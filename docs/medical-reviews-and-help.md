# Duyệt hồ sơ và thông tin hỗ trợ

## Quản lý duyệt hồ sơ

Vai trò 1 có mục Duyệt hồ sơ (`#/medical-reviews`). Ba nhóm là `blood-groups`, `conditions`, `medications`. Mỗi nhóm có số mục chờ duyệt; danh sách tìm theo tên người đeo/mã vòng, lọc Chờ duyệt/Đã duyệt/Tất cả và phân trang. Không dùng tên bệnh hoặc thuốc làm từ khóa URL để tránh đưa nội dung sức khỏe vào access log tìm kiếm.

Bấm mục để mở chi tiết; nút Duyệt thông tin/Bỏ duyệt nằm ở đầu trang. Nội dung gồm đúng người đeo, mã vòng, dữ liệu được cung cấp, ngày dùng thuốc nếu có, ưu tiên và ảnh minh chứng riêng tư nếu có. Ảnh được ký với ID chủ vòng và ID vòng thực tế, không dùng namespace tài khoản admin. Liên kết hết hạn có thể tải lại; ảnh không công khai trên trang quét.

Trạng thái dùng `TrangThai` boolean sẵn có: false chờ duyệt, true đã duyệt. Bỏ duyệt không xóa dữ liệu. Người dùng sửa nội dung vẫn tự trở về false theo luồng hiện có và không thể tự duyệt bằng dữ liệu gửi lên. Không thêm trạng thái từ chối hoặc ghi chú duyệt chưa có trong yêu cầu.

PUT kiểm tra version là hash của nội dung, trạng thái và tên người đeo, khóa hàng hồ sơ và vòng trong transaction. Nếu nội dung hoặc tên người đeo đã đổi, trả 409 để quản lý đọc lại. Không tự phê duyệt dữ liệu mới theo một nội dung cũ đã xem. Duyệt không bật chia sẻ, không gia hạn hay mở khóa vòng hết hạn. Trang công khai và chủ vòng hiển thị “Đã được quản lý duyệt” hoặc “Thông tin chưa duyệt”; trường verified hiện có trong API được giữ tương thích.

API prefix `/api/v1`, tất cả chỉ vai trò 1, phản hồi no-store/private:

- GET `/admin/medical-reviews?section=blood-groups&status=pending&q=&page=1`: danh sách và pending_counts cho cả ba nhóm, không trả ảnh/token.
- GET `/admin/medical-reviews/:section/:id`: chi tiết, version và URL ảnh có thời hạn.
- PUT `/admin/medical-reviews/:section/:id`: `{approved: true|false, version}`. Các loại khác như contacts không có luồng duyệt này.

Không cần migration, không tự duyệt hồ sơ thật để kiểm thử. Kiểm thử riêng gồm duyệt/bỏ duyệt cả 3 nhóm, nguồn ảnh đúng chủ vòng, quyền truy cập, reset sau sửa, version cũ và đổi tên người đeo.

## Footer và trang thông tin

- `#/privacy`: dữ liệu thu thập, mục đích, người xem trang quét, lưu trữ/provider, sessionStorage và cách kiểm soát/yêu cầu hỗ trợ dữ liệu.
- `#/guide`: đăng nhập, đặt hàng, cấu hình hồ sơ, duyệt, chia sẻ QR/NFC, hạn và gia hạn.
- `#/faq`: QR không khả dụng, trạng thái duyệt, phân biệt QR hồ sơ và QR thanh toán, hết hạn và hỗ trợ.

Footer mở rộng thành 4 nhóm trên desktop, 2 cột trên màn hình nhỏ; mục lục trang thông tin chuyển thành nội dung bình thường trên điện thoại. Liên kết mục lục không phá hash route, có focus khi chuyển phần. Thông tin công khai không bị yêu cầu đăng nhập hoặc chặn bởi lỗi xác thực phiên/Neon. Không viết số điện thoại/email doanh nghiệp chưa cung cấp hoặc khẳng định tuân thủ pháp luật chưa kiểm chứng.

## Kiểm tra ứng dụng thật

Đã gọi HTTP backend đang chạy và Neon: health/ready, đăng nhập, auth/me, usages, cart, orders, renewals, dashboard, đủ ba danh sách duyệt và chi tiết nhóm máu có dữ liệu đều trả 200. Chỉ đọc hồ sơ thật, không duyệt/sửa hoặc mở ảnh chứa dữ liệu thực trong quá trình kiểm thử. Các thao tác ghi được kiểm thử bằng dữ liệu tổng hợp trong SQLite riêng. Không có phiên trình duyệt nên chưa xác minh trực quan.
