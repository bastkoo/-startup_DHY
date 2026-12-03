# Quản lý vòng của người dùng

## Giao diện

Sidebar có Danh mục vòng (`#/bracelets`) cho mẫu sản phẩm và Vòng người dùng (`#/assigned-bracelets`) cho từng chiếc đã cấp. Trang Quản lý tài khoản có nút biểu tượng vòng ở mỗi tài khoản, mở danh sách với user_id tương ứng.

Danh sách có tìm kiếm chủ tài khoản, số điện thoại, người đeo, mẫu vòng hoặc #mã sử dụng; lọc còn hạn/đủ điều kiện, quản lý khóa, hết hạn, sắp hết hạn (tối đa 15 ngày), tài khoản khóa hoặc chưa đủ ngày sử dụng. Có phân trang, giữ bộ lọc khi vào chi tiết và quay lại. Các bộ lọc điều kiện có thể giao nhau: ví dụ vòng vừa hết hạn vừa bị quản lý khóa.

Bấm thẻ mở chi tiết. Phần khóa/mở nằm ngay đầu trang, yêu cầu lý do khi khóa và có xác nhận trước khi lưu. Hiển thị chủ tài khoản, mã tài khoản, số điện thoại, người đeo, mẫu vòng, thời hạn/đếm ngược, lựa chọn chia sẻ, khả năng truy cập thực tế, lý do khóa, lần cập nhật gần nhất và người thực hiện. Liên kết tới quản lý tài khoản, đơn mua/QR nếu có dữ liệu ghép và trang duyệt hồ sơ đúng mã vòng.

Trang này không trả hoặc hiển thị token công khai, địa chỉ, năm sinh, dữ liệu bệnh/thuốc/nhóm máu hoặc ảnh minh chứng. Các tác vụ hồ sơ nằm trong trang Duyệt hồ sơ đã phân quyền riêng.

## Quy tắc khóa

- Khóa bởi quản lý độc lập với cờ chia sẻ của chủ vòng. Chỉ vai trò 1 được thay đổi; người dùng không thể tự gỡ bằng dữ liệu gửi lên, bật chia sẻ, thay token hoặc gia hạn.
- Khóa chặn API tra cứu công khai bằng token/QR, nhưng giữ nguyên token, hạn và dữ liệu hồ sơ. Chủ vòng còn hạn vẫn có thể sửa hồ sơ riêng để cập nhật/correct thông tin, tắt chia sẻ và xem lý do khóa. Không được bật chia sẻ hoặc thay token trong lúc khóa.
- Gia hạn được phép cộng thời gian nhưng không xóa khóa quản lý, không tự mở chia sẻ nếu bị khóa. Checkout và trang thanh toán có thông báo trước cho người dùng. Cờ sharing_enabled luôn phản ánh cả khóa quản lý.
- Gỡ khóa không gia hạn, không mở tài khoản bị khóa, không tự bật lựa chọn chia sẻ đã tắt của chủ vòng. Chỉ truy cập công khai nếu đủ ngày hiệu lực, TrangThai=0, tài khoản không khóa và chủ vòng cho phép chia sẻ.
- Vòng hết hạn vẫn tự khóa theo thời gian thực như trước, chỉ gia hạn; gỡ khóa quản lý không vượt quy tắc hết hạn.
- Kiểm tra version trên trạng thái khóa/tên người đeo và khóa hàng CSDL trước khi thay đổi; dữ liệu đã đổi trả 409. Thời điểm và tài khoản quản lý thực hiện lần gần nhất được lưu. Không phải bảng lịch sử toàn bộ các lần thay đổi.

Quyền truy cập công khai bị chặn từ yêu cầu kế tiếp. Trang quét đã mở trước đó kiểm tra lại theo chu kỳ hiện có; không có khả năng thu hồi bản đã tải/in/lưu ngoài hệ thống. Trang cấu hình chủ vòng theo dõi cờ khóa từ API danh sách; cập nhật lại phần chia sẻ khi cờ thay đổi. Chi tiết quản lý tải lại mỗi phút và khi quay về cửa sổ, tạm ngưng trong lúc xác nhận thao tác.

## API

Prefix `/api/v1`, yêu cầu vai trò 1; phản hồi no-store/private.

- GET `/admin/usages?q=&status=all&user_id=&page=1`: danh sách phân trang. status hỗ trợ all, active, admin_locked, expired, expiring, undated, account_locked.
- GET `/admin/usages/:id`: chi tiết quản lý, version và thông tin cập nhật khóa gần nhất.
- PUT `/admin/usages/:id`: `{locked: true|false, reason, version}`; reason bắt buộc khi khóa, tối đa 500 ký tự. Không dùng endpoint này để thay hạn hoặc thay chủ vòng.

API account bổ sung admin_locked/admin_lock_reason. Chia sẻ PUT và thay token kiểm tra khóa quản lý trong transaction có khóa hàng để không vượt khóa bằng yêu cầu đồng thời. API tra cứu công khai kiểm tra cờ trong điều kiện truy vấn trước khi tải dữ liệu hồ sơ.

## Schema và xác minh

Migration ac12bd903e45 thêm SuDungVong.KhoaBoiQuanLy=false, LyDoKhoa, NgayCapNhatKhoa, MaNguoiCapNhatKhoa và FK có tên tới tài khoản quản lý. Không đổi trạng thái, token, thời hạn hoặc lựa chọn chia sẻ của vòng hiện có. Quan hệ chủ tài khoản và người thực hiện khóa được xác định foreign_keys riêng.

Đã chạy migration trên Neon và db check không có thay đổi còn thiếu. Kiểm thử gồm quyền admin, lý do bắt buộc, version cũ, dữ liệu trả về tối thiểu, bộ lọc, khóa QR, không tự vượt khóa bằng chỉnh sửa/chia sẻ/gia hạn, giữ lựa chọn của chủ vòng khi gỡ khóa, gỡ khóa không vượt hết hạn và rollback khi commit thất bại. Các thử nghiệm ghi chỉ chạy trên database kiểm thử riêng.

Smoke HTTP trên backend đang chạy/Neon: auth/me, account/usages, admin/usages, bộ lọc admin_locked và chi tiết vòng có dữ liệu trả 200; không khóa hoặc thay đổi vòng thật. Chưa kiểm tra trực quan do không có phiên trình duyệt khả dụng.
