"""Số liệu tháng, dự báo cuối tháng và cảnh báo. Mọi con số đều tính bằng công thức giải thích được."""
from __future__ import annotations

import calendar
from collections import defaultdict
from datetime import date, timedelta
from statistics import median

WARN_AT = 80  # % hạn mức


def shift_month(month: str, delta: int) -> str:
    n = int(month[:4]) * 12 + int(month[5:]) - 1 + delta
    return f"{n // 12:04d}-{n % 12 + 1:02d}"


def days_in(month: str) -> int:
    return calendar.monthrange(int(month[:4]), int(month[5:]))[1]


def next_occurrence(current: date, frequency: str, anchor_day: int) -> date:
    """Lần kế tiếp. Hẹn ngày 31 thì tháng thiếu ngày rơi vào ngày cuối tháng."""
    if frequency == "weekly":
        return current + timedelta(days=7)
    month = shift_month(f"{current:%Y-%m}", 1)
    return date.fromisoformat(f"{month}-{min(anchor_day, days_in(month)):02d}")


def upcoming(rules, start: date, end: date):
    """Các lần ghi định kỳ chưa phát sinh trong khoảng [start, end]."""
    result = []
    for r in rules:
        when = date.fromisoformat(r["next_date"])
        while r["active"] and when <= end:
            if when >= start:
                result.append({"date": when.isoformat(), "description": r["description"], "type": r["type"],
                               "category": r["category"], "amount": r["amount"]})
            when = next_occurrence(when, r["frequency"], r["anchor_day"])
    return sorted(result, key=lambda x: x["date"])


def summarize(month: str, transactions, budgets, rules, names: dict[str, str], today: date) -> dict:
    by_month = defaultdict(list)
    for t in transactions:
        by_month[t["tx_date"][:7]].append(t)

    def total(rows, type_):
        return sum(t["amount"] for t in rows if t["type"] == type_)

    def per_category(rows):
        out = defaultdict(int)
        for t in rows:
            if t["type"] == "expense":
                out[t["category"]] += t["amount"]
        return out

    def cumulative(key, last_day):
        daily = defaultdict(int)
        for t in by_month[key]:
            if t["type"] == "expense":
                daily[int(t["tx_date"][8:])] += t["amount"]
        out, running = [], 0
        for day in range(1, last_day + 1):
            running += daily[day]
            out.append(running)
        return out

    rows, previous = by_month[month], shift_month(month, -1)
    income, expenses = total(rows, "income"), total(rows, "expense")
    spent, spent_before = per_category(rows), per_category(by_month[previous])
    limits = {b["category"]: b["amount"] for b in budgets}
    budget_total = sum(limits.values())
    size, is_current = days_in(month), month == f"{today:%Y-%m}"
    is_future = month > f"{today:%Y-%m}"

    result = {
        "month": month, "days": size, "today": today.day if is_current else None,
        "income": income, "expenses": expenses, "balance": income - expenses,
        "budgetTotal": budget_total, "budgetRemaining": budget_total - expenses,
        "budgetCategories": [{"category": c, "limit": v, "spent": spent[c]} for c, v in limits.items()],
        "categories": [{"category": c, "spent": spent[c], "previous": spent_before[c], "limit": limits.get(c)}
                       for c in sorted(set(spent) | set(spent_before) | set(limits), key=lambda c: -spent[c])],
        "count": len(rows),
        "daily": cumulative(month, today.day if is_current else size),
        "previousDaily": cumulative(previous, days_in(previous)),
        "previousExpenses": total(by_month[previous], "expense"),
        "trend": [{"month": m, "income": total(by_month[m], "income"), "expenses": total(by_month[m], "expense")}
                  for m in (shift_month(month, i) for i in range(-5, 1))],
        "upcoming": [], "forecast": None, "dailyAllowance": None,
    }

    if is_current:
        end = date(today.year, today.month, size)
        coming = upcoming(rules, today, end)
        result["upcoming"] = coming
        fixed_ahead = sum(x["amount"] for x in coming if x["type"] == "expense")
        planned = sum(t["amount"] for t in rows if t["type"] == "expense" and t["tx_date"] > today.isoformat())
        result["forecast"] = _forecast(rows, by_month, month, today, size, fixed_ahead + planned)
        days_left = size - today.day + 1
        result["daysLeft"] = days_left
        if budget_total:
            result["dailyAllowance"] = max(0, budget_total - expenses - fixed_ahead) // days_left
    result["notices"] = [] if is_future else _notices(result, by_month, names, month)
    return result


def _is_variable(t) -> bool:
    """Tiền nhà và khoản định kỳ không lặp lại mỗi ngày nên không đưa vào tốc độ chi."""
    return t["type"] == "expense" and not t["recurring_id"] and t["category"] != "housing"


def _forecast(rows, by_month, month, today, size, known_ahead):
    """Đã chi + khoản đã biết trước + tốc độ chi linh hoạt mỗi ngày x số ngày còn lại.

    5 ngày đầu tháng dữ liệu còn ít, nên dùng tốc độ trung bình của tối đa 3 tháng trước.
    """
    iso = today.isoformat()
    so_far = sum(t["amount"] for t in rows if t["type"] == "expense" and t["tx_date"] <= iso)
    basis = "current"
    pace = sum(t["amount"] for t in rows if _is_variable(t) and t["tx_date"] <= iso) / today.day
    if today.day <= 5:
        history = [m for m in (shift_month(month, -i) for i in (1, 2, 3)) if by_month[m]]
        if history:
            basis = "history"
            pace = (sum(t["amount"] for m in history for t in by_month[m] if _is_variable(t))
                    / sum(days_in(m) for m in history))
    left = size - today.day
    return {"total": round((so_far + known_ahead + pace * left) / 1000) * 1000, "spent": so_far,
            "known": known_ahead, "pace": round(pace), "daysLeft": left, "basis": basis}


def money(value: int) -> str:
    return f"{value:,}".replace(",", ".") + " ₫"


def _notices(s, by_month, names, month):
    out = []
    for c in s["budgetCategories"]:
        percent = c["spent"] * 100 / c["limit"]
        name = names.get(c["category"], "Khác")
        if percent > 100:
            out.append({"level": "over", "category": c["category"],
                        "text": f"{name} đã vượt hạn mức {money(c['spent'] - c['limit'])}."})
        elif percent >= WARN_AT:
            out.append({"level": "near", "category": c["category"],
                        "text": f"{name} đã dùng {percent:.0f}% hạn mức, còn {money(c['limit'] - c['spent'])}."})
    out.sort(key=lambda n: n["level"] != "over")
    f = s["forecast"]
    if f and s["budgetTotal"] and s["expenses"] <= s["budgetTotal"] < f["total"]:
        out.append({"level": "near", "category": None,
                    "text": f"Với tốc độ hiện tại, cuối tháng bạn sẽ chi khoảng {money(f['total'])}, "
                            f"cao hơn ngân sách {money(f['total'] - s['budgetTotal'])}."})
    # Khoản lớn bất thường: gấp 3 lần mức thường gặp (trung vị) của danh mục trong 6 tháng, cần ít nhất 6 mẫu.
    samples = defaultdict(list)
    for i in range(6):
        for t in by_month[shift_month(month, -i)]:
            if _is_variable(t):
                samples[t["category"]].append(t["amount"])
    odd = [t for t in by_month[month] if _is_variable(t) and len(samples[t["category"]]) >= 6
           and t["amount"] >= 3 * median(samples[t["category"]]) and t["amount"] >= 200_000]
    for t in sorted(odd, key=lambda t: -t["amount"])[:2]:
        out.append({"level": "info", "category": t["category"],
                    "text": f"“{t['description']}” {money(t['amount'])} lớn hơn hẳn các khoản "
                            f"{names.get(t['category'], 'khác').lower()} thường ngày."})
    return out
