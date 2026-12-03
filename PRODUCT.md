# Sản phẩm

## Nền tảng

Website React + Vite, API Flask và PostgreSQL trên Neon. Sản phẩm quản lý vòng tay NFC/QR hỗ trợ liên hệ khẩn cấp; dùng logo có sẵn ở `FE/src/assets/logo.png`.

## Phạm vi quản lý hiện tại

- Vai trò 0 và 1 đều vào trang chủ sau đăng nhập; nếu đang xem sản phẩm/giỏ hàng thì tiếp tục trang đó. Quản lý có `VaiTro = 1`, vào dashboard qua mục “Quản lý” trong menu avatar.
- CRUD danh mục vòng: tên, mô tả, giá bán, giá gia hạn, nhiều hình ảnh trên Cloudinary và ảnh đại diện.
- Cấp, sửa, khóa/mở khóa và xóa tài khoản; bảo toàn lịch sử hóa đơn và sử dụng vòng.
- Dashboard lấy số liệu thật; doanh thu chỉ cộng hóa đơn đã thanh toán.
- Xử lý đơn và gia hạn có trong sidebar, chức năng nghiệp vụ chưa triển khai ở bước này.
- Khách hàng xem trang chủ, danh sách/chi tiết vòng và giỏ hàng lưu trong database.
- Chưa đăng nhập: giỏ chỉ lưu ID mẫu vòng và số lượng trong sessionStorage của tab, không tạo giỏ trong database. Đăng nhập/đăng ký thành công sẽ gộp vào giỏ tài khoản, rồi xóa giỏ phiên sau khi server xác nhận. Khi lỗi, giữ phiên và cho thử lại.
- Số điện thoại mới được yêu cầu nhập họ tên và năm sinh trước khi tạo tài khoản vai trò 0. Tài khoản đã có đăng nhập trực tiếp.
- Menu avatar dẫn tới thông tin cá nhân, địa chỉ và hồ sơ theo từng vòng đã được cấp.
- Địa chỉ tỉnh/phường lấy từ Province Open API v2, kiểm tra lại tại server trước khi lưu.
- Giảm giá cấu hình trong hai bảng ChuongTrinhGiamGia/ChiTietGiamGia; theo tổng số vòng trong giỏ, lấy phần trăm cao nhất đang hiệu lực, không cộng dồn.
- Bốn bảng hồ sơ đã dùng MaSuDung, không cần chuyển từ MaNguoiDung. Người dùng chỉ quản lý thông tin của các vòng thuộc tài khoản mình.
- Ảnh minh chứng sức khỏe dùng Cloudinary authenticated, liên kết xem có thời hạn và không dùng ảnh công khai của danh mục sản phẩm.

## Ràng buộc

- Đăng nhập chỉ bằng số điện thoại là yêu cầu tạm thời; chưa có mật khẩu/OTP.
- Model hiện có chỉ cho phép vai trò 0 và 1. Vai trò 0 dùng cho khách hàng/tài khoản thường, kể cả tài khoản nhân viên đã cấp ở bước trước, và chưa có quyền quản trị. Phân biệt khách hàng/nhân viên là quyết định cho giai đoạn sau.
- `DangHoatDong = true` nghĩa là bị khóa; false nghĩa là hoạt động.
- Không công khai dữ liệu y tế hoặc token hồ sơ trong màn hình quản trị tài khoản.
- Tuân thủ `DESIGN.md`; không thay đổi schema Neon nếu chưa được phép.
- Giỏ hàng chưa tạo đơn hàng/thanh toán/cấp vòng; các chức năng này ở bước tiếp theo. Hồ sơ chỉ hiển thị khi có bản ghi SuDungVong thuộc tài khoản.
