# Thay đổi từ v5 sang v6

## Giao diện

v5 có nhiều dấu hiệu thường gặp ở giao diện do AI tạo: màu tím và gradient, mọi thứ nằm trong thẻ bo góc, dòng chữ in hoa giãn cách phía trên tiêu đề, emoji thay cho biểu tượng, nhãn trang trí như "BACKEND + SQLITE".

| v5 | v6 | Lý do |
|---|---|---|
| Ba thẻ số liệu lớn, biểu đồ tròn | Một câu trả lời: còn được chi bao nhiêu mỗi ngày | Đó là câu người dùng cần khi mở ứng dụng |
| Biểu đồ cột tách rời | Đường chi cộng dồn, so với tháng trước và ngân sách | Thấy sớm việc chi nhanh hơn bình thường |
| Thẻ ngân sách, mỗi thẻ hai nút lớn | Bảng, có vạch ngày hiện tại trên thanh tiến độ | So sánh được các danh mục với nhau |
| Bảng giao dịch | Sổ nhóm theo ngày | Giống cách ghi sổ thu chi |
| Ký tự và emoji làm biểu tượng | Một bộ biểu tượng nét mảnh | Hiển thị giống nhau trên mọi máy |
| Inter hoặc Segoe UI | IBM Plex Sans | Chữ số rộng bằng nhau, cột tiền thẳng hàng |
| Tím | Xanh lá đậm; đỏ và vàng chỉ dùng cho cảnh báo | Màu có ý nghĩa, không để trang trí |

Nguồn tham khảo: bố cục thanh bên của Actual Budget (https://actualbudget.org/docs/tour/user-interface), so sánh tính năng Money Lover, Sổ Thu Chi MISA, MoMo (https://www.momo.vn/blog/ung-dung-quan-ly-tai-chinh-ca-nhan-pho-bien-nhat-c103dt2282), danh sách dấu hiệu giao diện AI (https://supercharge.design/blog/60-signs-of-ai-slop-in-ui-design).

## Chức năng mới

- Nhiều ví và chuyển tiền giữa các ví. Rút tiền mặt không còn bị tính nhầm là chi tiêu.
- Khoản định kỳ hằng tuần, hằng tháng.
- Ghi nhanh: "cơm trưa 45k hôm qua" tự tách số tiền, ngày, danh mục.
- Nhập sao kê CSV: xem lại trước khi lưu, đánh dấu dòng trùng.
- Dự báo chi cuối tháng, số tiền chi được mỗi ngày, phát hiện khoản lớn bất thường.
- Mục tiêu có hạn hoàn thành, lịch sử góp và rút.
- So sánh với tháng trước, quy tắc 50/30/20, in báo cáo.
- Đổi mật khẩu, khóa 15 phút khi sai 5 lần, nhật ký đăng nhập, tải và xóa dữ liệu cá nhân, đồng ý xử lý dữ liệu khi đăng ký.

## Kỹ thuật

- v5 gửi lại toàn bộ dữ liệu mỗi lần lưu (`PUT /api/state`), nên hai tab mở cùng lúc có thể ghi đè nhau. v6 có API riêng cho từng loại dữ liệu và đã bỏ endpoint này.
- `app.py` được tách thành 6 file theo nhiệm vụ. `app.js` được tách theo trang.
- Trang có địa chỉ riêng, nút Back của trình duyệt hoạt động.
- "Danh mục thu chi" không còn là trang riêng: xem ở Ngân sách, thêm/sửa/xóa ở Cài đặt.

## v6.1: giảm thao tác

- Tài khoản mới trả lời 3 câu (định chi bao nhiêu, tiền mặt, tiền trong thẻ) thay vì nhận sẵn một ngân sách.
- Ghi giao dịch chỉ bắt buộc số tiền. Danh mục được đoán theo mô tả; ngày và ví có sẵn, bấm "Đổi" khi cần.
- Menu chia hai nhóm, 4 mục dùng hằng ngày đứng trước.
- Bộ lọc giao dịch gập lại sau nút "Lọc". Trang Ngân sách còn một nút chính, tạo danh mục ngay trong form hạn mức.
- Vùng bấm trên điện thoại cao 44px.
- Một file `chay_smartspend.bat` vừa cài vừa chạy và tự mở trình duyệt.
- Đã quét bằng axe-core 8 trang, trang đăng nhập và form ghi ở khổ 1366px và 390px: không còn lỗi được báo. Đây là kiểm tra tự động, chưa phải thử nghiệm với người dùng.
