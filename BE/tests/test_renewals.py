import uuid
from datetime import datetime, timezone, timedelta

from sqlalchemy.exc import OperationalError

from app.extensions import db
from app.models import HoaDonGiaHan
from app.services.usage_service import add_calendar_months
from tests.test_public_bracelets import bracelet, lookup
from tests.test_customer import customers, products
from tests.test_admin import manager

PREFIX = '/api/v1'


def request_payload(client, headers, usage_id, months=2):
    quote = client.get(f'{PREFIX}/account/usages/{usage_id}/renewal-preview?months={months}', headers=headers)
    assert quote.status_code == 200
    return {'months': months, 'quote_id': quote.json['quote_id'], 'request_id': str(uuid.uuid4()), 'consent': True}


def test_sharing_is_the_only_owner_link_control(app, client, customers, bracelet):
    path = f'{PREFIX}/account/usages/{bracelet.MaSuDung}/sharing'
    token = bracelet.Token
    assert lookup(client, token).status_code == 404
    assert client.put(path, json={'enabled': True, 'consent': True}).status_code == 401
    assert client.put(path, headers=customers[1][1], json={'enabled': True, 'consent': True}).status_code == 404
    assert client.put(path, headers=customers[0][1], json={'enabled': True}).status_code == 400
    assert client.put(path, headers=customers[0][1], json={'enabled': True, 'consent': True}).status_code == 200
    assert lookup(client, token).status_code == 200
    assert client.put(path, headers=customers[0][1], json={'enabled': False, 'locked': False}).status_code == 200
    assert lookup(client, token).status_code == 404
    assert client.put(path, headers=customers[0][1], json={'enabled': True, 'consent': True}).status_code == 200
    assert lookup(client, token).status_code == 200 and bracelet.Token == token
    assert client.put(f'{PREFIX}/account/usages/{bracelet.MaSuDung}/lock', headers=customers[0][1], json={'locked': True}).status_code in (404, 405)
    assert lookup(client, token).status_code == 200
    bracelet.NgayHetHan = bracelet.NgayBatDau
    db.session.commit()
    assert lookup(client, token).status_code == 404

def test_renewal_price_quote_pending_and_idempotency(app, client, customers, bracelet):
    headers = customers[0][1]
    uid = bracelet.MaSuDung
    before = bracelet.NgayHetHan
    payload = request_payload(client, headers, uid, 3)
    path = f'{PREFIX}/account/usages/{uid}/renewals'
    created = client.post(path, headers=headers, json={**payload, 'paid': True, 'total': 1})
    assert created.status_code == 201
    assert created.json['total'] == 3000 and created.json['unit_price'] == 1000
    assert created.json['paid'] is False and created.json['status'] == 0
    assert bracelet.NgayHetHan == before
    retry = client.post(path, headers=headers, json=payload)
    assert retry.status_code == 200 and retry.json['id'] == created.json['id']
    assert db.session.scalar(db.select(db.func.count()).select_from(HoaDonGiaHan)) == 1
    assert client.post(path, headers=headers, json={**payload, 'months': 1}).status_code == 409
    assert client.get(f"{PREFIX}/account/renewals/{created.json['id']}", headers=customers[1][1]).status_code == 404
    assert client.post(path, headers=customers[1][1], json=payload).status_code == 404


def test_payment_extends_existing_expiry_once_and_reopens_sharing(app, client, customers, bracelet, manager):
    headers = customers[0][1]
    db.session.commit()
    uid = bracelet.MaSuDung
    before = bracelet.NgayHetHan.replace(tzinfo=timezone.utc)
    payload = request_payload(client, headers, uid)
    created = client.post(f'{PREFIX}/account/usages/{uid}/renewals', headers=headers, json=payload).json
    path = f"{PREFIX}/admin/renewals/{created['id']}/confirm-payment"
    assert client.post(path, headers=headers, json={'paid': True}).status_code == 403
    assert client.post(path, headers=manager, json={'paid': False}).status_code == 400
    paid = client.post(path, headers=manager, json={'paid': True})
    assert paid.status_code == 200 and paid.json['paid'] is True
    assert bracelet.NgayHetHan.replace(tzinfo=timezone.utc) == add_calendar_months(before, 2)
    assert bracelet.ChiaSeCongKhai is True
    assert client.post(path, headers=manager, json={'paid': True}).json['end_date'] == paid.json['end_date']
    assert bracelet.NgayHetHan.replace(tzinfo=timezone.utc) == add_calendar_months(before, 2)
    dashboard = client.get(f'{PREFIX}/admin/dashboard', headers=manager).json
    assert dashboard['revenue'] == 2000 and dashboard['month_revenue'] == 2000
    # Retrying an already paid invoice must not undo a later voluntary lock.
    assert client.put(f'{PREFIX}/account/usages/{uid}/sharing', headers=headers, json={'enabled': False}).status_code == 200
    assert client.post(path, headers=manager, json={'paid': True}).status_code == 200
    assert bracelet.ChiaSeCongKhai is False


def test_multiple_pending_renewals_add_to_latest_end_date(app, client, customers, bracelet, manager):
    headers = customers[0][1]
    uid = bracelet.MaSuDung
    before = bracelet.NgayHetHan.replace(tzinfo=timezone.utc)
    ids = []
    for _ in range(2):
        payload = request_payload(client, headers, uid, 1)
        row = client.post(f'{PREFIX}/account/usages/{uid}/renewals', headers=headers, json=payload).json
        ids.append(row['id'])
    for rid in ids:
        assert client.post(f'{PREFIX}/admin/renewals/{rid}/confirm-payment', headers=manager, json={'paid': True}).status_code == 200
    assert bracelet.NgayHetHan.replace(tzinfo=timezone.utc) == add_calendar_months(add_calendar_months(before, 1), 1)


def test_stale_quote_and_invalid_months_do_not_extend(app, client, customers, bracelet):
    headers = customers[0][1]
    uid = bracelet.MaSuDung
    payload = request_payload(client, headers, uid)
    bracelet.vong.GiaGiaHan = 2000
    db.session.commit()
    assert client.post(f'{PREFIX}/account/usages/{uid}/renewals', headers=headers, json=payload).status_code == 409
    for value in ('0', '37', '-1', '1.5', 'x', '9' * 100):
        assert client.get(f'{PREFIX}/account/usages/{uid}/renewal-preview?months={value}', headers=headers).status_code == 400
    assert client.get(f'{PREFIX}/account/usages/{uid}/renewal-preview', headers=customers[1][1]).status_code == 404
    bracelet.NgayHetHan = None
    db.session.commit()
    assert client.get(f'{PREFIX}/account/usages/{uid}/renewal-preview', headers=headers).status_code == 409


def test_payment_commit_failure_rolls_back_extension(app, client, customers, bracelet, manager, monkeypatch):
    headers = customers[0][1]
    uid = bracelet.MaSuDung
    before = bracelet.NgayHetHan
    payload = request_payload(client, headers, uid)
    rid = client.post(f'{PREFIX}/account/usages/{uid}/renewals', headers=headers, json=payload).json['id']
    path = f'{PREFIX}/admin/renewals/{rid}/confirm-payment'
    def fail():
        raise OperationalError('Synthetic database failure', {}, Exception('Synthetic'))
    with monkeypatch.context() as scoped:
        scoped.setattr(db.session, 'commit', fail)
        assert client.post(path, headers=manager, json={'paid': True}).status_code == 503
    assert bracelet.NgayHetHan == before
    assert db.session.get(HoaDonGiaHan, rid).TrangThaiThanhToan is False
    assert bracelet.ChiaSeCongKhai is False
    assert client.post(path, headers=manager, json={'paid': True}).status_code == 200


def test_expired_bracelet_adds_to_existing_end_without_resetting_start(app, client, customers, bracelet, manager):
    before = datetime.now(timezone.utc) - timedelta(days=5)
    bracelet.NgayBatDau = before - timedelta(days=60)
    bracelet.NgayHetHan = before
    db.session.commit()
    start = bracelet.NgayBatDau
    uid = bracelet.MaSuDung
    payload = request_payload(client, customers[0][1], uid, 1)
    row = client.post(f'{PREFIX}/account/usages/{uid}/renewals', headers=customers[0][1], json=payload).json
    assert client.post(f"{PREFIX}/admin/renewals/{row['id']}/confirm-payment", headers=manager, json={'paid': True}).status_code == 200
    assert bracelet.NgayHetHan.replace(tzinfo=timezone.utc) == add_calendar_months(before, 1)
    assert bracelet.NgayBatDau == start
    assert bracelet.ChiaSeCongKhai is True


def test_expired_usage_is_renewal_only_and_cannot_self_unlock(app, client, customers, bracelet, manager):
    bracelet.NgayHetHan = datetime.now(timezone.utc) - timedelta(hours=1)
    bracelet.ChiaSeCongKhai = True
    db.session.commit()
    headers = customers[0][1]
    uid = bracelet.MaSuDung
    token = bracelet.Token
    path = f'{PREFIX}/account/usages/{uid}'
    assert client.get(f'{PREFIX}/account/usages', headers=headers).json[0]['expired'] is True
    assert lookup(client, token).status_code == 404
    assert client.get(path + '/sharing', headers=headers).status_code == 409
    assert client.put(path + '/sharing', headers=headers, json={'enabled': True, 'consent': True}).status_code == 409
    assert client.post(path + '/sharing/rotate', headers=headers).status_code == 409
    assert client.put(path, headers=headers, json={'wearer_name': 'Synthetic Change', 'end_date': '2099-01-01'}).status_code == 409
    assert client.get(path + '/contacts', headers=headers).status_code == 409
    assert client.post(path + '/contacts', headers=headers, json={}).status_code == 409
    assert client.put(path + '/contacts/1', headers=headers, json={}).status_code == 409
    assert client.delete(path + '/contacts/1', headers=headers).status_code == 409
    assert client.post(path + '/images', headers=headers).status_code == 409
    payload = request_payload(client, headers, uid)
    assert client.post(path + '/renewals', headers=headers, json={**payload, 'consent': False}).status_code == 400
    row = client.post(path + '/renewals', headers=headers, json=payload).json
    assert lookup(client, token).status_code == 404
    assert client.post(f"{PREFIX}/admin/renewals/{row['id']}/confirm-payment", headers=manager, json={'paid': True}).status_code == 200
    assert lookup(client, token).status_code == 200
    assert client.get(path + '/sharing', headers=headers).status_code == 200
    assert client.put(path + '/sharing', headers=headers, json={'enabled': False}).status_code == 200
    assert lookup(client, token).status_code == 404
    assert client.put(path + '/sharing', headers=headers, json={'enabled': True, 'consent': True}).status_code == 200
    assert lookup(client, token).status_code == 200
