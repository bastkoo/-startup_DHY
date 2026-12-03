# Sản phẩm

## Nền tảng

Website React + Vite, API Flask và PostgreSQL trên Neon. Sản phẩm quản lý vòng tay NFC/QR hỗ trợ liên hệ khẩn cấp; dùng logo có sẵn ở `FE/src/assets/logo.png`.

## Phạm vi quản lý hiện tại

- Vai trò 0 và 1 đều vào trang chủ sau đăng nhập; nếu đang xem sản phẩm/giỏ hàng thì tiếp tục trang đó. Quản lý có `VaiTro = 1`, vào dashboard qua mục “Quản lý” trong menu avatar.
- CRUD danh mục vòng: tên, mô tả, giá bán, giá gia hạn, nhiều hình ảnh trên Cloudinary và ảnh đại diện.
- Cấp, sửa, khóa/mở khóa và xóa tài khoản; bảo toàn lịch sử hóa đơn và sử dụng vòng.
- Dashboard lấy số liệu thật; doanh thu chỉ cộng hóa đơn đã thanh toán.
- Admin xử lý đơn mua vòng: xác nhận, chuẩn bị, giao hàng, hoàn tất, hủy khi đủ điều kiện và xác nhận thu tiền COD. Trang Gia hạn vòng có danh sách yêu cầu và xác nhận đã thu đủ tiền để cộng hạn.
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
- Giỏ hàng có nút Mua ngay dẫn tới xác nhận địa chỉ, ghi chú, sản phẩm và COD; tạo đơn thật trong CSDL. QR hiển thị nhưng chưa khả dụng. Phí giao hàng được admin xác nhận khi xử lý đơn.
- Khách xem đơn trong menu avatar, chỉ hủy khi đang chờ xác nhận/đang xử lý và chưa thanh toán. Tiến trình lấy từ trạng thái thật, không tự chạy giả.
- Khi admin chuyển đơn từ Đang giao sang Đã giao, mỗi chiếc trong đơn tạo một SuDungVong thuộc tài khoản người mua, cùng giao dịch với cập nhật trạng thái. Bắt đầu tại thời điểm xác nhận giao, hết hạn sau 2 tháng theo lịch Việt Nam (ngày vượt cuối tháng được lùi về ngày cuối tháng). Tên người đeo ban đầu là tên chủ tài khoản và có thể sửa. Gửi lại xác nhận không cấp trùng; chưa tự gắn vòng vật lý NFC/QR.
- Quản lý vòng hiển thị đếm ngược. Mỗi vòng còn tối đa 15 ngày hoặc đã hết hạn có cảnh báo đỏ trên mọi trang sau đăng nhập, dẫn tới đúng vòng; đóng cảnh báo trong phiên tab, nhưng khi chuyển sang đã hết hạn hoặc đổi hạn sẽ hiện cảnh báo mới.
- Trang Vòng - người đeo hiển thị mỗi vòng một thẻ, chỉ gồm “Vòng của…”, thời gian còn lại, biểu tượng cấu hình và nút Gia hạn thêm. Bấm thẻ mở cấu hình riêng. Bật/tắt chia sẻ là điều khiển duy nhất cho phép/chặn liên kết; đã bỏ khóa vòng riêng. Trang điện thoại `#/v/<token>` dùng Token của SuDungVong; chỉ mở khi chủ vòng đã đồng ý và bật chia sẻ, vòng trạng thái 0, còn hạn và tài khoản không khóa. Có thay token để thu hồi liên kết cũ.
- Gia hạn chọn 1–36 tháng, tính theo GiaGiaHan/tháng, tạo hóa đơn chờ thanh toán QR; chưa tích hợp QR hoặc xác minh ngân hàng. Quản lý xác nhận đã thu đủ tiền thì cộng đúng số tháng vào ngày hết hạn mới nhất, gửi lại không cộng trùng. Yêu cầu gia hạn mới ghi nhận đồng ý mở lại chia sẻ; xác nhận thu tiền tự bật chia sẻ khi hạn mới còn hiệu lực. Ngày bắt đầu giữ nguyên; vòng hết hạn cũng cộng từ ngày hết hạn cũ theo yêu cầu.
- Trang chia sẻ chỉ đọc: tên người đeo, người liên hệ, nhóm máu, tên bệnh/dị ứng ưu tiên và thuốc đang dùng; có ghi rõ xác minh. Không trả địa chỉ, thông tin tài khoản, mô tả bệnh, ảnh minh chứng, ID nội bộ hoặc token trong dữ liệu công khai.
- Trang quét hiển thị bệnh/dị ứng ưu tiên trước nếu có (khung đỏ, icon cảnh báo), rồi liên hệ khẩn cấp (nút gọi và icon điện thoại), nhóm máu (icon giọt máu), thuốc đang dùng (icon thuốc). Tối ưu đọc và thao tác trên điện thoại; không dùng hiệu ứng cản trở liên hệ.

- Hết hạn: vòng tự khóa theo thời gian thực, thẻ chỉ còn Gia hạn thêm, không mở cấu hình/chia sẻ/hồ sơ hoặc upload. API chủ vòng trả 409 cho các thao tác này. Khi thanh toán gia hạn mới được xác nhận và hạn mới còn hiệu lực, tự mở lại chia sẻ; sau đó chủ vòng có thể tự bật/tắt như bình thường. Xác nhận lặp hóa đơn đã trả tiền không mở lại nếu chủ vòng đã chủ động tắt sau đó.
- Danh sách đơn mua và gia hạn dùng thẻ bấm toàn bộ để mở chi tiết; có tìm kiếm, lọc trạng thái và phân trang giữ bộ lọc. Cập nhật đơn mua và xác nhận thu tiền gia hạn nằm ở đầu trang, mở chi tiết luôn cuộn lên đầu.
- Giao thành công gắn mỗi SuDungVong với dòng đơn đã mua, tạo QR riêng trong chi tiết đơn và cho tải PNG. QR chỉ chứa link token, tạo tại frontend, không gửi dữ liệu tới dịch vụ QR bên ngoài. Không tự bật chia sẻ khi giao hàng. QR thanh toán vẫn chưa tích hợp.
- Quản lý có trang Duyệt hồ sơ với 3 nhóm: nhóm máu, tiền sử bệnh/dị ứng và thuốc đang dùng. Xem minh chứng riêng tư, duyệt hoặc bỏ duyệt; chỉ vai trò 1. Sửa nội dung tự đưa về chờ duyệt, nội dung/tên người đeo thay đổi khi đang xem sẽ chặn duyệt bản cũ. Dùng TrangThai hiện có, không cần đổi schema.
- Footer có Chính sách bảo mật, Hướng dẫn sử dụng và Câu hỏi thường gặp. Các trang công khai mô tả chức năng/dữ liệu thực tế, truy cập được không cần đăng nhập và không bị chặn bởi lỗi kiểm tra phiên. Nội dung không đưa cam kết pháp lý, thời hạn xóa hoặc liên hệ doanh nghiệp chưa được cung cấp.
- Vòng người dùng (`#/assigned-bracelets`) dành cho quản lý: tìm/lọc vòng đã cấp, xem chủ tài khoản, người đeo, mẫu, hạn, trạng thái chia sẻ và khóa. Có khóa/gỡ khóa, lý do và thông tin người/thời điểm cập nhật gần nhất. Khóa quản lý độc lập với lựa chọn chia sẻ của chủ vòng, không bị vượt qua bằng chia sẻ, thay token hoặc gia hạn; gỡ khóa vẫn tôn trọng hết hạn, khóa tài khoản và lựa chọn tắt chia sẻ. Không lộ token hoặc hồ sơ y tế trong API quản lý vòng này.
