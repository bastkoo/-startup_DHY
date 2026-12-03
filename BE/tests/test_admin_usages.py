from datetime import datetime, timedelta, timezone

from sqlalchemy.exc import OperationalError

from app.extensions import db
from app.models import SuDungVong
from tests.test_customer import customers, products
from tests.test_admin import manager
from tests.test_public_bracelets import bracelet, lookup
from tests.test_renewals import request_payload

PREFIX = '/api/v1'


def lock(client, manager, usage_id, locked=True, reason='Synthetic restriction'):
    path = f'{PREFIX}/admin/usages/{usage_id}'
    current = client.get(path, headers=manager)
    assert current.status_code == 200
    return client.put(path, headers=manager, json={'locked': locked, 'reason': reason, 'version': current.json['version']})


def test_admin_lock_blocks_qr_and_user_cannot_override(app, client, customers, bracelet, manager):
    bracelet.ChiaSeCongKhai = True
    db.session.commit()
    token, end = bracelet.Token, bracelet.NgayHetHan
    path = f'{PREFIX}/admin/usages/{bracelet.MaSuDung}'
    assert client.get(path).status_code == 401
    assert client.get(path, headers=customers[0][1]).status_code == 403
    assert client.put(path, headers=customers[0][1], json={'locked': False}).status_code == 403
    assert lookup(client, token).status_code == 200
    locked = lock(client, manager, bracelet.MaSuDung)
    assert locked.status_code == 200 and locked.json['admin_locked'] is True
    assert locked.json['lock_changed_at'] and locked.json['lock_changed_by'] == 'Test Manager'
    assert locked.json['public_accessible'] is False
    assert lookup(client, token).status_code == 404
    sharing = f'{PREFIX}/account/usages/{bracelet.MaSuDung}/sharing'
    assert client.put(sharing, headers=customers[0][1], json={'enabled': True, 'consent': True}).status_code == 409
    assert client.post(sharing + '/rotate', headers=customers[0][1]).status_code == 409
    # Owner may correct private information but cannot change the administrator flag.
    assert client.put(f'{PREFIX}/account/usages/{bracelet.MaSuDung}', headers=customers[0][1], json={'wearer_name': bracelet.TenNguoiDeo, 'admin_locked': False}).status_code == 200
    assert bracelet.KhoaBoiQuanLy is True and lookup(client, token).status_code == 404
    account = client.get(f'{PREFIX}/account/usages', headers=customers[0][1]).json[0]
    assert account['admin_locked'] is True and account['admin_lock_reason'] == 'Synthetic restriction'
    # A user's later decision to stop sharing survives administrator unlock.
    assert client.put(sharing, headers=customers[0][1], json={'enabled': False}).status_code == 200
    assert lock(client, manager, bracelet.MaSuDung, locked=False).status_code == 200
    assert lookup(client, token).status_code == 404
    assert client.put(sharing, headers=customers[0][1], json={'enabled': True, 'consent': True}).status_code == 200
    assert lookup(client, token).status_code == 200
    assert bracelet.Token == token and bracelet.NgayHetHan == end


def test_renewal_does_not_remove_admin_restriction(app, client, customers, bracelet, manager):
    uid, headers = bracelet.MaSuDung, customers[0][1]
    assert lock(client, manager, uid).status_code == 200
    preview = client.get(f'{PREFIX}/account/usages/{uid}/renewal-preview', headers=headers)
    assert preview.json['admin_locked'] is True
    payload = request_payload(client, headers, uid, 1)
    row = client.post(f'{PREFIX}/account/usages/{uid}/renewals', headers=headers, json=payload).json
    paid = client.post(f"{PREFIX}/admin/renewals/{row['id']}/confirm-payment", headers=manager, json={'paid': True})
    assert paid.status_code == 200 and paid.json['paid'] is True
    assert paid.json['admin_locked'] is True and paid.json['sharing_enabled'] is False
    assert bracelet.KhoaBoiQuanLy is True and bracelet.ChiaSeCongKhai is False
    assert lookup(client, bracelet.Token).status_code == 404


def test_unlock_cannot_bypass_expiry(app, client, customers, bracelet, manager):
    assert lock(client, manager, bracelet.MaSuDung).status_code == 200
    bracelet.ChiaSeCongKhai = True
    bracelet.NgayHetHan = datetime.now(timezone.utc) - timedelta(hours=1)
    db.session.commit()
    result = lock(client, manager, bracelet.MaSuDung, locked=False)
    assert result.status_code == 200 and result.json['expired'] is True
    assert result.json['public_accessible'] is False
    assert lookup(client, bracelet.Token).status_code == 404
    assert client.put(f'{PREFIX}/account/usages/{bracelet.MaSuDung}/sharing', headers=customers[0][1], json={'enabled': True, 'consent': True}).status_code == 409


def test_admin_list_filters_and_data_minimization(app, client, customers, products, bracelet, manager):
    now = datetime.now(timezone.utc)
    bracelet.KhoaBoiQuanLy = True
    rows = [
        SuDungVong(MaNguoiDung=customers[0][0]['id'], MaVong=products[0], TenNguoiDeo='Synthetic Soon', NgayBatDau=now - timedelta(days=1), NgayHetHan=now + timedelta(days=5)),
        SuDungVong(MaNguoiDung=customers[1][0]['id'], MaVong=products[0], TenNguoiDeo='Synthetic Expired', NgayBatDau=now - timedelta(days=30), NgayHetHan=now - timedelta(days=1)),
        SuDungVong(MaNguoiDung=customers[0][0]['id'], MaVong=products[0], TenNguoiDeo='Synthetic Undated'),
    ]
    db.session.add_all(rows)
    db.session.commit()
    path = f'{PREFIX}/admin/usages'
    for status in ('admin_locked', 'expired', 'expiring', 'undated'):
        result = client.get(path, headers=manager, query_string={'status': status})
        assert result.status_code == 200 and result.json['total'] == 1
    assert client.get(path, headers=manager, query_string={'user_id': customers[1][0]['id']}).json['total'] == 1
    assert client.get(path, headers=manager, query_string={'q': '0900000011'}).json['total'] == 3
    assert client.get(path, headers=manager, query_string={'q': '%'}).json['total'] == 0
    result = client.get(path, headers=manager, query_string={'q': f'#{bracelet.MaSuDung}'}).json
    assert result['total'] == 1
    assert not {'Token', 'token', 'public_token', 'contacts', 'conditions'} & result['items'][0].keys()
    for query in ({'user_id': '-1'}, {'status': 'unknown'}, {'q': 'x' * 101}):
        assert client.get(path, headers=manager, query_string=query).status_code == 400
    assert client.get(path, headers=customers[0][1]).status_code == 403


def test_lock_requires_reason_and_fresh_version(app, client, bracelet, manager):
    path = f'{PREFIX}/admin/usages/{bracelet.MaSuDung}'
    original = client.get(path, headers=manager).json
    assert client.put(path, headers=manager, json={'locked': True, 'reason': '', 'version': original['version']}).status_code == 400
    result = lock(client, manager, bracelet.MaSuDung)
    assert result.status_code == 200
    assert client.put(path, headers=manager, json={'locked': False, 'version': original['version']}).status_code == 409
    assert bracelet.KhoaBoiQuanLy is True
    assert client.get(f'{PREFIX}/admin/usages/999999', headers=manager).status_code == 404


def test_failed_lock_commit_rolls_back(app, client, bracelet, manager, monkeypatch):
    path = f'{PREFIX}/admin/usages/{bracelet.MaSuDung}'
    original = client.get(path, headers=manager).json
    def fail():
        raise OperationalError('Synthetic failure', {}, Exception('Synthetic'))
    with monkeypatch.context() as scoped:
        scoped.setattr(db.session, 'commit', fail)
        assert client.put(path, headers=manager, json={'locked': True, 'reason': 'Synthetic', 'version': original['version']}).status_code == 503
    assert bracelet.KhoaBoiQuanLy is False and bracelet.LyDoKhoa is None and bracelet.MaNguoiCapNhatKhoa is None
