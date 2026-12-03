from flask import Blueprint, abort, jsonify, request
from sqlalchemy import or_
from sqlalchemy.orm import selectinload

from app.extensions import db
from app.models import SuDungVong
from app.services.admin_service import body, paginate, save_changes
from app.services.auth_service import require_user
from app.services.customer_service import boolean
from app.services.order_service import digest
from app.services.profile_service import section_info
from app.services.profile_images import image_preview

medical_reviews_bp = Blueprint('medical_reviews', __name__)
NAMES = {'blood-groups': 'TenNhomMau', 'conditions': 'TenBenh', 'medications': 'TenThuoc'}


@medical_reviews_bp.after_request
def private_response(response):
    response.headers['Cache-Control'] = 'no-store, private'
    response.headers['Referrer-Policy'] = 'no-referrer'
    response.vary.add('Authorization')
    return response


def medical_section(section):
    if section not in NAMES:
        abort(404)
    return section_info(section)


def version(record):
    values = {column.name: getattr(record, column.name) for column in record.__table__.columns}
    values['wearer_name'] = record.su_dung_vong.TenNguoiDeo
    return digest({key: value.isoformat() if hasattr(value, 'isoformat') else value for key, value in values.items()})


def review_json(section, record, detail=False):
    _, key = medical_section(section)
    usage = record.su_dung_vong
    data = {'id': getattr(record, key), 'section': section, 'usage_id': record.MaSuDung,
            'wearer_name': usage.TenNguoiDeo, 'name': getattr(record, NAMES[section]),
            'approved': record.TrangThai, 'version': version(record)}
    if detail:
        data.update({'description': getattr(record, 'MoTa', None) or '',
                     'priority': bool(getattr(record, 'UuTien', False)),
                     'image_url': image_preview(record.HinhAnhMinhChung, usage.MaNguoiDung, usage.MaSuDung)})
        if section == 'medications':
            data.update({'start_date': record.NgayBatDau.date().isoformat(),
                         'end_date': record.NgayKetThuc.date().isoformat() if record.NgayKetThuc else None})
    return data


@medical_reviews_bp.get('/admin/medical-reviews')
@require_user(manager=True)
def list_reviews():
    section = request.args.get('section', 'blood-groups')
    model, key = medical_section(section)
    status = request.args.get('status', 'pending')
    q = request.args.get('q', '').strip()
    if status not in ('pending', 'approved', 'all') or len(q) > 100:
        abort(400, description='Bộ lọc không hợp lệ hoặc từ khóa vượt quá 100 ký tự.')
    query = db.select(model).join(SuDungVong).options(selectinload(model.su_dung_vong))
    if status != 'all':
        query = query.where(model.TrangThai.is_(status == 'approved'))
    if q:
        matches = [SuDungVong.TenNguoiDeo.icontains(q, autoescape=True)]
        identifier = q.removeprefix('#')
        if identifier.isascii() and identifier.isdigit() and len(identifier) <= 16 and int(identifier) <= 9007199254740991:
            matches.append(SuDungVong.MaSuDung == int(identifier))
        query = query.where(or_(*matches))
    result = paginate(query.order_by(getattr(model, key).desc()), lambda record: review_json(section, record))
    result['pending_counts'] = {name: db.session.scalar(db.select(db.func.count()).select_from(medical_section(name)[0])
                               .where(medical_section(name)[0].TrangThai.is_(False))) for name in NAMES}
    return jsonify(result)


@medical_reviews_bp.route('/admin/medical-reviews/<section>/<int:record_id>', methods=['GET', 'PUT'])
@require_user(manager=True)
def review_record(section, record_id):
    model, key = medical_section(section)
    statement = db.select(model).where(getattr(model, key) == record_id).options(selectinload(model.su_dung_vong))
    record = db.first_or_404(statement.with_for_update() if request.method == 'PUT' else statement)
    if request.method == 'PUT':
        db.session.scalar(db.select(SuDungVong).where(SuDungVong.MaSuDung == record.MaSuDung)
                          .with_for_update().execution_options(populate_existing=True))
        data = body()
        if 'approved' not in data:
            abort(400, description='Vui lòng chọn duyệt hoặc bỏ duyệt.')
        if data.get('version') != version(record):
            abort(409, description='Thông tin vừa thay đổi. Tải lại hồ sơ, kiểm tra nội dung mới trước khi duyệt.')
        record.TrangThai = boolean(data, 'approved')
        result = review_json(section, record, detail=True)
        save_changes()
        return jsonify(result)
    return jsonify(review_json(section, record, detail=True))
