import math
from datetime import datetime, timedelta, timezone

from flask import Blueprint, abort, g, jsonify, request
from sqlalchemy import or_
from sqlalchemy.orm import selectinload

from app.extensions import db
from app.models import SuDungVong, NguoiDung, Vong, ChiTietHoaDon
from app.services.admin_service import body, paginate, save_changes, text
from app.services.auth_service import require_user
from app.services.customer_service import boolean
from app.services.order_service import digest, iso

admin_usages_bp = Blueprint('admin_usages', __name__)


@admin_usages_bp.after_request
def no_store(response):
    response.headers['Cache-Control'] = 'no-store, private'
    response.vary.add('Authorization')
    return response


def usage_query():
    return db.select(SuDungVong).options(selectinload(SuDungVong.nguoi_dung), selectinload(SuDungVong.vong),
                                      selectinload(SuDungVong.nguoi_cap_nhat_khoa))


def lock_version(row):
    return digest({'id': row.MaSuDung, 'owner': row.MaNguoiDung, 'wearer': row.TenNguoiDeo,
                   'locked': row.KhoaBoiQuanLy, 'reason': row.LyDoKhoa, 'changed_at': iso(row.NgayCapNhatKhoa)})


def admin_usage_json(row, detail=False):
    now = datetime.now(timezone.utc)
    start = datetime.fromisoformat(iso(row.NgayBatDau)) if row.NgayBatDau else None
    end = datetime.fromisoformat(iso(row.NgayHetHan)) if row.NgayHetHan else None
    state, label = 'sharing_off', 'Chưa bật chia sẻ'
    if row.KhoaBoiQuanLy:
        state, label = 'admin_locked', 'Quản lý đã khóa'
    elif row.nguoi_dung.DangHoatDong:
        state, label = 'account_locked', 'Tài khoản bị khóa'
    elif end and end <= now:
        state, label = 'expired', 'Hết hạn · Tự khóa'
    elif not start or not end:
        state, label = 'undated', 'Chưa đủ thời hạn'
    elif start > now:
        state, label = 'not_started', 'Chưa bắt đầu'
    elif row.TrangThai != 0:
        state, label = 'unavailable', 'Trạng thái vòng không khả dụng'
    elif row.ChiaSeCongKhai:
        state, label = 'open', 'Đang mở chia sẻ'
    data = {'id': row.MaSuDung, 'wearer_name': row.TenNguoiDeo,
            'owner': {'id': row.MaNguoiDung, 'name': row.nguoi_dung.HoTen, 'phone': row.nguoi_dung.SDT, 'locked': row.nguoi_dung.DangHoatDong},
            'product': {'id': row.MaVong, 'name': row.vong.TenVong}, 'start_date': iso(row.NgayBatDau), 'end_date': iso(row.NgayHetHan),
            'remaining_days': max(0, math.ceil((end - now).total_seconds() / 86400)) if end else None,
            'expired': bool(end and end <= now), 'admin_locked': row.KhoaBoiQuanLy, 'lock_reason': row.LyDoKhoa or '',
            'sharing_requested': row.ChiaSeCongKhai, 'public_accessible': state == 'open', 'access_state': state, 'access_label': label,
            'version': lock_version(row)}
    if detail:
        line = db.session.get(ChiTietHoaDon, row.MaChiTietHoaDon) if row.MaChiTietHoaDon else None
        data.update({'lock_changed_at': iso(row.NgayCapNhatKhoa),
                     'lock_changed_by': row.nguoi_cap_nhat_khoa.HoTen if row.nguoi_cap_nhat_khoa else None,
                     'order_id': line.MaHoaDon if line else None, 'legacy_status': row.TrangThai})
    return data


@admin_usages_bp.get('/admin/usages')
@require_user(manager=True)
def list_usages():
    query = usage_query().join(SuDungVong.nguoi_dung).join(SuDungVong.vong)
    status, q = request.args.get('status', 'all'), request.args.get('q', '').strip()
    if status not in ('all', 'active', 'admin_locked', 'expired', 'expiring', 'undated', 'account_locked') or len(q) > 100:
        abort(400, description='Bộ lọc không hợp lệ hoặc từ khóa vượt quá 100 ký tự.')
    owner = request.args.get('user_id', '')
    if owner:
        if not owner.isascii() or not owner.isdigit() or len(owner) > 16 or not 1 <= int(owner) <= 9007199254740991:
            abort(400, description='Mã tài khoản không hợp lệ.')
        query = query.where(SuDungVong.MaNguoiDung == int(owner))
    now = datetime.now(timezone.utc)
    if status == 'admin_locked': query = query.where(SuDungVong.KhoaBoiQuanLy.is_(True))
    elif status == 'expired': query = query.where(SuDungVong.NgayHetHan <= now)
    elif status == 'expiring': query = query.where(SuDungVong.NgayHetHan > now, SuDungVong.NgayHetHan <= now + timedelta(days=15))
    elif status == 'undated': query = query.where(or_(SuDungVong.NgayBatDau.is_(None), SuDungVong.NgayHetHan.is_(None)))
    elif status == 'account_locked': query = query.where(NguoiDung.DangHoatDong.is_(True))
    elif status == 'active': query = query.where(SuDungVong.NgayBatDau <= now, SuDungVong.NgayHetHan > now, SuDungVong.KhoaBoiQuanLy.is_(False), NguoiDung.DangHoatDong.is_(False), SuDungVong.TrangThai == 0)
    if q:
        matches = [SuDungVong.TenNguoiDeo.icontains(q, autoescape=True), NguoiDung.HoTen.icontains(q, autoescape=True),
                   NguoiDung.SDT.icontains(q, autoescape=True), Vong.TenVong.icontains(q, autoescape=True)]
        number = q.removeprefix('#')
        if number.isascii() and number.isdigit() and len(number) <= 16 and int(number) <= 9007199254740991:
            matches.append(SuDungVong.MaSuDung == int(number))
        query = query.where(or_(*matches))
    return jsonify(paginate(query.order_by(SuDungVong.MaSuDung.desc()), admin_usage_json))


@admin_usages_bp.route('/admin/usages/<int:usage_id>', methods=['GET', 'PUT'])
@require_user(manager=True)
def usage_detail(usage_id):
    query = usage_query().where(SuDungVong.MaSuDung == usage_id)
    row = db.first_or_404(query.with_for_update() if request.method == 'PUT' else query)
    if request.method == 'PUT':
        data = body()
        if 'locked' not in data:
            abort(400, description='Vui lòng chọn khóa hoặc gỡ khóa vòng.')
        if data.get('version') != lock_version(row):
            abort(409, description='Thông tin vòng đã thay đổi. Tải lại trước khi cập nhật khóa.')
        locked = boolean(data, 'locked')
        reason = text(data, 'reason', 'Lý do khóa', 500) if locked else None
        row.KhoaBoiQuanLy, row.LyDoKhoa = locked, reason
        row.NgayCapNhatKhoa, row.MaNguoiCapNhatKhoa = datetime.now(timezone.utc), g.current_user.MaNguoiDung
        save_changes()
    return jsonify(admin_usage_json(row, detail=True))
