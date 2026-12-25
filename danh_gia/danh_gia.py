"""Đánh giá định lượng cho mục "Kết quả" của báo cáo.

Chạy từ thư mục gốc:  python -m danh_gia.danh_gia
Muốn đánh giá trên dữ liệu thật: thay hai file CSV trong thư mục này (giữ nguyên tên cột) rồi chạy lại.
"""
import csv
import platform
import re
import statistics
import tempfile
import time
from collections import Counter
from datetime import date, timedelta
from pathlib import Path
from random import Random

from fastapi.testclient import TestClient

from backend import classify, database, insights
from backend.app import app, BUILTIN

HERE = Path(__file__).resolve().parent
TODAY = date(2026, 12, 16)


def read(name):
    with open(HERE / name, encoding="utf-8") as f:
        return list(csv.DictReader(f))


def percent(ok, total):
    return f"{ok}/{total} ({ok / total * 100:.1f}%)"


def categories():
    rows = read("mo_ta_giao_dich.csv")
    majority = {t: Counter(r["danh_muc"] for r in rows if r["loai"] == t).most_common(1)[0][0] for t in ("expense", "income")}
    base1 = sum(majority[r["loai"]] == r["danh_muc"] for r in rows)
    base2 = 0
    for r in rows:  # chỉ khớp khi mô tả chứa đúng tên danh mục
        text = classify.plain(r["mo_ta"])
        guess = next((c for c, n in BUILTIN.items() if classify.plain(n) in text), "other" if r["loai"] == "expense" else "other_income")
        base2 += guess == r["danh_muc"]
    wrong = [(r["mo_ta"], r["danh_muc"], g) for r in rows
             if (g := classify.guess_category(r["mo_ta"], r["loai"], {}, {})[1]) != r["danh_muc"]]
    print(f"## 1. Đoán danh mục ({len(rows)} mô tả)")
    print(f"- Cơ bản A, luôn chọn danh mục đông nhất: {percent(base1, len(rows))}")
    print(f"- Cơ bản B, khớp tên danh mục: {percent(base2, len(rows))}")
    print(f"- SmartSpend, từ khóa (chưa có lịch sử): {percent(len(rows) - len(wrong), len(rows))}")
    print("- SmartSpend sau khi người dùng sửa một lần: các mô tả giống hệt được đoán theo lịch sử (không tính vào tỷ lệ trên).")
    print("- Một số dòng đoán sai (mô tả | đúng | đoán):")
    for text, truth, guess in wrong[:8]:
        print(f"    - {text} | {BUILTIN[truth]} | {BUILTIN[guess]}")


def quick_entry():
    rows = read("cau_ghi_nhanh.csv")
    base = ok_amount = ok_day = 0
    failed = []
    for r in rows:
        number = re.search(r"\d+", r["cau"])
        base += bool(number) and int(number[0]) == int(r["so_tien"])
        amount, _, when = classify.parse_quick(r["cau"], TODAY)
        ok_amount += amount == int(r["so_tien"])
        ok_day += when == TODAY - timedelta(days=int(r["so_ngay_truoc"]))
        if amount != int(r["so_tien"]):
            failed.append((r["cau"], r["so_tien"], amount))
    print(f"\n## 2. Đọc câu ghi nhanh ({len(rows)} câu)")
    print(f"- Cơ bản, lấy dãy số đầu tiên: số tiền đúng {percent(base, len(rows))}")
    print(f"- SmartSpend: số tiền đúng {percent(ok_amount, len(rows))}, ngày đúng {percent(ok_day, len(rows))}")
    for text, truth, got in failed:
        print(f"    - sai: {text!r} cần {truth}, đọc {got}")


def simulate_month(rng, month):
    """Một tháng giả lập: tiền nhà đầu tháng và khoảng 45 khoản chi lặt vặt, rải ngẫu nhiên."""
    size = insights.days_in(month)
    rows = [{"type": "expense", "category": "housing", "amount": rng.randrange(2000, 2800, 10) * 1000,
             "tx_date": f"{month}-05", "recurring_id": "r", "description": "Phòng"}]
    for _ in range(rng.randint(35, 55)):
        rows.append({"type": "expense", "category": "food", "amount": rng.randint(20, 150) * 1000,
                     "tx_date": f"{month}-{rng.randint(1, size):02d}", "recurring_id": None, "description": "Chi"})
    return rows


def forecast():
    rng = Random(7)
    errors = {"Cơ bản A, bằng tổng tháng trước": {}, "Cơ bản B, ngoại suy đều mọi khoản": {}, "SmartSpend": {}}
    days = (3, 7, 10, 15, 20, 25)
    for _ in range(300):
        months = ["2026-09", "2026-10", "2026-11", "2026-12"]
        data = [t for m in months for t in simulate_month(rng, m)]
        actual = sum(t["amount"] for t in data if t["tx_date"].startswith("2026-12"))
        last = sum(t["amount"] for t in data if t["tx_date"].startswith("2026-11"))
        for d in days:
            today = date(2026, 12, d)
            seen = [t for t in data if t["tx_date"] <= today.isoformat()]
            spent = sum(t["amount"] for t in seen if t["tx_date"].startswith("2026-12"))
            known = 0 if d >= 5 else 2_400_000  # tiền nhà đã đặt lịch định kỳ, lấy mức giữa
            ours = insights.summarize("2026-12", seen, [], [], {}, today)["forecast"]["total"] + known
            for name, value in zip(errors, (last, spent / d * 31, ours)):
                errors[name].setdefault(d, []).append(abs(value - actual) / actual * 100)
    print("\n## 3. Sai số dự báo chi cuối tháng (MAPE, 300 tháng giả lập)")
    print("| Cách dự báo | " + " | ".join(f"Ngày {d}" for d in days) + " |")
    print("|---" * (len(days) + 1) + "|")
    for name, by_day in errors.items():
        print(f"| {name} | " + " | ".join(f"{statistics.mean(by_day[d]):.1f}%" for d in days) + " |")


def speed():
    print(f"\n## 4. Thời gian phản hồi API (trung vị 30 lần gọi, {platform.system()}, Python {platform.python_version()})")
    print("| Số giao dịch | GET /api/state | GET /api/summary |\n|---|---|---|")
    with tempfile.TemporaryDirectory() as folder:
        database.DATABASE = Path(folder) / "speed.sqlite3"
        database.today = lambda: TODAY
        with TestClient(app) as client:
            client.post("/api/auth/login", json={"username": "demo", "password": "Demo123!"})
            for target in (None, 10_000):
                with database.database() as con:
                    have = con.execute("SELECT COUNT(*) FROM transactions").fetchone()[0]
                    if target:
                        wallet = con.execute("SELECT id FROM wallets LIMIT 1").fetchone()[0]
                        con.executemany("""INSERT INTO transactions(id,user_id,type,category,amount,description,tx_date,wallet_id)
                            VALUES(?,1,'expense','food',30000,'Chi',?,?)""",
                                        [(database.new_id(), (TODAY - timedelta(days=i % 700)).isoformat(), wallet)
                                         for i in range(target - have)])
                times = []
                for path in ("/api/state", "/api/summary?month=2026-12"):
                    samples = []
                    for _ in range(30):
                        start = time.perf_counter()
                        assert client.get(path).status_code == 200
                        samples.append((time.perf_counter() - start) * 1000)
                    times.append(statistics.median(samples))
                print(f"| {target or have} | {times[0]:.1f} ms | {times[1]:.1f} ms |")


if __name__ == "__main__":
    categories()
    quick_entry()
    forecast()
    speed()
