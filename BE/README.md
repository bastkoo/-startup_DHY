# Backend quản lý vòng

Kiểm tra kết nối thực trước bàn giao: [readiness và smoke test HTTP](../docs/database-availability.md). Duyệt nhóm máu/bệnh/thuốc: [hướng dẫn](../docs/medical-reviews-and-help.md).

## Chạy ứng dụng

Từ thư mục `BE`, dùng Python trong môi trường ảo:

```powershell
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe run.py
```

Điền `DATABASE_URL`, `SECRET_KEY`, `CLOUDINARY_CLOUD_NAME`, `CLOUDINARY_API_KEY`, `CLOUDINARY_API_SECRET` trong `.env` theo `.env.example`. Không đưa khóa bí mật vào biến `VITE_*`.

Migration `07b2395a2264` tạo 12 bảng theo các model hiện có. Khóa ngoại vòng/ảnh được tạo sau khi cả hai bảng tồn tại. Với database Neon, chỉ chạy lệnh sau khi đã được phép áp dụng schema:

```powershell
.\.venv\Scripts\python.exe -m flask --app run.py db upgrade
.\.venv\Scripts\python.exe -m flask --app run.py seed-manager --phone <so-dien-thoai-quan-ly> --name "Quản lý"
```

Seed có thể chạy lại, chỉ tạo hoặc nâng quyền/mở khóa đúng tài khoản được chỉ định. Không tự seed khi ứng dụng khởi động. `SECRET_KEY` cần là chuỗi ngẫu nhiên ổn định khi chạy nhiều worker; nếu không đặt, khóa tạm sẽ thay đổi sau mỗi lần khởi động.

## API

Prefix: `/api/v1`. Ngoài login và health, gửi `Authorization: Bearer <token>`. Token hết hạn sau 8 giờ; quyền và trạng thái khóa được kiểm tra lại trên mọi request. Frontend xóa token khi đăng xuất; token đã cấp hết hạn tự nhiên, chưa có cơ chế thu hồi từng phiên riêng.

| Method | Đường dẫn | Chức năng |
| --- | --- | --- |
| POST | `/auth/login` | `{ "phone": "..." }`, trả token và user |
| GET | `/auth/me` | Tài khoản hiện tại |
| GET | `/admin/dashboard` | Số liệu thật và doanh thu 6 tháng |
| GET, POST | `/admin/bracelets` | Danh sách / tạo vòng |
| GET, PUT, DELETE | `/admin/bracelets/:id` | Xem / sửa / xóa vòng |
| POST | `/admin/images` | Multipart field `file`, tải 1 ảnh lên Cloudinary |
| GET, POST | `/admin/users` | Danh sách / cấp tài khoản |
| PUT, DELETE | `/admin/users/:id` | Sửa / xóa tài khoản |
| PATCH | `/admin/users/:id/lock` | `{ "locked": true/false }` |

Các API `/admin/*` yêu cầu vai trò 1. Login chỉ nhận số điện thoại theo yêu cầu thử nghiệm, chưa xác minh OTP/mật khẩu. Tài khoản chưa được cấp không tự đăng ký qua login.

Body vòng: `name`, `description`, `price` (số nguyên VND), `renewal_price` (số nguyên VND), `image_urls` (tối đa 8 URL, ảnh đầu tiên là ảnh đại diện). Body user: `name`, `phone`, `role` (0/1), `locked` (boolean). Vai trò 0 hiện dùng chung cho tài khoản thường/nhân viên, chưa có chức năng nhân viên riêng.

Danh sách phân trang 10 dòng: `q`, `page`; user thêm `role`, `locked`. Trả `{items, total, page, pages}`. Lỗi trả JSON có `message`.

## Cloudinary

Backend tải ảnh qua Cloudinary Python SDK với thông tin trong `.env`; frontend không nhận khóa API. Cho phép JPG/PNG/WebP, tối đa 10 MB mỗi ảnh, 8 ảnh mỗi vòng. Các URL được lưu trong `HinhAnhVong`, khóa `Vong.HinhAnh` chọn ảnh đại diện. Gỡ ảnh/xóa vòng xóa liên kết database, giữ asset trên Cloudinary để tránh xóa nhầm ảnh đang dùng nơi khác. Ảnh đã upload nhưng hủy biểu mẫu vẫn nằm trên Cloudinary; cần dọn asset không dùng khi triển khai lưu trữ lâu dài.

SDK tham khảo: [Cloudinary Python uploads](https://cloudinary.com/documentation/django_image_and_video_upload).

## Doanh thu

Chỉ cộng `ThanhTien` của hóa đơn có `TrangThaiThanhToan=true`. Biểu đồ mua vòng theo `NgayTao`, gia hạn theo `NgayBatDau` vì model gia hạn chưa có ngày tạo. Chia tháng theo giờ Việt Nam. Đây là tổng tiền đã thanh toán; chưa xử lý đối soát hoàn tiền hoặc doanh thu thuần.

## Kiểm thử

```powershell
.\.venv\Scripts\python.exe -m pytest -q
```

Kiểm thử dùng SQLite trong bộ nhớ và ép BIGINT thành INTEGER riêng cho SQLite để mô phỏng identity; không thay đổi model PostgreSQL. Test migration biên dịch SQL PostgreSQL offline, chưa thay thế kiểm thử áp dụng thực tế trên PostgreSQL.

Máy chủ kiểm tra UI riêng (chỉ localhost, database trong bộ nhớ, không kết nối Neon):

```powershell
.\.venv\Scripts\python.exe -m scripts.preview_admin
```

Tài khoản giả lập kiểm thử: `0900000001`, tên “Quản lý kiểm thử”. Dữ liệu mất khi dừng máy chủ. Không dùng script này để chạy ứng dụng thật.
