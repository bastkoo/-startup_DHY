import uuid
from datetime import datetime, timezone
from decimal import Decimal, InvalidOperation

from flask import abort, g
from sqlalchemy import or_

from app.extensions import db
from app.models import HoaDonMuaVong, HoaDonGiaHan, SuDungVong, ThanhToanSePay, BienNhanSePay
from app.services import sepay_gateway as gateway

LABELS = {'pending': 'Chờ thanh toán', 'paid': 'Đã xác nhận SePay', 'review': 'Cần đối soát', 'void': 'SePay đã hủy'}


def iso(value):
    return (value if value.tzinfo else value.replace(tzinfo=timezone.utc)).isoformat() if value else None


def integer_amount(value, positive=True):
    try:
        number = Decimal(str(value))
        if not number.is_finite() or (positive and number <= 0) or number != number.to_integral_value() or abs(number) > 9007199254740991:
            raise ValueError
        return int(number)
    except (InvalidOperation, ValueError, TypeError):
        abort(400, description='Số tiền thanh toán không hợp lệ.')


def invoice(kind, identifier, owner=True, lock=False):
    model = HoaDonMuaVong if kind == 'order' else HoaDonGiaHan
    key = model.MaHoaDon if kind == 'order' else model.MaGiaHan
    query = db.select(model).where(key == identifier)
    if owner:
        if kind == 'order': query = query.where(model.MaNguoiDung == g.current_user.MaNguoiDung)
        else: query = query.join(SuDungVong).where(SuDungVong.MaNguoiDung == g.current_user.MaNguoiDung)
    if lock:
        query = query.with_for_update(of=model).execution_options(populate_existing=True)
    return db.first_or_404(query)


def summary(payment):
    if not payment:
        return None
    return {'reference': payment.MaThamChieu, 'environment': payment.MoiTruong, 'status': payment.TrangThai,
            'status_label': LABELS[payment.TrangThai], 'amount': payment.SoTien, 'created_at': iso(payment.NgayTao),
            'paid_at': iso(payment.NgayThanhToan), 'needs_review': payment.TrangThai == 'review'}


def payment_info(parent, kind):
    capability = gateway.capabilities()
    payment = parent.thanh_toan_sepay
    reason = capability.get('message', '')
    eligible = capability['enabled'] and not parent.TrangThaiThanhToan
    if parent.ThanhTien <= 0:
        eligible, reason = False, 'Hóa đơn không phát sinh số tiền thanh toán SePay. Liên hệ quản lý để xác nhận.'
    elif kind == 'order' and parent.HinhThucThanhToan != 'SEPAY':
        eligible, reason = False, 'Đơn dùng phương thức thanh toán khi nhận hàng.'
    elif kind == 'order' and parent.PhiVanChuyen is None:
        eligible, reason = False, 'Chờ quản lý xác nhận phí giao hàng trước khi thanh toán SePay.'
    elif (kind == 'order' and parent.TrangThai in (4, 5)) or (kind == 'renewal' and parent.TrangThai != 0):
        eligible, reason = False, 'Hóa đơn không còn chờ thanh toán.'
    if payment and (payment.TrangThai != 'pending' or payment.MoiTruong != capability.get('environment')):
        eligible, reason = False, 'Giao dịch đã có kết quả hoặc thuộc môi trường khác. Kiểm tra trạng thái trước khi tiếp tục.'
    return {**capability, 'can_pay': bool(eligible), 'message': reason, 'payment': summary(payment)}


def start_payment(kind, identifier, data):
    parent = invoice(kind, identifier, lock=True)
    config = gateway.settings(checkout=True)
    if data.get('environment', config.environment) != config.environment:
        abort(409, description='Môi trường thanh toán đã thay đổi. Tải lại và kiểm tra trước khi tiếp tục.')
    if 'expected_total' in data and (type(data['expected_total']) is not int or data['expected_total'] != parent.ThanhTien):
        abort(409, description='Tổng tiền đã thay đổi. Tải lại hóa đơn trước khi thanh toán.')
    info = payment_info(parent, kind)
    if not info['can_pay']:
        abort(409, description=info['message'] or 'Hóa đơn đã được thanh toán.')
    payment = parent.thanh_toan_sepay
    if not payment:
        identifier_uuid = uuid.uuid4()
        payment = ThanhToanSePay(MaThanhToan=str(identifier_uuid),
            MaThamChieu=f'SW{"S" if config.environment == "sandbox" else "P"}{"O" if kind == "order" else "R"}{identifier_uuid.hex}',
            MaHoaDon=identifier if kind == 'order' else None, MaGiaHan=identifier if kind == 'renewal' else None,
            MoiTruong=config.environment, MerchantId=config.merchant, SoTien=integer_amount(parent.ThanhTien),
            TienTe='VND', TrangThai='pending', NgayTao=datetime.now(timezone.utc))
        db.session.add(payment)
    if payment.SoTien != parent.ThanhTien or payment.MerchantId != config.merchant:
        abort(409, description='Hóa đơn không khớp yêu cầu thanh toán đã khởi tạo.')
    return gateway.checkout_form(payment, kind, identifier)


def _identifier(value):
    if not isinstance(value, str) or not 1 <= len(value) <= 100:
        abort(400, description='Mã giao dịch SePay không hợp lệ.')
    return value


def _locked_payment(payment):
    kind = 'order' if payment.MaHoaDon else 'renewal'
    parent = invoice(kind, payment.MaHoaDon or payment.MaGiaHan, owner=False, lock=True)
    fresh = db.session.scalar(db.select(ThanhToanSePay).where(ThanhToanSePay.MaThanhToan == payment.MaThanhToan)
                              .with_for_update().execution_options(populate_existing=True))
    return kind, parent, fresh


def apply_verified(payment, provider, event=None):
    """Only called with data fetched using this merchant's server credentials."""
    if provider.get('order_invoice_number') != payment.MaThamChieu or provider.get('order_currency') != 'VND':
        abort(400, description='SePay trả về hóa đơn hoặc loại tiền không khớp.')
    provider_id = _identifier(str(provider.get('id') or ''))
    provider_amount = integer_amount(provider.get('order_amount'))
    transactions = provider.get('transactions', [])
    if not isinstance(transactions, list):
        raise gateway.GatewayError('SePay chưa trả đủ thông tin giao dịch để đối chiếu.')
    event_type = event.get('notification_type') if event else 'ORDER_PAID'
    event_transaction = event.get('transaction', {}) if event else None
    candidates = [row for row in transactions if isinstance(row, dict) and (not event_transaction or str(row.get('id')) == str(event_transaction.get('id')))]
    captured = provider.get('order_status') == 'CAPTURED'
    if event_type == 'TRANSACTION_VOID' or provider.get('order_status') == 'CANCELLED':
        kind, parent, payment = _locked_payment(payment)
        if provider.get('order_status') != 'CANCELLED' and not any(row.get('transaction_status') in ('VOIDED', 'VOID', 'CANCELLED') for row in candidates):
            raise gateway.GatewayError('Chưa đối chiếu được thông báo hủy với SePay.')
        payment.MaDonSePay = provider_id
        payment.TrangThai = 'review' if parent.TrangThaiThanhToan or payment.TrangThai in ('paid', 'review') else 'void'
        payment.LyDoDoiSoat = 'void_after_payment' if payment.TrangThai == 'review' else None
        for transaction in candidates:
            if transaction.get('transaction_status') not in ('VOIDED', 'VOID', 'CANCELLED'):
                continue
            transaction_id = _identifier(str(transaction.get('id') or ''))
            existing = db.session.scalar(db.select(BienNhanSePay).where(BienNhanSePay.MoiTruong == payment.MoiTruong,
                BienNhanSePay.MaGiaoDich == transaction_id, BienNhanSePay.LoaiThongBao == 'TRANSACTION_VOID'))
            if existing and existing.MaThanhToan != payment.MaThanhToan:
                abort(409, description='Biên nhận hủy đã thuộc hóa đơn khác.')
            if not existing:
                db.session.add(BienNhanSePay(MaBienNhan=str(uuid.uuid4()), MaThanhToan=payment.MaThanhToan,
                    MoiTruong=payment.MoiTruong, MaGiaoDich=transaction_id, LoaiThongBao='TRANSACTION_VOID',
                    SoTien=integer_amount(transaction.get('transaction_amount'), positive=False), NgayNhan=datetime.now(timezone.utc)))
        return payment
    if not captured:
        if event:
            raise gateway.GatewayError('SePay chưa xác nhận hoàn tất thanh toán. Thông báo sẽ được thử lại.')
        return payment
    candidates = [row for row in candidates if row.get('transaction_status') == 'APPROVED' and row.get('transaction_type') == 'PAYMENT']
    if not candidates:
        raise gateway.GatewayError('Chưa tìm thấy giao dịch SePay đã hoàn tất để đối chiếu.')
    # Reconcile every approved capture, including any unexpected extra payment.
    for transaction in candidates:
        transaction_id = _identifier(str(transaction.get('id') or ''))
        amount = integer_amount(transaction.get('transaction_amount'))
        if transaction.get('transaction_currency') != 'VND' or transaction.get('payment_method') != 'BANK_TRANSFER':
            abort(400, description='Giao dịch không khớp phương thức hoặc loại tiền đã chọn.')
        if event:
            order = event.get('order', {})
            if (order.get('order_status') != 'CAPTURED' or event_transaction.get('transaction_status') != 'APPROVED'
                    or event_transaction.get('transaction_type') != 'PAYMENT'
                    or event_transaction.get('transaction_currency') != 'VND' or order.get('order_currency') != 'VND'
                    or event_transaction.get('payment_method') != 'BANK_TRANSFER'
                    or str(order.get('id')) != provider_id or integer_amount(order.get('order_amount')) != provider_amount
                    or integer_amount(event_transaction.get('transaction_amount')) != amount):
                abort(400, description='Thông báo IPN không khớp giao dịch đã đối chiếu với SePay.')
        kind, parent, payment = _locked_payment(payment)
        existing = db.session.scalar(db.select(BienNhanSePay).where(BienNhanSePay.MoiTruong == payment.MoiTruong,
            BienNhanSePay.MaGiaoDich == transaction_id, BienNhanSePay.LoaiThongBao == 'ORDER_PAID'))
        if existing:
            if existing.MaThanhToan != payment.MaThanhToan:
                abort(409, description='Giao dịch đã được gắn với hóa đơn khác.')
            continue
        db.session.add(BienNhanSePay(MaBienNhan=str(uuid.uuid4()), MaThanhToan=payment.MaThanhToan,
            MoiTruong=payment.MoiTruong, MaGiaoDich=transaction_id, LoaiThongBao='ORDER_PAID', SoTien=amount,
            NgayNhan=datetime.now(timezone.utc)))
        payment.MaDonSePay = provider_id
        payment.NgayThanhToan = payment.NgayThanhToan or datetime.now(timezone.utc)
        if payment.TrangThai == 'review':
            continue
        reason = None
        if payment.TrangThai == 'paid': reason = 'additional_capture'
        elif provider_amount != payment.SoTien or amount != payment.SoTien or parent.ThanhTien != payment.SoTien: reason = 'amount_mismatch'
        elif parent.TrangThaiThanhToan: reason = 'invoice_already_paid'
        elif (kind == 'order' and parent.TrangThai in (4, 5)) or (kind == 'renewal' and parent.TrangThai != 0): reason = 'invoice_cancelled'
        elif kind == 'order' and parent.PhiVanChuyen is None: reason = 'shipping_not_confirmed'
        elif kind == 'renewal' and (parent.DonGia is None or not parent.su_dung_vong.NgayHetHan): reason = 'invalid_renewal'
        if reason:
            payment.TrangThai, payment.LyDoDoiSoat = 'review', reason
            continue
        if kind == 'order':
            parent.TrangThaiThanhToan = True
        else:
            from app.services.renewal_service import confirm_payment
            confirm_payment(parent)
        payment.MaGiaoDichSePay = transaction_id
        payment.TrangThai = 'paid'
    return payment


def reconcile(parent):
    payment = parent.thanh_toan_sepay
    if not payment:
        abort(404, description='Hóa đơn chưa khởi tạo thanh toán SePay.')
    if gateway.settings(payment.MoiTruong).merchant != payment.MerchantId:
        raise gateway.GatewayError('Merchant hiện tại không khớp giao dịch đã lưu.')
    provider = gateway.fetch_order(payment.MoiTruong, payment.MaThamChieu)
    return apply_verified(payment, provider) if provider else payment


def receive_ipn(data, environments):
    if not isinstance(data, dict) or type(data.get('timestamp')) is not int or data['timestamp'] <= 0:
        abort(400, description='Nội dung IPN không hợp lệ.')
    if data.get('notification_type') not in ('ORDER_PAID', 'TRANSACTION_VOID'):
        return None
    order, transaction = data.get('order'), data.get('transaction')
    if not isinstance(order, dict) or not isinstance(transaction, dict):
        abort(400, description='IPN thiếu thông tin đơn hoặc giao dịch.')
    reference = _identifier(order.get('order_invoice_number'))
    payment = db.first_or_404(db.select(ThanhToanSePay).where(ThanhToanSePay.MaThamChieu == reference))
    if payment.MoiTruong not in environments:
        abort(403, description='IPN không thuộc môi trường thanh toán này.')
    if gateway.settings(payment.MoiTruong).merchant != payment.MerchantId:
        raise gateway.GatewayError('Merchant IPN không khớp giao dịch đã lưu.')
    provider = gateway.fetch_order(payment.MoiTruong, reference)
    if not provider:
        raise gateway.GatewayError('SePay chưa có dữ liệu để đối chiếu. Vui lòng thử lại sau.')
    return apply_verified(payment, provider, data)


def real_revenue_condition(model):
    field = ThanhToanSePay.MaHoaDon if model is HoaDonMuaVong else ThanhToanSePay.MaGiaHan
    key = model.MaHoaDon if model is HoaDonMuaVong else model.MaGiaHan
    excluded = db.select(ThanhToanSePay.MaThanhToan).where(field == key,
        or_(ThanhToanSePay.MoiTruong == 'sandbox', ThanhToanSePay.TrangThai != 'paid')).exists()
    return ~excluded
