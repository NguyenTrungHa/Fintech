# Thiết kế hệ thống SmartSpend v8.0

## Kiến trúc

```mermaid
flowchart LR
  U[Trình duyệt] --> F[Frontend: HTML, CSS, ES modules]
  F -->|JSON /api, cookie phiên, CSRF token| A[app.py: API FastAPI]
  A --> S[security.py]
  A --> C[classify.py: ghi nhanh, sao kê]
  A --> I[insights.py: số liệu, dự báo]
  A --> D[database.py]
  D --> Q[(SQLite)]
```

## Cơ sở dữ liệu

```mermaid
erDiagram
  users ||--o{ sessions : "có"
  users ||--o{ security_log : "có"
  users ||--o{ wallets : "có"
  users ||--o{ categories : "tự tạo"
  users ||--o{ budgets : "đặt"
  wallets ||--o{ transactions : "ghi vào"
  wallets ||--o{ transfers : "chuyển đi, đến"
  wallets ||--o{ recurring : "ghi vào"
  recurring ||--o{ transactions : "sinh ra"
```

| Bảng | Cột chính | Ghi chú |
|---|---|---|
| users | username, email, password_hash, full_name | |
| sessions | token_hash, csrf, expires_at | Chỉ lưu mã băm của token |
| login_failures | username, ip, at | Đếm số lần sai để khóa tạm |
| security_log | event, ip, at | Người dùng xem được trong Cài đặt |
| wallets | name, kind, opening | Số dư được tính, không lưu |
| transactions | type, category, amount, tx_date, wallet_id, recurring_id | Tiền là số nguyên VNĐ |
| transfers | from_wallet, to_wallet, amount, tx_date | Không tính vào thu chi |
| recurring | amount, frequency, anchor_day, next_date, active | |
| budgets | month, category, amount | Khóa: tài khoản + tháng + danh mục |
| budget_months | month | Đánh dấu tháng đã thiết lập |
| categories | name, icon, color | Danh mục tự tạo |

Khóa ngoại trong cơ sở dữ liệu nối mọi bảng dữ liệu với `users` (xóa tài khoản thì xóa theo). Quan hệ với ví và khoản định kỳ do backend kiểm tra.

## Luồng ghi nhanh "cơm trưa 45k"

1. Frontend gọi `GET /api/quick-entry?text=...`.
2. `classify.py` tách số tiền và ngày, rồi đoán danh mục: ưu tiên lịch sử của chính người dùng, sau đó tên danh mục tự tạo, cuối cùng là từ khóa. Lịch sử chỉ ghi "Khác" thì nhường cho từ khóa. Câu như "mẹ gửi tiền học" được hiểu là khoản thu. Không đoán được thì app nói rõ và mời chọn danh mục.
3. Đủ thông tin thì frontend gọi `POST /api/transactions`. Thiếu số tiền thì mở form điền sẵn.
4. Backend kiểm tra phiên, CSRF, dữ liệu, ví và danh mục rồi mới lưu.
5. Frontend tải lại `GET /api/state` và `GET /api/summary`.

## Công thức

**Số dư ví** = số dư ban đầu + thu − chi + tiền chuyển đến − tiền chuyển đi, tính đến hôm nay.

**Dò trùng khi nhập sao kê**: chỉ so giao dịch cùng loại và cùng số tiền, mỗi giao dịch cũ ghép tối đa một lần. Cùng ngày và cùng mô tả là "trùng". Cùng ngày, hoặc lệch tối đa 3 ngày và mô tả có từ chung, là "có thể trùng". Cả hai được bỏ chọn sẵn để người dùng xem lại.

**Ô số tiền**: hiểu `35k`, `1tr5`, `20k+15k`, `120.000/3`. Bộ đọc tự viết, không dùng `eval`.

**Hay ghi**: khoản chi tự ghi cùng mô tả từ 3 lần trong 90 ngày, lấy số tiền lần gần nhất, tối đa 4 khoản.

**Chi được mỗi ngày** = (tổng hạn mức − đã chi − khoản định kỳ còn lại trong tháng) ÷ số ngày còn lại, tính cả hôm nay.

**Dự báo cuối tháng** = đã chi + khoản đã biết trước + tốc độ chi linh hoạt × số ngày còn lại. Tốc độ không tính tiền nhà và khoản định kỳ vì chúng không lặp lại mỗi ngày. Trong 5 ngày đầu tháng, dùng tốc độ của tối đa 3 tháng trước.

**Khoản bất thường**: từ 200.000 ₫ và gấp ít nhất 3 lần trung vị của danh mục trong 6 tháng, khi có ít nhất 6 giao dịch.

## Quy tắc tháng

- Mỗi tháng có hạn mức riêng. Khi sang tháng mới, hạn mức được chép từ tháng gần nhất trước đó.
- Số đã chi luôn tính từ giao dịch đúng tháng, nên tháng mới bắt đầu từ 0 và lịch sử không mất.
- Khoản định kỳ được ghi khi người dùng mở ứng dụng. Mã giao dịch gắn với ngày nên không bị ghi hai lần.

## API

| Nhóm | Endpoint |
|---|---|
| Tài khoản | `POST /api/auth/register`, `login`, `logout`; `GET /api/auth/me`; `PATCH, DELETE /api/account`; `POST /api/account/password`; `GET /api/account/export`, `security-log` |
| Đọc | `GET /api/state`, `GET /api/summary?month=2026-12` |
| Giao dịch | `POST /api/transactions`; `PUT, DELETE /api/transactions/{id}`; `POST /api/transactions/bulk`; `GET /api/quick-entry`; `POST /api/import/preview` |
| Ví | `POST /api/wallets`; `PUT, DELETE /api/wallets/{id}`; `POST /api/transfers`; `DELETE /api/transfers/{id}` |
| Định kỳ | `POST /api/recurring`; `PUT, PATCH, DELETE /api/recurring/{id}` |
| Ngân sách | `PUT, DELETE /api/budgets/{month}/{category}`; `POST /api/budgets/{month}/copy`; `POST /api/setup`; `POST /api/categories`; `PUT, DELETE /api/categories/{id}` |

Danh sách đầy đủ, có thể gọi thử: http://127.0.0.1:8000/docs
