# Đối chiếu với đề bài cuối kỳ FinTech

Theo file `FinTech_Final_Project_Assignment.pdf` của giảng viên.

## 4.1 Problem Statement

- **Vấn đề:** ghi chép chi tiêu mất công nên bỏ dở, và chỉ biết mình tiêu quá khi đã cuối tháng.
- **Đối tượng:** sinh viên có vài nguồn tiền nhỏ (gia đình gửi, làm thêm), chi bằng tiền mặt, thẻ và ví điện tử.
- **Vì sao cần giải quyết:** không nhìn thấy số còn lại thì khó điều chỉnh kịp trong tháng.

*Còn thiếu: khảo sát hoặc số liệu có nguồn để chứng minh vấn đề.*

## 4.2 Proposed FinTech Solution

**Ý tưởng:** sổ thu chi trên web trả lời một câu hỏi: hôm nay còn được chi bao nhiêu.

| Vấn đề | Chức năng chính |
|---|---|
| Ghi chép mất công | Ghi nhanh một câu, "Hay ghi", khoản định kỳ, nhập sao kê CSV có dò trùng |
| Biết quá muộn | Ngân sách theo danh mục, số còn được chi mỗi ngày, cảnh báo từ 80% hạn mức, dự báo cuối tháng, báo cáo tháng |
| Tiền ở nhiều nơi | Nhiều ví, chuyển tiền giữa các ví không bị tính là chi |

**Quy trình sử dụng:** đăng ký, trả lời ba con số ban đầu, ghi giao dịch hoặc nhập sao kê, xem số còn được chi, cuối tháng xem báo cáo và chỉnh hạn mức.

## 4.3 Technology

| Công nghệ | Giúp gì cho bài toán tài chính |
|---|---|
| Web (HTML, CSS, JavaScript) | Dùng ngay trên trình duyệt, không phải cài ứng dụng riêng |
| API FastAPI | Mọi phép kiểm tra tiền, ví, quyền truy cập nằm ở máy chủ |
| SQLite, tiền lưu bằng số nguyên VNĐ | Không sai số làm tròn |
| Luật từ khóa và lịch sử người dùng | Tự đoán danh mục, bớt thao tác |
| Công thức dự báo và ngân sách | Cho biết sớm khi chi quá nhanh, giải thích được |
| PBKDF2, cookie phiên, CSRF token | Bảo vệ dữ liệu tài chính cá nhân |

Ứng dụng **không dùng AI/ML**. Đề bài khuyến khích nhưng không bắt buộc.

## 4.4 System Design

Kiến trúc, cơ sở dữ liệu, luồng dữ liệu, API và công thức: `KIEN_TRUC.md`. Ảnh giao diện: `anh/`. Đề bài gợi ý thêm sơ đồ Use Case và quy trình nghiệp vụ; hai sơ đồ này thuộc phần báo cáo.

## 4.5 Prototype / Demo

Web app chạy trên localhost, tài khoản demo có 6 tháng dữ liệu giả lập. Kịch bản: `HUONG_DAN_DEMO.md`.

## 4.6 Business Model

Đề xuất, **chưa kiểm chứng với người dùng**:

| Mục | Nội dung |
|---|---|
| Customer Segment | Sinh viên và người mới đi làm ở Việt Nam |
| Value Proposition | Ghi ít thao tác, biết hằng ngày còn được chi bao nhiêu, không quảng cáo |
| Revenue Model | Freemium: phần hiện có miễn phí; đồng bộ nhiều thiết bị và sổ chung là gói trả phí (chưa làm) |
| Chi phí chính | Máy chủ, bảo mật, hỗ trợ người dùng, tuân thủ pháp luật dữ liệu |
| Đối tác liên quan | Ngân hàng, ví điện tử (dữ liệu giao dịch), trường và đoàn hội sinh viên (tiếp cận người dùng) |
| Khả năng triển khai | Cần HTTPS, xác minh email, sao lưu; chi phí ban đầu thấp. Liên kết ngân hàng là phần khó nhất |

So sánh với app trên thị trường: `SO_SANH_SAN_PHAM.md`.

## 4.7 Security, Risk and Regulation

| Vấn đề | Đã làm | Chưa làm |
|---|---|---|
| Bảo mật dữ liệu | Mật khẩu băm PBKDF2 310.000 vòng; khóa 15 phút sau 5 lần sai; cookie HttpOnly, SameSite; CSRF token; tự escape, CSP, truy vấn có tham số | HTTPS, xác thực hai lớp, kiểm thử xâm nhập |
| Quyền riêng tư | Mỗi tài khoản chỉ thấy dữ liệu của mình (có kiểm thử); tải và xóa dữ liệu; không gửi cho bên thứ ba | Mã hóa file cơ sở dữ liệu |
| Gian lận tài chính | Không giữ tiền, không thanh toán; dặn không nhập số thẻ, OTP; nhật ký đăng nhập | Cảnh báo đăng nhập lạ tự động |
| Rủi ro công nghệ | Kiểm thử tự động; tải dữ liệu về máy | Sao lưu tự động, chạy nhiều máy chủ |
| Rủi ro tài chính | Hiện công thức của dự báo để người dùng tự đánh giá; khoản bất thường được cảnh báo | Đo sai số trên dữ liệu thật. Số liệu chỉ để tham khảo, không phải tư vấn tài chính |

**Pháp lý.** Luật Bảo vệ dữ liệu cá nhân số 91/2025/QH15 có hiệu lực từ 01/01/2026. Khoản 1 Điều 4 nêu quyền được biết, đồng ý, xem, chỉnh sửa, yêu cầu cung cấp và xóa dữ liệu. SmartSpend thể hiện các quyền này qua ô đồng ý khi đăng ký, trang thông báo xử lý dữ liệu, nút tải dữ liệu và nút xóa tài khoản. Nguồn: https://hatinh.gov.vn/vi/bai-viet/luat-bao-ve-du-lieu-ca-nhan-chinh-thuc-co-hieu-luc-thi-hanh-tu-ngay-112026

Nếu sau này kết nối ngân hàng hoặc thanh toán, cần tìm hiểu thêm quy định của Ngân hàng Nhà nước.

## 4.8 Conclusion and Future Development

- **Kết quả:** bản chạy được đủ vòng ghi chép, lập ngân sách, cảnh báo, dự báo, báo cáo.
- **Hạn chế:** không liên kết ngân hàng, chạy trên một máy, không dùng AI/ML, chưa có người dùng thật thử.
- **Phát triển:** xác minh email và quên mật khẩu, triển khai HTTPS, kết nối ngân hàng qua API mở, mô hình học máy để phân loại khi có đủ dữ liệu, sổ chung.
- **Ứng dụng thực tế:** dùng được cho một người trên máy cá nhân; chưa đủ điều kiện đưa lên Internet.

## Sản phẩm cần nộp

- [ ] Project Report: 10–20 trang không kể phụ lục; Introduction, Problem Statement, Proposed Solution, Related Technologies, System Design, Implementation, Business Model, Security/Risk/Regulation, Evaluation, Conclusion, References
- [ ] Presentation Slides
- [x] Prototype và source code
- [ ] Link GitHub, Figma hoặc web demo
- [ ] Video demo ngắn, chỉ khi không trình diễn trực tiếp được
