from datetime import datetime, timezone

import pytest
from sqlalchemy.exc import OperationalError

from app.extensions import db
from app.models import HoaDonMuaVong, SuDungVong
from app.services.usage_service import initial_expiry
from tests.test_customer import customers, products
from tests.test_admin import manager
from tests.test_orders import addresses, prepare, place, PREFIX


def ready_order(client, customers, products, addresses, manager):
    headers = customers[0][1]
    order = place(client, headers, prepare(client, headers, products, addresses[0])).json
    path = f"{PREFIX}/admin/orders/{order['id']}/status"
    assert client.patch(path, headers=manager, json={"status": 1}).status_code == 200
    assert client.patch(path, headers=manager, json={"status": 2, "shipping_fee": 0}).status_code == 200
    return order, path


@pytest.mark.parametrize('start,end', [
    ('2026-12-31T17:45:00+00:00', '2027-02-28T17:45:00+00:00'),
    ('2026-12-30T18:00:00+00:00', '2027-02-27T18:00:00+00:00'),
    ('2027-12-30T18:00:00+00:00', '2028-02-28T18:00:00+00:00'),
    ('2026-11-03T01:02:03+00:00', '2027-01-03T01:02:03+00:00'),
])
def test_initial_term_uses_calendar_months_in_vietnam(start, end):
    assert initial_expiry(datetime.fromisoformat(start)) == datetime.fromisoformat(end)


def test_delivery_allocates_each_unit_once_to_buyer(app, client, customers, products, addresses, manager):
    order, path = ready_order(client, customers, products, addresses, manager)
    assert db.session.scalar(db.select(db.func.count()).select_from(SuDungVong)) == 0
    before = datetime.now(timezone.utc)
    result = client.patch(path, headers=manager, json={"status": 3})
    assert result.status_code == 200 and result.json['paid'] is False
    assert len(result.json['usages']) == 4
    assert len({usage['public_token'] for usage in result.json['usages']}) == 4
    rows = db.session.scalars(db.select(SuDungVong)).all()
    assert len(rows) == order['item_count'] == 4
    for row in rows:
        start = row.NgayBatDau.replace(tzinfo=timezone.utc)
        assert before <= start <= datetime.now(timezone.utc)
        assert row.NgayHetHan.replace(tzinfo=timezone.utc) == initial_expiry(start)
        assert row.MaNguoiDung == customers[0][0]['id']
        assert row.TenNguoiDeo == customers[0][0]['name']
        assert row.MaChiTietHoaDon in {line['id'] for line in result.json['items']}
    assert sorted(row.MaVong for row in rows) == sorted(products * 2)
    assert len({row.Token for row in rows}) == 4
    for paid in (False, False, True, True):
        assert client.patch(path, headers=manager, json={"status": 3, "paid": paid}).status_code == 200
    assert db.session.scalar(db.select(db.func.count()).select_from(SuDungVong)) == 4
    owner = client.get(f'{PREFIX}/account/usages', headers=customers[0][1])
    assert len(owner.json) == 4
    assert all('Token' not in row and 'token' not in row for row in owner.json)
    assert all(row['start_date'].endswith('+00:00') and row['end_date'].endswith('+00:00') for row in owner.json)
    assert client.get(f'{PREFIX}/account/usages', headers=customers[1][1]).json == []
    detail = f"{PREFIX}/account/orders/{order['id']}"
    assert client.get(detail, headers=customers[1][1]).status_code == 404
    assert client.get(detail).status_code == 401
    assert 'usages' not in client.get(f'{PREFIX}/admin/orders', headers=manager).json['items'][0]
    assert client.patch(path, headers=customers[0][1], json={"status": 3}).status_code == 403


def test_failed_delivery_commit_rolls_back_status_and_all_usages(app, client, customers, products, addresses, manager, monkeypatch):
    order, path = ready_order(client, customers, products, addresses, manager)
    def fail():
        raise OperationalError('Synthetic database failure', {}, Exception('Synthetic'))
    with monkeypatch.context() as scoped:
        scoped.setattr(db.session, 'commit', fail)
        assert client.patch(path, headers=manager, json={"status": 3, "paid": True}).status_code == 503
    saved = db.session.get(HoaDonMuaVong, order['id'])
    assert saved.TrangThai == 2 and saved.NgayHoanTat is None and not saved.TrangThaiThanhToan
    assert db.session.scalar(db.select(db.func.count()).select_from(SuDungVong)) == 0
    assert client.patch(path, headers=manager, json={"status": 3, "paid": True}).status_code == 200
    assert db.session.scalar(db.select(db.func.count()).select_from(SuDungVong)) == 4
