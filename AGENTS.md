# AGENTS.md — KhoiNghiep

## 1. Phạm vi dự án
- Website quản lý vòng tay NFC và QR hỗ trợ liên hệ khẩn cấp.
- Frontend: React + Vite.
- Backend: Python, Flask, Flask-SQLAlchemy, Flask-Migrate.
- Database: PostgreSQL (Neon Cloud).
- Kiểm tra cấu trúc thư mục và công nghệ thực tế trước khi sửa; không tự ý thay framework.

## 2. Quy trình làm việc
- Đọc AGENTS.md, DESIGN.md và các hướng dẫn cấp thư mục liên quan trước khi sửa code.
- Kiểm tra code, API, models và dependencies hiện có trước khi triển khai.
- Ưu tiên thay đổi nhỏ, đúng phạm vi yêu cầu; giữ nguyên chức năng không liên quan.
- Hỏi người dùng khi nghiệp vụ chưa rõ hoặc thay đổi có ảnh hưởng lớn.
- Không tự ý xóa file, reset Git, ghi đè thay đổi của người dùng hoặc thay đổi schema database.
- Sau khi thực hiện, báo cáo file đã sửa, kiểm thử đã chạy và vấn đề còn tồn tại.

## 3. Frontend và Design System
- DESIGN.md là nguồn quy chuẩn thiết kế chính. Không tự ý thay bảng màu hoặc phong cách.
- Header và navbar chủ yếu màu trắng; phối xanh lá, xanh kem và kem ấm theo design tokens trong DESIGN.md.
- Dùng CSS variables hoặc hệ thống tokens hiện có; không rải mã màu tùy ý trong components.
- Tránh giao diện AI đại trà: gradient không cần thiết, card lồng card, pill quá mức, shadow nặng, glassmorphism và bố cục lặp lại.
- Ưu tiên typography tiếng Việt rõ ràng, khoảng trắng hợp lý, hình ảnh sản phẩm phù hợp và phân cấp thị giác có chủ đích.
- Thiết kế responsive cho desktop, tablet và mobile; hỗ trợ bàn phím, focus rõ ràng, độ tương phản và reduced motion.
- Xử lý đầy đủ loading, empty, error, success và disabled states.
- Không dùng emoji thay icon chức năng. Không tạo dữ liệu giả thay API thật.
- Tách component tái sử dụng, API service và logic nghiệp vụ; tránh component quá lớn.
- Không áp dụng quy tắc dành riêng cho Next.js vào Vite.

## 4. Skills của Codex
- Kiểm tra các Skills thực tế trong .agents/skills và các Skills mà Codex cung cấp.
- Đọc SKILL.md của từng Skill phù hợp trước khi thực hiện tác vụ.
- frontend-design: định hướng thẩm mỹ, chống AI Slop.
- ui-ux-pro-max: UI/UX và design system.
- impeccable: đánh giá và hoàn thiện giao diện.
- vercel-react-best-practices: chất lượng code React.
- web-design-guidelines: accessibility và kiểm tra UI.
- emil-design-eng: animation và tương tác.
- Các tên trên là danh sách dự kiến; chỉ sử dụng Skill thực sự được cài đặt. Không tự tạo Skill giả hoặc tự tải thêm nếu chưa được yêu cầu.
- Nếu các Skill xung đột, ưu tiên yêu cầu người dùng, DESIGN.md và kiến trúc hiện có; báo cáo xung đột quan trọng.
- Không thực thi script bên thứ ba chưa được kiểm tra hoặc cấp quyền ngoài phạm vi cần thiết.

## 5. Backend và PostgreSQL
- Giữ kiến trúc Flask hiện có; phân tách routes, services, models và validation phù hợp.
- Dùng SQLAlchemy và truy vấn tham số hóa; kiểm tra dữ liệu đầu vào phía server.
- Không tự ý đổi tên bảng, cột, khóa ngoại, kiểu dữ liệu hoặc quy ước trạng thái đã thống nhất.
- NguoiDung.DangHoatDong: true = bị khóa, false = không bị khóa.
- Thông tin y tế và liên hệ khẩn cấp gắn với từng SuDungVong; không gộp hồ sơ của nhiều người đeo.
- Thay đổi schema phải qua migration được kiểm tra; không tự chạy migration lên Neon production khi chưa được phép.
- Giữ tương thích hợp đồng API giữa Frontend và Backend.
- Không hardcode DATABASE_URL, mật khẩu, API key hoặc token bí mật.

## 6. Bảo mật và quyền riêng tư
- QR/NFC chỉ chứa token ngẫu nhiên hoặc URL chứa token, không chứa trực tiếp hồ sơ cá nhân.
- Token công khai không cấp quyền chỉnh sửa hồ sơ; kiểm tra quyền sở hữu ở backend.
- Chỉ hiển thị thông tin khẩn cấp tối thiểu đã được người giám hộ cho phép; không công khai địa chỉ, hồ sơ đầy đủ hoặc dữ liệu không cần thiết.
- Có cơ chế thu hồi token, kiểm tra trạng thái vòng và giới hạn truy cập phù hợp.
- Không ghi dữ liệu y tế, token hoặc thông tin xác thực vào log, fixture, screenshot hay Git.
- Không đọc hoặc truyền bí mật trong .env cho công cụ bên thứ ba.

## 7. Kiểm thử và hoàn thành
- Kiểm tra scripts trong package.json; chạy lint, test và build nếu có và phù hợp.
- Kiểm tra luồng API, phân quyền, lỗi dữ liệu và các trạng thái giao diện liên quan.
- Kiểm tra responsive và accessibility bằng công cụ sẵn có; không tuyên bố đã kiểm tra trực quan nếu chưa thực hiện.
- Không báo thành công khi build hoặc test thất bại; nêu rõ blocker và cách tái hiện.
- Với thay đổi backend/CSDL, ngoài pytest cần kiểm tra HTTP trên backend đang chạy qua health/ready và các API liên quan bằng scripts/check_live_api.py. Không coi health 200 hoặc SQLite test đạt là bằng chứng kết nối Neon hoạt động; nếu chưa xác minh được phải ghi rõ giới hạn.
- Không commit hoặc push Git nếu người dùng chưa yêu cầu.
