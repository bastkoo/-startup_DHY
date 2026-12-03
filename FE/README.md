# Giao diện quản lý vòng tay

Chạy API Flask ở cổng 5000, sau đó từ thư mục `FE`:

```powershell
npm install
npm run dev
```

Mở địa chỉ Vite in ra trong terminal. Proxy `/api` đã trỏ tới `http://localhost:5000`. Có thể đổi base URL API bằng `VITE_API_BASE_URL` theo `.env.example`; không đặt thông tin bí mật Cloudinary vào frontend.

Vai trò 0 và 1 đều truy cập trang chủ `#/home` sau đăng nhập. Khi đang đăng nhập để xem sản phẩm/giỏ hàng, người dùng được tiếp tục trang đó. Quản lý (vai trò 1) vào `#/dashboard` qua mục “Quản lý” trong menu avatar. Các trang quản trị: `#/bracelets`, `#/users`, `#/orders`, `#/renewals`. Trang orders xử lý đơn; trang renewals có yêu cầu gia hạn và xác nhận thu tiền để cộng hạn. Bộ lọc và phân trang được phản ánh trên URL.

Trang vòng hỗ trợ tải tối đa 8 ảnh lên Cloudinary qua backend, chọn ảnh đại diện và gỡ ảnh. Biểu mẫu thêm/sửa mở trực tiếp trên trang; xóa và khóa tài khoản cần xác nhận. Token lưu trong sessionStorage của tab và được xóa khi đăng xuất.

Kiểm tra: `npm run lint`, `npm run build`. Xem [hướng dẫn backend](../BE/README.md) để khởi tạo database, cấp quản lý hoặc chạy máy chủ UI kiểm thử tách biệt.

## Thông tin template ban đầu

Phần khách hàng mới mở mặc định ở `#/home`. Xem [mô tả trang khách hàng và API](../docs/customer-features.md) để dùng giỏ hàng, đăng ký, địa chỉ, hồ sơ từng vòng và cấu hình giảm giá.

Khách chưa đăng nhập được dùng giỏ phiên tại `#/cart`. Khi đăng nhập, giỏ phiên tự gộp vào giỏ tài khoản; phiên chỉ được xóa sau khi server xác nhận thành công. Kiểm thử luồng này bằng `npm test` (Node test runner, không cần thêm dependency).

This template provides a minimal setup to get React working in Vite with HMR and some Oxlint rules.

Currently, two official plugins are available:

- [@vitejs/plugin-react](https://github.com/vitejs/vite-plugin-react/blob/main/packages/plugin-react) uses [Oxc](https://oxc.rs)
- [@vitejs/plugin-react-swc](https://github.com/vitejs/vite-plugin-react/blob/main/packages/plugin-react-swc) uses [SWC](https://swc.rs/)

## React Compiler

The React Compiler is not enabled on this template because of its impact on dev & build performances. To add it, see [this documentation](https://react.dev/learn/react-compiler/installation).

## Expanding the Oxlint configuration

If you are developing a production application, we recommend using TypeScript with type-aware lint rules enabled. Check out the [TS template](https://github.com/vitejs/vite/tree/main/packages/create-vite/template-react-ts) for information on how to integrate TypeScript and Oxlint's TypeScript related rules in your project.

Luồng Mua ngay/đặt hàng COD và theo dõi đơn: xem [hướng dẫn](../docs/checkout-orders.md).

Duyệt nhanh, tìm kiếm/lọc đơn và mã QR từng vòng: xem [hướng dẫn](../docs/order-management-qr.md). QR PNG được sinh tại frontend; VITE_PUBLIC_APP_URL tùy chọn cố định địa chỉ website dùng trong mã.
