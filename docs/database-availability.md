# Kiểm tra kết nối Neon trước khi bàn giao

`/api/v1/health` chỉ kiểm tra process hoạt động; 200 ở đây không chứng minh CSDL đang truy cập được. `/api/v1/health/ready` thực hiện SELECT 1 bằng SQLAlchemy và trả 200 khi kết nối/truy vấn thực sự thành công, hoặc 503 khi thất bại.

PostgreSQL có pool_pre_ping, pool_recycle=300 giây và timeout chờ pool mặc định 5 giây. Nếu DATABASE_URL chưa đặt connect_timeout, dùng DATABASE_CONNECT_TIMEOUT (mặc định 5 giây) cho mỗi địa chỉ IP; DATABASE_POOL_TIMEOUT kiểm soát thời gian chờ pool. Hostname nhiều địa chỉ có thể mất nhiều lần connect_timeout. SQLite kiểm thử không nhận các tham số PostgreSQL.

Lỗi CSDL trả code riêng như database_connection_timeout, database_pool_timeout, database_authentication_failed hoặc database_request_failed. Log chỉ ghi loại lỗi/code, không ghi DSN, tham số SQL, nội dung driver hoặc hồ sơ cá nhân. Không tự chạy lại giao dịch ghi vì có thể chưa biết commit trước đã thành công hay chưa.

## Smoke test HTTP

Từ thư mục BE, với backend đang chạy:

```powershell
.\.venv\Scripts\python.exe -u -X utf8 scripts/check_live_api.py
```

Kiểm tra các API cần đăng nhập bằng tài khoản có sẵn:

```powershell
$soDienThoai = Read-Host 'Số điện thoại tài khoản đã có'
.\.venv\Scripts\python.exe -u -X utf8 scripts/check_live_api.py --phone $soDienThoai
```

Script chỉ đọc, không tạo tài khoản mới, đơn hay gia hạn; không duyệt hồ sơ, không in token hoặc phản hồi chứa thông tin người dùng. Chỉ in path, mã HTTP, thời gian và mã lỗi an toàn. Exit code khác 0 nếu không xác minh được đầy đủ. Có thể chỉ định --base-url khi kiểm tra môi trường khác.

## Ghi nhận sự cố 03/12/2026

Đã tái hiện ConnectionTimeout khi kết nối PostgreSQL trực tiếp từ tiến trình chẩn đoán: DNS phân giải, TCP mở nhưng không nhận phản hồi SSLRequest trên cổng 5432; HTTPS cùng endpoint vẫn bắt tay TLS được. Thử endpoint pooled và trực tiếp cùng gặp timeout. Chưa đủ bằng chứng để khẳng định do VPN, firewall hay phía Neon; không kết luận sai mật khẩu hoặc schema từ log OperationalError chung.

Sau cập nhật timeout/readiness và reload backend, nhiều lần kiểm tra HTTP trên process ứng dụng thật trả 200 cho readiness, đăng nhập, auth/me, usages, giỏ hàng và API quản lý. Điều đó xác nhận ứng dụng thực tế truy cập Neon tại thời điểm kiểm tra; không coi pytest SQLite là bằng chứng thay thế hoặc khẳng định loại trừ mọi sự cố mạng trong tương lai.
