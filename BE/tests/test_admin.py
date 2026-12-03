from datetime import datetime, timedelta, timezone
from io import BytesIO

import pytest

from app.extensions import db
from app.models import ChiTietHoaDon, HoaDonGiaHan, HoaDonMuaVong, NguoiDung, SuDungVong, Vong

PREFIX = "/api/v1"


@pytest.fixture
def manager(app, client):
    user = NguoiDung(HoTen="Test Manager", SDT="0900000001", VaiTro=1)
    db.session.add(user)
    db.session.commit()
    result = client.post(f"{PREFIX}/auth/login", json={"phone": user.SDT})
    assert result.status_code == 200
    return {"Authorization": f"Bearer {result.json['token']}"}


def bracelet_payload(**overrides):
    return {"name": "Vòng kiểm thử", "description": "NFC và QR", "price": 250000,
            "renewal_price": 10000, "image_urls": [], **overrides}


def test_login_validation_and_permissions(app, client, manager):
    assert client.get(f"{PREFIX}/admin/users").status_code == 401
    assert client.get(f"{PREFIX}/admin/users", headers={"Authorization": "Bearer invalid"}).status_code == 401
    assert client.post(f"{PREFIX}/auth/login", json={"phone": "bad"}).status_code == 400
    assert client.post(f"{PREFIX}/auth/login", json={"phone": "0900000099"}).json["registration_required"] is True
    created = client.post(f"{PREFIX}/admin/users", headers=manager, json={"name": "Nhân viên", "phone": "0900000002", "role": 0})
    assert created.status_code == 201
    login = client.post(f"{PREFIX}/auth/login", json={"phone": "+84 900000002"})
    staff = {"Authorization": f"Bearer {login.json['token']}"}
    for endpoint in ("users", "bracelets", "dashboard"):
        assert client.get(f"{PREFIX}/admin/{endpoint}", headers=staff).status_code == 403
    uid = created.json["id"]
    assert client.patch(f"{PREFIX}/admin/users/{uid}/lock", headers=manager, json={"locked": True}).status_code == 200
    assert client.get(f"{PREFIX}/auth/me", headers=staff).status_code == 401
    assert client.post(f"{PREFIX}/auth/login", json={"phone": "0900000002"}).status_code == 403


def test_user_crud_and_self_protection(app, client, manager):
    payload = {"name": "Nhân viên mới", "phone": "0900000003", "role": 0, "locked": False}
    created = client.post(f"{PREFIX}/admin/users", headers=manager, json=payload)
    assert created.status_code == 201
    uid = created.json["id"]
    assert client.post(f"{PREFIX}/admin/users", headers=manager, json=payload).status_code == 409
    updated = client.put(f"{PREFIX}/admin/users/{uid}", headers=manager, json={**payload, "name": "Đã sửa"})
    assert updated.json["name"] == "Đã sửa"
    assert client.get(f"{PREFIX}/admin/users?q=000003&role=0&locked=false", headers=manager).json["total"] == 1
    own = client.get(f"{PREFIX}/auth/me", headers=manager).json
    assert client.delete(f"{PREFIX}/admin/users/{own['id']}", headers=manager).status_code == 409
    assert client.patch(f"{PREFIX}/admin/users/{own['id']}/lock", headers=manager, json={"locked": True}).status_code == 409
    assert client.put(f"{PREFIX}/admin/users/{own['id']}", headers=manager, json={**own, "role": 0}).status_code == 409
    assert client.delete(f"{PREFIX}/admin/users/{uid}", headers=manager).status_code == 204


def test_bracelet_gallery_crud(app, client, manager):
    photos = ["https://res.cloudinary.com/demo/image/upload/one.png", "https://res.cloudinary.com/demo/image/upload/two.png"]
    result = client.post(f"{PREFIX}/admin/bracelets", headers=manager, json=bracelet_payload(image_urls=photos))
    assert result.status_code == 201
    bid = result.json["id"]
    assert result.json["image_url"] == photos[0]
    assert len(result.json["images"]) == 2
    updated = client.put(f"{PREFIX}/admin/bracelets/{bid}", headers=manager, json=bracelet_payload(image_urls=photos[::-1]))
    assert updated.json["image_url"] == photos[1]
    updated = client.put(f"{PREFIX}/admin/bracelets/{bid}", headers=manager, json=bracelet_payload(image_urls=[photos[1]]))
    assert len(updated.json["images"]) == 1
    assert client.get(f"{PREFIX}/admin/bracelets?q=NFC", headers=manager).json["total"] == 0
    assert client.get(f"{PREFIX}/admin/bracelets?q=kiểm", headers=manager).json["total"] == 1
    assert client.delete(f"{PREFIX}/admin/bracelets/{bid}", headers=manager).status_code == 204
    assert client.get(f"{PREFIX}/admin/bracelets/{bid}", headers=manager).status_code == 404


@pytest.mark.parametrize("overrides", [{"price": -1}, {"price": True}, {"price": 1.2}, {"name": " "}, {"image_urls": ["javascript:test"]}, {"image_urls": ["https://example.com/a.png"] * 9}])
def test_bracelet_validation(client, manager, overrides):
    assert client.post(f"{PREFIX}/admin/bracelets", headers=manager, json=bracelet_payload(**overrides)).status_code == 400


def test_history_protection_and_paid_revenue(app, client, manager):
    user = NguoiDung(HoTen="History", SDT="0900000004", VaiTro=0)
    bracelet = Vong(TenVong="History", MoTa="Test", Gia=100, GiaGiaHan=10)
    db.session.add_all([user, bracelet])
    db.session.flush()
    now = datetime.now(timezone.utc) - timedelta(minutes=1)
    order = HoaDonMuaVong(MaNguoiDung=user.MaNguoiDung, ThanhTien=100, HinhThucThanhToan="Test", TrangThaiThanhToan=True, NgayTao=now)
    unpaid = HoaDonMuaVong(MaNguoiDung=user.MaNguoiDung, ThanhTien=999, HinhThucThanhToan="Test", TrangThaiThanhToan=False, NgayTao=now)
    usage = SuDungVong(MaNguoiDung=user.MaNguoiDung, MaVong=bracelet.MaVong, TenNguoiDeo="Test")
    db.session.add_all([order, unpaid, usage])
    db.session.flush()
    db.session.add_all([
        ChiTietHoaDon(MaHoaDon=order.MaHoaDon, MaVong=bracelet.MaVong, SoLuong=1, DonGia=100, ThanhTien=100),
        HoaDonGiaHan(MaSuDung=usage.MaSuDung, NgayBatDau=now, NgayHetHan=now + timedelta(days=30), SoThangThanhToan=1, ThanhTien=10, TrangThaiThanhToan=True),
    ])
    db.session.commit()
    assert client.delete(f"{PREFIX}/admin/users/{user.MaNguoiDung}", headers=manager).status_code == 409
    assert client.delete(f"{PREFIX}/admin/bracelets/{bracelet.MaVong}", headers=manager).status_code == 409
    result = client.get(f"{PREFIX}/admin/dashboard", headers=manager)
    assert result.status_code == 200
    assert result.json["revenue"] == 110
    assert sum(row["sales"] + row["renewals"] for row in result.json["monthly"]) == 110


def test_cloudinary_upload_permissions_validation_and_success(client, manager, monkeypatch):
    import cloudinary.uploader
    for key in ("CLOUDINARY_CLOUD_NAME", "CLOUDINARY_API_KEY", "CLOUDINARY_API_SECRET"):
        monkeypatch.setenv(key, "test-placeholder")
    assert client.post(f"{PREFIX}/admin/images").status_code == 401
    assert client.post(f"{PREFIX}/admin/images", headers=manager).status_code == 400
    assert client.post(f"{PREFIX}/admin/images", headers=manager, data={"file": (BytesIO(b"text"), "test.txt")}).status_code == 400
    calls = []
    def upload(content, **options):
        calls.append(options)
        return {"secure_url": "https://res.cloudinary.com/demo/image/upload/test.png"}
    monkeypatch.setattr(cloudinary.uploader, "upload", upload)
    result = client.post(f"{PREFIX}/admin/images", headers=manager, data={"file": (BytesIO(b"mock-image"), "test.png")})
    assert result.status_code == 201
    assert result.json["url"].startswith("https://")
    assert calls[0]["resource_type"] == "image"


def test_seed_manager_is_repeatable(app):
    runner = app.test_cli_runner()
    for _ in range(2):
        result = runner.invoke(args=["seed-manager", "--phone", "0900000010"])
        assert result.exit_code == 0
    assert db.session.scalar(db.select(db.func.count()).select_from(NguoiDung)) == 1
