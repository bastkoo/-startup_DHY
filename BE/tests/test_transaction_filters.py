from datetime import datetime, timedelta, timezone

import pytest

from app.extensions import db
from app.models import HoaDonMuaVong, ChiTietHoaDon, HoaDonGiaHan, SuDungVong
from tests.test_customer import customers, products
from tests.test_admin import manager
from tests.test_public_bracelets import bracelet

PREFIX = '/api/v1'


def test_order_filters_search_pagination_and_owner_scope(app, client, customers, products, manager):
    for index in range(11):
        row = HoaDonMuaVong(MaNguoiDung=customers[0][0]['id'], TrangThai=0, HinhThucThanhToan='COD',
                            TrangThaiThanhToan=False, ThanhTien=1000, TenNguoiNhan=f'Synthetic Blue {index}', SDTNguoiNhan='0900000080')
        row.chi_tiet = [ChiTietHoaDon(MaVong=products[0], SoLuong=1, DonGia=1000, ThanhTien=1000)]
        db.session.add(row)
    paid = HoaDonMuaVong(MaNguoiDung=customers[0][0]['id'], TrangThai=3, HinhThucThanhToan='COD', TrangThaiThanhToan=True, ThanhTien=2000, TenNguoiNhan='Synthetic Rate%_literal')
    other = HoaDonMuaVong(MaNguoiDung=customers[1][0]['id'], TrangThai=0, HinhThucThanhToan='COD', TrangThaiThanhToan=False, ThanhTien=3000, TenNguoiNhan='Synthetic Other Owner')
    db.session.add_all([paid, other])
    db.session.commit()
    path = f'{PREFIX}/admin/orders'
    result = client.get(path, headers=manager, query_string={'q': 'synthetic blue', 'status': '0', 'payment': 'unpaid', 'page': 2})
    assert result.status_code == 200 and result.json['total'] == 11 and len(result.json['items']) == 1
    assert result.json['items'][0]['recipient_phone'] == '0900000080'
    assert client.get(path, headers=manager, query_string={'q': '%_'}).json['total'] == 1
    assert client.get(path, headers=manager, query_string={'q': f'#{paid.MaHoaDon}'}).json['items'][0]['id'] == paid.MaHoaDon
    assert client.get(path, headers=manager, query_string={'status': '3', 'payment': 'paid'}).json['total'] == 1
    assert client.get(path, headers=manager, query_string={'status': '3', 'payment': 'unpaid'}).json['total'] == 0
    assert client.get(f'{PREFIX}/account/orders', headers=customers[0][1], query_string={'q': 'Other Owner'}).json['total'] == 0
    assert client.get(path, headers=manager, query_string={'q': 'Other Owner'}).json['total'] == 1
    assert client.get(path, headers=customers[0][1]).status_code == 403


def test_renewal_filters_use_actual_payment_and_wearer(app, client, customers, products, bracelet, manager):
    now = datetime.now(timezone.utc)
    for status, paid in [(0, False), (1, True), (4, False)]:
        db.session.add(HoaDonGiaHan(MaSuDung=bracelet.MaSuDung, NgayBatDau=now, NgayHetHan=now + timedelta(days=31),
                                   SoThangThanhToan=1, ThanhTien=1000, DonGia=1000, TrangThai=status, TrangThaiThanhToan=paid))
    db.session.commit()
    path = f'{PREFIX}/admin/renewals'
    for status in ['pending', 'paid', 'cancelled']:
        response = client.get(path, headers=manager, query_string={'q': 'synthetic wearer', 'status': status})
        assert response.status_code == 200 and response.json['total'] == 1
    assert client.get(path, headers=manager, query_string={'q': '0900000011'}).json['total'] == 3
    assert client.get(path, headers=manager, query_string={'q': '%'}).json['total'] == 0
    assert client.get(path, headers=manager, query_string={'status': 'pending', 'payment': 'paid'}).json['total'] == 0
    assert client.get(path, headers=customers[0][1]).status_code == 403


@pytest.mark.parametrize('route', ['admin/orders', 'admin/renewals', 'account/orders'])
def test_transaction_filters_reject_invalid_input(client, manager, route):
    for query in [{'status': 'invalid'}, {'payment': 'invalid'}, {'q': 'x' * 101}]:
        assert client.get(f'{PREFIX}/{route}', headers=manager, query_string=query).status_code == 400
