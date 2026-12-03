# Duyệt đơn, tìm kiếm và QR vòng

## Thao tác quản lý

Danh sách Đơn hàng và Gia hạn vòng dùng thẻ liên kết toàn bộ thay bảng có nút xem riêng. Có thể nhấp, dùng bàn phím hoặc mở tab mới. Chuyển vào chi tiết cuộn về đầu trang; đơn mua có form cập nhật ngay phía trên thông tin đơn/sản phẩm, gia hạn có nút xác nhận đã thu đủ tiền ngay sau tiêu đề. Các thao tác thay đổi vẫn dùng xác nhận và phân quyền hiện có.

Tìm kiếm/lọc qua URL, submit từ khóa hoặc đổi trạng thái để áp dụng; đổi bộ lọc quay về trang 1. Phân trang và liên kết quay lại danh sách giữ q/status/payment/page. Có xóa bộ lọc, số kết quả, loading, lỗi và trạng thái không có kết quả.

- Đơn mua: `q` tìm mã đơn (hỗ trợ #id), tên/số điện thoại người nhận hoặc tài khoản mua; `status=0..5`; `payment=paid|unpaid`.
- Gia hạn: `q` tìm mã yêu cầu/mã vòng, tên người đeo hoặc tên/số điện thoại tài khoản; `status=pending|paid|cancelled`. API cũng hỗ trợ payment nếu cần.
- Tìm kiếm là chuỗi literal, có escape %/_; không phân biệt hoa/thường, không tự bỏ dấu tiếng Việt. Giới hạn 100 ký tự, trạng thái/thanh toán sai trả 400. Điều kiện quyền sở hữu được giữ khi lọc API khách hàng.

API danh sách hiện có không thay endpoint. Đơn mua trả thêm tên/số điện thoại người nhận đã chốt khi tạo, không suy đoán thông tin người nhận của hóa đơn cũ.

## QR từng chiếc vòng

Khi admin cập nhật Đang giao → Đã giao, mỗi chiếc được tạo hồ sơ sử dụng và gắn MaChiTietHoaDon trong cùng transaction. Trạng thái đã giao trả về danh sách vòng thuộc chính tài khoản người mua và dòng đơn đó; API danh sách không trả token. Chi tiết chỉ chủ đơn hoặc admin được xem. Gửi lại xác nhận không cấp thêm vòng/token mới.

Phần QR ở đầu nội dung chi tiết đơn đã giao tự tạo PNG cho từng vòng, có số vòng, mẫu, người đeo, nút Tải QR và mở liên kết. File tên vong-ID.png, ảnh 768px, nền trắng/đen, có vùng trống quanh mã. Nhiều chiếc cùng mẫu vẫn có token/QR riêng. Tạo ảnh trong ứng dụng bằng [node-qrcode](https://github.com/soldair/node-qrcode), tải module khi cần; không gọi dịch vụ tạo QR từ xa, không nhúng tên hoặc dữ liệu y tế vào nội dung QR. Ảnh tải được đã kiểm thử giải mã ra đúng link.

Link là `${website}/#/v/<token>`, giữ base path nếu website chạy trong thư mục con. Dùng VITE_PUBLIC_APP_URL nếu muốn cố định URL website dùng trong QR; để trống thì lấy origin/path của frontend đang mở. Dùng URL điện thoại truy cập được khi in mã; localhost trên điện thoại không trỏ về máy phát triển. Sau khi thay cấu hình Vite cần chạy lại dev/build.

QR dẫn tới hồ sơ vòng, không phải QR thanh toán. Link vẫn tuân thủ đồng ý chia sẻ, thời hạn và trạng thái tài khoản/vòng; tạo hoặc tải QR không tự bật chia sẻ. Thay token làm QR cũ hết hiệu lực, tải lại QR từ chi tiết đơn sau khi làm mới.

## Migration và dữ liệu cũ

`f97a405c12de` thêm FK nullable có tên từ SuDungVong.MaChiTietHoaDon tới ChiTietHoaDon.MaChiTiet và index. Với đơn đã giao cũ, chỉ nối khi khớp chính xác chủ tài khoản, mẫu, NgayBatDau=NgayHoanTat, mỗi vòng chỉ có một dòng ứng viên và đủ đúng số lượng của dòng. Thiếu số lượng hoặc thời điểm trùng giữa nhiều đơn thì không nối đoán; giao diện báo đơn cũ chưa có vòng liên kết. Không đổi token, hạn, trạng thái hoặc sinh thêm hồ sơ khi backfill.

Migration đã chạy trên Neon, db check khớp model. Kiểm thử gồm SQL PostgreSQL, backfill đủ/thiếu/trùng, số lượng và token riêng từng vòng, phân quyền chủ đơn/admin, ẩn token trong danh sách, lọc/phân trang và giải mã PNG thật. Chưa kiểm tra trực quan do không có phiên trình duyệt khả dụng.
