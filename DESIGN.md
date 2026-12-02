# DESIGN.md — Quy chuẩn Frontend

## 1. Phạm vi
React + Vite, REST API Flask. Website vòng tay NFC/QR. Áp dụng cho trang công khai, tài khoản, quản lý vòng và quản trị. Không thay đổi nghiệp vụ API. Tên thương hiệu lấy từ dự án, không tự đặt.

## 2. Định hướng
Clean & Premium: trắng chủ đạo, xanh lá tươi, xanh kem và kem ấm. Header luôn trắng, thoáng, đường viền mảnh. Tỷ lệ màu tham khảo: trắng 60%, kem 20%, xanh kem 10%, xanh thương hiệu 10%. Không ép tỷ lệ cho từng trang.

## 3. Design tokens
Khai báo tập trung trong src/styles/tokens.css (hoặc hệ thống token hiện có), không hardcode màu trong component.

```css
:root {
  --color-white: #FFFFFF;
  --color-primary: #32965D;
  --color-primary-strong: #247A48;
  --color-primary-hover: #1C633A;
  --color-green-soft: #E8F5E9;
  --color-mint-cream: #F1F7ED;
  --color-cream: #FAF8F0;
  --color-background: #F8FAF8;
  --color-border: #E2E8E1;
  --color-text: #202C26;
  --color-muted: #6B756E;
  --color-danger: #B42318;
  --color-warning: #805500;
  --color-info: #245D9C;
  --radius-sm: 6px;
  --radius-md: 10px;
  --radius-lg: 16px;
  --space-1: 4px;
  --space-2: 8px;
  --space-3: 12px;
  --space-4: 16px;
  --space-6: 24px;
  --space-8: 32px;
  --space-12: 48px;
  --space-16: 64px;
  --font-body: 'Be Vietnam Pro', system-ui, sans-serif;
  --content-max: 1280px;
}
```
Dùng primary-strong cho nút nền xanh chữ trắng và chữ liên kết; primary dùng cho điểm nhấn. Kiểm tra WCAG AA cho mọi cặp màu thực tế. Không dùng màu làm tín hiệu trạng thái duy nhất.

## 4. Typography và layout
Ưu tiên Be Vietnam Pro hỗ trợ tiếng Việt, font fallback hệ thống. Body 16px, phụ 14px, H1 32–48px tùy màn hình, H2 24–32px. Line-height thân bài 1.5–1.7. Không lạm dụng chữ in hoa. Container tối đa 1280px, gutter 16px mobile, 24–32px desktop. Dùng khoảng trắng và phân cấp nội dung thay cho card lồng card.

## 5. Component
- Header trắng, cao khoảng 72px desktop, 60px mobile; logo trái, điều hướng rõ ràng, giỏ hàng và tài khoản bên phải nếu phù hợp nghiệp vụ. Active dùng xanh đậm; không phủ xanh toàn header.
- Hero: nền mint cream hoặc warm cream, hình ảnh sản phẩm thật nếu có; không dùng gradient mặc định. Một CTA chính, nội dung ngắn gọn.
- Button: chính nền primary-strong chữ trắng; phụ nền trắng viền xanh; hover, focus, disabled, loading rõ ràng.
- Card: nền trắng, viền nhẹ, bo 10–16px, shadow tối thiểu. Không biến mọi section thành card.
- Form: label luôn hiển thị, lỗi ngay cạnh trường, không chỉ dựa vào placeholder. Input có focus ring rõ.
- Table: nền trắng, header xanh kem nhẹ, hàng phân cách tinh tế, responsive có cuộn ngang khi cần.
- Icon: dùng một bộ nhất quán (Lucide nếu dự án chưa có bộ icon). Không dùng emoji thay icon chức năng.
- Footer: trắng hoặc kem nhẹ, đường phân cách, thông tin liên hệ và chính sách thực tế.

## 6. Đặc thù nghiệp vụ
Trang quét QR/NFC ưu tiên mobile, nội dung khẩn cấp dễ đọc, ít bước, không animation cản thao tác. Chỉ hiển thị thông tin được phép chia sẻ; không đưa token, dữ liệu y tế riêng tư hay bí mật backend vào log hoặc mock. Trang quản lý vòng phân biệt người đeo, trạng thái, thời hạn. Không tự suy diễn trạng thái API. Có loading, empty, error, retry và success phù hợp.

## 7. Chống AI Slop
Không gradient tím xanh, glassmorphism, blob trang trí, shadow nặng, pill tràn lan, card lồng nhau, hero và dashboard rập khuôn. Không tự tạo số liệu, đánh giá, chứng nhận hoặc ảnh sản phẩm giả như dữ liệu thật. Bố cục theo nội dung và mục tiêu trang. Animation ngắn 150–250ms, tôn trọng prefers-reduced-motion. Không hy sinh tính dễ dùng để tạo sự khác biệt.

## 8. Quy chuẩn React
Tái sử dụng component và token hiện có; tách page, component, service API, style theo kiến trúc dự án. Không áp dụng quy tắc Next.js cho Vite. Không thêm dependency khi chưa cần. Không hardcode endpoint, mật khẩu, dữ liệu cá nhân. Chỉ biến môi trường công khai được phép vào VITE_*.

## 9. Quy trình Codex
Đọc AGENTS.md, DESIGN.md và các SKILL.md đã cài phù hợp nhiệm vụ (frontend-design, ui-ux-pro-max, impeccable, vercel-react-best-practices, web-design-guidelines, emil-design-eng nếu có). Không giả định skill đã cài. DESIGN.md là quy chuẩn riêng của dự án; không để skill tự đổi palette. Kiểm tra repo trước khi code, lập kế hoạch ngắn, triển khai, chạy build/lint/test hiện có, kiểm tra responsive 360/768/1024/1440px và keyboard focus. Nếu có công cụ trình duyệt, kiểm tra giao diện thực tế. Báo rõ phần chưa kiểm thử, không tuyên bố đã chạy khi chưa chạy. Không chạy script bên thứ ba chưa kiểm tra hoặc cấp quyền đọc bí mật.
