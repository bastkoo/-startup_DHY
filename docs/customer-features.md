# Trang khách hàng và giỏ hàng

## Hướng thiết kế

Kế thừa DESIGN.md: header trắng, nền mint cho banner, xanh lá cho hành động, Be Vietnam Pro. Banner dùng logo hoặc ảnh sản phẩm thật đầu tiên, không tạo ảnh hay giá giả. Nội dung căn trái, tối đa 1280px. Danh mục dùng ảnh, tên, giá bán và nút thêm vào giỏ. Desktop ba cột, tablet/mobile hai cột và một cột ở màn hình rất hẹp.

Thẻ danh mục đã được rút gọn còn ảnh, tên, giá bán và nút giỏ hàng nhanh. Mô tả và giá gia hạn hiển thị trong trang chi tiết. Trang chi tiết có gallery ảnh/thumbnail, tạm tính theo số lượng và khu vực mô tả riêng. Component QuantityStepper dùng chung cho chi tiết và giỏ hàng, giới hạn 1–999; nút −/+ ở giỏ lưu ngay, còn nhập số có thể nhấn Enter/Cập nhật.

Menu avatar mở tới tài khoản, địa chỉ, vòng/hồ sơ và trang quản lý nếu có quyền. Biểu mẫu chỉnh sửa đặt trong trang; dialog chỉ dùng cho xác nhận xóa. Có loading, empty, lỗi/thử lại và disabled trong lúc lưu/upload.

Dưới danh mục là phần giới thiệu hồ sơ riêng theo vòng, sơ đồ các mục thông tin, hướng dẫn 3 bước và FAQ dạng mở/đóng. Nội dung bám theo các chức năng đang có, không giả lập hồ sơ cá nhân hoặc quy trình thanh toán chưa triển khai. Hook useScrollReveal dùng IntersectionObserver để hiện từng khu vực/thẻ khi cuộn tới; theo dõi cả thẻ tải bất đồng bộ, chỉ chạy hiệu ứng một lần. Nội dung luôn hiển thị mặc định nếu trình duyệt không hỗ trợ hiệu ứng, và tắt chuyển động với prefers-reduced-motion.

## Đường dẫn React

- `#/home`: banner, danh mục, tìm kiếm, phân trang, ưu đãi còn hiệu lực.
- `#/product/:id`: nhiều ảnh, mô tả, giá, số lượng, thêm giỏ.
- `#/login`: nhập điện thoại; số mới chuyển bước họ tên/năm sinh và tạo tài khoản.
- `#/cart`: giỏ hàng đã lưu, sửa số lượng, gỡ sản phẩm, tổng tiền/giảm giá tính ở server.
- `#/checkout`: xác nhận địa chỉ, người nhận, ghi chú và đặt hàng COD; QR chưa tích hợp.
- `#/my-orders`, `#/order/:id`: lịch sử, chi tiết và theo dõi trạng thái đơn hàng.
- `#/account`: cập nhật tên và năm sinh.
- `#/addresses`: thêm/sửa/xóa địa chỉ, chọn tỉnh/phường qua API và đặt mặc định.
- `#/my-bracelets`: chọn vòng của tài khoản và quản lý người liên hệ, bệnh/dị ứng, thuốc, nhóm máu.
- `#/promotions`: quản lý cấu hình giảm giá, chỉ vai trò 1.

## Schema và migration

Migration `474f7b6846b5` thêm `NguoiDung.NamSinh` nullable cho các tài khoản cũ, kèm check từ 1900 đến 9999. API yêu cầu năm sinh mới nằm trong 1900 đến năm hiện tại theo giờ Việt Nam. Không suy đoán năm sinh của người dùng cũ.

Bốn bảng mới: GioHang, ChiTietGioHang, ChuongTrinhGiamGia, ChiTietGiamGia. Một giỏ mỗi tài khoản; một dòng mỗi mẫu vòng, số lượng 1–999 và tối đa 100 mẫu. Ghi giỏ được khóa theo tài khoản trên PostgreSQL để xử lý cập nhật đồng thời.

Bốn bảng NguoiLienHe, TienSuBenhDiUng, ThuocDangDung, NhomMau trong schema hiện tại đã liên kết MaSuDung tới SuDungVong; migration không sửa hoặc phân bổ lại hồ sơ. Không có API cho khách hàng tự nhận vòng chưa được cấp. Không trả Token hồ sơ trong các API tài khoản này.

## Quy tắc giảm giá

Chương trình gồm tên, ngày bắt đầu/kết thúc và cờ bật/tắt. Mỗi mức gồm số lượng tối thiểu và phần trăm giảm (0 < % <= 100, tối đa 2 chữ số thập phân). Ngưỡng trong cùng chương trình không được trùng nhau.

Thời gian theo ngày Việt Nam, gồm cả ngày bắt đầu và kết thúc. Tổng số vòng tính trên toàn bộ mẫu trong giỏ. Server chọn một phần trăm lớn nhất trong các mức đã đạt của các chương trình còn hiệu lực. Không cộng dồn; tiền giảm làm tròn tới đồng bằng Decimal ROUND_HALF_UP. Mọi giá đều lấy lại từ Vong, không tin giá/tổng tiền do frontend gửi.

Đổi giá hoặc chương trình sẽ làm thay đổi tổng dự kiến khi tải lại giỏ. Nút Mua ngay mở bước xác nhận; chỉ khi khách xác nhận đặt hàng thì server tạo hóa đơn, chốt giá/giảm giá và xóa các dòng giỏ trong cùng giao dịch. COD chưa thanh toán khi tạo đơn; QR chưa tích hợp. Xem [luồng đặt hàng](checkout-orders.md) để biết API, trạng thái, phí giao hàng và điều kiện hủy.

## API mới

Prefix `/api/v1`. `/account/*` yêu cầu bearer token và kiểm tra chủ sở hữu. `/admin/promotions*` yêu cầu vai trò 1.

| Method | Endpoint | Chức năng |
| --- | --- | --- |
| POST | `/auth/login` | Số chưa đăng ký trả `registration_required=true`, không cấp token |
| POST | `/auth/register` | `phone`, `name`, `birth_year`; server luôn cấp vai trò 0 |
| GET | `/products`, `/products/:id` | Danh mục công khai |
| GET | `/promotions` | Các chương trình đang hiệu lực |
| GET/POST | `/admin/promotions` | Danh sách / tạo chương trình |
| PUT/DELETE | `/admin/promotions/:id` | Sửa / xóa chương trình |
| POST | `/cart/quote` | Tính giá giỏ khách, chỉ đọc database, không lưu giỏ |
| POST | `/account/cart/merge` | Gộp giỏ phiên sau đăng nhập, chống cộng trùng theo merge_id |
| GET | `/account/cart` | Giỏ hàng và giá tính tại server |
| POST | `/account/cart/items` | Cộng thêm `product_id`, `quantity` |
| PUT/DELETE | `/account/cart/items/:product_id` | Đặt số lượng / gỡ sản phẩm |
| PUT | `/account/profile` | Cập nhật họ tên, năm sinh |
| GET | `/locations/provinces`, `/locations/provinces/:code/wards` | API tỉnh/phường |
| GET/POST | `/account/addresses` | Danh sách / tạo địa chỉ |
| PUT/DELETE | `/account/addresses/:id` | Sửa / xóa địa chỉ sở hữu |
| GET | `/account/usages` | Vòng đã thuộc tài khoản |
| PUT | `/account/usages/:id` | Cập nhật tên người đeo |
| GET/POST | `/account/usages/:id/:section` | Xem / thêm thông tin |
| PUT/DELETE | `/account/usages/:id/:section/:record_id` | Sửa / xóa thông tin |
| POST | `/account/usages/:id/images` | Upload ảnh minh chứng riêng tư |

Section gồm `contacts`, `conditions`, `medications`, `blood-groups`. Các trường MaNguoiDung/MaSuDung và quyền xác minh đều do backend quyết định; khách hàng không tự đặt TrangThai xác minh. Đổi hồ sơ sẽ đặt trạng thái xác minh về false.

## Địa chỉ và ảnh

[Province Open API v2](https://provinces.open-api.vn/) cung cấp dữ liệu sau sáp nhập 07/2025. Backend chỉ gửi mã tỉnh tới API, không gửi tên người dùng hay địa chỉ cụ thể. Cache một giờ, timeout 8 giây; lỗi trả thông báo để thử lại. Tên tỉnh/phường được kiểm tra theo mã rồi lưu vào các trường hiện có của DiaChi. LoaiDiaChi dùng làm địa chỉ mặc định, các địa chỉ khác của cùng tài khoản được bỏ mặc định khi chọn địa chỉ mới.

Ảnh sản phẩm dùng Cloudinary public như trước. Ảnh minh chứng dùng [authenticated upload và link xem có thời hạn](https://cloudinary.com/documentation/control_access_to_media). Chỉ nhận JPG/PNG/WebP tối đa 10 MB. Lưu reference Cloudinary theo namespace tài khoản/vòng vào HinhAnhMinhChung; URL tải được ký lại, hết hạn sau 5 phút. API tài khoản đặt Cache-Control no-store. Không trả URL minh chứng công khai cũ. Khi link hết hạn, tải lại mục hồ sơ để nhận link mới. Các asset upload rồi hủy form chưa có job dọn tự động.

Thông tin Cloudinary trong .env cần hợp lệ; lần kiểm tra trước đó bị nhà cung cấp từ chối Cloud name. Code không thể suy ra Cloud name đúng từ API key/secret.

## Kiểm chứng

### Giỏ phiên và đồng bộ sau đăng nhập

Khách chưa đăng nhập có thể thêm, đổi số lượng và gỡ sản phẩm tại `#/cart`. Giỏ chỉ lưu `product_id`, `quantity` và mã lô đồng bộ trong sessionStorage của tab; không lưu giá. Huy hiệu giỏ hàng đọc số lượng từ phiên. `/cart/quote` đọc giá sản phẩm và ưu đãi hiện tại, không tạo bất kỳ bản ghi giỏ hàng nào.

Sau đăng nhập hoặc đăng ký, frontend gửi cả lô tới `/account/cart/merge`. Server lấy tài khoản từ bearer token, cộng số lượng vào giỏ đã có và ghi biên nhận DongBoGioHang trong cùng giao dịch. Migration `27dfc47f2feb` bổ sung riêng bảng này. Mỗi merge_id chỉ áp dụng một lần, cả khi phản hồi bị mất và frontend thử lại hoặc khôi phục phiên sau reload.

Frontend chỉ xóa giỏ phiên sau phản hồi thành công có merge_id khớp. Lỗi mạng/lỗi chưa rõ kết quả giữ nguyên lô và khóa chỉnh sửa để thử lại đúng tài khoản, tránh cộng trùng. Lỗi kiểm tra dữ liệu rõ ràng đã rollback thì cho chỉnh sửa lại giỏ phiên. Không lấy tài khoản hoặc giá từ dữ liệu giỏ gửi lên.

Mẫu vòng đã bị xóa khỏi danh mục được đánh dấu trong giỏ khách, bỏ qua khi đồng bộ và có thông báo; các mẫu còn hợp lệ vẫn được gộp. Nếu số lượng cộng vượt 999 hoặc tổng số mẫu vượt 100, toàn bộ lô không được ghi, giữ giỏ phiên để xử lý và thử lại. Giỏ tài khoản không được sao chép lại sang giỏ phiên khi đăng xuất.

JavaScript tests: `cd FE; npm test`. Kiểm tra thêm/sửa/xóa phiên, giữ phiên khi lỗi, xác nhận trước khi xóa, dùng lại merge_id khi retry, gộp đồng thời chỉ một request và ràng buộc tài khoản của lô đang chờ.

Kiểm thử database trong bộ nhớ: đăng ký, quyền quản trị, năm sinh, giỏ hàng từng người, giá hiện tại, giảm giá/làm tròn, hạn chương trình, địa chỉ theo provider, quyền hồ sơ và Cloudinary authenticated. Test migration biên dịch SQL PostgreSQL offline. Lint/build bằng các script trong FE/package.json. Cần kiểm tra giao diện thực tế khi có trình duyệt khả dụng.
