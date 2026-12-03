import hashlib
import json
import uuid
from datetime import datetime, timezone
from decimal import Decimal

from flask import abort, g
from sqlalchemy.orm import selectinload

from app.extensions import db
from app.models import HoaDonMuaVong, ChiTietHoaDon, DiaChi, ChiTietGioHang, Vong, SuDungVong
from app.services.admin_service import text, phone_number
from app.services.customer_service import integer, optional_text, boolean
from app.services.cart_service import get_cart, cart_json
from app.services.usage_service import activate_delivered_order
from app.services.payment_service import payment_info
from app.services.sepay_gateway import capabilities

ORDER_STATUSES = {0: "Chờ xác nhận", 1: "Đang xử lý", 2: "Đang giao", 3: "Đã giao", 4: "Đã hủy", 5: "Không hoàn tất"}
TRANSITIONS = {0: (1, 4), 1: (2, 4), 2: (3,), 3: (), 4: (), 5: ()}


def iso(value):
    if value is None:
        return None
    return (value if value.tzinfo else value.replace(tzinfo=timezone.utc)).isoformat()


def digest(value):
    return hashlib.sha256(json.dumps(value, sort_keys=True, ensure_ascii=False).encode()).hexdigest()


def cart_fingerprint(cart):
    return digest({"items": sorted([{"id": row["product"]["id"], "name": row["product"]["name"], "price": row["product"]["price"], "quantity": row["quantity"]} for row in cart["items"]], key=lambda row: row["id"]),
                   "subtotal": cart["subtotal"], "total": cart["total"], "discount": cart["discount_amount"], "promotion": cart["promotion"]})


def checkout_preview():
    cart = cart_json(get_cart())
    if cart["subtotal"] > 9007199254740991 or cart["total"] > 9007199254740991:
        abort(400, description="Giá trị giỏ hàng vượt phạm vi cho phép. Vui lòng giảm số lượng và thử lại.")
    return {"cart": cart, "quote_id": cart_fingerprint(cart), "shipping_fee": None,
            "payment_methods": [{"id": "cod", "label": "Thanh toán khi nhận hàng", "available": True},
                                {"id": "qr", "label": "Thanh toán SePay", "available": capabilities()['enabled'] and cart['total'] > 0}], 'sepay': capabilities()}


def order_query(admin=False):
    statement = db.select(HoaDonMuaVong).options(selectinload(HoaDonMuaVong.chi_tiet).selectinload(ChiTietHoaDon.vong), selectinload(HoaDonMuaVong.thanh_toan_sepay))
    if not admin:
        statement = statement.where(HoaDonMuaVong.MaNguoiDung == g.current_user.MaNguoiDung)
    return statement


def get_order(order_id, admin=False, lock=False):
    statement = order_query(admin).where(HoaDonMuaVong.MaHoaDon == order_id)
    if lock:
        statement = statement.with_for_update()
    return db.first_or_404(statement)


def order_json(order, detail=True):
    status = order.TrangThai
    summary = {"id": order.MaHoaDon, "created_at": iso(order.NgayTao), "status": status,
               "recipient_name": order.TenNguoiNhan, "recipient_phone": order.SDTNguoiNhan,
               "status_label": ORDER_STATUSES.get(status, "Chưa xác định"), "paid": order.TrangThaiThanhToan,
               "payment_method": "cod" if order.HinhThucThanhToan == "COD" else 'sepay' if order.HinhThucThanhToan == 'SEPAY' else order.HinhThucThanhToan,
               "payment_label": "Thanh toán khi nhận hàng" if order.HinhThucThanhToan == "COD" else 'Thanh toán SePay' if order.HinhThucThanhToan == 'SEPAY' else order.HinhThucThanhToan,
               'sepay': payment_info(order, 'order') if order.HinhThucThanhToan == 'SEPAY' else None,
               "total": order.ThanhTien, "shipping_fee": order.PhiVanChuyen,
               "has_checkout_snapshot": order.TongTienHang is not None,
               "can_cancel": status in (0, 1) and not order.TrangThaiThanhToan,
               "item_count": sum(row.SoLuong for row in order.chi_tiet),
               "allowed_statuses": [{"value": value, "label": ORDER_STATUSES[value]} for value in TRANSITIONS.get(status, ())]}
    if not detail:
        return summary
    subtotal = order.TongTienHang if order.TongTienHang is not None else sum(row.ThanhTien for row in order.chi_tiet) if order.chi_tiet else order.ThanhTien
    dates = [order.NgayTao, order.NgayXacNhan, order.NgayGiaoHang, order.NgayHoanTat]
    stopped = status in (4, 5)
    current = status if status in (0, 1, 2, 3) else max((index for index, value in enumerate(dates) if value), default=0)
    steps = [{"label": label, "at": iso(dates[index]),
              "state": "complete" if index < current or (index == current and (status == 3 or stopped)) else "current" if index == current else "pending"}
             for index, label in enumerate(("Đặt hàng", "Đang xử lý", "Đang giao", "Đã giao"))]
    usages = []
    if status == 3:
        lines = {line.MaChiTiet: line for line in order.chi_tiet}
        rows = db.session.scalars(db.select(SuDungVong).where(
            SuDungVong.MaChiTietHoaDon.in_(list(lines)), SuDungVong.MaNguoiDung == order.MaNguoiDung
        ).order_by(SuDungVong.MaSuDung))
        usages = [{"id": row.MaSuDung, "wearer_name": row.TenNguoiDeo, "public_token": row.Token,
                   "product_name": lines[row.MaChiTietHoaDon].TenVong or lines[row.MaChiTietHoaDon].vong.TenVong} for row in rows]
    return {**summary, "recipient_name": order.TenNguoiNhan, "recipient_phone": order.SDTNguoiNhan,
            "address": order.DiaChiNhanHang, "note": order.GhiChu or "", "subtotal": subtotal,
            "discount_amount": order.TienGiamGia or 0, "discount_percent": float(order.PhanTramGiam or 0),
            "promotion_name": order.TenChuongTrinhGiamGia, "cancelled_at": iso(order.NgayHuy),
            "tracking": {"steps": steps, "current_index": current, "stopped": stopped}, "usages": usages,
            "items": [{"id": row.MaChiTiet, "product_id": row.MaVong, "name": row.TenVong or row.vong.TenVong,
                       "image_url": row.AnhVong or "", "quantity": row.SoLuong, "price": row.DonGia,
                       "line_total": row.ThanhTien} for row in order.chi_tiet]}


def create_order(data):
    address_id = integer(data, "address_id", "Địa chỉ nhận hàng", 1, 9007199254740991)
    recipient_name = text(data, "recipient_name", "Tên người nhận")
    recipient_phone = phone_number({"phone": data.get("recipient_phone")})
    note = optional_text(data, "note", 2000)
    method = data.get('payment_method')
    if method not in ('cod', 'qr') or (method == 'qr' and not capabilities()['enabled']):
        abort(400, description="Thanh toán SePay chưa khả dụng. Vui lòng chọn thanh toán khi nhận hàng.")
    quote_id = text(data, "quote_id", "Mã xác nhận giỏ hàng", 64)
    try:
        request_id = str(uuid.UUID(data.get("request_id", "")))
    except (TypeError, ValueError, AttributeError):
        abort(400, description="Mã yêu cầu đặt hàng không hợp lệ.")
    fingerprint = digest({"address_id": address_id, "name": recipient_name, "phone": recipient_phone,
                          "note": note, "payment_method": method, "quote_id": quote_id})
    cart = get_cart(lock=True)
    existing = db.session.scalar(db.select(HoaDonMuaVong).where(HoaDonMuaVong.MaYeuCau == request_id))
    if existing:
        if existing.MaNguoiDung != g.current_user.MaNguoiDung or existing.MaNoiDungYeuCau != fingerprint:
            abort(409, description="Mã đặt hàng đã được sử dụng cho yêu cầu khác. Vui lòng tải lại trang đặt hàng.")
        return existing, False
    if cart is None:
        abort(409, description="Giỏ hàng đang trống. Hãy thêm sản phẩm trước khi đặt hàng.")
    address = db.first_or_404(db.select(DiaChi).where(DiaChi.MaDiaChi == address_id,
                                                    DiaChi.MaNguoiDung == g.current_user.MaNguoiDung).with_for_update())
    product_ids = db.session.scalars(db.select(ChiTietGioHang.MaVong).where(ChiTietGioHang.MaGioHang == cart.MaGioHang)).all()
    # Freeze product prices until the invoice lines have been saved.
    db.session.scalars(db.select(Vong).where(Vong.MaVong.in_(product_ids)).order_by(Vong.MaVong).with_for_update()).all()
    current = cart_json(cart)
    if current["subtotal"] > 9007199254740991 or current["total"] > 9007199254740991:
        abort(400, description="Giá trị giỏ hàng vượt phạm vi cho phép. Vui lòng giảm số lượng và thử lại.")
    if not current["items"]:
        abort(409, description="Giỏ hàng đang trống. Hãy thêm sản phẩm trước khi đặt hàng.")
    if quote_id != cart_fingerprint(current):
        abort(409, description="Giỏ hàng, giá hoặc ưu đãi vừa thay đổi. Tải lại phần xác nhận và kiểm tra tổng tiền trước khi đặt hàng.")
    if method == 'qr' and current['total'] <= 0:
        abort(400, description='Đơn không có tiền hàng, vui lòng chọn thanh toán khi nhận hàng để quản lý xác nhận chi phí.')
    now = datetime.now(timezone.utc)
    order = HoaDonMuaVong(MaNguoiDung=g.current_user.MaNguoiDung, TrangThai=0, HinhThucThanhToan='SEPAY' if method == 'qr' else 'COD',
                          TrangThaiThanhToan=False, NgayTao=now, ThanhTien=current["total"],
                          TenNguoiNhan=recipient_name, SDTNguoiNhan=recipient_phone,
                          DiaChiNhanHang=f"{address.DiaChiCuThe}, {address.Phuong}, {address.Tinh}", GhiChu=note,
                          TongTienHang=current["subtotal"], TienGiamGia=current["discount_amount"],
                          PhanTramGiam=Decimal(str(current["discount_percent"])),
                          TenChuongTrinhGiamGia=current["promotion"]["name"] if current["promotion"] else None,
                          PhiVanChuyen=None, MaYeuCau=request_id, MaNoiDungYeuCau=fingerprint)
    order.chi_tiet = [ChiTietHoaDon(MaVong=row["product"]["id"], SoLuong=row["quantity"], DonGia=row["product"]["price"],
                                   ThanhTien=row["line_total"], TenVong=row["product"]["name"], AnhVong=row["product"]["image_url"] or None)
                      for row in current["items"]]
    db.session.add(order)
    for line in db.session.scalars(db.select(ChiTietGioHang).where(ChiTietGioHang.MaGioHang == cart.MaGioHang)):
        db.session.delete(line)
    return order, True


def cancel_order(order):
    if order.TrangThai == 4:
        return
    if order.TrangThai not in (0, 1) or order.TrangThaiThanhToan:
        abort(409, description="Chỉ có thể hủy đơn đang chờ xác nhận hoặc đang xử lý và chưa thanh toán.")
    order.TrangThai = 4
    order.NgayHuy = datetime.now(timezone.utc)


def update_order_status(order, data):
    status = integer(data, "status", "Trạng thái đơn hàng", 0, 5)
    paid = boolean(data, "paid")
    if status == order.TrangThai == 3:
        if paid and order.HinhThucThanhToan != "COD":
            abort(400, description="Chỉ xác nhận đã thu tiền COD cho đơn COD.")
        if paid:
            order.TrangThaiThanhToan = True
        return
    if status not in TRANSITIONS.get(order.TrangThai, ()):
        abort(409, description="Không thể chuyển đơn sang trạng thái này. Vui lòng tải lại đơn để kiểm tra.")
    if paid and (status != 3 or order.HinhThucThanhToan != "COD"):
        abort(400, description="Chỉ xác nhận đã thu tiền COD khi giao hàng thành công.")
    if status == 4:
        cancel_order(order)
        return
    if "shipping_fee" in data:
        if order.TrangThai not in (0, 1) or order.TrangThaiThanhToan:
            abort(409, description="Phí giao hàng chỉ được xác nhận trước khi giao và trước thanh toán.")
        fee = integer(data, "shipping_fee", "Phí giao hàng", 0, 1000000000)
        if order.thanh_toan_sepay and fee != order.PhiVanChuyen:
            abort(409, description='Đã khởi tạo thanh toán SePay, không thể đổi số tiền của hóa đơn này.')
        order.PhiVanChuyen = fee
        if order.TongTienHang is not None:
            order.ThanhTien = order.TongTienHang - (order.TienGiamGia or 0) + fee
        else:
            abort(409, description="Đơn cũ chưa có thông tin tính phí giao hàng. Cần kiểm tra riêng.")
    if status == 2 and order.PhiVanChuyen is None:
        abort(400, description="Vui lòng xác nhận phí giao hàng trước khi chuyển sang đang giao (nhập 0 nếu miễn phí).")
    if order.HinhThucThanhToan == 'SEPAY':
        if status == 1 and order.PhiVanChuyen is None:
            abort(400, description='Đơn SePay cần xác nhận phí giao hàng khi duyệt để khách thanh toán đúng tổng tiền.')
        if status in (2, 3) and not order.TrangThaiThanhToan:
            abort(409, description='Cần xác nhận thanh toán SePay trước khi giao đơn.')
        if status in (2, 3) and order.thanh_toan_sepay and order.thanh_toan_sepay.TrangThai != 'paid':
            abort(409, description='Giao dịch SePay cần đối soát trước khi tiếp tục giao hàng.')
    now = datetime.now(timezone.utc)
    order.TrangThai = status
    if status == 1:
        order.NgayXacNhan = now
    elif status == 2:
        order.NgayGiaoHang = now
    elif status == 3:
        order.NgayHoanTat = now
        activate_delivered_order(order, now)
        if paid:
            order.TrangThaiThanhToan = True
