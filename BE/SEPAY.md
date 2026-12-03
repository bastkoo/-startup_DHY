# Thanh toán SePay Gateway

Hỗ trợ đơn mua vòng và yêu cầu gia hạn, QR chuyển khoản trên Checkout của SePay.
Cấu hình hiện tại lấy từ `BE/.env`; dùng sandbox trước, production chỉ mở khi
`SEPAY_ENV=production` **và** `SEPAY_PRODUCTION_ENABLED=true`.
Không đưa khóa vào `FE/.env`, Git, ảnh chụp hoặc log. `.env.example` chỉ chứa tên biến trống.

## Luồng sử dụng

1. Đơn mua: khách chọn QR SePay khi đặt hàng. Quản lý duyệt và nhập phí giao hàng
   (0 nếu miễn phí). Khách mở chi tiết đơn và bấm **Thanh toán qua SePay**.
   Sau khi khởi tạo thanh toán, số tiền/phí không được sửa. COD tiếp tục hoạt động riêng.
2. Gia hạn: khách xác nhận số tháng, giá và đồng ý mở lại chia sẻ; trang gia hạn
   có nút Checkout SePay. Tiền được tính từ snapshot của hóa đơn tại backend.
3. Backend lưu một mã thanh toán cho mỗi hóa đơn, trả form POST có chữ ký.
   React gửi form tới đúng host Checkout của môi trường đã chọn.
4. IPN xác thực bằng khóa riêng rồi backend tra API SePay bằng tài khoản merchant
   cùng môi trường. Chỉ khi trạng thái, giao dịch, VND và số tiền khớp mới ghi nhận.
   URL quay về hoặc dữ liệu từ trình duyệt không xác nhận thanh toán.
5. Đơn mua được đánh dấu đã trả tiền, vẫn cần quản lý xử lý/giao. Gia hạn được cộng
   số tháng theo lịch vào hạn hiện tại, đúng một lần; giữ khóa do quản lý áp dụng.
   Thông báo lặp không bật lại chia sẻ nếu khách đã tắt sau lần thanh toán trước.

Sandbox có nhãn rõ trong danh sách, chi tiết và trang đối soát. Thanh toán sandbox
không được cộng vào doanh thu thật, nhưng mô phỏng đầy đủ việc ghi nhận/gia hạn.
Không sử dụng hóa đơn thử để giao hàng thật.

## Cấu hình công khai cần có

- Trên SePay của đúng môi trường, đặt IPN:
  `https://YOUR_BACKEND/api/payments/sepay/ipn`.
- Authentication type `SECRET_KEY`; giá trị là `SEPAY_IPN_SECRET_KEY` cho sandbox
  hoặc `SEPAY_PRODUCTION_IPN_SECRET_KEY` cho production. SePay gửi trong header
  `X-Secret-Key`. Không dùng merchant secret làm IPN secret.
- Trong `BE/.env`, đặt `SEPAY_FRONTEND_URL=https://YOUR_FRONTEND` rồi khởi động lại
  backend. Ứng dụng tự tạo link về đúng đơn/gia hạn bằng hash route. Có thể thay bằng
  `SEPAY_SUCCESS_URL`, `SEPAY_ERROR_URL`, `SEPAY_CANCEL_URL` có `{kind}`/`{id}`.
- HTTPS công khai mới nhận được IPN; localhost không nhận IPN từ SePay. Nếu chưa có
  tên miền, người dùng quay lại ứng dụng và bấm **Kiểm tra thanh toán** để backend
  tra SePay trực tiếp. Không cần và không được tự đánh dấu đã trả tiền ở frontend.
- Nếu dùng lại merchant từ dự án khác, kiểm tra IPN trong portal trước khi đổi:
  thay địa chỉ dùng chung có thể ảnh hưởng dự án cũ. Code không tự đổi thiết lập portal.

## API

| Thao tác | Endpoint |
| --- | --- |
| Khả dụng/môi trường (không có secret) | `GET /api/v1/payments/sepay/status` |
| Điều kiện thanh toán / form đã ký của đơn | `GET/POST /api/v1/account/orders/<id>/payment` |
| Điều kiện thanh toán / form đã ký gia hạn | `GET/POST /api/v1/account/renewals/<id>/payment` |
| Khách tra kết quả từ SePay | `POST .../payment/reconcile` |
| IPN, độc lập phiên người dùng | `POST /api/payments/sepay/ipn` |
| Quản lý danh sách giao dịch | `GET /api/v1/admin/payments/sepay` |
| Quản lý đối chiếu lại | `POST /api/v1/admin/payments/sepay/<reference>/reconcile` |

Tương thích thêm `GET/POST /api/orders/<id>/payment`, `/api/renewals/<id>/payment`
và `POST /api/v1/payments/sepay/ipn`. Các endpoint của khách đều kiểm tra quyền sở hữu.
POST form có thể truyền `environment`, `expected_total` để phát hiện giao diện cũ;
không nhận số tiền tùy ý từ khách.

## Đối soát và vận hành

Trong sidebar quản lý có **Thanh toán SePay**, tìm theo mã thanh toán/số hóa đơn,
lọc trạng thái và môi trường; có biên nhận tối thiểu và nút đối chiếu API.
Sai tiền, đơn đã hủy nhận tiền muộn, thêm giao dịch lần hai hoặc SePay hủy giao dịch
đã ghi nhận sẽ chuyển **Cần đối soát**. Không tự cộng thêm hạn, tự hoàn tiền hoặc tự
thu hồi quyền lợi đã cấp. Kiểm tra merchant portal và xử lý nghiệp vụ với khách;
trang này không có nút ép trạng thái đã trả tiền hoặc tự hoàn tiền.
Giao dịch cần đối soát chặn tiếp tục giao hàng. Doanh thu loại trừ các giao dịch này.
Khi đã có ledger SePay, xác nhận gia hạn thu tiền thủ công bị chặn để tránh hai kênh
cùng xử lý một hóa đơn. Giao dịch chưa có ledger vẫn giữ luồng thu tiền thủ công cũ.

Mỗi hóa đơn gắn cố định một môi trường và merchant; đổi môi trường không cho tạo
thanh toán khác trên cùng hóa đơn. Hóa đơn production đã khởi tạo vẫn nhận IPN/đối
soát khi tắt cờ tạo thanh toán production mới. Không xóa/đổi khóa merchant đang có
giao dịch chờ xử lý. IPN lỗi kết nối/ghi DB trả lỗi để SePay có thể thử lại.

## Kiểm tra

```powershell
cd BE
.venv/Scripts/python.exe -m pytest -q
.venv/Scripts/python.exe scripts/check_live_api.py --phone <existing-manager-phone>
cd ../FE
npm.cmd run lint
npm.cmd test
npm.cmd run build
```

`tests/test_sepay.py` dùng SQLite, khóa tổng hợp và phản hồi API mô phỏng để kiểm tra
chữ ký, phân quyền, callback, rollback và idempotency. Chạy HTTP smoke riêng để xác
minh backend/Neon; các test mô phỏng không chứng minh IPN từ Internet đã về được.
Sau khi cấu hình URL công khai, cần hoàn tất một giao dịch sandbox thực tế và kiểm
tra IPN được nhận, rồi kiểm tra lại callback lặp. Không dùng giao dịch production
để thử nghiệm tự động.

Kiểm tra ngày 03/12/2026: 131 test backend và 17 test frontend đạt; lint/build đạt.
HTTP trên backend đang chạy gồm health/ready, tài khoản, đơn hàng, gia hạn,
dashboard và danh sách thanh toán đều 200. Neon ở revision `c76ec492a103`, hai bảng
thanh toán và biên nhận tồn tại. Kiểm tra read-only xác thực API ở cả hai môi trường
đạt. Form sandbox trả 302 tới host Checkout đúng; GET trang Checkout bằng công cụ
HTTP (kể cả giữ cookie) trả 403, nên chưa xác minh giao diện Checkout bằng trình duyệt
hay giao dịch sandbox hoàn tất. Chưa có URL công khai để kiểm tra IPN từ SePay thực tế.

Tài liệu chính thức:
- [Form Checkout và chữ ký](https://developer.sepay.vn/vi/cong-thanh-toan/API/don-hang/form-thanh-toan)
- [IPN](https://developer.sepay.vn/vi/cong-thanh-toan/IPN)
- [Sandbox](https://developer.sepay.vn/vi/cong-thanh-toan/sandbox)
- [Tra chi tiết đơn](https://developer.sepay.vn/vi/cong-thanh-toan/API/don-hang/chi-tiet-don-hang)
