# Quản lý vòng và trang thông tin khẩn cấp

## Sử dụng

Vào `#/my-bracelets` để xem các thẻ vòng. Mỗi thẻ chỉ hiển thị “Vòng của…”, đếm ngược, biểu tượng cấu hình và nút Gia hạn thêm. Desktop ba cột, tablet hai cột, điện thoại một cột. Bấm thẻ mở `#/my-bracelets?usage=:id` để cấu hình và xem hồ sơ; nút Về danh sách vòng quay lại các thẻ. Cảnh báo hạn vẫn dẫn trực tiếp tới đúng trang cấu hình.

Trong cấu hình chỉ có Bật chia sẻ/Tắt chia sẻ để cho phép hoặc chặn liên kết. Đã bỏ nút khóa vòng riêng, API `/account/usages/:id/lock` và cột BiKhoa. Tắt chia sẻ trả 404 ở API công khai. Chủ vòng còn hạn vẫn quản lý hồ sơ riêng được; hết hạn thì chỉ gia hạn, API cấu hình/hồ sơ/ảnh/chia sẻ trả 409. Bật lại yêu cầu xác nhận đồng ý, vòng còn hạn và đúng trạng thái. Khi gia hạn mới có đồng ý mở lại được xác nhận đã thu tiền và hạn mới còn hiệu lực, hệ thống tự bật lại chia sẻ. Sau đó chủ vòng có thể tự bật/tắt. Không tự mở khi mới tạo yêu cầu chờ thanh toán.

Trang quét có phần tên người đeo, rồi bệnh/dị ứng ưu tiên nếu có, liên hệ khẩn cấp, nhóm máu và thuốc đang dùng. Mục ưu tiên dùng nền đỏ nhạt, viền đỏ và icon cảnh báo; các mục còn lại dùng icon điện thoại, người thân, giọt máu và thuốc. Mỗi liên hệ có nút Gọi ngay tối thiểu 48px. Không có bệnh ưu tiên thì bỏ phần ưu tiên, không kết luận người đeo không có bệnh. Tình trạng xác minh vẫn hiển thị cạnh dữ liệu.

Trong “Trang thông tin khi quét vòng”, chủ tài khoản xác nhận mình có quyền chia sẻ thông tin người đeo rồi bật chia sẻ. Sao chép liên kết hoặc mở trang để kiểm tra. Link `${origin}${pathname}#/v/<token>` dùng giá trị cột SuDungVong.Token đã được sinh tự động. Chi tiết đơn đã giao có ảnh QR và nút tải PNG cho từng vòng, xem [hướng dẫn QR](order-management-qr.md). Việc ghi NFC vật lý chưa tự động.

Tắt chia sẻ chặn liên kết; tạo lại liên kết thay token, lập tức vô hiệu hóa token cũ. Khi vòng hết hạn, chưa có đủ thời gian bắt đầu/hết hạn, trạng thái khác 0 hoặc chủ tài khoản bị khóa, trang không trả thông tin người đeo. Các mã trạng thái khác giữ nguyên, không gán thêm nghĩa nghiệp vụ. Vòng mới/cũ đều mặc định không chia sẻ cho tới khi chủ vòng đồng ý.

## Dữ liệu được chia sẻ

Tên người đeo; tên, quan hệ, điện thoại liên hệ khẩn cấp; tên nhóm máu; tên bệnh/dị ứng chỉ khi đánh dấu ưu tiên; tên thuốc đang dùng. Hồ sơ y tế ghi rõ trạng thái xác minh, không tự đánh dấu xác minh khi khách nhập. Thuốc kết thúc được ẩn. Không chia sẻ địa chỉ, ngày sinh, dữ liệu tài khoản, mô tả chi tiết, ảnh minh chứng hoặc token hồ sơ khác.

## API

- GET/PUT `/api/v1/account/usages/:id/sharing`: chỉ chủ vòng; PUT nhận `enabled`, và yêu cầu `consent: true` khi bật. GET trả `enabled`, `public_token`; dùng API riêng để không đưa token vào API danh sách cảnh báo toàn hệ thống.
- POST `/api/v1/account/usages/:id/sharing/rotate`: chỉ chủ vòng, thay token ngẫu nhiên. Không tự bật chia sẻ.
- POST `/api/v1/public/bracelets/lookup`: không cần đăng nhập, nhận `{token}` trong body. Frontend không gửi bearer token tài khoản và không gửi cookie. Token nằm trong fragment của link trang, không ở URL yêu cầu HTTP tới API/access log. Không có API sửa hồ sơ bằng token công khai.

Phản hồi no-store, no-referrer, noindex. HTML đặt no-referrer; trang công khai thêm noindex và không có liên kết ảnh bên thứ ba. Trang tải lại mỗi phút và khi quay lại tab để phát hiện thu hồi/hết hạn; lỗi tải lại xóa dữ liệu đang hiển thị. Không lưu hồ sơ công khai trong localStorage/sessionStorage.

Giới hạn 60 lần tra cứu/phút/IP thực của kết nối trong từng process, bộ nhớ giới hạn 2048 IP; không tin X-Forwarded-For từ caller. Khi triển khai nhiều worker hoặc reverse proxy cần cấu hình giới hạn chung ở proxy để tránh giới hạn theo toàn bộ địa chỉ proxy. Các token sai, tắt chia sẻ, hết hạn, thu hồi đều trả cùng lỗi 404, không tiết lộ chủ vòng.

## Migration và kiểm thử

Migration `a91d637ef204` thêm duy nhất `SuDungVong.ChiaSeCongKhai BOOLEAN NOT NULL DEFAULT false`, giữ nguyên mọi token và hồ sơ hiện có. Đã nâng cấp Neon và chạy db check khớp model.

Migration `d65be08731af` hợp nhất khóa vòng cũ với chia sẻ: đặt ChiaSeCongKhai=false cho vòng từng BiKhoa=true trước khi bỏ BiKhoa. Như vậy không tự mở lại liên kết từng bị chặn. Đã kiểm thử đủ bốn tổ hợp khóa/chia sẻ và chạy trên Neon; downgrade chỉ khôi phục cột khóa mặc định false, giữ trạng thái tắt chia sẻ đã hợp nhất.

Kiểm thử gồm đồng ý chia sẻ, phân quyền chủ vòng, dữ liệu tối thiểu, lọc bệnh ưu tiên/thuốc, thay token, tắt chia sẻ, vòng hết hạn/chưa bắt đầu/tạm ngừng, tài khoản khóa, thiếu ngày, giới hạn truy cập và SQL migration. Frontend kiểm thử riêng yêu cầu công khai không gửi thông tin xác thực hoặc token trong URL. Chưa kiểm tra trực quan do công cụ không có phiên trình duyệt.

Khóa quản lý bổ sung: KhoaBoiQuanLy là cờ độc lập do admin điều khiển. Chủ vòng không thể bật chia sẻ/thay token để vượt khóa; gia hạn cũng không gỡ khóa này. Chủ vòng còn hạn vẫn sửa hồ sơ riêng và tắt chia sẻ được. Xem [quản lý vòng của người dùng](admin-assigned-bracelets.md).
