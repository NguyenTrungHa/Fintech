# Thay đổi ở v8.0: bớt tính năng để tập trung

App giải quyết hai vấn đề: ghi chép mất công, và biết mình tiêu quá thì đã muộn. Tính năng nào không phục vụ hai việc đó được bỏ. Bản v7 vẫn được giữ, nên lấy lại được.

## Đã bỏ

| Tính năng | Lý do |
|---|---|
| Sổ vay nợ, câu vay mượn ở ô ghi nhanh, nhắc nợ, tài sản ròng | Bài toán riêng, nhiều quy tắc (số dư, trả từng phần, nợ cũ), dễ bị hỏi sâu khi vấn đáp |
| Mục tiêu tiết kiệm | Tiền góp chỉ là con số tự theo dõi, không trừ vào số dư ví, khó giải thích "tiền nằm ở đâu" |
| Lịch thu chi | Chỉ là cách xem khác của danh sách giao dịch |
| Bảng quy tắc 50/30/20 | Thêm một cách lập ngân sách thứ hai; việc xếp danh mục vào "thiết yếu" hay "mong muốn" là tùy ý |

Bảng dữ liệu `goals`, `goal_entries`, `debts`, `debt_payments` không còn được tạo. Với cơ sở dữ liệu cũ, các bảng này để nguyên và không hiển thị; xóa tài khoản vẫn xóa cả dữ liệu trong đó.

## Được giữ

| Tính năng | Phục vụ |
|---|---|
| Ghi nhanh một câu, "Hay ghi", tự điền số tiền lần trước, ô số tiền hiểu `35k`, `20k+15k` | Ghi ít thao tác |
| Nhập sao kê, dò "trùng" và "có thể trùng" | Ghi nhiều khoản một lúc mà không bị tính hai lần |
| Khoản định kỳ | Tự ghi, và được tính vào số còn được chi |
| Ngân sách, số còn được chi mỗi ngày, cảnh báo, dự báo, báo cáo tháng | Biết sớm |
| Nhiều ví, chuyển tiền | Rút tiền, nạp ví không bị tính là chi |
| Danh mục tự tạo, bảo mật, tải và xóa dữ liệu | Cần cho phần bảo mật, quyền riêng tư |

Menu còn 7 mục: Tổng quan, Giao dịch, Ngân sách, Báo cáo, Ví, Định kỳ, Cài đặt (v6.1 có 8, v7 có 9).

## So với v6.1

| Việc | v6.1 | v8.0 |
|---|---|---|
| Ghi lại một khoản hay dùng | 2 thao tác (gõ, Enter) | 1 |
| Đổi danh mục trong form | 2 (mở danh sách, chọn) | 1 |

Đếm theo thiết kế, chưa đo trên người dùng.

## Sửa sau khi dùng thử (25/12/2026)

- Trang đăng nhập bỏ khung ví dụ bên phải, form nằm giữa.
- "Tiền học" từng bị xếp vào Khác. Bổ sung từ khóa cho các cách nói thường gặp (học, ăn uống, nhà ở, đi lại, mua sắm, giải trí, thu nhập).
- "Mẹ gửi tiền học", "học bổng" là khoản thu; "trả nợ Nam" là khoản chi.
- Lịch sử chỉ ghi "Khác" không còn át từ khóa. Đã chọn một danh mục cụ thể thì app nhớ danh mục đó.
- Không đoán được thì thông báo nói rõ và có nút "Chọn danh mục".

Đoán danh mục trên bộ 93 mô tả: 72,0% trước khi sửa, 88,2% sau khi sửa. **Số 88,2% không phải đánh giá khách quan**, vì một số từ khóa được thêm sau khi đã biết dòng nào sai. Muốn có số đáng tin cần đo trên mô tả mới, tốt nhất là khoản chi thật của người dùng.

## Kiểm tra

- 49/49 bài kiểm thử đạt (gồm 17 bài cho phần đoán danh mục vừa sửa).
- Chạy lại trên trình duyệt: đăng ký, ghi, sửa, hoàn tác, ví, định kỳ, ngân sách, nhập và xuất CSV, "Hay ghi", đổi mật khẩu, xóa tài khoản.
- axe-core không báo lỗi ở 1366px và 390px.
- Mở được cơ sở dữ liệu của v6.1 và v7.
- File `.bat` chưa được thử trên Windows.
