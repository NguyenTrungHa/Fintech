"""Kết nối SQLite, tạo bảng và nâng cấp dữ liệu từ bản v3–v5."""
from __future__ import annotations

import os
import sqlite3
from contextlib import contextmanager
from datetime import date, datetime
from pathlib import Path
from uuid import uuid4
from zoneinfo import ZoneInfo

HERE = Path(__file__).resolve().parent
DATABASE = Path(os.environ.get("SMARTSPEND_DB", HERE / "data" / "smartspend.sqlite3"))

SCHEMA = """
CREATE TABLE IF NOT EXISTS users (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    username TEXT NOT NULL UNIQUE COLLATE NOCASE,
    email TEXT NOT NULL UNIQUE COLLATE NOCASE,
    password_hash TEXT NOT NULL,
    full_name TEXT NOT NULL,
    is_demo INTEGER NOT NULL DEFAULT 0,
    created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
);
CREATE TABLE IF NOT EXISTS sessions (
    token_hash TEXT PRIMARY KEY,
    user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    csrf TEXT NOT NULL,
    expires_at INTEGER NOT NULL
);
CREATE TABLE IF NOT EXISTS login_failures (
    username TEXT NOT NULL, ip TEXT NOT NULL, at INTEGER NOT NULL
);
CREATE TABLE IF NOT EXISTS security_log (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    event TEXT NOT NULL, ip TEXT NOT NULL, at TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS categories (
    id TEXT NOT NULL,
    user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    name TEXT NOT NULL, icon TEXT NOT NULL, color TEXT NOT NULL,
    PRIMARY KEY (user_id, id)
);
CREATE TABLE IF NOT EXISTS wallets (
    id TEXT NOT NULL,
    user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    name TEXT NOT NULL,
    kind TEXT NOT NULL CHECK(kind IN ('cash','bank','ewallet')),
    opening INTEGER NOT NULL DEFAULT 0,
    position INTEGER NOT NULL DEFAULT 0,
    PRIMARY KEY (user_id, id)
);
CREATE TABLE IF NOT EXISTS transactions (
    id TEXT NOT NULL,
    user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    type TEXT NOT NULL CHECK(type IN ('income','expense')),
    category TEXT NOT NULL, amount INTEGER NOT NULL CHECK(amount >= 1000),
    description TEXT NOT NULL, tx_date TEXT NOT NULL,
    wallet_id TEXT, recurring_id TEXT,
    PRIMARY KEY (user_id, id)
);
CREATE INDEX IF NOT EXISTS transactions_month_idx ON transactions(user_id,tx_date);
CREATE TABLE IF NOT EXISTS transfers (
    id TEXT NOT NULL,
    user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    from_wallet TEXT NOT NULL, to_wallet TEXT NOT NULL,
    amount INTEGER NOT NULL CHECK(amount >= 1000),
    note TEXT NOT NULL DEFAULT '', tx_date TEXT NOT NULL,
    PRIMARY KEY (user_id, id)
);
CREATE TABLE IF NOT EXISTS recurring (
    id TEXT NOT NULL,
    user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    type TEXT NOT NULL CHECK(type IN ('income','expense')),
    category TEXT NOT NULL, wallet_id TEXT NOT NULL,
    amount INTEGER NOT NULL CHECK(amount >= 1000),
    description TEXT NOT NULL,
    frequency TEXT NOT NULL CHECK(frequency IN ('weekly','monthly')),
    anchor_day INTEGER NOT NULL,
    next_date TEXT NOT NULL,
    active INTEGER NOT NULL DEFAULT 1,
    PRIMARY KEY (user_id, id)
);
CREATE TABLE IF NOT EXISTS budget_months (
    user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    month TEXT NOT NULL,
    PRIMARY KEY (user_id, month)
);
CREATE TABLE IF NOT EXISTS budgets (
    user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    month TEXT NOT NULL, category TEXT NOT NULL,
    amount INTEGER NOT NULL CHECK(amount >= 1000),
    PRIMARY KEY (user_id, month, category)
);
"""

# v3–v5 lưu biểu tượng bằng emoji; v6 lưu tên icon để frontend tự vẽ SVG.
OLD_ICONS = {"✈️": "travel", "🐾": "pet", "💊": "health", "🎁": "gift", "☕": "coffee", "💳": "card"}


@contextmanager
def database():
    DATABASE.parent.mkdir(parents=True, exist_ok=True)
    con = sqlite3.connect(DATABASE, timeout=15)
    con.row_factory = sqlite3.Row
    con.execute("PRAGMA foreign_keys = ON")
    try:
        yield con
        con.commit()
    except Exception:
        con.rollback()
        raise
    finally:
        con.close()


def today() -> date:
    return datetime.now(ZoneInfo("Asia/Ho_Chi_Minh")).date()


def new_id() -> str:
    return uuid4().hex


def create_tables(con: sqlite3.Connection) -> None:
    con.executescript(SCHEMA)
    _upgrade_from_v5(con)


def _upgrade_from_v5(con: sqlite3.Connection) -> None:
    """Chạy lại nhiều lần vẫn an toàn. Không xóa bất kỳ dòng dữ liệu cũ nào."""
    def columns(table):
        return {r["name"] for r in con.execute(f"PRAGMA table_info({table})")}

    for name in ("wallet_id", "recurring_id"):
        if name not in columns("transactions"):
            con.execute(f"ALTER TABLE transactions ADD COLUMN {name} TEXT")
    con.execute("INSERT OR IGNORE INTO budget_months(user_id,month) SELECT DISTINCT user_id,month FROM budgets")
    for emoji, key in OLD_ICONS.items():
        con.execute("UPDATE categories SET icon=? WHERE icon=?", (key, emoji))

    # Giao dịch cũ chưa thuộc ví nào: gom vào ví "Tiền mặt".
    for user in con.execute("SELECT id FROM users WHERE id NOT IN (SELECT user_id FROM wallets)").fetchall():
        add_wallet(con, user["id"], "Tiền mặt", "cash")
    con.execute("""UPDATE transactions SET wallet_id =
        (SELECT id FROM wallets w WHERE w.user_id = transactions.user_id ORDER BY position LIMIT 1)
        WHERE wallet_id IS NULL""")


def add_wallet(con, user_id: int, name: str, kind: str, opening: int = 0) -> str:
    wallet_id = new_id()
    position = con.execute("SELECT COALESCE(MAX(position),-1)+1 FROM wallets WHERE user_id=?", (user_id,)).fetchone()[0]
    con.execute("INSERT INTO wallets(id,user_id,name,kind,opening,position) VALUES(?,?,?,?,?,?)",
                (wallet_id, user_id, name, kind, opening, position))
    return wallet_id
