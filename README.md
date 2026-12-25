# SmartSpend v8.0

Ứng dụng web quản lý chi tiêu và lập ngân sách cá nhân cho sinh viên. Đồ án môn FinTech.

Frontend dùng HTML, CSS, JavaScript thuần. Backend dùng Python FastAPI. Dữ liệu lưu trong SQLite.

## Chạy trên Windows

Cần Python 3.10 trở lên và Internet cho lần cài đầu tiên.

1. Giải nén vào thư mục mới, không đè lên bản cũ.
2. Nhấp đúp `chay_smartspend.bat`. Lần đầu file này tự cài đặt, sau đó trình duyệt tự mở.

Hoặc dùng PowerShell tại thư mục gốc:

```powershell
py -m venv .venv
.venv\Scripts\python.exe -m pip install -r backend\requirements.txt
.venv\Scripts\python.exe -m uvicorn backend.app:app --reload
```

**Lỗi `Could not find a suitable TLS CA certificate bundle`.** Một phần mềm khác trên máy (thường là PostgreSQL) đã đặt biến môi trường trỏ tới file chứng chỉ không tồn tại. File `.bat` tự bỏ qua biến đó. Nếu chạy tay trong PowerShell hoặc VS Code, gõ lệnh này rồi cài lại, trong cùng cửa sổ:

```powershell
Remove-Item Env:CURL_CA_BUNDLE, Env:REQUESTS_CA_BUNDLE, Env:SSL_CERT_FILE, Env:PIP_CERT -ErrorAction SilentlyContinue
```

Tài khoản demo: `demo` / `Demo123!`. Tài liệu API: http://127.0.0.1:8000/docs

Không mở trực tiếp file `index.html`, vì giao diện cần gọi API.

## Giữ dữ liệu từ bản cũ (v3 đến v7)

1. Tắt server cũ (Ctrl+C).
2. Chép `backend/data/smartspend.sqlite3` của bản cũ vào `SmartSpend_v8/backend/data/`. Giữ lại file gốc để dự phòng.
3. Chạy v8. Server tự thêm bảng mới và gom giao dịch cũ vào ví "Tiền mặt". Tài khoản, giao dịch, ngân sách và danh mục cũ được giữ nguyên.

Mục tiêu tiết kiệm và sổ vay nợ của bản cũ vẫn nằm trong file dữ liệu nhưng v8 không hiển thị. Nếu từng ghi vay nợ ở v7, số dư ví ở v8 không còn tính các khoản đó.

## Chức năng

| Trang | Làm được gì |
|---|---|
| Tổng quan | Số tiền còn được chi mỗi ngày, cảnh báo, biểu đồ chi cộng dồn so với tháng trước và ngân sách |
| Giao dịch | Ghi nhanh một câu, ghi lại khoản hay dùng bằng một lần bấm, sửa, xóa có hoàn tác, lọc, nhập sao kê CSV (dò dòng trùng), xuất CSV |
| Ngân sách | Hạn mức riêng từng tháng, vạch nhịp độ theo ngày, chép hạn mức tháng trước |
| Báo cáo | Thu chi 6 tháng, dự báo cuối tháng, so với tháng trước, in PDF |
| Ví | Tiền mặt, ngân hàng, ví điện tử; chuyển tiền giữa các ví |
| Định kỳ | Tiền phòng, gói cước, lương… tự ghi khi đến hạn |
| Cài đặt | Danh mục tự tạo, đổi mật khẩu, nhật ký đăng nhập, tải hoặc xóa toàn bộ dữ liệu |

## Kiểm thử

```powershell
.venv\Scripts\python.exe -m pip install -r backend\requirements-dev.txt
.venv\Scripts\python.exe -m pytest tests -q
```

## Thư mục

```text
backend/    app.py (API), database.py, security.py, classify.py, insights.py, seed.py
frontend/   index.html, auth.html, privacy.html, style.css
  js/       main.js, api.js, store.js, forms.js, charts.js, ui.js, format.js, icons.js
  js/pages/ mỗi trang một file
tests/      kiểm thử API
danh_gia/   đánh giá định lượng: python -m danh_gia.danh_gia (cần requirements-dev)
docs/       tài liệu cho báo cáo, ảnh giao diện, file sao kê mẫu
```

## Giới hạn

- Không kết nối ngân hàng, không chuyển tiền thật. Chỉ dùng dữ liệu mô phỏng.
- Đoán danh mục và dự báo dùng luật và công thức, không phải mô hình AI.
- Chưa có xác minh email, quên mật khẩu, HTTPS và sao lưu tự động, nên chưa phù hợp để đưa lên Internet.

Phông chữ IBM Plex Sans (giấy phép OFL) và biểu tượng Phosphor Icons (MIT) được chép sẵn trong dự án.
