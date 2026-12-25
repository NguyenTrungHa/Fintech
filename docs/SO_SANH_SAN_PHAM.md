# So sánh SmartSpend với app thu chi trên thị trường (đọc ngày 24/12/2026)

SmartSpend mạnh ở chỗ ghi ít thao tác, con số giải thích được và dữ liệu nằm trên máy người dùng. Yếu nhất là không liên kết ngân hàng, chỉ chạy trên một máy và chưa có người dùng thật thử.

Không app thương mại nào được cài thử. Thông tin lấy từ trang App Store, trang trợ giúp và bài đánh giá; giao diện Money Lover và MISA chỉ biết qua mô tả chữ.

## Tính năng

| | SmartSpend v8 | Money Lover | Sổ Thu Chi MISA |
|---|---|---|---|
| Ghi giao dịch | Gõ một câu; khoản hay ghi một lần bấm | Nhập tay, máy tính trong ô, AI, quét hóa đơn | Nhập tay, giọng nói, chat, chụp hóa đơn |
| Liên kết ngân hàng | Không, nhập sao kê CSV | Có, trả phí | Có |
| Vay nợ | Không (ngoài phạm vi) | Có | Có, nhắc trước hạn |
| Xem theo lịch | Không | Có | Có |
| Dùng chung nhiều người | Không | Ví chung cho nhóm (theo MoMo) | Có |
| Phí, quảng cáo | Không | Trọn đời 299.000–599.000 đ; có quảng cáo | 49.000 đ/tháng, 215.000 đ/năm; bản miễn phí có quảng cáo |
| Trên điện thoại | Chưa (chạy trên máy tính) | Có | Có |

YNAB (khoảng 109 USD/năm) mạnh về ngân sách chia hết từng đồng nhưng khó làm quen. Monarch (khoảng 100 USD/năm) mạnh về tài sản ròng, đầu tư và phát hiện gói đăng ký.

## Điểm mạnh của đề tài

- Ít thao tác: gõ "cơm trưa 35k", hoặc bấm một nút cho khoản hay ghi.
- "Còn được chi mỗi ngày" đã trừ sẵn khoản định kỳ sắp tới, và giải thích được bằng công thức.
- Chuyển tiền giữa các ví không bị tính là thu hay chi.
- Không phí, không quảng cáo, dữ liệu không rời máy.

## Điểm yếu của đề tài

- Không liên kết ngân hàng. Đây là khoảng cách lớn nhất, cần thỏa thuận với ngân hàng nên ngoài phạm vi đồ án.
- Không quét hóa đơn, không nhập bằng giọng nói.
- Không đồng bộ, không sao lưu tự động, chưa dùng được trên điện thoại.
- Không có thông báo đẩy: cảnh báo chỉ hiện khi mở app.
- Không có sổ vay nợ, lịch thu chi, mục tiêu tiết kiệm. Đồ án bỏ để tập trung vào chi tiêu và ngân sách.
- Đoán danh mục bằng từ khóa, đúng 88% trên 93 mô tả do AI soạn (72% trước khi bổ sung từ khóa; số mới lạc quan vì đã xem các dòng sai).
- Chưa khảo sát hay cho người dùng thật thử.

## Cải tiến đã làm sau khi xem các app

| Cải tiến | Học từ |
|---|---|
| Máy tính trong ô số tiền | Money Lover, Actual Budget |
| "Hay ghi" và điền số tiền lần trước | GnuCash |
| Dò dòng "có thể trùng" khi nhập sao kê | GnuCash, Actual Budget |
| Chọn danh mục bằng ô biểu tượng | Kiểu thường gặp ở app điện thoại |

## Để sau

Chế độ tối, dùng chung, đồng bộ và sao lưu, quét hóa đơn, liên kết ngân hàng, phát hiện gói đăng ký.

## Nguồn

- [Money Lover trên App Store](https://apps.apple.com/vn/app/money-lover-money-manager/id486312413)
- [Money Lover: Debt & Loan](https://moneylover.zendesk.com/hc/en-us/articles/36403994024345-Debt-Loan-definition-and-usage)
- [Sổ Thu Chi MISA trên App Store](https://apps.apple.com/vn/app/s%E1%BB%95-thu-chi-misa-qu%E1%BA%A3n-l%C3%BD-ti%E1%BB%81n/id865818973?l=vi)
- [So sánh app của MoMo](https://www.momo.vn/blog/ung-dung-quan-ly-tai-chinh-ca-nhan-pho-bien-nhat-c103dt2282) (bài của chính một bên cạnh tranh)
- [YNAB vs Monarch, Rob Berger](https://robberger.com/ynab-vs-monarch-money/) (bài có liên kết tiếp thị)
- Mã nguồn mở, chỉ học cách làm, không chép mã: [Actual Budget](https://github.com/actualbudget/actual) (MIT), [Firefly III](https://github.com/firefly-iii/firefly-iii) (AGPL-3.0), [GnuCash](https://en.wikipedia.org/wiki/GnuCash) (dự án GNU). Số sao: [OpenAlternative](https://openalternative.co/compare/actual/vs/firefly-iii).
