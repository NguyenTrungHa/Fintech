"""Đọc câu ghi nhanh, đoán danh mục và đọc file sao kê CSV.

Toàn bộ là luật từ khóa + lịch sử của chính người dùng, không phải mô hình AI.
"""
from __future__ import annotations

import csv
import io
import re
import unicodedata
from collections import Counter
from datetime import date, datetime, timedelta

# Từ khóa viết không dấu, khớp trọn từ, từ khóa dài hơn thắng. Từ ngắn dễ nhầm khi bỏ dấu (bố/bơ, cháo/chảo,
# nhậu/nhau) chỉ được ghi kèm từ đứng cạnh.
EXPENSE_WORDS = {
    "food": ["an sang", "an trua", "an toi", "an vat", "an dem", "an khuya", "an uong", "an com", "tien an", "com", "pho",
             "bun", "banh mi", "banh", "xoi", "hu tieu", "mi tom", "mi goi", "mi quang", "mi cay", "chao ga", "chao long",
             "chao suon", "an chao", "lau", "nuong", "ga ran", "oc", "buffet", "di nhau", "an nhau", "tra sua", "tra da",
             "tra chanh", "ca phe", "cafe", "cf", "coffee", "highlands", "sinh to", "nuoc uong", "nuoc suoi", "nuoc ngot",
             "nuoc mia", "nuoc ep", "sua tuoi", "sua chua", "di cho", "sieu thi", "tap hoa", "rau", "thit", "trai cay",
             "hoa qua", "winmart", "bach hoa xanh", "circle k", "gs25", "do an", "shopeefood", "grabfood", "foody",
             "kfc", "lotteria"],
    "housing": ["tien nha", "tien tro", "thue nha", "phong tro", "tien phong", "ky tuc xa", "ktx", "tien dien",
                "tien nuoc", "dien nuoc", "internet", "wifi", "tien mang", "tien rac", "phi rac", "tien ve sinh",
                "phi ve sinh", "phi quan ly", "evn", "gas"],
    "transport": ["xang", "grab", "xanh sm", "be group", "gui xe", "xe buyt", "ve xe", "xe khach", "xe om", "taxi",
                  "sua xe", "rua xe", "va xe", "thay nhot", "vo xe", "mua vo xe", "ve tau", "may bay", "petrolimex",
                  "metro"],
    "shopping": ["shopee", "lazada", "tiki", "tiktok shop", "quan ao", "quan jean", "quan dai", "ao", "giay", "doi dep",
                 "mua dep", "tui xach", "balo", "my pham", "son moi", "sua rua mat", "sua tam", "dau goi",
                 "kem danh rang", "tai nghe", "sac du phong", "op lung", "vo dien thoai", "do dung", "uniqlo"],
    "entertainment": ["xem phim", "ve phim", "cgv", "netflix", "spotify", "game", "nap the game", "karaoke",
                      "youtube premium", "du lich", "di choi", "concert", "nhac", "steam", "tien net", "da bong",
                      "cau long", "bida", "bi a", "gym", "ho boi", "di boi"],
    "education": ["sach", "hoc phi", "tien hoc", "dong hoc", "hoc them", "hoc lai", "thi lai", "hoc ky", "tin chi",
                  "khoa hoc", "lop hoc", "hoc tieng", "lop tieng", "le phi thi", "phi thi", "hoc bang lai",
                  "thi bang lai", "thue gia su", "photo", "in tai lieu", "in do an", "tai lieu", "van phong pham",
                  "do dung hoc tap", "mua vo", "tap vo", "vo ghi", "but", "ielts", "toeic", "giao trinh"],
    "other": ["cat toc", "cao rau", "mua thuoc", "tien thuoc", "kham benh", "kham rang", "benh vien",
              "tien dien thoai", "nap dien thoai", "cuoc dien thoai", "nap the", "4g", "qua sinh nhat",
              "mung sinh nhat", "mung cuoi", "dam cuoi"],
}
INCOME_WORDS = {
    "salary": ["luong", "salary", "payroll"],
    "parttime": ["day kem", "day them", "day hoc", "gia su", "lam them", "part time", "parttime", "freelance",
                 "cong tac vien", "ctv"],
    "other_income": ["me gui", "bo gui", "ba gui", "gia dinh gui", "hoc bong", "duoc tang",
                     "duoc cho", "li xi", "hoan tien", "ban do", "lai tiet kiem", "thuong", "tra no"],
}
# Tiền người nhà đưa, học bổng… là khoản thu dù câu có nhắc "tiền học", "tiền nhà".
_RECEIVED = re.compile(r"^(?:tien )?(?:bo me|ba me|gia dinh|me|bo|ba) (?:gui|cho)\b|\b(?:hoc bong|duoc tang|duoc cho|duoc tra no)\b")
DEFAULTS = ("other", "other_income")


def plain(text: str) -> str:
    """'Cà phê' -> 'ca phe' để người dùng gõ có dấu hay không đều khớp."""
    text = text.lower().replace("đ", "d")
    text = "".join(c for c in unicodedata.normalize("NFD", text) if unicodedata.category(c) != "Mn")
    return re.sub(r"[^a-z0-9]+", " ", text).strip()


def _match(words: dict[str, list[str]], text: str):
    padded, best = f" {plain(text)} ", (0, None)
    for category, keywords in words.items():
        for word in keywords:
            if f" {word} " in padded and len(word) > best[0]:
                best = (len(word), category)
    return best


def _by_words(text: str, type_: str | None, custom: dict[str, str]):
    key = plain(text)
    if type_ is None:
        if _RECEIVED.search(key):
            return "income", "other_income", "keyword"
        if key.startswith("tra no"):         # "trả nợ Nam": tiền mình trả ra, khác với "Nam trả nợ"
            return "expense", "other", "keyword"
    if type_ != "income":
        for category, name in custom.items():
            if f" {plain(name)} " in f" {key} ":
                return "expense", category, "keyword"
    expense, income = _match(EXPENSE_WORDS, text), _match(INCOME_WORDS, text)
    if type_ == "expense" or (type_ is None and expense[0] >= income[0]):
        return "expense", expense[1] or "other", "keyword" if expense[1] else "default"
    return "income", income[1] or "other_income", "keyword" if income[1] else "default"


def guess_category(text: str, type_: str | None, history: dict, custom: dict[str, str]):
    """Trả về (loại, danh mục, nguồn). Ưu tiên: lịch sử > tên danh mục tự tạo > từ khóa.

    Riêng lịch sử chỉ ghi "Khác" thì nhường cho từ khóa, vì đó thường là lần app chưa đoán được.
    """
    key = plain(text)
    remembered = next(((c, history[(c, key)], "history")
                       for c in ([type_] if type_ else ["expense", "income"]) if (c, key) in history), None)
    if remembered and remembered[1] not in DEFAULTS:
        return remembered
    guess = _by_words(text, type_, custom)
    return remembered if remembered and guess[1] in DEFAULTS else guess


def build_history(rows) -> dict:
    """{(loại, mô tả đã bỏ dấu): danh mục cụ thể hay dùng nhất, không có thì "Khác"}."""
    counts: dict = {}
    for r in rows:
        counts.setdefault((r["type"], plain(r["description"])), Counter())[r["category"]] += 1
    return {k: max(c, key=lambda category: (category not in DEFAULTS, c[category])) for k, c in counts.items()}


_MILLION = r"(?:triệu|trieu|tr|củ)"
_THOUSAND = r"(?:nghìn|nghin|ngàn|ngan|k)"
_AMOUNTS = [
    (re.compile(rf"(?<![\w.,])(\d{{1,4}})\s*{_MILLION}\s+(\d{{3}})(?![\w.,])", re.I),   # "12 triệu 500"
     lambda m: int(m[1]) * 1_000_000 + int(m[2]) * 1000),
    (re.compile(rf"(?<![\w.,])(\d{{1,4}}){_MILLION}(\d{{1,3}})(?!\w)", re.I),
     lambda m: int(m[1]) * 1_000_000 + int(m[2].ljust(3, "0")) * 1000),
    (re.compile(rf"(?<![\w.,])(\d{{1,5}}(?:[.,]\d{{1,3}})?)\s*{_MILLION}(?!\w)", re.I),
     lambda m: round(float(m[1].replace(",", ".")) * 1_000_000)),
    (re.compile(rf"(?<![\w.,])(\d{{1,6}}(?:[.,]\d)?)\s*{_THOUSAND}(?!\w)", re.I),
     lambda m: round(float(m[1].replace(",", ".")) * 1000)),
    (re.compile(r"(?<![\w.,])(\d{1,3}(?:[.,]\d{3})+|\d{4,12})\s*(?:đồng|vnđ|vnd|đ|₫)?(?!\w)", re.I),
     lambda m: int(re.sub(r"[.,]", "", m[1]))),
]
_DAYS = [(r"hôm kia|hom kia", 2), (r"hôm qua|hom qua", 1), (r"hôm nay|hom nay", 0)]


def parse_quick(text: str, today: date):
    """'cơm trưa 45k hôm qua' -> (45000, 'Cơm trưa', ngày hôm qua)."""
    rest, amount, when = unicodedata.normalize("NFC", text).strip(), None, today
    for pattern, days in _DAYS:
        rest, found = re.subn(rf"(?<!\w)(?:{pattern})(?!\w)", " ", rest, flags=re.I)
        if found:
            when = today - timedelta(days=days)
            break
    for pattern, value in _AMOUNTS:
        match = pattern.search(rest)
        if match:
            amount = value(match)
            rest = rest[:match.start()] + " " + rest[match.end():]
            break
    description = re.sub(r"\s+", " ", rest).strip(" ,.-:")
    return amount, description[:1].upper() + description[1:80], when


# ---------- Dò giao dịch trùng khi nhập sao kê ----------
def mark_duplicates(rows: list[dict], existing) -> None:
    """Gắn r['duplicate'] (trùng hệt) và r['similar'] (có thể trùng) cho từng dòng sao kê.

    Ý tưởng chấm theo số tiền, ngày, mô tả giống GnuCash; mỗi giao dịch cũ chỉ được ghép một lần như Actual Budget.
    Cùng loại và cùng số tiền, sau đó: cùng ngày, hoặc lệch tối đa 3 ngày và mô tả có từ chung.
    """
    pool: dict = {}
    for t in existing:
        pool.setdefault((t["type"], t["amount"]), []).append(
            {"date": t["tx_date"], "text": plain(t["description"]), "description": t["description"], "used": False})
    for r in rows:
        r["duplicate"], r["similar"] = False, None
        for old in pool.get((r["type"], r["amount"]), []):
            if not old["used"] and old["date"] == r["date"] and old["text"] == plain(r["description"]):
                r["duplicate"], old["used"] = True, True
                break
    for r in rows:
        if r["duplicate"]:
            continue
        words = {w for w in plain(r["description"]).split() if len(w) >= 3 and not w.isdigit()}
        best = None
        for old in pool.get((r["type"], r["amount"]), []):
            gap = abs((date.fromisoformat(r["date"]) - date.fromisoformat(old["date"])).days)
            if not old["used"] and (gap == 0 or gap <= 3 and words & set(old["text"].split())) \
                    and (best is None or gap < best[0]):
                best = (gap, old)
        if best:
            best[1]["used"] = True
            r["similar"] = {"date": best[1]["date"], "description": best[1]["description"]}


# ---------- File sao kê ----------
# So khớp trọn tên cột trước, sau đó mới tới "có chứa".
COLUMNS = {
    "date": ["ngay", "ngay giao dich", "date", "transaction date", "ngay hach toan", "thoi gian"],
    "description": ["mo ta", "noi dung", "dien giai", "description", "noi dung giao dich", "chi tiet"],
    "debit": ["ghi no", "so tien ghi no", "debit", "phat sinh no", "tien ra", "rut ra"],
    "credit": ["ghi co", "so tien ghi co", "credit", "phat sinh co", "tien vao", "gui vao"],
    "amount": ["so tien", "amount", "so tien vnd", "gia tri"],
    "type": ["loai", "type"],
    "category": ["danh muc", "category"],
}


def _find_columns(row: list[str]) -> dict[str, int]:
    names, found = [plain(c) for c in row], {}
    for exact in (True, False):
        for field, options in COLUMNS.items():
            for i, name in enumerate(names):
                if field in found or i in found.values() or not name:
                    continue
                if any(name == o if exact else f" {o} " in f" {name} " for o in options):
                    found[field] = i
    return found


def parse_date(value: str) -> str | None:
    match = re.search(r"\d{4}-\d{1,2}-\d{1,2}|\d{1,2}[/.-]\d{1,2}[/.-]\d{4}", value)
    if not match:
        return None
    text = re.sub(r"[/.]", "-", match[0])
    try:
        return datetime.strptime(text, "%Y-%m-%d" if re.match(r"\d{4}", text) else "%d-%m-%Y").date().isoformat()
    except ValueError:
        return None


def parse_money(value: str) -> int | None:
    """Hiểu '1.250.000', '1,250,000.00', '-45000', '+2,000,000 VND'."""
    text = re.sub(r"[^\d.,+\-()]", "", value.strip())
    negative = text.startswith(("-", "(")) or text.endswith("-")
    text = re.sub(r"[.,]\d{1,2}$", "", re.sub(r"[+\-()]", "", text))
    digits = re.sub(r"[.,]", "", text)
    if not digits:
        return None
    return -int(digits) if negative else int(digits)


def parse_statement(text: str, history: dict, custom: dict[str, str], category_names: dict[str, tuple[str, str]]):
    """Trả về (danh sách giao dịch, số dòng bỏ qua). Báo ValueError nếu không tìm thấy dòng tiêu đề."""
    text = text.lstrip("\ufeff")
    sample = "\n".join(text.splitlines()[:30])
    delimiter = max(",;\t", key=sample.count)
    rows = list(csv.reader(io.StringIO(text), delimiter=delimiter))
    for start, row in enumerate(rows[:30]):
        cols = _find_columns(row)
        if "date" in cols and ("amount" in cols or "debit" in cols or "credit" in cols):
            break
    else:
        raise ValueError("Không tìm thấy dòng tiêu đề có cột Ngày và Số tiền (hoặc Ghi nợ / Ghi có).")

    result, skipped = [], 0
    for row in rows[start + 1:]:
        if not any(c.strip() for c in row):
            continue

        def cell(field):
            index = cols.get(field)
            return row[index].strip() if index is not None and index < len(row) else ""

        when, type_, amount = parse_date(cell("date")), None, None
        debit, credit = parse_money(cell("debit")), parse_money(cell("credit"))
        if debit:
            type_, amount = "expense", abs(debit)
        elif credit:
            type_, amount = "income", abs(credit)
        elif parse_money(cell("amount")):
            value = parse_money(cell("amount"))
            label = plain(cell("type"))
            signed_in = value > 0 and cell("amount").startswith("+")
            type_ = ("income" if label.startswith(("thu", "income", "credit")) or (not label and signed_in) else "expense")
            amount = abs(value)
        if not when or not amount or amount < 1000 or not "2000" <= when[:4] <= "2099":
            skipped += 1
            continue
        # Ô bắt đầu bằng dấu nháy là do bản xuất CSV chống công thức Excel.
        description = re.sub(r"\s+", " ", cell("description")).lstrip("'")[:80] or "Giao dịch từ sao kê"
        known = category_names.get(plain(cell("category")))
        if known and known[0] == type_:
            category, source = known[1], "file"
        else:
            _, category, source = guess_category(description, type_, history, custom)
        result.append({"type": type_, "amount": amount, "description": description, "date": when,
                       "category": category, "source": source})
    return result, skipped
