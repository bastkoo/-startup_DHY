from flask import Blueprint, abort, jsonify, request
from sqlalchemy import or_
from sqlalchemy.orm import selectinload

from app.extensions import db
from app.models import ThanhToanSePay
from app.services.admin_service import body, paginate, save_changes
from app.services.auth_service import require_user
from app.services import sepay_gateway as gateway
from app.services import payment_service as payments

payments_bp = Blueprint('payments', __name__)
payment_compat_bp = Blueprint('payment_compat', __name__)


def no_store(response):
    response.headers['Cache-Control'] = 'no-store, private'
    response.headers['Referrer-Policy'] = 'no-referrer'
    return response


def gateway_error(error):
    db.session.rollback()
    return jsonify({'message': str(error), 'code': 'sepay_unavailable', 'status_code': 503}), 503


for blueprint in (payments_bp, payment_compat_bp):
    blueprint.after_request(no_store)
    blueprint.register_error_handler(gateway.GatewayError, gateway_error)


@payments_bp.get('/payments/sepay/status')
def status():
    return jsonify(gateway.capabilities())


@payments_bp.route('/account/orders/<int:identifier>/payment', methods=['GET', 'POST'])
@require_user()
def order_payment(identifier):
    if request.method == 'GET':
        return jsonify(payments.payment_info(payments.invoice('order', identifier), 'order'))
    result = payments.start_payment('order', identifier, body())
    save_changes()
    return jsonify(result)


@payments_bp.route('/account/renewals/<int:identifier>/payment', methods=['GET', 'POST'])
@require_user()
def renewal_payment(identifier):
    if request.method == 'GET':
        return jsonify(payments.payment_info(payments.invoice('renewal', identifier), 'renewal'))
    result = payments.start_payment('renewal', identifier, body())
    save_changes()
    return jsonify(result)


@payments_bp.post('/account/orders/<int:identifier>/payment/reconcile')
@require_user()
def reconcile_order(identifier):
    result = payments.reconcile(payments.invoice('order', identifier))
    save_changes()
    return jsonify(payments.summary(result))


@payments_bp.post('/account/renewals/<int:identifier>/payment/reconcile')
@require_user()
def reconcile_renewal(identifier):
    result = payments.reconcile(payments.invoice('renewal', identifier))
    save_changes()
    return jsonify(payments.summary(result))


@payments_bp.post('/payments/sepay/ipn')
def ipn():
    environments = gateway.authenticated_environments(request.headers.get('X-Secret-Key', ''))
    if not environments:
        abort(401, description='IPN chưa được xác thực.')
    request.max_content_length = 65536
    if request.content_length and request.content_length > 65536:
        abort(413, description='Nội dung IPN vượt giới hạn.')
    payments.receive_ipn(request.get_json(silent=True), environments)
    save_changes()
    return jsonify({'success': True})


@payments_bp.get('/admin/payments/sepay')
@require_user(manager=True)
def admin_payments():
    query = db.select(ThanhToanSePay).options(selectinload(ThanhToanSePay.bien_nhan))
    state, environment, q = request.args.get('status', ''), request.args.get('environment', ''), request.args.get('q', '').strip()
    if state not in ('', 'pending', 'paid', 'review', 'void') or environment not in ('', 'sandbox', 'production') or len(q) > 100:
        abort(400, description='Bộ lọc giao dịch không hợp lệ.')
    if state: query = query.where(ThanhToanSePay.TrangThai == state)
    if environment: query = query.where(ThanhToanSePay.MoiTruong == environment)
    if q:
        matches = [ThanhToanSePay.MaThamChieu.icontains(q, autoescape=True)]
        number = q.removeprefix('#')
        if number.isascii() and number.isdigit() and len(number) <= 16 and int(number) <= 9007199254740991:
            matches.extend([ThanhToanSePay.MaHoaDon == int(number), ThanhToanSePay.MaGiaHan == int(number)])
        query = query.where(or_(*matches))
    def serialize(row):
        return {**payments.summary(row), 'kind': 'order' if row.MaHoaDon else 'renewal', 'invoice_id': row.MaHoaDon or row.MaGiaHan,
                'review_reason': row.LyDoDoiSoat, 'provider_order_id': row.MaDonSePay,
                'receipts': [{'transaction_id': receipt.MaGiaoDich, 'type': receipt.LoaiThongBao, 'amount': receipt.SoTien, 'received_at': payments.iso(receipt.NgayNhan)} for receipt in row.bien_nhan]}
    return jsonify(paginate(query.order_by(ThanhToanSePay.NgayTao.desc()), serialize))


@payments_bp.post('/admin/payments/sepay/<reference>/reconcile')
@require_user(manager=True)
def admin_reconcile(reference):
    payment = db.first_or_404(db.select(ThanhToanSePay).where(ThanhToanSePay.MaThamChieu == reference))
    kind = 'order' if payment.MaHoaDon else 'renewal'
    result = payments.reconcile(payments.invoice(kind, payment.MaHoaDon or payment.MaGiaHan, owner=False))
    save_changes()
    return jsonify(payments.summary(result))


payment_compat_bp.add_url_rule('/payments/sepay/ipn', view_func=ipn, methods=['POST'])
payment_compat_bp.add_url_rule('/orders/<int:identifier>/payment', view_func=order_payment, methods=['GET', 'POST'])
payment_compat_bp.add_url_rule('/renewals/<int:identifier>/payment', view_func=renewal_payment, methods=['GET', 'POST'])
