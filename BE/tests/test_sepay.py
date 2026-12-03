import base64
import hashlib
import hmac
import uuid
from copy import deepcopy
from datetime import timezone

import pytest
from sqlalchemy.exc import OperationalError

from app.extensions import db
from app.models import ThanhToanSePay, BienNhanSePay, HoaDonMuaVong
from app.services import sepay_gateway as gateway
from app.services.usage_service import add_calendar_months
from tests.test_customer import customers, products
from tests.test_admin import manager
from tests.test_orders import addresses, prepare, place
from tests.test_public_bracelets import bracelet
from tests.test_renewals import request_payload

P = '/api/v1'


@pytest.fixture
def configured(app):
    for prefix in ('SEPAY_', 'SEPAY_PRODUCTION_'):
        app.config.update({prefix + 'MERCHANT_ID': 'synthetic-' + uuid.uuid4().hex,
                           prefix + 'SECRET_KEY': uuid.uuid4().hex,
                           prefix + 'IPN_SECRET_KEY': uuid.uuid4().hex})
    return app


def start_order(client, headers, products, address, manager):
    payload = prepare(client, headers, products[:1], address)
    created = place(client, headers, {**payload, 'payment_method': 'qr'})
    assert created.status_code == 201
    oid = created.json['id']
    path = f'{P}/account/orders/{oid}/payment'
    assert client.post(path, headers=headers, json={}).status_code == 409
    assert client.patch(f'{P}/admin/orders/{oid}/status', headers=manager,
                        json={'status': 1, 'shipping_fee': 20000}).status_code == 200
    signed = client.post(path, headers=headers, json={})
    assert signed.status_code == 200
    payment = db.session.scalar(db.select(ThanhToanSePay).where(ThanhToanSePay.MaHoaDon == oid))
    return oid, path, payment, signed.json


def proof(payment, **changes):
    transaction = {'id': str(uuid.uuid4()), 'transaction_type': 'PAYMENT', 'transaction_status': 'APPROVED',
                   'transaction_amount': str(payment.SoTien), 'transaction_currency': 'VND', 'payment_method': 'BANK_TRANSFER'}
    data = {'id': 'synthetic-order', 'order_invoice_number': payment.MaThamChieu, 'order_status': 'CAPTURED',
            'order_amount': str(payment.SoTien), 'order_currency': 'VND', 'transactions': [transaction]}
    data.update(changes)
    return data


def notify(client, app, data, event_type='ORDER_PAID', prefix='SEPAY_', **changes):
    order = {key: value for key, value in data.items() if key != 'transactions'}
    event = {'notification_type': event_type, 'timestamp': 1796290000, 'order': order, 'transaction': deepcopy(data['transactions'][0])}
    event.update(changes)
    return client.post('/api/payments/sepay/ipn', headers={'X-Secret-Key': app.config[prefix + 'IPN_SECRET_KEY']}, json=event)


def test_signing_order_and_environment_guards(configured):
    fields = {'merchant': 'Synthetic', 'order_amount': '10000', 'currency': 'VND', 'operation': 'PURCHASE',
              'payment_method': 'BANK_TRANSFER', 'order_description': 'Gia han #1', 'customer_id': '0'}
    secret = uuid.uuid4().hex
    expected = 'order_amount=10000,merchant=Synthetic,currency=VND,operation=PURCHASE,order_description=Gia han #1,payment_method=BANK_TRANSFER'
    assert gateway.signature(fields, secret) == base64.b64encode(hmac.new(secret.encode(), expected.encode(), hashlib.sha256).digest()).decode()
    assert gateway.capabilities()['enabled'] is True
    configured.config['SEPAY_ENV'] = 'production'
    assert gateway.capabilities()['enabled'] is False
    assert gateway.settings('production').environment == 'production'
    configured.config['SEPAY_PRODUCTION_ENABLED'] = True
    assert gateway.capabilities()['enabled'] is True
    configured.config['SEPAY_PRODUCTION_API_BASE_URL'] = 'https://invalid.example'
    assert gateway.capabilities()['enabled'] is False


@pytest.mark.parametrize('url', ['http://localhost:5173', 'https://127.0.0.1', 'https://user:pass@example.com'])
def test_reject_private_return_urls(configured, url):
    configured.config['SEPAY_FRONTEND_URL'] = url
    with pytest.raises(gateway.GatewayError): gateway.return_url('order', 1, 'success')


def test_owner_form_retry_tamper_and_fee_freeze(configured, client, customers, products, addresses, manager):
    headers = customers[0][1]
    oid, path, payment, form = start_order(client, headers, products, addresses[0], manager)
    assert form['action'] == gateway.HOSTS['sandbox'][0]
    assert [f['name'] for f in form['fields']][-2:] == ['lang', 'signature']
    assert client.post(path, headers=headers, json={}).json['invoice_number'] == payment.MaThamChieu
    assert client.post(f'/api/orders/{oid}/payment', headers=headers, json={}).status_code == 200
    assert client.post(path, headers=customers[1][1], json={}).status_code == 404
    assert client.get(path).status_code == 401
    assert client.post(path, headers=headers, json={'expected_total': 1}).status_code == 409
    assert client.post(path, headers=headers, json={'environment': 'production'}).status_code == 409
    assert client.patch(f'{P}/admin/orders/{oid}/status', headers=manager, json={'status': 2}).status_code == 409
    assert client.patch(f'{P}/admin/orders/{oid}/status', headers=manager, json={'status': 1, 'shipping_fee': 1}).status_code == 409
    assert db.session.scalar(db.select(db.func.count()).select_from(ThanhToanSePay)) == 1


def test_valid_purchase_ipn_idempotency_and_sandbox_accounting(configured, client, customers, products, addresses, manager, monkeypatch):
    oid, path, payment, _ = start_order(client, customers[0][1], products, addresses[0], manager)
    data = proof(payment)
    monkeypatch.setattr(gateway, 'fetch_order', lambda *args: data)
    assert notify(client, configured, data).status_code == 200
    assert notify(client, configured, data).status_code == 200
    row = db.session.get(HoaDonMuaVong, oid)
    assert row.TrangThaiThanhToan is True and row.TrangThai == 1
    assert payment.TrangThai == 'paid'
    assert db.session.scalar(db.select(db.func.count()).select_from(BienNhanSePay)) == 1
    assert client.get(f'{P}/admin/dashboard', headers=manager).json['revenue'] == 0
    assert client.post(path, headers=customers[0][1], json={}).status_code == 409
    assert client.patch(f'{P}/admin/orders/{oid}/status', headers=manager, json={'status': 2}).status_code == 200
    assert client.get(f'{P}/admin/payments/sepay', headers=customers[0][1]).status_code == 403
    assert client.get(f'{P}/admin/payments/sepay?environment=sandbox&status=paid', headers=manager).json['total'] == 1


@pytest.mark.parametrize('change,expected', [('amount',200), ('currency',400), ('reference',400), ('pending',503), ('transaction',400)])
def test_mismatched_proof_never_pays(configured, client, customers, products, addresses, manager, monkeypatch, change, expected):
    oid, _, payment, _ = start_order(client, customers[0][1], products, addresses[0], manager)
    data = proof(payment)
    if change == 'amount':
        data['order_amount'] = '1'; data['transactions'][0]['transaction_amount'] = '1'
    elif change == 'currency': data['order_currency'] = 'USD'
    elif change == 'reference': data['order_invoice_number'] = 'different'
    elif change == 'pending': data['order_status'] = 'AUTHENTICATION_NOT_NEEDED'
    elif change == 'transaction': data['transactions'][0]['transaction_currency'] = 'USD'
    event_data = deepcopy(data); event_data['order_invoice_number'] = payment.MaThamChieu
    monkeypatch.setattr(gateway, 'fetch_order', lambda *args: data)
    assert notify(client, configured, event_data).status_code == expected
    assert db.session.get(HoaDonMuaVong, oid).TrangThaiThanhToan is False
    if change == 'amount': assert payment.TrangThai == 'review'


def test_ipn_auth_and_environment_isolation(configured, client, customers, products, addresses, manager, monkeypatch):
    _, _, payment, _ = start_order(client, customers[0][1], products, addresses[0], manager)
    def must_not_fetch(*args): raise AssertionError('Unauthorized IPN must not call provider')
    monkeypatch.setattr(gateway, 'fetch_order', must_not_fetch)
    assert client.post('/api/payments/sepay/ipn', json={}).status_code == 401
    assert client.post('/api/payments/sepay/ipn', json={}, headers={'X-Secret-Key': configured.config['SEPAY_SECRET_KEY']}).status_code == 401
    assert notify(client, configured, proof(payment), prefix='SEPAY_PRODUCTION_').status_code == 403
    assert client.post('/api/payments/sepay/ipn', json={'timestamp': True}, headers={'X-Secret-Key': configured.config['SEPAY_IPN_SECRET_KEY']}).status_code == 400


@pytest.mark.parametrize('cancelled', [True, False])
def test_late_or_extra_capture_requires_review(configured, client, customers, products, addresses, manager, monkeypatch, cancelled):
    oid, _, payment, _ = start_order(client, customers[0][1], products, addresses[0], manager)
    data = proof(payment)
    monkeypatch.setattr(gateway, 'fetch_order', lambda *args: data)
    if cancelled:
        assert client.post(f'{P}/account/orders/{oid}/cancel', headers=customers[0][1]).status_code == 200
    else:
        assert notify(client, configured, data).status_code == 200
        data['transactions'][0]['id'] = str(uuid.uuid4())
    assert notify(client, configured, data).status_code == 200
    assert payment.TrangThai == 'review'
    assert payment.LyDoDoiSoat == ('invoice_cancelled' if cancelled else 'additional_capture')


@pytest.mark.parametrize('locked', [False, True])
def test_renewal_exactly_once_preserves_locks(configured, client, customers, bracelet, manager, monkeypatch, locked):
    headers = customers[0][1]
    bracelet.KhoaBoiQuanLy = locked
    db.session.commit()
    before = bracelet.NgayHetHan.replace(tzinfo=timezone.utc)
    uid = bracelet.MaSuDung
    created = client.post(f'{P}/account/usages/{uid}/renewals', headers=headers,
                          json=request_payload(client, headers, uid, 2)).json
    rid = created['id']; path = f'{P}/account/renewals/{rid}/payment'
    assert client.post(path, headers=headers, json={}).status_code == 200
    payment = db.session.scalar(db.select(ThanhToanSePay).where(ThanhToanSePay.MaGiaHan == rid))
    assert client.post(f'{P}/admin/renewals/{rid}/confirm-payment', headers=manager, json={'paid': True}).status_code == 409
    data = proof(payment); monkeypatch.setattr(gateway, 'fetch_order', lambda *args: data)
    assert notify(client, configured, data).status_code == 200
    assert bracelet.NgayHetHan.replace(tzinfo=timezone.utc) == add_calendar_months(before, 2)
    assert bracelet.KhoaBoiQuanLy == locked
    assert bracelet.ChiaSeCongKhai == (not locked)
    bracelet.ChiaSeCongKhai = False; db.session.commit()
    assert notify(client, configured, data).status_code == 200
    assert bracelet.ChiaSeCongKhai is False
    assert bracelet.NgayHetHan.replace(tzinfo=timezone.utc) == add_calendar_months(before, 2)


def test_reconcile_production_capture_after_gate_disabled(configured, client, customers, products, addresses, manager, monkeypatch):
    configured.config.update(SEPAY_ENV='production', SEPAY_PRODUCTION_ENABLED=True)
    oid, path, payment, _ = start_order(client, customers[0][1], products, addresses[0], manager)
    configured.config.update(SEPAY_ENV='sandbox', SEPAY_PRODUCTION_ENABLED=False)
    data = proof(payment); monkeypatch.setattr(gateway, 'fetch_order', lambda *args: data)
    assert notify(client, configured, data, prefix='SEPAY_PRODUCTION_').status_code == 200
    assert client.post(path + '/reconcile', headers=customers[0][1], json={}).json['status'] == 'paid'
    assert client.get(f'{P}/admin/dashboard', headers=manager).json['revenue'] == payment.SoTien
    data['order_status'] = 'CANCELLED'; data['transactions'][0]['transaction_status'] = 'VOIDED'
    assert notify(client, configured, data, event_type='TRANSACTION_VOID', prefix='SEPAY_PRODUCTION_').status_code == 200
    assert payment.TrangThai == 'review'
    assert db.session.get(HoaDonMuaVong, oid).TrangThaiThanhToan is True
    assert client.get(f'{P}/admin/dashboard', headers=manager).json['revenue'] == 0


def test_failed_commit_and_provider_error_are_retryable(configured, client, customers, products, addresses, manager, monkeypatch):
    oid, path, payment, _ = start_order(client, customers[0][1], products, addresses[0], manager)
    data = proof(payment); monkeypatch.setattr(gateway, 'fetch_order', lambda *args: data)
    def fail(): raise OperationalError('Synthetic', {}, Exception('Synthetic'))
    with monkeypatch.context() as patch:
        patch.setattr(db.session, 'commit', fail)
        assert notify(client, configured, data).status_code == 503
    assert db.session.get(HoaDonMuaVong, oid).TrangThaiThanhToan is False
    assert db.session.scalar(db.select(db.func.count()).select_from(BienNhanSePay)) == 0
    assert client.post(path + '/reconcile', headers=customers[0][1], json={}).json['status'] == 'paid'
    def unavailable(*args): raise gateway.GatewayError('Synthetic provider unavailable')
    monkeypatch.setattr(gateway, 'fetch_order', unavailable)
    assert notify(client, configured, data).status_code == 503


def test_cod_and_disabled_configuration(configured, client, customers, products, addresses):
    headers = customers[0][1]
    oid = place(client, headers, prepare(client, headers, products[:1], addresses[0])).json['id']
    assert client.post(f'{P}/account/orders/{oid}/payment', headers=headers, json={}).status_code == 409
    configured.config['SEPAY_IPN_SECRET_KEY'] = ''
    assert client.get(f'{P}/payments/sepay/status').json['enabled'] is False


@pytest.mark.parametrize('field,value', [('transaction_amount', '1'), ('transaction_status', 'DECLINED'),
                                       ('transaction_type', 'REFUND'), ('transaction_currency', 'USD'),
                                       ('payment_method', 'CARD')])
def test_ipn_body_cannot_override_provider(configured, client, customers, products, addresses, manager, monkeypatch, field, value):
    oid, _, payment, _ = start_order(client, customers[0][1], products, addresses[0], manager)
    data = proof(payment)
    monkeypatch.setattr(gateway, 'fetch_order', lambda *args: data)
    forged = deepcopy(data['transactions'][0]); forged[field] = value
    assert notify(client, configured, data, transaction=forged).status_code == 400
    assert db.session.get(HoaDonMuaVong, oid).TrangThaiThanhToan is False
    assert db.session.scalar(db.select(db.func.count()).select_from(BienNhanSePay)) == 0


def test_reconcile_missing_provider_and_void_before_payment(configured, client, customers, products, addresses, manager, monkeypatch):
    headers = customers[0][1]
    oid, path, payment, _ = start_order(client, headers, products, addresses[0], manager)
    monkeypatch.setattr(gateway, 'fetch_order', lambda *args: None)
    assert client.post(path + '/reconcile', headers=headers, json={}).json['status'] == 'pending'
    assert client.get(f'{P}/account/orders/{oid}?sepay=success', headers=headers).json['paid'] is False
    data = proof(payment, order_status='CANCELLED')
    data['transactions'][0]['transaction_status'] = 'VOIDED'
    monkeypatch.setattr(gateway, 'fetch_order', lambda *args: data)
    assert notify(client, configured, data, event_type='TRANSACTION_VOID').status_code == 200
    assert payment.TrangThai == 'void'
    assert client.post(path, headers=headers, json={}).status_code == 409
    assert db.session.get(HoaDonMuaVong, oid).TrangThaiThanhToan is False


def test_zero_amount_renewal_does_not_create_payment(configured, client, customers, bracelet):
    headers = customers[0][1]
    bracelet.vong.GiaGiaHan = 0; db.session.commit()
    uid = bracelet.MaSuDung
    created = client.post(f'{P}/account/usages/{uid}/renewals', headers=headers,
                          json=request_payload(client, headers, uid)).json
    assert client.post(f"{P}/account/renewals/{created['id']}/payment", headers=headers, json={}).status_code == 409
    assert db.session.scalar(db.select(db.func.count()).select_from(ThanhToanSePay)) == 0
