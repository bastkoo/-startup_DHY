import uuid
from datetime import datetime, timezone

from flask import abort, g
from sqlalchemy.orm import selectinload

from app.extensions import db
from app.models import SuDungVong, HoaDonGiaHan, Vong
from app.services.customer_service import integer
from app.services.order_service import digest, iso
from app.services.usage_service import add_calendar_months
from app.services.payment_service import payment_info


def own_usage(usage_id, lock=False):
    query = db.select(SuDungVong).where(SuDungVong.MaSuDung == usage_id, SuDungVong.MaNguoiDung == g.current_user.MaNguoiDung)
    return db.first_or_404(query.with_for_update() if lock else query)


def preview(usage, months):
    if not usage.NgayHetHan:
        abort(409, description='Vòng chưa có ngày hết hạn. Vui lòng liên hệ quản lý để kiểm tra trước khi gia hạn.')
    amount = usage.vong.GiaGiaHan * months
    if amount > 9007199254740991:
        abort(400, description='Số tiền gia hạn vượt giới hạn cho phép.')
    current_end = usage.NgayHetHan if usage.NgayHetHan.tzinfo else usage.NgayHetHan.replace(tzinfo=timezone.utc)
    data = {'usage_id': usage.MaSuDung, 'wearer_name': usage.TenNguoiDeo, 'months': months,
            'unit_price': usage.vong.GiaGiaHan, 'total': amount, 'current_end_date': iso(current_end),
            'admin_locked': usage.KhoaBoiQuanLy,
            'proposed_end_date': iso(add_calendar_months(current_end, months))}
    return {**data, 'quote_id': digest(data)}


def create_renewal(usage_id, data):
    months = integer(data, 'months', 'Số tháng gia hạn', 1, 36)
    try:
        request_id = str(uuid.UUID(data.get('request_id', '')))
    except (TypeError, ValueError, AttributeError):
        abort(400, description='Mã yêu cầu gia hạn không hợp lệ.')
    fingerprint = digest({'usage_id': usage_id, 'months': months, 'quote_id': data.get('quote_id'), 'consent': data.get('consent') is True})
    usage = own_usage(usage_id, lock=True)
    existing = db.session.scalar(db.select(HoaDonGiaHan).where(HoaDonGiaHan.MaYeuCau == request_id))
    if existing:
        if existing.MaSuDung != usage_id or existing.MaNoiDungYeuCau != fingerprint:
            abort(409, description='Mã yêu cầu đã được dùng cho nội dung khác. Vui lòng tải lại trang.')
        return existing, False
    if data.get('consent') is not True:
        abort(400, description='Vui lòng đồng ý mở lại chia sẻ thông tin khẩn cấp sau khi gia hạn thành công.')
    db.session.scalar(db.select(Vong).where(Vong.MaVong == usage.MaVong).with_for_update())
    quote = preview(usage, months)
    if data.get('quote_id') != quote['quote_id']:
        abort(409, description='Giá hoặc thời hạn vòng đã thay đổi. Tải lại xác nhận trước khi tiếp tục.')
    row = HoaDonGiaHan(MaSuDung=usage_id, NgayBatDau=datetime.fromisoformat(quote['current_end_date']),
                      NgayHetHan=datetime.fromisoformat(quote['proposed_end_date']), SoThangThanhToan=months,
                      ThanhTien=quote['total'], DonGia=quote['unit_price'], TrangThai=0, TrangThaiThanhToan=False,
                      NgayTao=datetime.now(timezone.utc), MaYeuCau=request_id, MaNoiDungYeuCau=fingerprint, DongYMoChiaSe=True)
    db.session.add(row)
    return row, True


def renewal_query(admin=False):
    query = db.select(HoaDonGiaHan).join(SuDungVong).options(selectinload(HoaDonGiaHan.su_dung_vong), selectinload(HoaDonGiaHan.thanh_toan_sepay))
    return query if admin else query.where(SuDungVong.MaNguoiDung == g.current_user.MaNguoiDung)


def renewal_json(row):
    current_end = row.su_dung_vong.NgayHetHan
    now = datetime.now(timezone.utc)
    end = datetime.fromisoformat(iso(current_end)) if current_end else None
    start = datetime.fromisoformat(iso(row.su_dung_vong.NgayBatDau)) if row.su_dung_vong.NgayBatDau else None
    expired = bool(end and end <= now)
    projected_end = row.NgayHetHan
    if not row.TrangThaiThanhToan and row.TrangThai == 0 and row.DonGia is not None and row.su_dung_vong.NgayHetHan:
        current = row.su_dung_vong.NgayHetHan
        projected_end = add_calendar_months(current if current.tzinfo else current.replace(tzinfo=timezone.utc), row.SoThangThanhToan)
    return {'id': row.MaGiaHan, 'usage_id': row.MaSuDung, 'wearer_name': row.su_dung_vong.TenNguoiDeo,
            'months': row.SoThangThanhToan, 'total': row.ThanhTien, 'unit_price': row.DonGia,
            'paid': row.TrangThaiThanhToan, 'status': row.TrangThai, 'has_snapshot': row.DonGia is not None, 'sepay': payment_info(row, 'renewal'),
            'status_label': 'Đã thanh toán' if row.TrangThaiThanhToan else 'Đã hủy' if row.TrangThai == 4 else 'Chờ thanh toán',
            'created_at': iso(row.NgayTao), 'paid_at': iso(row.NgayThanhToan),
            'start_date': iso(row.NgayBatDau), 'end_date': iso(projected_end),
            'current_end_date': iso(row.su_dung_vong.NgayHetHan), 'expired': expired,
            'admin_locked': row.su_dung_vong.KhoaBoiQuanLy,
            'sharing_enabled': bool(row.su_dung_vong.ChiaSeCongKhai and not row.su_dung_vong.KhoaBoiQuanLy and start and end and start <= now < end and row.su_dung_vong.TrangThai == 0)}


def confirm_payment(row):
    if row.TrangThaiThanhToan:
        return
    if row.TrangThai != 0 or row.DonGia is None:
        abort(409, description='Yêu cầu này không thể xác nhận thanh toán.')
    usage = db.first_or_404(db.select(SuDungVong).where(SuDungVong.MaSuDung == row.MaSuDung).with_for_update().execution_options(populate_existing=True))
    if not usage.NgayHetHan:
        abort(409, description='Vòng chưa có hạn sử dụng. Cần kiểm tra trước khi xác nhận.')
    start = usage.NgayHetHan if usage.NgayHetHan.tzinfo else usage.NgayHetHan.replace(tzinfo=timezone.utc)
    row.NgayBatDau = start
    row.NgayHetHan = add_calendar_months(start, row.SoThangThanhToan)
    usage.NgayHetHan = row.NgayHetHan
    row.TrangThai, row.TrangThaiThanhToan = 1, True
    row.NgayThanhToan = datetime.now(timezone.utc)
    if row.DongYMoChiaSe and row.NgayHetHan > row.NgayThanhToan and not usage.KhoaBoiQuanLy:
        usage.ChiaSeCongKhai = True
