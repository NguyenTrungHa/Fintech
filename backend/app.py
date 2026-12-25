"""SmartSpend – API FastAPI. Đồ án học tập, không phải phần mềm ngân hàng.

database.py   bảng dữ liệu và nâng cấp từ bản cũ
security.py   mật khẩu, phiên, CSRF, chống dò mật khẩu
classify.py   đọc câu ghi nhanh, đoán danh mục, đọc sao kê CSV, dò giao dịch trùng
insights.py   số liệu tháng, dự báo, cảnh báo
seed.py       dữ liệu mẫu của tài khoản demo
"""
from __future__ import annotations

import mimetypes
import os
import re
import sqlite3
from contextlib import asynccontextmanager
from datetime import date, timedelta
from pathlib import Path
from typing import Annotated, Literal

from fastapi import Depends, FastAPI, HTTPException, Query, Request, Response
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from fastapi.staticfiles import StaticFiles
from pydantic import AfterValidator, BaseModel, Field, StringConstraints

from . import classify, database as db, insights, security
from .security import current_user, writer
from .seed import BUDGETS as DEFAULT_BUDGETS, seed_demo

VERSION = "8.0"
FRONTEND = Path(__file__).resolve().parent.parent / "frontend"
MAX_MONEY = 100_000_000_000
BUILTIN = {"food": "Ăn uống", "housing": "Nhà ở", "transport": "Đi lại", "shopping": "Mua sắm",
           "entertainment": "Giải trí", "education": "Học tập", "other": "Khác",
           "salary": "Lương", "parttime": "Làm thêm", "other_income": "Thu nhập khác"}
INCOME = ("salary", "parttime", "other_income")
EXPENSE = tuple(c for c in BUILTIN if c not in INCOME)
ICONS = Literal["travel", "pet", "health", "gift", "coffee", "card", "sport", "baby", "phone", "clothes"]

# Windows có thể khai báo .js là text/plain trong registry, khiến trình duyệt từ chối chạy file.
mimetypes.add_type("text/javascript", ".js")
mimetypes.add_type("font/woff2", ".woff2")


# ---------- Kiểu dữ liệu đầu vào ----------
def _valid_date(value: str) -> str:
    if not re.fullmatch(r"20\d\d-\d\d-\d\d", value):
        raise ValueError("Ngày không hợp lệ.")
    try:
        date.fromisoformat(value)
    except ValueError:
        raise ValueError("Ngày không hợp lệ.") from None
    return value


def _valid_month(value: str) -> str:
    if not re.fullmatch(r"20\d\d-(0[1-9]|1[0-2])", value):
        raise ValueError("Tháng phải theo dạng YYYY-MM.")
    return value


Day = Annotated[str, AfterValidator(_valid_date)]
Month = Annotated[str, AfterValidator(_valid_month)]
Money = Annotated[int, Field(strict=True, ge=1000, le=MAX_MONEY)]
Kind = Literal["income", "expense"]


def Text(low: int, high: int):
    return Annotated[str, StringConstraints(strip_whitespace=True, min_length=low, max_length=high)]


class Registration(BaseModel):
    username: str
    fullName: Text(2, 70)
    email: Text(3, 120)
    password: Annotated[str, Field(min_length=8, max_length=128)]
    consent: bool = False


class Login(BaseModel):
    username: Text(1, 120)
    password: Annotated[str, Field(max_length=128)]


class PasswordChange(BaseModel):
    current: Annotated[str, Field(max_length=128)]
    new: Annotated[str, Field(min_length=8, max_length=128)]


class PasswordOnly(BaseModel):
    password: Annotated[str, Field(max_length=128)]


class Profile(BaseModel):
    fullName: Text(2, 70)


class Transaction(BaseModel):
    type: Kind
    category: str
    amount: Money
    description: Text(1, 80)
    date: Day
    walletId: str


class Bulk(BaseModel):
    transactions: Annotated[list[Transaction], Field(min_length=1, max_length=2000)]


class Statement(BaseModel):
    text: Annotated[str, Field(min_length=1, max_length=2_000_000)]


class Wallet(BaseModel):
    name: Text(1, 35)
    kind: Literal["cash", "bank", "ewallet"]
    opening: Annotated[int, Field(strict=True, ge=-MAX_MONEY, le=MAX_MONEY)] = 0


class Transfer(BaseModel):
    fromWallet: str
    toWallet: str
    amount: Money
    date: Day
    note: Text(0, 80) = ""


class Recurring(BaseModel):
    type: Kind
    category: str
    walletId: str
    amount: Money
    description: Text(1, 80)
    frequency: Literal["weekly", "monthly"]
    nextDate: Day


class Active(BaseModel):
    active: bool


class Limit(BaseModel):
    amount: Money


class Setup(BaseModel):
    monthly: Annotated[int, Field(strict=True, ge=500_000, le=MAX_MONEY)]
    cash: Annotated[int, Field(strict=True, ge=0, le=MAX_MONEY)] = 0
    bank: Annotated[int, Field(strict=True, ge=0, le=MAX_MONEY)] = 0


class CopyFrom(BaseModel):
    source: Month


class Category(BaseModel):
    name: Text(2, 35)
    icon: ICONS


# ---------- Ứng dụng ----------
@asynccontextmanager
async def lifespan(_app: FastAPI):
    with db.database() as con:
        db.create_tables(con)
        if os.environ.get("SMARTSPEND_ENABLE_DEMO", "1") == "1" and \
                not con.execute("SELECT 1 FROM users WHERE username='demo'").fetchone():
            user_id = con.execute("""INSERT INTO users(username,email,password_hash,full_name,is_demo)
                VALUES('demo','demo@smartspend.local',?,'Sinh viên Demo',1)""",
                                  (security.hash_password("Demo123!"),)).lastrowid
            seed_demo(con, user_id)
    yield


app = FastAPI(title="SmartSpend API", version=VERSION, lifespan=lifespan,
              description="Quản lý chi tiêu và lập ngân sách cá nhân – đồ án FinTech")


@app.middleware("http")
async def security_headers(request: Request, call_next):
    response = await call_next(request)
    response.headers["X-Content-Type-Options"] = "nosniff"
    response.headers["X-Frame-Options"] = "DENY"
    response.headers["Referrer-Policy"] = "same-origin"
    if request.url.path.startswith("/api/"):
        response.headers["Cache-Control"] = "no-store"
    else:
        response.headers["Cache-Control"] = "no-cache"  # luôn hỏi lại server, tránh thấy giao diện bản cũ
    if request.url.path not in ("/docs", "/redoc"):  # hai trang này tải Swagger từ CDN
        response.headers["Content-Security-Policy"] = (
            "default-src 'self'; style-src 'self' 'unsafe-inline'; img-src 'self' data:; "
            "base-uri 'none'; form-action 'self'; frame-ancestors 'none'")
    return response


FIELDS = {"amount": "Số tiền", "description": "Mô tả", "monthly": "Số tiền định chi", "name": "Tên", "fullName": "Họ tên", "password": "Mật khẩu",
          "new": "Mật khẩu mới", "date": "Ngày", "nextDate": "Ngày bắt đầu",
          "month": "Tháng", "email": "Email", "opening": "Số dư ban đầu"}


@app.exception_handler(RequestValidationError)
async def vietnamese_errors(_request, error: RequestValidationError):
    """Đổi lỗi kiểm tra dữ liệu mặc định (tiếng Anh) thành một câu tiếng Việt."""
    first = error.errors()[0]
    field = FIELDS.get(str(first["loc"][-1]), str(first["loc"][-1]))
    ctx = first.get("ctx", {})
    detail = {
        "string_too_short": f"{field} phải có ít nhất {ctx.get('min_length')} ký tự.",
        "string_too_long": f"{field} chỉ được dài tối đa {ctx.get('max_length')} ký tự.",
        "greater_than_equal": f"{field} quá nhỏ (tối thiểu {ctx.get('ge', 0):,} ₫).".replace(",", "."),
        "less_than_equal": f"{field} quá lớn.",
        "missing": f"Thiếu thông tin: {field}.",
    }.get(first["type"], f"{field} không hợp lệ.")
    return JSONResponse({"detail": detail}, status_code=422)


# ---------- Hàm dùng chung ----------
def custom_names(con, user_id) -> dict[str, str]:
    return {r["id"]: r["name"] for r in con.execute("SELECT id,name FROM categories WHERE user_id=?", (user_id,))}


def check_category(con, user_id, type_, category):
    if category in (INCOME if type_ == "income" else EXPENSE):
        return
    if type_ == "expense" and category in custom_names(con, user_id):
        return
    raise HTTPException(422, "Danh mục không tồn tại hoặc không khớp với loại thu/chi.")


def check_wallet(con, user_id, wallet_id):
    if not con.execute("SELECT 1 FROM wallets WHERE user_id=? AND id=?", (user_id, wallet_id)).fetchone():
        raise HTTPException(422, "Ví không tồn tại.")


def changed(cursor, what: str):
    if cursor.rowcount == 0:
        raise HTTPException(404, f"Không tìm thấy {what}.")
    return {"ok": True}


def insert_transaction(con, user_id, t: Transaction, recurring_id=None, tx_id=None):
    tx_id = tx_id or db.new_id()
    con.execute("""INSERT OR IGNORE INTO transactions
        (id,user_id,type,category,amount,description,tx_date,wallet_id,recurring_id) VALUES(?,?,?,?,?,?,?,?,?)""",
                (tx_id, user_id, t.type, t.category, t.amount, t.description, t.date, t.walletId, recurring_id))
    return tx_id


def post_due_recurring(con, user_id) -> int:
    """Ghi các khoản định kỳ đã tới hạn. Mã giao dịch cố định theo ngày nên gọi lại không bị ghi trùng."""
    today, posted = db.today(), 0
    for r in con.execute("SELECT * FROM recurring WHERE user_id=? AND active=1 AND next_date<=?",
                         (user_id, today.isoformat())).fetchall():
        when = date.fromisoformat(r["next_date"])
        while when <= today:
            insert_transaction(con, user_id, Transaction(
                type=r["type"], category=r["category"], amount=r["amount"], description=r["description"],
                date=when.isoformat(), walletId=r["wallet_id"]), r["id"], f"rec-{r['id']}-{when}")
            when, posted = insights.next_occurrence(when, r["frequency"], r["anchor_day"]), posted + 1
        con.execute("UPDATE recurring SET next_date=? WHERE user_id=? AND id=?", (when.isoformat(), user_id, r["id"]))
    return posted


def inherit_budget(con, user_id, month):
    """Tháng mới lấy hạn mức của tháng gần nhất trước đó; người dùng sửa riêng được."""
    if con.execute("SELECT 1 FROM budget_months WHERE user_id=? AND month=?", (user_id, month)).fetchone():
        return
    source = con.execute("SELECT MAX(month) FROM budget_months WHERE user_id=? AND month<?", (user_id, month)).fetchone()[0]
    con.execute("INSERT INTO budget_months(user_id,month) VALUES(?,?)", (user_id, month))
    if source:
        con.execute("""INSERT INTO budgets(user_id,month,category,amount)
            SELECT user_id,?,category,amount FROM budgets WHERE user_id=? AND month=?""", (month, user_id, source))


# ---------- Tài khoản ----------
@app.get("/api/health", tags=["Hệ thống"])
def health():
    return {"status": "ok", "service": "smartspend-backend", "version": VERSION}


@app.post("/api/auth/register", status_code=201, tags=["Tài khoản"])
def register(data: Registration, response: Response, request: Request):
    username, email = data.username.strip().lower(), data.email.lower()
    if not re.fullmatch(r"[a-z0-9_.-]{4,32}", username):
        raise HTTPException(422, "Tên đăng nhập dài 4–32 ký tự, chỉ gồm chữ không dấu, số, dấu chấm, gạch dưới, gạch ngang.")
    if not re.fullmatch(r"[^\s@]+@[^\s@]+\.[^\s@]+", email):
        raise HTTPException(422, "Email không hợp lệ.")
    if not data.consent:
        raise HTTPException(422, "Bạn cần đồng ý cho SmartSpend xử lý dữ liệu thu chi để tạo tài khoản.")
    with db.database() as con:
        try:
            user_id = con.execute("INSERT INTO users(username,email,password_hash,full_name) VALUES(?,?,?,?)",
                                  (username, email, security.hash_password(data.password), data.fullName)).lastrowid
        except sqlite3.IntegrityError:
            raise HTTPException(409, "Tên đăng nhập hoặc email đã được sử dụng.") from None
        db.add_wallet(con, user_id, "Tiền mặt", "cash")
        month = f"{db.today():%Y-%m}"
        con.execute("INSERT INTO budget_months(user_id,month) VALUES(?,?)", (user_id, month))
        security.log_event(con, user_id, "register", request)
        row = con.execute("SELECT * FROM users WHERE id=?", (user_id,)).fetchone()
    return security.start_session(response, request, row)


@app.post("/api/auth/login", tags=["Tài khoản"])
def login(data: Login, response: Response, request: Request):
    row = security.check_login(data.username.lower(), data.password, request)
    return security.start_session(response, request, row)


@app.get("/api/auth/me", tags=["Tài khoản"])
def me(user=Depends(current_user)):
    return {"user": security.public_user(user), "csrfToken": user["csrf"]}


@app.post("/api/auth/logout", tags=["Tài khoản"])
def logout(response: Response, request: Request, user=Depends(writer)):
    with db.database() as con:
        con.execute("DELETE FROM sessions WHERE token_hash=? AND user_id=?", (security.token_digest(request), user["id"]))
    response.delete_cookie(security.COOKIE, path="/")
    return {"ok": True}


@app.patch("/api/account", tags=["Tài khoản"])
def rename_user(data: Profile, user=Depends(writer)):
    with db.database() as con:
        con.execute("UPDATE users SET full_name=? WHERE id=?", (data.fullName, user["id"]))
    return {"ok": True}


@app.post("/api/account/password", tags=["Tài khoản"])
def change_password(data: PasswordChange, request: Request, user=Depends(writer)):
    if user["is_demo"]:
        raise HTTPException(403, "Tài khoản demo dùng chung nên không đổi được mật khẩu.")
    if not security.verify_password(data.current, user["password_hash"]):
        raise HTTPException(400, "Mật khẩu hiện tại không đúng.")
    with db.database() as con:
        con.execute("UPDATE users SET password_hash=? WHERE id=?", (security.hash_password(data.new), user["id"]))
        # Đăng xuất mọi thiết bị khác, chỉ giữ phiên đang dùng.
        con.execute("DELETE FROM sessions WHERE user_id=? AND token_hash<>?", (user["id"], security.token_digest(request)))
        security.log_event(con, user["id"], "password_changed", request)
    return {"ok": True}


@app.get("/api/account/security-log", tags=["Tài khoản"])
def security_log(user=Depends(current_user)):
    with db.database() as con:
        return [dict(r) for r in con.execute(
            "SELECT event,ip,at FROM security_log WHERE user_id=? ORDER BY id DESC LIMIT 15", (user["id"],))]


@app.get("/api/account/export", tags=["Tài khoản"])
def export_account(user=Depends(current_user)):
    """Toàn bộ dữ liệu cá nhân đang lưu, để người dùng xem và mang đi."""
    data = {"exportedAt": db.today().isoformat(), "user": security.public_user(user)}
    with db.database() as con:
        for table in ("wallets", "categories", "transactions", "transfers", "recurring", "budgets",
                      "security_log"):
            rows = con.execute(f"SELECT * FROM {table} WHERE user_id=?", (user["id"],))
            data[table] = [{k: r[k] for k in r.keys() if k != "user_id"} for r in rows]
    return data


@app.delete("/api/account", tags=["Tài khoản"])
def delete_account(data: PasswordOnly, response: Response, user=Depends(writer)):
    if user["is_demo"]:
        raise HTTPException(403, "Không xóa được tài khoản demo.")
    if not security.verify_password(data.password, user["password_hash"]):
        raise HTTPException(400, "Mật khẩu không đúng.")
    with db.database() as con:  # Các bảng khác xóa theo nhờ ON DELETE CASCADE.
        con.execute("DELETE FROM users WHERE id=?", (user["id"],))
        con.execute("DELETE FROM login_failures WHERE username=?", (user["username"].lower(),))
    response.delete_cookie(security.COOKIE, path="/")
    return {"ok": True}


@app.post("/api/demo/reset", tags=["Tài khoản"])
def reset_demo(user=Depends(writer)):
    if not user["is_demo"]:
        raise HTTPException(403, "Chỉ tài khoản demo mới khôi phục được dữ liệu mẫu.")
    with db.database() as con:
        for table in ("transactions", "transfers", "recurring", "wallets", "categories",
                      "budgets", "budget_months"):
            con.execute(f"DELETE FROM {table} WHERE user_id=?", (user["id"],))
        con.execute("UPDATE users SET full_name='Sinh viên Demo' WHERE id=?", (user["id"],))
        seed_demo(con, user["id"])
    return {"ok": True}


# ---------- Đọc dữ liệu ----------
@app.get("/api/state", tags=["Đọc dữ liệu"])
def get_state(user=Depends(current_user)):
    """Dữ liệu để dựng giao diện. Trước khi trả về, ghi các khoản định kỳ đã tới hạn."""
    uid, today = user["id"], db.today().isoformat()
    with db.database() as con:
        posted = post_due_recurring(con, uid)
        inherit_budget(con, uid, today[:7])

        def rows(sql, *args):
            return [dict(r) for r in con.execute(sql, args)]

        return {
            "today": today, "posted": posted, "csrfToken": user["csrf"],
            "user": security.public_user(user),
            # Số dư = số dư ban đầu + thu - chi + tiền chuyển đến - tiền chuyển đi, tính tới hôm nay.
            "wallets": rows("""SELECT id,name,kind,opening, opening
                + (SELECT COALESCE(SUM(CASE type WHEN 'income' THEN amount ELSE -amount END),0) FROM transactions
                   WHERE user_id=w.user_id AND wallet_id=w.id AND tx_date<=?2)
                + (SELECT COALESCE(SUM(CASE WHEN to_wallet=w.id THEN amount ELSE -amount END),0) FROM transfers
                   WHERE user_id=w.user_id AND (to_wallet=w.id OR from_wallet=w.id) AND tx_date<=?2) AS balance
                FROM wallets w WHERE user_id=?1 ORDER BY position""", uid, today),
            "transactions": rows("""SELECT id,type,category,amount,description,tx_date AS date,wallet_id AS walletId,
                recurring_id AS recurringId FROM transactions WHERE user_id=? ORDER BY tx_date DESC, rowid DESC""", uid),
            "transfers": rows("""SELECT id,from_wallet AS fromWallet,to_wallet AS toWallet,amount,note,tx_date AS date
                FROM transfers WHERE user_id=? ORDER BY tx_date DESC, rowid DESC""", uid),
            "recurring": rows("""SELECT id,type,category,wallet_id AS walletId,amount,description,frequency,
                next_date AS nextDate,active FROM recurring WHERE user_id=? ORDER BY active DESC,next_date""", uid),
            "categories": rows("SELECT id,name,icon,color FROM categories WHERE user_id=? ORDER BY rowid", uid),
            "budgetMonths": [r["month"] for r in con.execute(
                "SELECT month FROM budget_months WHERE user_id=? ORDER BY month", (uid,))],
        }


@app.get("/api/summary", tags=["Đọc dữ liệu"])
def summary(month: Month, user=Depends(current_user)):
    """Số liệu một tháng: tổng thu chi, ngân sách, so với tháng trước, dự báo và cảnh báo."""
    first = insights.shift_month(month, -6) + "-01"
    with db.database() as con:
        transactions = con.execute("""SELECT type,category,amount,description,tx_date,recurring_id FROM transactions
            WHERE user_id=? AND tx_date>=? AND tx_date<=?""", (user["id"], first, month + "-31")).fetchall()
        budgets = con.execute("SELECT category,amount FROM budgets WHERE user_id=? AND month=? ORDER BY amount DESC",
                              (user["id"], month)).fetchall()
        rules = con.execute("SELECT * FROM recurring WHERE user_id=? AND active=1", (user["id"],)).fetchall()
        names = BUILTIN | custom_names(con, user["id"])
    return insights.summarize(month, transactions, budgets, rules, names, db.today())


# ---------- Giao dịch ----------
@app.get("/api/quick-entry", tags=["Giao dịch"])
def quick_entry(text: Annotated[str, Query(min_length=1, max_length=120)], user=Depends(current_user)):
    """Đọc câu như 'cơm trưa 45k hôm qua' thành số tiền, mô tả, ngày và danh mục."""
    amount, description, when = classify.parse_quick(text, db.today())
    with db.database() as con:
        history = classify.build_history(con.execute(
            "SELECT type,category,description FROM transactions WHERE user_id=?", (user["id"],)))
        type_, category, source = classify.guess_category(description, None, history, custom_names(con, user["id"]))
    return {"amount": amount, "description": description, "date": when.isoformat(),
            "type": type_, "category": category, "source": source}


@app.post("/api/transactions", status_code=201, tags=["Giao dịch"])
def add_transaction(data: Transaction, user=Depends(writer)):
    with db.database() as con:
        check_category(con, user["id"], data.type, data.category)
        check_wallet(con, user["id"], data.walletId)
        return {"id": insert_transaction(con, user["id"], data)}


@app.put("/api/transactions/{tx_id}", tags=["Giao dịch"])
def edit_transaction(tx_id: str, data: Transaction, user=Depends(writer)):
    with db.database() as con:
        check_category(con, user["id"], data.type, data.category)
        check_wallet(con, user["id"], data.walletId)
        return changed(con.execute("""UPDATE transactions SET type=?,category=?,amount=?,description=?,tx_date=?,wallet_id=?
            WHERE user_id=? AND id=?""", (data.type, data.category, data.amount, data.description, data.date,
                                         data.walletId, user["id"], tx_id)), "giao dịch")


@app.delete("/api/transactions/{tx_id}", tags=["Giao dịch"])
def delete_transaction(tx_id: str, user=Depends(writer)):
    with db.database() as con:
        return changed(con.execute("DELETE FROM transactions WHERE user_id=? AND id=?", (user["id"], tx_id)), "giao dịch")


@app.post("/api/import/preview", tags=["Giao dịch"])
def preview_statement(data: Statement, user=Depends(current_user)):
    """Đọc sao kê CSV và đoán danh mục. Chưa lưu gì; người dùng xem lại rồi mới nhập."""
    with db.database() as con:
        existing = con.execute("SELECT type,category,amount,description,tx_date FROM transactions WHERE user_id=?",
                               (user["id"],)).fetchall()
        custom = custom_names(con, user["id"])
    names = {classify.plain(n): ("income" if c in INCOME else "expense", c) for c, n in (BUILTIN | custom).items()}
    try:
        rows, skipped = classify.parse_statement(data.text, classify.build_history(existing), custom, names)
    except ValueError as error:
        raise HTTPException(422, str(error)) from None
    except classify.csv.Error:
        raise HTTPException(422, "File không đúng định dạng CSV.") from None
    classify.mark_duplicates(rows, existing)
    return {"rows": rows[:2000], "skipped": skipped, "truncated": len(rows) > 2000}


@app.post("/api/transactions/bulk", status_code=201, tags=["Giao dịch"])
def add_many(data: Bulk, user=Depends(writer)):
    with db.database() as con:  # Một dòng sai thì không dòng nào được lưu.
        for t in data.transactions:
            check_category(con, user["id"], t.type, t.category)
            check_wallet(con, user["id"], t.walletId)
            insert_transaction(con, user["id"], t)
    return {"added": len(data.transactions)}


# ---------- Ví và chuyển tiền ----------
@app.post("/api/wallets", status_code=201, tags=["Ví"])
def create_wallet(data: Wallet, user=Depends(writer)):
    with db.database() as con:
        if con.execute("SELECT COUNT(*) FROM wallets WHERE user_id=?", (user["id"],)).fetchone()[0] >= 20:
            raise HTTPException(422, "Mỗi tài khoản có tối đa 20 ví.")
        return {"id": db.add_wallet(con, user["id"], data.name, data.kind, data.opening)}


@app.put("/api/wallets/{wallet_id}", tags=["Ví"])
def edit_wallet(wallet_id: str, data: Wallet, user=Depends(writer)):
    with db.database() as con:
        return changed(con.execute("UPDATE wallets SET name=?,kind=?,opening=? WHERE user_id=? AND id=?",
                                   (data.name, data.kind, data.opening, user["id"], wallet_id)), "ví")


@app.delete("/api/wallets/{wallet_id}", tags=["Ví"])
def delete_wallet(wallet_id: str, user=Depends(writer)):
    uid = user["id"]
    with db.database() as con:
        used = con.execute("""SELECT (SELECT COUNT(*) FROM transactions WHERE user_id=?1 AND wallet_id=?2)
            + (SELECT COUNT(*) FROM transfers WHERE user_id=?1 AND (from_wallet=?2 OR to_wallet=?2))
            + (SELECT COUNT(*) FROM recurring WHERE user_id=?1 AND wallet_id=?2)""", (uid, wallet_id)).fetchone()[0]
        if used:
            raise HTTPException(409, "Ví này đã có giao dịch nên không xóa được, vì sẽ làm sai số dư.")
        if con.execute("SELECT COUNT(*) FROM wallets WHERE user_id=?", (uid,)).fetchone()[0] == 1:
            raise HTTPException(409, "Cần giữ lại ít nhất một ví.")
        return changed(con.execute("DELETE FROM wallets WHERE user_id=? AND id=?", (uid, wallet_id)), "ví")


@app.post("/api/transfers", status_code=201, tags=["Ví"])
def add_transfer(data: Transfer, user=Depends(writer)):
    """Chuyển giữa hai ví của mình: không tính là thu nhập hay chi tiêu."""
    if data.fromWallet == data.toWallet:
        raise HTTPException(422, "Ví chuyển và ví nhận phải khác nhau.")
    with db.database() as con:
        check_wallet(con, user["id"], data.fromWallet)
        check_wallet(con, user["id"], data.toWallet)
        transfer_id = db.new_id()
        con.execute("INSERT INTO transfers(id,user_id,from_wallet,to_wallet,amount,note,tx_date) VALUES(?,?,?,?,?,?,?)",
                    (transfer_id, user["id"], data.fromWallet, data.toWallet, data.amount, data.note, data.date))
    return {"id": transfer_id}


@app.delete("/api/transfers/{transfer_id}", tags=["Ví"])
def delete_transfer(transfer_id: str, user=Depends(writer)):
    with db.database() as con:
        return changed(con.execute("DELETE FROM transfers WHERE user_id=? AND id=?", (user["id"], transfer_id)), "lần chuyển tiền")


# ---------- Khoản định kỳ ----------
def check_recurring(con, user_id, data: Recurring):
    check_category(con, user_id, data.type, data.category)
    check_wallet(con, user_id, data.walletId)
    if date.fromisoformat(data.nextDate) < db.today() - timedelta(days=31):
        raise HTTPException(422, "Ngày bắt đầu không được sớm hơn 31 ngày trước.")


@app.post("/api/recurring", status_code=201, tags=["Định kỳ"])
def add_recurring(data: Recurring, user=Depends(writer)):
    rule_id = db.new_id()
    with db.database() as con:
        check_recurring(con, user["id"], data)
        con.execute("""INSERT INTO recurring(id,user_id,type,category,wallet_id,amount,description,frequency,anchor_day,next_date)
            VALUES(?,?,?,?,?,?,?,?,?,?)""", (rule_id, user["id"], data.type, data.category, data.walletId, data.amount,
                                            data.description, data.frequency, int(data.nextDate[8:]), data.nextDate))
    return {"id": rule_id}


@app.put("/api/recurring/{rule_id}", tags=["Định kỳ"])
def edit_recurring(rule_id: str, data: Recurring, user=Depends(writer)):
    """Chỉ áp dụng cho các lần sau; giao dịch đã ghi giữ nguyên."""
    with db.database() as con:
        check_recurring(con, user["id"], data)
        old = con.execute("SELECT next_date,anchor_day FROM recurring WHERE user_id=? AND id=?", (user["id"], rule_id)).fetchone()
        # Không đổi ngày thì giữ ngày hẹn gốc (hẹn 31 không bị đổi thành 28 sau tháng 2).
        anchor = old["anchor_day"] if old and old["next_date"] == data.nextDate else int(data.nextDate[8:])
        return changed(con.execute("""UPDATE recurring SET type=?,category=?,wallet_id=?,amount=?,description=?,frequency=?,
            anchor_day=?,next_date=? WHERE user_id=? AND id=?""", (data.type, data.category, data.walletId, data.amount,
            data.description, data.frequency, anchor, data.nextDate, user["id"], rule_id)), "khoản định kỳ")


@app.patch("/api/recurring/{rule_id}", tags=["Định kỳ"])
def toggle_recurring(rule_id: str, data: Active, user=Depends(writer)):
    with db.database() as con:
        r = con.execute("SELECT * FROM recurring WHERE user_id=? AND id=?", (user["id"], rule_id)).fetchone()
        if not r:
            raise HTTPException(404, "Không tìm thấy khoản định kỳ.")
        when = date.fromisoformat(r["next_date"])
        while data.active and not r["active"] and when < db.today():  # bật lại thì bỏ qua các kỳ đã lỡ
            when = insights.next_occurrence(when, r["frequency"], r["anchor_day"])
        con.execute("UPDATE recurring SET active=?,next_date=? WHERE user_id=? AND id=?",
                    (int(data.active), when.isoformat(), user["id"], rule_id))
    return {"ok": True}


@app.delete("/api/recurring/{rule_id}", tags=["Định kỳ"])
def delete_recurring(rule_id: str, user=Depends(writer)):
    with db.database() as con:
        return changed(con.execute("DELETE FROM recurring WHERE user_id=? AND id=?", (user["id"], rule_id)), "khoản định kỳ")


# ---------- Ngân sách và danh mục ----------
@app.put("/api/budgets/{month}/{category}", tags=["Ngân sách"])
def set_budget(month: Month, category: str, data: Limit, user=Depends(writer)):
    """Đặt hoặc sửa hạn mức của MỘT danh mục trong MỘT tháng."""
    with db.database() as con:
        check_category(con, user["id"], "expense", category)
        con.execute("INSERT OR IGNORE INTO budget_months(user_id,month) VALUES(?,?)", (user["id"], month))
        con.execute("""INSERT INTO budgets(user_id,month,category,amount) VALUES(?,?,?,?)
            ON CONFLICT(user_id,month,category) DO UPDATE SET amount=excluded.amount""",
                    (user["id"], month, category, data.amount))
    return {"ok": True}


@app.delete("/api/budgets/{month}/{category}", tags=["Ngân sách"])
def delete_budget(month: Month, category: str, user=Depends(writer)):
    """Chỉ xóa hạn mức của tháng này. Giao dịch, danh mục và các tháng khác giữ nguyên."""
    with db.database() as con:
        return changed(con.execute("DELETE FROM budgets WHERE user_id=? AND month=? AND category=?",
                                   (user["id"], month, category)), "ngân sách trong tháng này")


@app.post("/api/budgets/{month}/copy", tags=["Ngân sách"])
def copy_budget(month: Month, data: CopyFrom, user=Depends(writer)):
    """Thay toàn bộ hạn mức của tháng bằng hạn mức của tháng khác."""
    uid = user["id"]
    with db.database() as con:
        if month == data.source or not con.execute("SELECT 1 FROM budgets WHERE user_id=? AND month=?",
                                                   (uid, data.source)).fetchone():
            raise HTTPException(404, "Tháng nguồn chưa có hạn mức nào để chép.")
        con.execute("DELETE FROM budgets WHERE user_id=? AND month=?", (uid, month))
        con.execute("INSERT OR IGNORE INTO budget_months(user_id,month) VALUES(?,?)", (uid, month))
        con.execute("""INSERT INTO budgets(user_id,month,category,amount)
            SELECT user_id,?,category,amount FROM budgets WHERE user_id=? AND month=?""", (month, uid, data.source))
    return {"ok": True}


@app.post("/api/setup", tags=["Ngân sách"])
def setup(data: Setup, user=Depends(writer)):
    """Bước đầu cho tài khoản mới: chia tổng tiền định chi thành hạn mức gợi ý và đặt số dư hai ví."""
    uid, month = user["id"], f"{db.today():%Y-%m}"
    with db.database() as con:
        if con.execute("SELECT 1 FROM budgets WHERE user_id=?1 UNION SELECT 1 FROM transactions WHERE user_id=?1", (uid,)).fetchone():
            raise HTTPException(409, "Tài khoản đã có dữ liệu. Hãy sửa hạn mức ở trang Ngân sách.")
        whole = sum(DEFAULT_BUDGETS.values())
        limits = {c: data.monthly * v // whole // 10_000 * 10_000 for c, v in DEFAULT_BUDGETS.items()}
        limits["food"] += data.monthly - sum(limits.values())  # phần lẻ do làm tròn dồn vào ăn uống
        con.execute("INSERT OR IGNORE INTO budget_months(user_id,month) VALUES(?,?)", (uid, month))
        con.executemany("INSERT INTO budgets(user_id,month,category,amount) VALUES(?,?,?,?)",
                        [(uid, month, c, v) for c, v in limits.items()])
        con.execute("UPDATE wallets SET opening=? WHERE user_id=? AND kind='cash'", (data.cash, uid))
        if data.bank:
            db.add_wallet(con, uid, "Thẻ ngân hàng", "bank", data.bank)
    return {"ok": True}


def check_category_name(con, user_id, name, own_id=None):
    taken = {n.casefold() for n in BUILTIN.values()}
    taken |= {n.casefold() for c, n in custom_names(con, user_id).items() if c != own_id}
    if name.casefold() in taken:
        raise HTTPException(409, "Đã có danh mục trùng tên.")


@app.post("/api/categories", status_code=201, tags=["Ngân sách"])
def add_category(data: Category, user=Depends(writer)):
    palette = ("#7a6a9b", "#b0713a", "#3f8079", "#a8566e", "#4a6fa0", "#7d8440")
    with db.database() as con:
        check_category_name(con, user["id"], data.name)
        count = len(custom_names(con, user["id"]))
        if count >= 50:
            raise HTTPException(422, "Tối đa 50 danh mục tự tạo.")
        category_id = "custom_" + db.new_id()[:24]
        con.execute("INSERT INTO categories(id,user_id,name,icon,color) VALUES(?,?,?,?,?)",
                    (category_id, user["id"], data.name, data.icon, palette[count % len(palette)]))
    return {"id": category_id}


@app.put("/api/categories/{category_id}", tags=["Ngân sách"])
def edit_category(category_id: str, data: Category, user=Depends(writer)):
    with db.database() as con:
        check_category_name(con, user["id"], data.name, category_id)
        return changed(con.execute("UPDATE categories SET name=?,icon=? WHERE user_id=? AND id=?",
                                   (data.name, data.icon, user["id"], category_id)), "danh mục tự tạo")


@app.delete("/api/categories/{category_id}", tags=["Ngân sách"])
def delete_category(category_id: str, user=Depends(writer)):
    with db.database() as con:
        for table in ("transactions", "recurring"):
            if con.execute(f"SELECT 1 FROM {table} WHERE user_id=? AND category=?", (user["id"], category_id)).fetchone():
                raise HTTPException(409, "Danh mục đang có giao dịch. Hãy chuyển các giao dịch đó sang danh mục khác trước.")
        result = changed(con.execute("DELETE FROM categories WHERE user_id=? AND id=?", (user["id"], category_id)), "danh mục tự tạo")
        con.execute("DELETE FROM budgets WHERE user_id=? AND category=?", (user["id"], category_id))
        return result


app.mount("/", StaticFiles(directory=str(FRONTEND), html=True), name="frontend")
