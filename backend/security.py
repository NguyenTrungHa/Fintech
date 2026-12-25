"""Mật khẩu, phiên đăng nhập, CSRF và chống dò mật khẩu."""
from __future__ import annotations

import hashlib
import hmac
import secrets
import sqlite3
import time
from datetime import datetime
from zoneinfo import ZoneInfo

from fastapi import Depends, HTTPException, Request, Response

from . import database as db

COOKIE = "smartspend_session"
SESSION_SECONDS = 7 * 24 * 3600
MAX_FAILURES = 5
LOCK_SECONDS = 15 * 60
ITERATIONS = 310_000


def hash_password(password: str) -> str:
    salt = secrets.token_bytes(16)
    digest = hashlib.pbkdf2_hmac("sha256", password.encode(), salt, ITERATIONS)
    return f"pbkdf2_sha256${ITERATIONS}${salt.hex()}${digest.hex()}"


def verify_password(password: str, stored: str) -> bool:
    try:
        algo, rounds, salt, expected = stored.split("$")
        if algo != "pbkdf2_sha256":
            return False
        actual = hashlib.pbkdf2_hmac("sha256", password.encode(), bytes.fromhex(salt), int(rounds))
        return hmac.compare_digest(actual, bytes.fromhex(expected))
    except (ValueError, TypeError):
        return False


# Dùng khi tên đăng nhập không tồn tại, để thời gian phản hồi không làm lộ tài khoản nào có thật.
_DUMMY_HASH = hash_password(secrets.token_hex(8))


def client_ip(request: Request) -> str:
    return request.client.host if request.client else "unknown"


def log_event(con, user_id: int, event: str, request: Request) -> None:
    now = datetime.now(ZoneInfo("Asia/Ho_Chi_Minh")).strftime("%Y-%m-%d %H:%M")
    con.execute("INSERT INTO security_log(user_id,event,ip,at) VALUES(?,?,?,?)",
                (user_id, event, client_ip(request), now))


def check_login(name: str, password: str, request: Request) -> sqlite3.Row:
    """Trả về tài khoản nếu đúng. Sai 5 lần trong 15 phút thì tạm khóa cặp (tài khoản, IP)."""
    ip, now = client_ip(request), int(time.time())
    with db.database() as con:
        con.execute("DELETE FROM login_failures WHERE at < ?", (now - LOCK_SECONDS,))
        row = con.execute("SELECT * FROM users WHERE username=? OR email=?", (name, name)).fetchone()
        # Đăng nhập bằng email hay tên đều tính chung một bộ đếm.
        key = row["username"].lower() if row else name[:120]
        failures = con.execute("SELECT COUNT(*) FROM login_failures WHERE username=? AND ip=?", (key, ip)).fetchone()[0]
    if failures >= MAX_FAILURES:
        raise HTTPException(429, "Bạn đã nhập sai 5 lần. Hãy thử lại sau 15 phút.")
    if not verify_password(password, row["password_hash"] if row else _DUMMY_HASH) or not row:
        with db.database() as con:
            con.execute("INSERT INTO login_failures(username,ip,at) VALUES(?,?,?)", (key, ip, now))
            if row:
                log_event(con, row["id"], "login_failed", request)
        raise HTTPException(401, "Tên đăng nhập hoặc mật khẩu không đúng.")
    with db.database() as con:
        con.execute("DELETE FROM login_failures WHERE username=? AND ip=?", (key, ip))
        log_event(con, row["id"], "login", request)
    return row


def public_user(row) -> dict:
    return {"id": row["id"], "username": row["username"], "fullName": row["full_name"],
            "email": row["email"], "isDemo": bool(row["is_demo"])}


def token_digest(request: Request) -> str:
    return hashlib.sha256(request.cookies.get(COOKIE, "").encode()).hexdigest()


def start_session(response: Response, request: Request, user) -> dict:
    token, csrf, now = secrets.token_urlsafe(40), secrets.token_urlsafe(32), int(time.time())
    with db.database() as con:
        con.execute("DELETE FROM sessions WHERE expires_at < ?", (now,))
        con.execute("INSERT INTO sessions(token_hash,user_id,csrf,expires_at) VALUES(?,?,?,?)",
                    (hashlib.sha256(token.encode()).hexdigest(), user["id"], csrf, now + SESSION_SECONDS))
    response.set_cookie(COOKIE, token, httponly=True, samesite="lax", path="/",
                        secure=request.url.scheme == "https", max_age=SESSION_SECONDS)
    return {"user": public_user(user), "csrfToken": csrf}


def current_user(request: Request):
    if not request.cookies.get(COOKIE):
        raise HTTPException(401, "Vui lòng đăng nhập.")
    with db.database() as con:
        row = con.execute("""SELECT s.csrf, u.* FROM sessions s JOIN users u ON s.user_id=u.id
            WHERE s.token_hash=? AND s.expires_at>?""", (token_digest(request), int(time.time()))).fetchone()
    if not row:
        raise HTTPException(401, "Phiên đăng nhập đã hết hạn. Hãy đăng nhập lại.")
    return row


def writer(request: Request, user=Depends(current_user)):
    """Mọi thao tác ghi đều phải gửi kèm CSRF token của phiên."""
    if not hmac.compare_digest(request.headers.get("x-csrf-token", "").encode(), user["csrf"].encode()):
        raise HTTPException(403, "Thiếu hoặc sai CSRF token. Hãy tải lại trang.")
    return user
