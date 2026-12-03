import secrets
from datetime import datetime, timedelta, timezone

import pytest

from app.extensions import db
from app.models import SuDungVong, NguoiLienHe, TienSuBenhDiUng, ThuocDangDung, NhomMau
from tests.test_customer import customers, products

PREFIX = '/api/v1'


@pytest.fixture
def bracelet(app, customers, products):
    now = datetime.now(timezone.utc)
    usage = SuDungVong(MaNguoiDung=customers[0][0]['id'], MaVong=products[0], TenNguoiDeo='Synthetic Wearer',
                      Token=secrets.token_urlsafe(32), NgayBatDau=now - timedelta(days=1), NgayHetHan=now + timedelta(days=20))
    db.session.add(usage)
    db.session.flush()
    db.session.add_all([
        NguoiLienHe(MaSuDung=usage.MaSuDung, TenNguoiThan='Synthetic Contact', SDTNguoiThan='0900000081', QuanHe='Test'),
        TienSuBenhDiUng(MaSuDung=usage.MaSuDung, TenBenh='Synthetic Priority', UuTien=True, MoTa='Private description', HinhAnhMinhChung='Private proof'),
        TienSuBenhDiUng(MaSuDung=usage.MaSuDung, TenBenh='Synthetic Private', UuTien=False),
        ThuocDangDung(MaSuDung=usage.MaSuDung, TenThuoc='Synthetic Current', NgayBatDau=now - timedelta(days=1)),
        ThuocDangDung(MaSuDung=usage.MaSuDung, TenThuoc='Synthetic Ended', NgayBatDau=now - timedelta(days=2), NgayKetThuc=now - timedelta(days=1)),
        NhomMau(MaSuDung=usage.MaSuDung, TenNhomMau='O'),
    ])
    db.session.commit()
    return usage


def lookup(client, token):
    return client.post(f'{PREFIX}/public/bracelets/lookup', json={'token': token})


def test_public_sharing_requires_consent_and_returns_only_minimum(app, client, customers, bracelet):
    path = f'{PREFIX}/account/usages/{bracelet.MaSuDung}/sharing'
    assert lookup(client, bracelet.Token).status_code == 404
    assert client.get(path).status_code == 401
    assert client.get(path, headers=customers[1][1]).status_code == 404
    assert client.put(path, headers=customers[0][1], json={'enabled': True}).status_code == 400
    assert client.put(path, headers=customers[0][1], json={'enabled': True, 'consent': True}).status_code == 200
    result = lookup(client, bracelet.Token)
    assert result.status_code == 200 and result.headers['Cache-Control'] == 'no-store, private'
    assert result.headers['Referrer-Policy'] == 'no-referrer'
    assert result.json['wearer_name'] == 'Synthetic Wearer'
    assert len(result.json['contacts']) == 1
    assert result.json['conditions'] == [{'name': 'Synthetic Priority', 'verified': False}]
    assert result.json['medications'] == [{'name': 'Synthetic Current', 'verified': False}]
    assert set(result.json) == {'wearer_name', 'contacts', 'conditions', 'medications', 'blood_groups'}
    encoded = result.get_data(as_text=True)
    for private in ['Private description', 'Private proof', 'Synthetic Private', 'Synthetic Ended', bracelet.Token]:
        assert private not in encoded
    # Public token never authorizes owner operations.
    assert client.put(f'{PREFIX}/account/usages/{bracelet.MaSuDung}', headers={'Authorization': f'Bearer {bracelet.Token}'}, json={'wearer_name': 'bad'}).status_code == 401


def test_rotation_and_disable_revoke_old_links(app, client, customers, bracelet):
    bracelet.ChiaSeCongKhai = True
    db.session.commit()
    old = bracelet.Token
    path = f'{PREFIX}/account/usages/{bracelet.MaSuDung}/sharing'
    assert client.post(path + '/rotate', headers=customers[1][1]).status_code == 404
    rotated = client.post(path + '/rotate', headers=customers[0][1])
    assert rotated.status_code == 200
    new = rotated.json['public_token']
    assert new != old and lookup(client, old).status_code == 404
    assert lookup(client, new).status_code == 200
    assert client.put(path, headers=customers[0][1], json={'enabled': False}).status_code == 200
    assert lookup(client, new).status_code == 404


@pytest.mark.parametrize('case', ['expired', 'future', 'locked', 'inactive', 'undated'])
def test_unavailable_bracelets_never_disclose_profile(app, client, bracelet, case):
    bracelet.ChiaSeCongKhai = True
    now = datetime.now(timezone.utc)
    if case == 'expired': bracelet.NgayHetHan = now - timedelta(seconds=1)
    elif case == 'future': bracelet.NgayBatDau = now + timedelta(days=1)
    elif case == 'locked': bracelet.nguoi_dung.DangHoatDong = True
    elif case == 'inactive': bracelet.TrangThai = 1
    else: bracelet.NgayHetHan = None
    db.session.commit()
    assert lookup(client, bracelet.Token).status_code == 404


def test_lookup_limiter_and_malformed_tokens(client):
    for _ in range(60): assert lookup(client, 'invalid').status_code == 404
    result = lookup(client, 'invalid')
    assert result.status_code == 429 and result.headers['Cache-Control'] == 'no-store, private'
