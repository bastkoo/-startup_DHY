# Đặt hàng và theo dõi đơn

## Luồng giao diện

Trong giỏ có nút Mua ngay. Khách chưa đăng nhập được đưa tới đăng nhập/đăng ký; giỏ phiên được đồng bộ trước khi vào trang xác nhận. Luồng hiện đặt toàn bộ sản phẩm trong giỏ, chưa có chọn riêng một phần giỏ.

`#/checkout` gồm bốn phần: địa chỉ nhận hàng, ghi chú, sản phẩm đã chọn và phương thức thanh toán. Có thể sửa tên/số điện thoại người nhận. Nếu chưa có địa chỉ, tới `#/addresses?next=checkout` để thêm và quay lại. COD khả dụng; QR bị vô hiệu hóa và API từ chối tạo đơn QR.

Sau khi khách bấm Xác nhận đặt hàng, chuyển tới `#/order/:id`. Trang gồm mã/thời gian/trạng thái đơn, tiến trình bốn mốc, thông tin nhận hàng, ghi chú, sản phẩm và tổng tiền. Menu avatar có Đơn hàng của tôi (`#/my-orders`). Chủ đơn có thể hủy khi đủ điều kiện, cần xác nhận trước khi gửi yêu cầu.

Admin dùng `#/orders` và `#/manage-order/:id` để cập nhật trạng thái, xác nhận phí giao hàng và ghi nhận đã thu tiền COD. Không gửi dữ liệu sang đơn vị vận chuyển và không thực hiện thanh toán tự động. Timeline phản ánh trạng thái thật, có hiệu ứng ngắn khi trạng thái đổi; tự tải lại mỗi 30 giây khi tab đang mở và đơn chưa kết thúc, hoặc làm mới thủ công.

## Trạng thái của luồng mới

| Mã | Trạng thái | Chuyển tiếp |
| --- | --- | --- |
| 0 | Chờ xác nhận | 1 hoặc hủy (4) |
| 1 | Đang xử lý | 2 hoặc hủy (4) |
| 2 | Đang giao | 3 |
| 3 | Đã giao | Chỉ bổ sung xác nhận đã thu COD nếu chưa ghi nhận |
| 4 | Đã hủy | Không mở lại |
| 5 | Không hoàn tất | Giữ để hiển thị bản ghi cũ, luồng mới chưa tạo mã này |

Khách chỉ được hủy 0/1 và chưa thanh toán. Hủy không tự khôi phục giỏ, không tự hoàn tiền. Đang giao/đã giao không hủy qua API này. Cập nhật trạng thái yêu cầu vai trò 1, khóa dòng hóa đơn để xử lý tranh chấp với yêu cầu hủy.

## Tính tiền và giao dịch

`GET /account/checkout` trả bản xem trước, giá lấy từ server, giảm giá theo cấu hình hiện hành và quote_id. Khi tạo đơn, backend khóa giỏ/tài khoản và sản phẩm, kiểm tra lại quote_id; nếu giỏ, giá hoặc ưu đãi thay đổi thì trả 409 để khách kiểm tra lại.

`POST /account/orders` cần address_id, recipient_name, recipient_phone, note, payment_method=cod, quote_id và request_id UUID. Địa chỉ phải thuộc người đăng nhập. Server không tin giá, tổng tiền, trạng thái thanh toán do client gửi. Mỗi request_id có khóa duy nhất và fingerprint dữ liệu đã chuẩn hóa, gửi lại đúng yêu cầu trả lại cùng đơn thay vì tạo trùng. UI giữ nguyên yêu cầu khi chưa rõ kết quả và cho thử lại.

Tạo đơn, lưu chi tiết và xóa dòng giỏ nằm trong cùng một giao dịch. Lỗi lưu sẽ rollback, giữ giỏ. Mỗi dòng lưu tên/ảnh/đơn giá/số lượng/thành tiền; đơn lưu thông tin người nhận, địa chỉ đầy đủ, ghi chú, tiền hàng, giảm giá, tên chương trình và các mốc trạng thái. Việc đổi địa chỉ/giá/danh mục sau đó không sửa bản chụp của đơn.

Phí giao hàng ban đầu chưa xác nhận (`null`), tổng lúc đặt là tiền sản phẩm sau giảm giá, chưa bao gồm phí giao hàng. Admin phải nhập phí (0 nếu miễn phí) trước khi chuyển sang đang giao; tổng thanh toán được cập nhật bằng tiền hàng trừ giảm giá cộng phí giao hàng. Không tự đoán mức phí. COD chỉ thành đã thanh toán khi admin xác nhận đã thu tiền, không tự đánh dấu khi giao hàng. Doanh thu dashboard vẫn chỉ cộng các hóa đơn đã ghi nhận thanh toán.

## API

Prefix `/api/v1`, yêu cầu bearer token; API tài khoản kiểm tra chủ sở hữu. Phản hồi có Cache-Control no-store.

| Method | Đường dẫn | Chức năng |
| --- | --- | --- |
| GET | `/account/checkout` | Bản xem trước toàn bộ giỏ và quote_id |
| GET/POST | `/account/orders` | Danh sách / tạo đơn |
| GET | `/account/orders/:id` | Chi tiết đơn thuộc tài khoản |
| POST | `/account/orders/:id/cancel` | Hủy đơn đủ điều kiện |
| GET | `/admin/orders` | Danh sách đơn cho quản lý |
| GET | `/admin/orders/:id` | Chi tiết đơn cho quản lý |
| PATCH | `/admin/orders/:id/status` | Chuyển trạng thái, phí giao hàng, xác nhận thu COD |

## Migration và kiểm thử

Migration `bf2cb0bf30ff` thêm 17 cột nullable vào HoaDonMuaVong/ChiTietHoaDon và unique constraint có tên `uq_hoadon_mayeucau`; không xóa hoặc ghi đè dữ liệu cũ. Đơn cũ thiếu địa chỉ/người nhận/giá chốt được hiển thị là chưa có dữ liệu; không tự suy đoán hoặc backfill từ thông tin hiện tại.

Kiểm thử bao gồm tạo đơn, chỉ xóa giỏ sau commit, rollback khi commit lỗi, ngăn QR, giá/ưu đãi đổi, địa chỉ khác chủ, idempotency, chặn xem/hủy đơn khác người, lưu bản chụp, chuyển trạng thái đúng thứ tự, phí giao hàng và ghi nhận COD. Các đơn thử chỉ tạo trong database kiểm thử độc lập. Kiểm tra Neon sau migration chỉ đọc API, không đặt đơn thật thay khách.

Chưa tích hợp QR thanh toán, cổng thanh toán, đơn vị vận chuyển, hoàn tiền, tính thuế hoặc tự gắn NFC/QR vào vòng vật lý. Chưa kiểm tra trực quan được do công cụ trình duyệt không có phiên khả dụng.

## Cấp hồ sơ sử dụng khi giao thành công

Chuyển trạng thái 2 → 3 tạo một SuDungVong cho mỗi đơn vị sản phẩm trong đơn, thuộc tài khoản người mua. Ngày bắt đầu trùng NgayHoanTat, ngày hết hạn cộng 2 tháng theo lịch và giờ Việt Nam; nếu tháng đích không có ngày tương ứng thì dùng ngày cuối tháng. Không phụ thuộc việc đã thu COD. Tên người đeo mặc định là tên chủ tài khoản, khách có thể sửa riêng cho từng vòng.

Đơn được khóa khi chuyển trạng thái. Cập nhật đơn và cấp toàn bộ vòng cùng một transaction; lưu thất bại hoàn tác tất cả. Gửi lại trạng thái 3 hoặc xác nhận thu COD sau giao không tạo thêm vòng. Không cấp cho đơn hủy, không phân bổ lại những đơn đã hoàn tất trước khi tính năng này được triển khai. Dùng các bảng/cột hiện có, không cần migration mới.

Trang quản lý vòng đếm ngược ngày, giờ, phút, giây đến hạn. Cảnh báo đỏ trên các trang khách hàng và quản trị chỉ lấy vòng của tài khoản đang đăng nhập; mỗi vòng còn tối đa 15 ngày hoặc hết hạn là một thông báo. Liên kết có usage ID để chọn đúng vòng kể cả mua nhiều chiếc cùng mẫu. Dữ liệu cảnh báo tải lại mỗi phút và khi quay lại tab; ngưỡng cảnh báo kiểm tra mỗi phút, đếm ngược chi tiết cập nhật mỗi giây. Ngày cũ chưa có thời hạn hiển thị chưa xác định, không tự gán hạn.

Đóng cảnh báo lưu trong sessionStorage theo tài khoản, ID vòng, hạn và giai đoạn sắp hết/hết hạn. Không hiện lại khi đổi trang trong cùng tab; hết hạn hoặc gia hạn sang mốc mới tạo cảnh báo mới khi đủ điều kiện. Không lưu token hoặc hồ sơ sức khỏe trong dữ liệu đóng cảnh báo. Gia hạn đã có bước chọn tháng, tính tiền và hóa đơn chờ thanh toán; QR chưa tích hợp. Quản lý xác nhận thu tiền mới cộng hạn. Xem [luồng gia hạn](renewals.md).

Danh sách quản lý có tìm kiếm/lọc trạng thái, thẻ bấm trực tiếp và cập nhật ở đầu chi tiết. Đơn đã giao có QR riêng cho từng chiếc và tải PNG: xem [hướng dẫn quản lý và QR](order-management-qr.md).
