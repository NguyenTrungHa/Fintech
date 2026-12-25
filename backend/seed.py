"""Dữ liệu giả lập cho tài khoản demo: một sinh viên ở trọ, 6 tháng gần nhất, không vượt quá hôm nay."""
from __future__ import annotations

from datetime import date
from random import Random

from . import database as db
from .insights import days_in, next_occurrence, shift_month

BUDGETS = {"food": 2_200_000, "housing": 2_600_000, "transport": 450_000, "shopping": 600_000,
           "entertainment": 350_000, "education": 400_000, "other": 300_000}

# (danh mục, mô tả, thấp nhất, cao nhất tính bằng nghìn đồng, ví, số lần mỗi tháng)
HABITS = [
    ("food", "Cơm trưa căng tin", 30, 40, "cash", 11),
    ("food", "Bún bò", 40, 55, "cash", 3),
    ("food", "Cà phê với nhóm đồ án", 35, 59, "ewallet", 4),
    ("food", "Đi chợ nấu ăn", 95, 180, "cash", 4),
    ("food", "Trà sữa", 35, 52, "ewallet", 3),
    ("food", "Siêu thị WinMart", 120, 260, "bank", 2),
    ("transport", "Đổ xăng", 60, 80, "cash", 3),
    ("transport", "Grab đi học", 22, 48, "ewallet", 3),
    ("transport", "Gửi xe tháng", 80, 80, "cash", 1),
    ("shopping", "Đơn Shopee", 79, 289, "ewallet", 2),
    ("entertainment", "Vé xem phim", 75, 110, "ewallet", 1),
    ("entertainment", "Đá bóng với lớp", 40, 60, "cash", 2),
    ("education", "Photo tài liệu", 18, 45, "cash", 2),
    ("other", "Cắt tóc", 60, 80, "cash", 1),
]


def seed_demo(con, user_id: int) -> None:
    today = db.today()
    rng = Random(2026)
    current = f"{today:%Y-%m}"
    first = shift_month(current, -5)
    wallets = {kind: db.add_wallet(con, user_id, name, kind, opening) for kind, name, opening in (
        ("cash", "Tiền mặt", 650_000), ("bank", "Thẻ ngân hàng", 1_900_000), ("ewallet", "Ví điện tử", 850_000))}

    def add(day: date, type_, category, amount, text, wallet, rule=None):
        if day <= today:
            con.execute("""INSERT INTO transactions(id,user_id,type,category,amount,description,tx_date,wallet_id,recurring_id)
                VALUES(?,?,?,?,?,?,?,?,?)""", (db.new_id(), user_id, type_, category, amount, text,
                                             day.isoformat(), wallets[wallet], rule))

    def move(day: date, target, amount, text):
        if day <= today:
            con.execute("INSERT INTO transfers(id,user_id,from_wallet,to_wallet,amount,note,tx_date) VALUES(?,?,?,?,?,?,?)",
                        (db.new_id(), user_id, wallets["bank"], wallets[target], amount, text, day.isoformat()))

    rules = []
    for type_, category, amount, text, day in (
            ("expense", "housing", 2_200_000, "Tiền phòng trọ", 5),
            ("expense", "entertainment", 59_000, "Gói nghe nhạc", 20),
            ("income", "other_income", 3_500_000, "Mẹ gửi sinh hoạt phí", 2)):
        rule, when = db.new_id(), date.fromisoformat(f"{first}-{day:02d}")
        while when <= today:
            add(when, type_, category, amount, text, "bank", rule)
            when = next_occurrence(when, "monthly", day)
        rules.append((rule, user_id, type_, category, wallets["bank"], amount, text, "monthly", day, when.isoformat()))
    con.executemany("""INSERT INTO recurring(id,user_id,type,category,wallet_id,amount,description,frequency,
        anchor_day,next_date) VALUES(?,?,?,?,?,?,?,?,?,?)""", rules)

    for back in range(5, -1, -1):
        month = shift_month(current, -back)
        con.execute("INSERT INTO budget_months(user_id,month) VALUES(?,?)", (user_id, month))
        con.executemany("INSERT INTO budgets(user_id,month,category,amount) VALUES(?,?,?,?)",
                        [(user_id, month, c, v) for c, v in BUDGETS.items()])

        def on(day):
            return date.fromisoformat(f"{month}-{min(day, days_in(month)):02d}")

        add(on(10), "income", "parttime", rng.randrange(1200, 1701, 50) * 1000, "Lương gia sư", "bank")
        add(on(15), "income", "parttime", rng.randrange(700, 1151, 10) * 1000, "Lương làm thêm quán cà phê", "bank")
        add(on(8), "expense", "housing", rng.randrange(240, 395) * 1000, "Tiền điện nước", "bank")
        for start in (3, 12, 21):
            move(on(start), "cash", 600_000, "Rút tiền mặt")
        for start in (4, 16):
            move(on(start), "ewallet", 500_000, "Nạp ví")
        for category, text, low, high, wallet, times in HABITS:
            for _ in range(times):
                add(on(rng.randint(1, days_in(month))), "expense", category,
                    rng.randint(low, high) * 1000, text, wallet)
    # Hai khoản để bài demo có cảnh báo vượt hạn mức.
    add(date(today.year, today.month, min(today.day, 12)), "expense", "entertainment", 420_000,
        "Vé concert cuối năm", "ewallet")
    add(date(today.year, today.month, min(today.day, 6)), "expense", "education", 185_000,
        "Giáo trình Tài chính số", "bank")
