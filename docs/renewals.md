# Gia hạn vòng

## Luồng sử dụng

Mỗi thẻ trong Vòng - người đeo có nút Gia hạn thêm. Mở `#/my-bracelets?usage=:id&renew=1`, chọn 1–36 tháng, kiểm tra giá mỗi tháng, tổng tiền và hạn dự kiến. Giá mỗi tháng là Vong.GiaGiaHan; tổng tiền chỉ tính ở server, không áp dụng chương trình giảm giá theo số lượng sản phẩm mua mới.

Xác nhận tạo HoaDonGiaHan chờ thanh toán và chuyển tới `#/renewal/:id`. Trang QR thể hiện rõ chưa tích hợp QR, không tạo mã thanh toán giả và không tự đánh dấu đã trả tiền. Có trạng thái và lịch sử yêu cầu theo vòng để khách quay lại xem. Thông tin ngày hết hạn dự kiến lấy từ hạn hiện tại mới nhất.

Quản lý mở Gia hạn vòng (`#/renewals`) → chi tiết (`#/manage-renewal/:id`) → Xác nhận đã thu đủ tiền. Chỉ dùng khi đã thực sự nhận đủ số tiền trên hóa đơn. Khi tích hợp nhà cung cấp QR, cần webhook có xác thực, đối chiếu số tiền/mã hóa đơn; không dùng thông báo từ trình duyệt để xác nhận đã trả tiền.

## Quy tắc cộng hạn

- Chỉ sau khi quản lý xác nhận đã thu tiền, cộng số tháng đã mua vào NgayHetHan hiện tại mới nhất. Ngày bắt đầu sử dụng giữ nguyên.
- Dùng tháng theo lịch Việt Nam, giữ giờ/phút/giây, ngày vượt cuối tháng thì dùng ngày cuối tháng đích. Vòng đã hết hạn cũng cộng từ ngày hết hạn cũ theo yêu cầu, không tự tính lại từ hôm nay; giao diện nêu rõ trước khi xác nhận.
- Khóa hóa đơn và vòng khi xác nhận; cập nhật đã thanh toán và hạn cùng transaction. Gửi lại xác nhận của cùng hóa đơn không cộng trùng. Hai hóa đơn riêng được cộng tuần tự vào hạn mới nhất.
- Gia hạn không thay token hoặc người đeo. Yêu cầu mới bắt buộc consent=true để ghi nhận đồng ý mở lại chia sẻ thông tin khẩn cấp; sau xác nhận thu tiền, tự bật chia sẻ nếu hạn mới còn hiệu lực. Vòng chưa có ngày hết hạn cần quản lý kiểm tra riêng.
- Hóa đơn lưu giá chốt khi tạo, số tháng, request ID chống tạo trùng, thời điểm tạo và thời điểm thu tiền. Đổi giá/hạn trước khi tạo làm quote hết hiệu lực. Thất bại không cộng hạn hoặc ghi nhận thanh toán một phần.
- Doanh thu gia hạn chỉ tính khi đã thanh toán; biểu đồ tháng dùng thời điểm thu tiền, dữ liệu cũ không có ngày thu tiền giữ cách tính theo NgayBatDau.

## API

Prefix `/api/v1`; tất cả yêu cầu đăng nhập. API account chỉ truy cập vòng/hóa đơn thuộc tài khoản; API admin chỉ vai trò 1.

| Method | Route | Chức năng |
| --- | --- | --- |
| GET | `/account/usages/:id/renewal-preview?months=1` | Giá/hạn dự kiến và quote_id |
| GET/POST | `/account/usages/:id/renewals` | Lịch sử phân trang/tạo yêu cầu; POST nhận months, quote_id, UUID request_id, consent=true |
| GET | `/account/renewals/:id` | Chi tiết hóa đơn của chủ vòng |
| GET | `/admin/renewals` | Danh sách phân trang |
| GET | `/admin/renewals/:id` | Chi tiết quản lý |
| POST | `/admin/renewals/:id/confirm-payment` | `paid: true`; xác nhận đã thu đủ và cộng hạn |

Yêu cầu mới dùng trạng thái 0 chờ thanh toán, 1 hoàn tất sau khi thu tiền. Không đổi dữ liệu trạng thái hóa đơn cũ, không tự duyệt hóa đơn cũ thiếu snapshot giá. Không có endpoint cho khách tự đánh dấu paid. Phản hồi no-store/private.

## Migration

`c04f7a213b98` thêm SuDungVong.BiKhoa (false) và 5 cột theo dõi hóa đơn gia hạn, unique có tên cho request ID. Bảo toàn dữ liệu cũ, không suy đoán đơn giá hoặc ngày tạo/thanh toán cũ. Migration đã kiểm thử SQL PostgreSQL, chạy trên Neon và db check khớp model. Không thu tiền hay gia hạn vòng thật trong quá trình kiểm thử.

Kiểm thử: giá và quote, tháng hợp lệ, quyền chủ vòng/admin, chờ thanh toán không đổi hạn, bỏ qua giá/paid giả từ khách, chống lặp, hai yêu cầu cộng tiếp, vòng hết hạn, bảo toàn cờ chia sẻ và rollback khi commit thất bại.

Lưu ý cập nhật: migration d65be08731af đã bỏ BiKhoa, chuyển vòng từng khóa sang tắt chia sẻ. Bật/tắt chia sẻ hiện là điều khiển truy cập duy nhất của chủ vòng.

## Khóa tự động khi hết hạn và mở lại sau gia hạn

Hết hạn được tính từ NgayHetHan tại mỗi yêu cầu API; không có cron hoặc cờ khóa riêng cần đồng bộ. Trang thẻ không có đường dẫn cấu hình khi hết hạn; truy cập cấu hình trực tiếp cũng chỉ hiện gia hạn. API chủ vòng chặn sửa tên, đọc/sửa hồ sơ, ảnh, bật/tắt chia sẻ và thay token khi hết hạn. Danh sách vòng, xem trước/tạo gia hạn và lịch sử thanh toán vẫn hoạt động.

Migration e48a062bd937 thêm HoaDonGiaHan.DongYMoChiaSe, mặc định false cho hóa đơn cũ; không suy đoán đồng ý từ yêu cầu cũ. Checkout mới yêu cầu chủ vòng/người giám hộ đồng ý tự mở lại thông tin khẩn cấp. Hóa đơn mới được xác nhận sẽ cộng hạn và bật chia sẻ trong cùng transaction nếu hạn mới còn hiệu lực. Hóa đơn cũ không có đồng ý giữ lựa chọn chia sẻ cũ; có thể tự bật sau gia hạn khi vòng còn hạn. Nếu cộng tháng mà hạn vẫn ở quá khứ thì tiếp tục khóa, trang thanh toán giải thích cần gia hạn thêm.

Gửi lại xác nhận hóa đơn đã trả tiền không cộng hạn hoặc bật lại chia sẻ, bảo toàn lựa chọn tự tắt sau đó. Kiểm thử gồm chặn tất cả các API cấu hình khi hết hạn, tạo yêu cầu chưa mở vòng, xác nhận thu tiền mở lại, cho tự bật/tắt sau đó và rollback cả hạn lẫn chia sẻ nếu lưu thất bại.

Khóa bởi quản lý: gia hạn không gỡ KhoaBoiQuanLy hoặc tự bật chia sẻ nếu cờ này đang bật. Preview và chi tiết hóa đơn trả admin_locked để giải thích trước khi thanh toán. Chỉ quản lý gỡ khóa trong trang Vòng người dùng; các điều kiện thời hạn/tài khoản/chia sẻ vẫn áp dụng. Xem [quản lý vòng đã cấp](admin-assigned-bracelets.md).
