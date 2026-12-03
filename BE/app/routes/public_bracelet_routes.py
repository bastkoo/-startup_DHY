import re
import secrets
import time
from collections import OrderedDict
from datetime import datetime, timezone
from threading import Lock

from flask import Blueprint, abort, current_app, jsonify, request
from sqlalchemy.orm import selectinload

from app.extensions import db
from app.models import SuDungVong
from app.services.admin_service import body, save_changes
from app.services.auth_service import require_user
from app.services.customer_service import owned_usage, boolean

public_bracelets_bp = Blueprint('public_bracelets', __name__)


@public_bracelets_bp.after_request
def private_response(response):
    response.headers['Cache-Control'] = 'no-store, private'
    response.headers['Referrer-Policy'] = 'no-referrer'
    response.headers['X-Robots-Tag'] = 'noindex, nofollow, noarchive'
    return response


def sharing_json(usage):
    return {'enabled': usage.ChiaSeCongKhai, 'public_token': usage.Token,
            'admin_locked': usage.KhoaBoiQuanLy, 'admin_lock_reason': (usage.LyDoKhoa or '') if usage.KhoaBoiQuanLy else ''}


@public_bracelets_bp.route('/account/usages/<int:usage_id>/sharing', methods=['GET', 'PUT'])
@require_user()
def sharing(usage_id):
    usage = owned_usage(usage_id, lock=request.method == 'PUT')
    if request.method == 'PUT':
        data = body()
        enabled = boolean(data, 'enabled')
        if enabled and usage.KhoaBoiQuanLy:
            abort(409, description='Vòng đang bị quản lý khóa. Vui lòng liên hệ quản lý để được mở lại.')
        if enabled and not boolean(data, 'consent'):
            abort(400, description='Vui lòng xác nhận đồng ý chia sẻ thông tin khẩn cấp của người đeo.')
        usage.ChiaSeCongKhai = enabled
        save_changes()
    return jsonify(sharing_json(usage))


@public_bracelets_bp.post('/account/usages/<int:usage_id>/sharing/rotate')
@require_user()
def rotate(usage_id):
    usage = owned_usage(usage_id, lock=True)
    if usage.KhoaBoiQuanLy:
        abort(409, description='Vòng đang bị quản lý khóa, chưa thể thay liên kết. Vui lòng liên hệ quản lý.')
    usage.Token = secrets.token_urlsafe(32)
    save_changes()
    return jsonify(sharing_json(usage))


def limit_lookup():
    # Per-process bounded limiter; never trust a caller-supplied forwarded IP.
    state = current_app.extensions.setdefault('bracelet_lookup_limit', (Lock(), OrderedDict()))
    lock, entries = state
    now = time.monotonic()
    with lock:
        key = request.remote_addr or 'unknown'
        start, count = entries.pop(key, (now, 0))
        if now - start >= 60:
            start, count = now, 0
        entries[key] = (start, count + 1)
        if len(entries) > 2048:
            entries.popitem(last=False)
        if count >= 60:
            abort(429, description='Bạn đang truy cập quá nhanh. Vui lòng thử lại sau một phút.')


@public_bracelets_bp.post('/public/bracelets/lookup')
def lookup():
    limit_lookup()
    token = body().get('token')
    if not isinstance(token, str) or not re.fullmatch(r'[A-Za-z0-9_-]{32,255}', token):
        abort(404, description='Liên kết vòng không khả dụng.')
    usage = db.session.scalar(db.select(SuDungVong).options(
        selectinload(SuDungVong.nguoi_dung), selectinload(SuDungVong.nguoi_lien_he),
        selectinload(SuDungVong.tien_su), selectinload(SuDungVong.thuoc), selectinload(SuDungVong.nhom_mau)
    ).where(SuDungVong.Token == token, SuDungVong.ChiaSeCongKhai.is_(True), SuDungVong.KhoaBoiQuanLy.is_(False), SuDungVong.TrangThai == 0))
    def utc(value):
        return value if value.tzinfo else value.replace(tzinfo=timezone.utc)
    now = datetime.now(timezone.utc)
    if (not usage or usage.nguoi_dung.DangHoatDong or not usage.NgayBatDau or not usage.NgayHetHan
            or not utc(usage.NgayBatDau) <= now < utc(usage.NgayHetHan)):
        abort(404, description='Liên kết vòng không khả dụng.')
    return jsonify({
        'wearer_name': usage.TenNguoiDeo,
        'contacts': [{'name': row.TenNguoiThan, 'phone': row.SDTNguoiThan, 'relationship': row.QuanHe}
                     for row in sorted(usage.nguoi_lien_he, key=lambda row: row.MaLienHe)],
        'conditions': [{'name': row.TenBenh, 'verified': row.TrangThai}
                       for row in sorted(usage.tien_su, key=lambda row: row.MaLoai) if row.UuTien],
        'medications': [{'name': row.TenThuoc, 'verified': row.TrangThai} for row in sorted(usage.thuoc, key=lambda row: row.MaThuoc)
                        if utc(row.NgayBatDau) <= now and (not row.NgayKetThuc or utc(row.NgayKetThuc).date() >= now.date())],
        'blood_groups': [{'name': row.TenNhomMau, 'verified': row.TrangThai}
                         for row in sorted(usage.nhom_mau, key=lambda row: row.MaNhomMau)],
    })
