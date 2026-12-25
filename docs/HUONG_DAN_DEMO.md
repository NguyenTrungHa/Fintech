# Kịch bản demo (khoảng 6 phút)

Đề bài cho 10–15 phút trình bày và 5 phút hỏi đáp. Thứ tự nên theo: vấn đề, giải pháp, công nghệ, demo, giá trị kinh doanh, rủi ro, hướng phát triển.

## Chuẩn bị

1. Nhấp đúp `chay_smartspend.bat`, chờ trình duyệt mở trang đăng nhập. Nên chạy thử trước ngày demo, vì lần đầu cần Internet. Gặp lỗi chứng chỉ TLS khi cài thì xem mục "Chạy trên Windows" trong `README.md`.
2. Đăng nhập demo, vào Cài đặt, chọn "Khôi phục dữ liệu mẫu" để số liệu sạch.
3. Mở sẵn tab http://127.0.0.1:8000/docs và để sẵn file `docs/sao_ke_mau.csv`.

Số liệu demo tính theo ngày chạy, nên con số có thể khác ảnh trong báo cáo.

## Các bước

Mỗi bước gắn với một trong hai vấn đề: ghi chép mất công, hoặc biết mình tiêu quá thì đã muộn.

1. **Tổng quan.** Đọc số còn được chi mỗi ngày. Chỉ vào biểu đồ: đường xanh là tháng này, xám là tháng trước, nét đứt là dự báo. Nói về cảnh báo Giải trí vượt hạn mức.
2. **Ghi nhanh.** Gõ `cơm trưa 45k`, Enter. Danh mục tự chọn, các số cập nhật ngay. Bấm một nút ở dòng "Hay ghi" rồi bấm Hoàn tác.
3. **Nhập sao kê.** Giao dịch, Nhập sao kê, chọn file mẫu. Chỉ vào cột danh mục được đoán và nguồn đoán. Lưu. Nhập lại lần nữa để thấy các dòng trùng bị bỏ chọn.
4. **Ngân sách.** Sửa một hạn mức. Quay về Tổng quan để thấy số được chi mỗi ngày đổi theo.
5. **Ví.** Chuyển 200.000 ₫ từ thẻ sang tiền mặt. Tổng số dư và số đã chi không đổi.
6. **Báo cáo.** Tới phần dự báo, giải thích từng dòng cộng lại thành kết quả.
7. **Bảo mật.** Mở Cài đặt: nhật ký đăng nhập, tải dữ liệu, xóa tài khoản.

## Câu hỏi có thể gặp

- **Có dùng AI không?** Không. Phân loại bằng từ khóa và lịch sử của người dùng, dự báo bằng công thức. Ưu điểm là giải thích được từng con số. Học máy là hướng phát triển.
- **Đoán sai danh mục thì sao?** Bấm "Sửa" trên thông báo và chọn lại, lần sau cùng mô tả đó app nhớ. Từ khóa đúng 88% trên 93 mô tả do AI soạn, nhưng danh sách từ khóa được bổ sung sau khi đã xem các dòng sai, nên số này lạc quan. Trước khi bổ sung là 72%.
- **Sao không kết nối ngân hàng?** Cần thỏa thuận với ngân hàng và đáp ứng yêu cầu pháp lý, vượt phạm vi đồ án. Nhập sao kê CSV là cách thay thế.
- **Sao không có vay nợ hay mục tiêu tiết kiệm như app khác?** Đồ án chọn hai vấn đề cụ thể là ghi chép và kiểm soát chi tiêu. Phần khác để sau.
- **Cho bạn vay tiền thì ghi thế nào?** Hiện ghi như một khoản chi ở danh mục Khác, khi được trả thì ghi là thu. Đây là một hạn chế: số chi của tháng bị tính cả khoản đó.
- **"Trùng" và "có thể trùng" khác gì?** Trùng: cùng loại, số tiền, ngày và mô tả. Có thể trùng: cùng loại và số tiền, cùng ngày, hoặc lệch tối đa 3 ngày và mô tả có từ chung. Cả hai bị bỏ chọn sẵn để người dùng tự quyết.
- **Vì sao dùng SQLite?** Đủ cho một máy và không cần cài thêm. Khi có nhiều người dùng đồng thời nên chuyển sang PostgreSQL.
- **Dự báo có chính xác không?** Là ước lượng, giả định những ngày còn lại chi theo cùng tốc độ. Mới đo trên dữ liệu giả lập, chưa đo trên người dùng thật.
