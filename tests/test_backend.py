"""Kiểm thử API. Chạy từ thư mục gốc: python -m pytest tests -q"""
import sqlite3
from datetime import date

import pytest
from fastapi.testclient import TestClient

from backend import classify, database, insights
from backend.app import app

TODAY = date(2026, 12, 16)


class Api:
    """TestClient tự gửi CSRF token và báo rõ mã lỗi khi khác mong đợi."""
    def __init__(self, client):
        self.http, self.token = client, ""

    def __call__(self, method, path, body=None, expect=None):
        res = self.http.request(method, "/api" + path, json=body, headers={"X-CSRF-Token": self.token})
        if expect:
            assert res.status_code == expect, res.text
        else:
            assert res.status_code < 300, res.text
        return res.json()

    def register(self, name):
        self.token = self("POST", "/auth/register", {
            "username": name, "fullName": "Nguyễn Văn A", "email": f"{name}@example.com",
            "password": "Test12345!", "consent": True}, 201)["csrfToken"]
        self.wallet = self("GET", "/state")["wallets"][0]["id"]
        return self

    def spend(self, amount, category="food", when="2026-12-10", text="Ăn trưa", type="expense", expect=201, wallet=None):
        return self("POST", "/transactions", {"type": type, "category": category, "amount": amount, "date": when,
                                              "description": text, "walletId": wallet or self.wallet}, expect)


@pytest.fixture()
def db_file(tmp_path, monkeypatch):
    monkeypatch.setattr(database, "DATABASE", tmp_path / "test.sqlite3")
    monkeypatch.setattr(database, "today", lambda: TODAY)
    return tmp_path / "test.sqlite3"


@pytest.fixture()
def clients(db_file):
    with TestClient(app) as a, TestClient(app) as b:
        yield Api(a), Api(b)


@pytest.fixture()
def api(clients):
    return clients[0].register("student01")


# ---------- Tài khoản và bảo mật ----------
def test_login_required_and_accounts_isolated(clients):
    a, b = clients
    a("GET", "/state", expect=401)
    a.register("student01"), b.register("student02")
    tx = a.spend(123_000)["id"]
    assert b("GET", "/state")["transactions"] == []
    b("DELETE", f"/transactions/{tx}", expect=404)
    b.spend(50_000, wallet=a.wallet, expect=422)
    assert a("GET", "/state")["transactions"][0]["amount"] == 123_000


def test_csrf_and_consent(api, clients):
    api.token = "sai"
    api.spend(50_000, expect=403)
    clients[1]("POST", "/auth/register", {"username": "noconsent", "fullName": "Lê B", "email": "b@example.com",
                                          "password": "Test12345!"}, 422)


def test_lockout_after_five_failures(clients):
    a, b = clients
    a.register("student01")
    for _ in range(5):
        b("POST", "/auth/login", {"username": "student01", "password": "sai"}, 401)
    b("POST", "/auth/login", {"username": "student01", "password": "Test12345!"}, 429)
    b("POST", "/auth/login", {"username": "student01@example.com", "password": "Test12345!"}, 429)


def test_change_password_signs_out_other_devices(clients):
    a, b = clients
    a.register("student01")
    b("POST", "/auth/login", {"username": "student01", "password": "Test12345!"})
    a("POST", "/account/password", {"current": "sai", "new": "MatKhauMoi1"}, 400)
    a("POST", "/account/password", {"current": "Test12345!", "new": "MatKhauMoi1"})
    b("GET", "/state", expect=401)
    a("GET", "/state")
    assert a("GET", "/account/security-log")[0]["event"] == "password_changed"


def test_export_and_delete_account(api, db_file):
    api.spend(70_000)
    data = api("GET", "/account/export")
    assert data["transactions"][0]["amount"] == 70_000 and "password" not in str(data)
    api("DELETE", "/account", {"password": "sai"}, 400)
    api("DELETE", "/account", {"password": "Test12345!"})
    with sqlite3.connect(db_file) as con:
        assert con.execute("SELECT COUNT(*) FROM transactions WHERE amount=70000").fetchone()[0] == 0
        assert con.execute("SELECT COUNT(*) FROM users WHERE username='student01'").fetchone()[0] == 0


def test_password_is_hashed_and_demo_protected(clients, db_file):
    a, _ = clients
    a.token = a("POST", "/auth/login", {"username": "demo", "password": "Demo123!"})["csrfToken"]
    state = a("GET", "/state")
    assert len(state["transactions"]) > 150 and len(state["wallets"]) == 3
    assert all(t["date"] <= TODAY.isoformat() for t in state["transactions"])
    assert all(w["balance"] >= 0 for w in state["wallets"])
    a("POST", "/account/password", {"current": "Demo123!", "new": "MatKhauMoi1"}, 403)
    a("POST", "/demo/reset")
    with sqlite3.connect(db_file) as con:
        assert con.execute("SELECT password_hash FROM users").fetchone()[0].startswith("pbkdf2_sha256$")


# ---------- Giao dịch, ví ----------
def test_transaction_crud_and_validation(api):
    tx = api.spend(45_000)["id"]
    body = {"type": "expense", "category": "transport", "amount": 60_000, "date": "2026-12-11",
            "description": "Đổ xăng", "walletId": api.wallet}
    api("PUT", f"/transactions/{tx}", body)
    assert api("GET", "/state")["transactions"][0]["category"] == "transport"
    for bad in ({"amount": 999}, {"amount": 1000.5}, {"date": "2026-02-30"}, {"category": "salary"}, {"description": "  "}):
        api("POST", "/transactions", body | bad, 422)
    api("DELETE", f"/transactions/{tx}")
    assert api("GET", "/state")["transactions"] == []


def test_transfer_moves_balance_but_is_not_spending(api):
    bank = api("POST", "/wallets", {"name": "Ngân hàng", "kind": "bank", "opening": 1_000_000})["id"]
    api("POST", "/transfers", {"fromWallet": bank, "toWallet": api.wallet, "amount": 300_000, "date": "2026-12-02"})
    api.spend(100_000)
    balance = {w["id"]: w["balance"] for w in api("GET", "/state")["wallets"]}
    assert balance == {bank: 700_000, api.wallet: 200_000}
    assert api("GET", "/summary?month=2026-12")["expenses"] == 100_000
    api("DELETE", f"/wallets/{bank}", expect=409)
    api("POST", "/transfers", {"fromWallet": bank, "toWallet": bank, "amount": 1000, "date": "2026-12-02"}, 422)


# ---------- Ngân sách ----------
def test_budget_is_independent_per_month(api):
    api("PUT", "/budgets/2026-11/food", {"amount": 1_500_000})
    api("PUT", "/budgets/2026-12/food", {"amount": 2_000_000})
    api.spend(1_200_000, when="2026-11-12"), api.spend(200_000, when="2026-12-01")
    november, december = (api("GET", f"/summary?month=2026-{m}") for m in (11, 12))
    assert (november["expenses"], november["budgetRemaining"]) == (1_200_000, 300_000)
    assert december["expenses"] == 200_000
    api("DELETE", "/budgets/2026-11/food")
    api("DELETE", "/budgets/2026-11/food", expect=404)
    assert api("GET", "/summary?month=2026-11")["expenses"] == 1_200_000
    assert {"category": "food", "limit": 2_000_000, "spent": 200_000} in api("GET", "/summary?month=2026-12")["budgetCategories"]


def test_new_month_inherits_budget_and_copy(api, monkeypatch):
    api("PUT", "/budgets/2026-12/food", {"amount": 1_111_000})
    monkeypatch.setattr(database, "today", lambda: date(2027, 1, 1))
    api("GET", "/state")
    january = api("GET", "/summary?month=2027-01")
    assert january["expenses"] == 0
    assert {"category": "food", "limit": 1_111_000, "spent": 0} in january["budgetCategories"]
    api("POST", "/budgets/2027-02/copy", {"source": "2026-12"})
    assert january["budgetTotal"] == 1_111_000
    assert api("GET", "/summary?month=2027-02")["budgetTotal"] == january["budgetTotal"]


def test_custom_category(api):
    cat = api("POST", "/categories", {"name": "Du lịch", "icon": "travel"})["id"]
    api("POST", "/categories", {"name": "du lịch", "icon": "travel"}, 409)
    api("POST", "/categories", {"name": "Ăn uống", "icon": "travel"}, 409)
    api("PUT", f"/categories/{cat}", {"name": "Đi phượt", "icon": "gift"})
    api("PUT", f"/budgets/2026-12/{cat}", {"amount": 500_000})
    tx = api.spend(600_000, cat)["id"]
    assert any("Đi phượt đã vượt" in n["text"] for n in api("GET", "/summary?month=2026-12")["notices"])
    api("DELETE", f"/categories/{cat}", expect=409)
    api("DELETE", f"/transactions/{tx}")
    api("DELETE", f"/categories/{cat}")


def test_first_time_setup_splits_monthly_amount(api):
    assert api("GET", "/summary?month=2026-12")["budgetTotal"] == 0
    api("POST", "/setup", {"monthly": 100_000}, 422)
    api("POST", "/setup", {"monthly": 4_000_000, "cash": 300_000, "bank": 1_500_000})
    assert api("GET", "/summary?month=2026-12")["budgetTotal"] == 4_000_000
    assert [w["balance"] for w in api("GET", "/state")["wallets"]] == [300_000, 1_500_000]
    api("POST", "/setup", {"monthly": 4_000_000}, 409)


# ---------- Định kỳ ----------
def test_recurring_posts_once_and_catches_up(api, monkeypatch):
    rule = {"type": "expense", "category": "housing", "walletId": api.wallet, "amount": 2_000_000,
            "description": "Tiền phòng", "frequency": "monthly", "nextDate": "2026-12-05"}
    rule_id = api("POST", "/recurring", rule)["id"]
    assert api("GET", "/state")["posted"] == 1
    assert api("GET", "/state")["posted"] == 0
    monkeypatch.setattr(database, "today", lambda: date(2027, 2, 6))
    assert api("GET", "/state")["posted"] == 2
    api("PATCH", f"/recurring/{rule_id}", {"active": False})
    monkeypatch.setattr(database, "today", lambda: date(2027, 5, 10))
    assert api("GET", "/state")["posted"] == 0
    api("PATCH", f"/recurring/{rule_id}", {"active": True})
    state = api("GET", "/state")
    assert state["posted"] == 0 and state["recurring"][0]["nextDate"] == "2027-06-05"


def test_day_31_returns_after_short_month():
    feb = insights.next_occurrence(date(2027, 1, 31), "monthly", 31)
    assert feb == date(2027, 2, 28)
    assert insights.next_occurrence(feb, "monthly", 31) == date(2027, 3, 31)


# ---------- Dự báo ----------
def test_forecast_formula(api):
    api.spend(2_000_000, "housing", "2026-12-05", "Tiền phòng")
    api.spend(1_600_000, "food", "2026-12-10")            # 16 ngày -> 100.000/ngày
    api("PUT", "/budgets/2026-12/food", {"amount": 6_000_000})
    api("POST", "/recurring", {"type": "expense", "category": "entertainment", "walletId": api.wallet, "amount": 59_000,
                               "description": "Nhạc", "frequency": "monthly", "nextDate": "2026-12-20"})
    s = api("GET", "/summary?month=2026-12")
    f = s["forecast"]
    assert (f["spent"], f["known"], f["pace"], f["daysLeft"]) == (3_600_000, 59_000, 100_000, 15)
    assert f["total"] == 3_600_000 + 59_000 + 15 * 100_000
    assert s["dailyAllowance"] == (s["budgetTotal"] - 3_600_000 - 59_000) // 16
    assert api("GET", "/summary?month=2026-11")["forecast"] is None


# ---------- Ghi nhanh và sao kê ----------
@pytest.mark.parametrize("text,amount,description,day", [
    ("cơm trưa 45k", 45_000, "Cơm trưa", 16),
    ("2 ly cà phê 58k hôm qua", 58_000, "2 ly cà phê", 15),
    ("lương 8tr5", 8_500_000, "Lương", 16),
    ("mua laptop 1tr250", 1_250_000, "Mua laptop", 16),
    ("mua laptop 12 triệu 500", 12_500_000, "Mua laptop", 16),
    ("học phí 1,2 triệu", 1_200_000, "Học phí", 16),
    ("đổ xăng 70.000đ", 70_000, "Đổ xăng", 16),
    ("ăn sáng", None, "Ăn sáng", 16),
])
def test_quick_entry(text, amount, description, day):
    assert classify.parse_quick(text, TODAY) == (amount, description, date(2026, 12, day))


def test_category_guess_learns_from_history(api):
    guess = api("GET", "/quick-entry?text=đổ xăng 70k")
    assert (guess["category"], guess["source"]) == ("transport", "keyword")
    assert api("GET", "/quick-entry?text=lương gia sư 2tr")["type"] == "income"
    api.spend(70_000, "shopping", text="Đổ xăng")
    assert api("GET", "/quick-entry?text=do xang 80k")["category"] == "shopping"


@pytest.mark.parametrize("text,type_,category", [
    ("Tiền học", "expense", "education"), ("Đóng học", "expense", "education"), ("In đồ án", "expense", "education"),
    ("Thuê gia sư", "expense", "education"), ("Xôi", "expense", "food"), ("Tiền phòng", "expense", "housing"),
    ("Tiền điện thoại", "expense", "other"), ("Trả nợ Nam", "expense", "other"), ("Mẹ gửi tiền học", "income", "other_income"),
    ("Tiền học bổng", "income", "other_income"), ("Dạy thêm", "income", "parttime"), ("Nam trả nợ", "income", "other_income"),
    ("Mua bơ cho mèo", "expense", "other"), ("Mua chảo", "expense", "other"), ("Đi chơi với nhau", "expense", "entertainment"),
    ("Mua vỏ xe", "expense", "transport"),
])
def test_common_phrases(text, type_, category):
    assert classify.guess_category(text, None, {}, {})[:2] == (type_, category)


def test_fallback_history_does_not_stick(api):
    api.spend(3_000_000, "other", text="Tiền học")           # lần trước app xếp nhầm vào Khác
    guess = api("GET", "/quick-entry?text=tiền học 3tr")
    assert (guess["category"], guess["source"]) == ("education", "keyword")
    api.spend(20_000, "other", text="Mixue")
    api.spend(20_000, "food", text="Mixue")                  # sửa một lần là app nhớ
    guess = api("GET", "/quick-entry?text=mixue 20k")
    assert (guess["category"], guess["source"]) == ("food", "history")


def test_import_bank_statement(api):
    api.spend(35_000, when="2026-12-03", text="Highlands Coffee")
    text = ("NGÂN HÀNG MẪU;;;\nSao kê tháng 12;;;\nNgày giao dịch;Diễn giải;Ghi nợ;Ghi có\n"
            "03/12/2026;Highlands Coffee;35.000;\n05/12/2026;GRAB*TRIP;42.000;\n"
            "10/12/2026;Lương gia sư;;2.000.000\nTổng cộng;;77.000;2.000.000\n")
    result = api("POST", "/import/preview", {"text": text})
    rows = result["rows"]
    assert [(r["type"], r["amount"], r["category"], r["duplicate"]) for r in rows] == [
        ("expense", 35_000, "food", True), ("expense", 42_000, "transport", False), ("income", 2_000_000, "parttime", False)]
    assert result["skipped"] == 1
    new = [{k: r[k] for k in ("type", "category", "amount", "description", "date")} | {"walletId": api.wallet} for r in rows[1:]]
    api("POST", "/transactions/bulk", {"transactions": new + [new[0] | {"category": "khong_co"}]}, 422)
    assert len(api("GET", "/state")["transactions"]) == 1
    assert api("POST", "/transactions/bulk", {"transactions": new})["added"] == 2
    api("POST", "/import/preview", {"text": "a,b\n1,2"}, 422)


@pytest.mark.parametrize("text,value", [("1.250.000", 1_250_000), ("1,250,000.00", 1_250_000), ("-45000", -45_000),
                                        ("+2,000,000 VND", 2_000_000), ("", None)])
def test_money_formats(text, value):
    assert classify.parse_money(text) == value


# ---------- Nâng cấp từ v5 ----------
def test_v5_database_upgrades_without_losing_data(db_file):
    with sqlite3.connect(db_file) as con:
        con.executescript("""
        CREATE TABLE users (id INTEGER PRIMARY KEY AUTOINCREMENT, username TEXT NOT NULL UNIQUE COLLATE NOCASE,
            email TEXT NOT NULL UNIQUE COLLATE NOCASE, password_hash TEXT NOT NULL, full_name TEXT NOT NULL,
            is_demo INTEGER NOT NULL DEFAULT 0, created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP);
        CREATE TABLE categories (id TEXT NOT NULL, user_id INTEGER NOT NULL, name TEXT NOT NULL, icon TEXT NOT NULL,
            color TEXT NOT NULL, PRIMARY KEY (user_id,id));
        CREATE TABLE transactions (id TEXT NOT NULL, user_id INTEGER NOT NULL, type TEXT NOT NULL, category TEXT NOT NULL,
            amount INTEGER NOT NULL, description TEXT NOT NULL, tx_date TEXT NOT NULL, PRIMARY KEY (user_id,id));
        CREATE TABLE goals (id TEXT NOT NULL, user_id INTEGER NOT NULL, name TEXT NOT NULL, target INTEGER NOT NULL,
            saved INTEGER NOT NULL, PRIMARY KEY (user_id,id));
        INSERT INTO users(username,email,password_hash,full_name) VALUES('cu','cu@example.com','x','Người Cũ');
        INSERT INTO categories VALUES('custom_abc12345',1,'Du lịch','✈️','#9580e4');
        INSERT INTO transactions VALUES('tx1',1,'expense','custom_abc12345',250000,'Vé tàu','2026-11-10');
        INSERT INTO goals VALUES('g1',1,'Xe máy',9000000,100000);""")
    for _ in range(2):  # khởi động hai lần không được tạo thêm ví
        with TestClient(app):
            pass
    with sqlite3.connect(db_file) as con:
        assert con.execute("SELECT icon FROM categories WHERE user_id=1").fetchone()[0] == "travel"
        wallets = con.execute("SELECT id,name FROM wallets WHERE user_id=1").fetchall()
        assert len(wallets) == 1 and wallets[0][1] == "Tiền mặt"
        assert con.execute("SELECT amount,wallet_id FROM transactions WHERE user_id=1").fetchall() == [(250_000, wallets[0][0])]
        assert con.execute("SELECT saved FROM goals WHERE user_id=1").fetchone() == (100_000,)  # bảng cũ để nguyên


# ---------- Dò trùng khi nhập sao kê ----------
def test_duplicate_detection_is_one_to_one_and_flags_near_matches(api):
    api.spend(35_000, when="2026-12-10", text="Cơm trưa")
    api.spend(80_000, when="2026-12-08", text="Đổ xăng Petrolimex")
    text = ("Ngày,Nội dung,Ghi nợ\n"
            "10/12/2026,Cơm trưa,35000\n"          # trùng hệt
            "10/12/2026,Cơm trưa,35000\n"          # bản thứ hai: giao dịch cũ đã ghép rồi nên là khoản mới
            "10/12/2026,POS PETROLIMEX 123,80000\n"  # lệch 2 ngày, có từ chung: có thể trùng
            "20/12/2026,Đổ xăng Petrolimex,80000\n")  # xa ngày: khoản mới
    rows = api("POST", "/import/preview", {"text": text})["rows"]
    assert [r["duplicate"] for r in rows] == [True, False, False, False]
    assert [bool(r["similar"]) for r in rows] == [False, False, True, False]
    assert rows[2]["similar"] == {"date": "2026-12-08", "description": "Đổ xăng Petrolimex"}
