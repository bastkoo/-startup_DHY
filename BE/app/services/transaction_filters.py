from flask import abort, request
from sqlalchemy import or_

from app.models import HoaDonMuaVong, HoaDonGiaHan, NguoiDung, SuDungVong


def filter_transactions(query, renewal=False):
    model = HoaDonGiaHan if renewal else HoaDonMuaVong
    q = request.args.get('q', '').strip()
    status = request.args.get('status', '')
    payment = request.args.get('payment', '')
    if len(q) > 100:
        abort(400, description='Từ khóa tìm kiếm không quá 100 ký tự.')
    if payment not in ('', 'paid', 'unpaid'):
        abort(400, description='Bộ lọc thanh toán không hợp lệ.')
    if renewal:
        if status not in ('', 'pending', 'paid', 'cancelled'):
            abort(400, description='Bộ lọc trạng thái gia hạn không hợp lệ.')
        if status == 'pending':
            query = query.where(model.TrangThai == 0, model.TrangThaiThanhToan.is_(False))
        elif status == 'paid':
            query = query.where(model.TrangThaiThanhToan.is_(True))
        elif status == 'cancelled':
            query = query.where(model.TrangThai == 4, model.TrangThaiThanhToan.is_(False))
    else:
        if status not in ('', '0', '1', '2', '3', '4', '5'):
            abort(400, description='Bộ lọc trạng thái đơn hàng không hợp lệ.')
        if status:
            query = query.where(model.TrangThai == int(status))
    if payment:
        query = query.where(model.TrangThaiThanhToan.is_(payment == 'paid'))
    if q:
        user_matches = or_(NguoiDung.HoTen.icontains(q, autoescape=True), NguoiDung.SDT.icontains(q, autoescape=True))
        number = q.removeprefix('#')
        identifier = int(number) if number.isascii() and number.isdigit() and len(number) <= 16 else None
        if identifier is not None and identifier > 9007199254740991:
            identifier = None
        if renewal:
            matches = [SuDungVong.TenNguoiDeo.icontains(q, autoescape=True), SuDungVong.nguoi_dung.has(user_matches)]
            if identifier is not None:
                matches.extend([model.MaGiaHan == identifier, model.MaSuDung == identifier])
        else:
            matches = [model.TenNguoiNhan.icontains(q, autoescape=True), model.SDTNguoiNhan.icontains(q, autoescape=True), model.nguoi_dung.has(user_matches)]
            if identifier is not None:
                matches.append(model.MaHoaDon == identifier)
        query = query.where(or_(*matches))
    return query
