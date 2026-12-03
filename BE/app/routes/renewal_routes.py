from flask import Blueprint, jsonify, request, abort

from app.extensions import db
from app.models import HoaDonGiaHan
from app.services.auth_service import require_user
from app.services.admin_service import body, save_changes, paginate
from app.services.customer_service import integer
from app.services.transaction_filters import filter_transactions
from app.services.renewal_service import own_usage, preview, create_renewal, renewal_query, renewal_json, confirm_payment

renewals_bp = Blueprint('renewals', __name__)


@renewals_bp.after_request
def no_store(response):
    response.headers['Cache-Control'] = 'no-store, private'
    response.vary.add('Authorization')
    return response


@renewals_bp.get('/account/usages/<int:usage_id>/renewal-preview')
@require_user()
def show_preview(usage_id):
    raw = request.args.get('months', '1')
    months = integer({'months': int(raw) if len(raw) <= 2 and raw.isascii() and raw.isdigit() else raw}, 'months', 'Số tháng gia hạn', 1, 36)
    return jsonify(preview(own_usage(usage_id), months))


@renewals_bp.route('/account/usages/<int:usage_id>/renewals', methods=['GET', 'POST'])
@require_user()
def usage_renewals(usage_id):
    own_usage(usage_id)
    if request.method == 'GET':
        return jsonify(paginate(renewal_query().where(HoaDonGiaHan.MaSuDung == usage_id).order_by(HoaDonGiaHan.MaGiaHan.desc()), renewal_json))
    row, created = create_renewal(usage_id, body())
    save_changes()
    return jsonify(renewal_json(row)), 201 if created else 200


@renewals_bp.get('/account/renewals/<int:renewal_id>')
@require_user()
def customer_renewal(renewal_id):
    return jsonify(renewal_json(db.first_or_404(renewal_query().where(HoaDonGiaHan.MaGiaHan == renewal_id))))


@renewals_bp.get('/admin/renewals')
@require_user(manager=True)
def list_admin_renewals():
    return jsonify(paginate(filter_transactions(renewal_query(admin=True), renewal=True).order_by(HoaDonGiaHan.MaGiaHan.desc()), renewal_json))


@renewals_bp.get('/admin/renewals/<int:renewal_id>')
@require_user(manager=True)
def admin_renewal(renewal_id):
    return jsonify(renewal_json(db.first_or_404(renewal_query(admin=True).where(HoaDonGiaHan.MaGiaHan == renewal_id))))


@renewals_bp.post('/admin/renewals/<int:renewal_id>/confirm-payment')
@require_user(manager=True)
def confirm(renewal_id):
    if body().get('paid') is not True:
        abort(400, description='Chỉ xác nhận khi đã thực sự thu đủ tiền gia hạn.')
    row = db.first_or_404(db.select(HoaDonGiaHan).where(HoaDonGiaHan.MaGiaHan == renewal_id).with_for_update())
    if row.thanh_toan_sepay:
        abort(409, description='Yêu cầu đã khởi tạo SePay. Hãy đối chiếu bằng API SePay, không xác nhận thu tiền thủ công.')
    confirm_payment(row)
    save_changes()
    return jsonify(renewal_json(row))
