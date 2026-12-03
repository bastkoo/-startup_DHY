from datetime import datetime, timedelta
from decimal import Decimal
from io import BytesIO

import pytest

from app.extensions import db
from app.models import NguoiDung, Vong, SuDungVong, ChuongTrinhGiamGia, ChiTietGiamGia
from app.services.customer_service import VN_TIMEZONE
from app.services.discount_service import calculate_discount
from tests.test_admin import manager

PREFIX = "/api/v1"


@pytest.fixture
def customers(app, client):
    results = []
    for suffix in (11, 12):
        response = client.post(f"{PREFIX}/auth/register", json={"phone": f"09000000{suffix}", "name": "Test Customer", "birth_year": 2000, "role": 1})
        assert response.status_code == 201
        assert response.json["user"]["role"] == 0
        results.append((response.json["user"], {"Authorization": f"Bearer {response.json['token']}"}))
    return results


@pytest.fixture
def products(app):
    rows = [Vong(TenVong=f"Test Product {index}", MoTa="Synthetic test product", Gia=price, GiaGiaHan=1000) for index, price in enumerate((100001, 200000))]
    db.session.add_all(rows)
    db.session.commit()
    return [row.MaVong for row in rows]


@pytest.fixture
def usage_ids(app, customers, products):
    rows = [SuDungVong(MaNguoiDung=user["id"], MaVong=products[0], TenNguoiDeo="Test Wearer") for user, _ in customers]
    db.session.add_all(rows)
    db.session.commit()
    return [row.MaSuDung for row in rows]


def test_registration_flow_and_validation(app, client):
    phone = "0900000020"
    result = client.post(f"{PREFIX}/auth/login", json={"phone": phone})
    assert result.json == {"registration_required": True, "phone": phone}
    assert "token" not in result.json
    for year in (1899, datetime.now(VN_TIMEZONE).year + 1, True, "2000"):
        assert client.post(f"{PREFIX}/auth/register", json={"phone": phone, "name": "Test", "birth_year": year}).status_code == 400
    result = client.post(f"{PREFIX}/auth/register", json={"phone": phone, "name": "Test", "birth_year": 2000, "role": 1, "locked": True})
    assert result.status_code == 201
    assert result.json["user"]["role"] == 0 and result.json["user"]["locked"] is False
    assert result.json["user"]["birth_year"] == 2000
    assert client.post(f"{PREFIX}/auth/register", json={"phone": phone, "name": "Test", "birth_year": 2000}).status_code == 409
    assert client.post(f"{PREFIX}/auth/login", json={"phone": phone}).json["user"]["birth_year"] == 2000


def test_public_catalog_and_account_no_privilege_escalation(client, customers, products):
    assert client.get(f"{PREFIX}/products").json["total"] == 2
    assert client.get(f"{PREFIX}/products/{products[0]}").status_code == 200
    assert client.get(f"{PREFIX}/account/cart").status_code == 401
    user, headers = customers[0]
    result = client.put(f"{PREFIX}/account/profile", headers=headers, json={"name": "Changed", "birth_year": 2001, "role": 1})
    assert result.json["role"] == 0 and result.json["birth_year"] == 2001
    assert client.get(f"{PREFIX}/admin/promotions", headers=headers).status_code == 403


def test_persistent_cart_isolation_and_current_prices(app, client, customers, products):
    _, first = customers[0]
    _, second = customers[1]
    for _ in range(2):
        result = client.post(f"{PREFIX}/account/cart/items", headers=first, json={"product_id": products[0], "quantity": 2, "price": 1})
        assert result.status_code == 200
    assert result.json["quantity"] == 4
    assert result.json["subtotal"] == 400004
    assert client.get(f"{PREFIX}/account/cart", headers=second).json["quantity"] == 0
    assert client.put(f"{PREFIX}/account/cart/items/{products[0]}", headers=first, json={"quantity": 0}).status_code == 400
    assert client.post(f"{PREFIX}/account/cart/items", headers=first, json={"product_id": products[0], "quantity": 999}).status_code == 400
    db.session.get(Vong, products[0]).Gia = 100
    db.session.commit()
    assert client.get(f"{PREFIX}/account/cart", headers=first).json["total"] == 400
    assert client.delete(f"{PREFIX}/account/cart/items/{products[0]}", headers=second).json["quantity"] == 0
    assert client.get(f"{PREFIX}/account/cart", headers=first).json["quantity"] == 4
    assert client.delete(f"{PREFIX}/account/cart/items/{products[0]}", headers=first).json["quantity"] == 0


def promotion_payload(**overrides):
    today = datetime.now(VN_TIMEZONE).date()
    return {"name": "Test Promotion", "start_date": today.isoformat(), "end_date": today.isoformat(),
            "enabled": True, "tiers": [{"min_quantity": 2, "percent": 5}, {"min_quantity": 4, "percent": 10}], **overrides}


def test_discount_admin_crud_and_cart_best_tier(app, client, manager, customers, products):
    first = client.post(f"{PREFIX}/admin/promotions", headers=manager, json=promotion_payload())
    assert first.status_code == 201
    pid = first.json["id"]
    assert len(client.get(f"{PREFIX}/promotions").json) == 1
    second = client.post(f"{PREFIX}/admin/promotions", headers=manager, json=promotion_payload(tiers=[{"min_quantity": 3, "percent": 7.5}]))
    assert second.status_code == 201
    headers = customers[0][1]
    client.post(f"{PREFIX}/account/cart/items", headers=headers, json={"product_id": products[0], "quantity": 2})
    result = client.post(f"{PREFIX}/account/cart/items", headers=headers, json={"product_id": products[1], "quantity": 2})
    assert result.json["discount_percent"] == 10
    assert result.json["subtotal"] == 600002
    assert result.json["discount_amount"] == 60000
    updated = client.put(f"{PREFIX}/admin/promotions/{pid}", headers=manager, json=promotion_payload(tiers=[{"min_quantity": 2, "percent": 20}]))
    assert updated.status_code == 200
    assert client.get(f"{PREFIX}/account/cart", headers=headers).json["discount_percent"] == 20
    assert client.delete(f"{PREFIX}/admin/promotions/{pid}", headers=manager).status_code == 204
    assert client.get(f"{PREFIX}/account/cart", headers=headers).json["discount_percent"] == 7.5


@pytest.mark.parametrize("data", [
    {"end_date": "2000-01-01"}, {"tiers": []},
    {"tiers": [{"min_quantity": 0, "percent": 1}]},
    {"tiers": [{"min_quantity": 2, "percent": 101}]},
    {"tiers": [{"min_quantity": 2, "percent": 5.001}]},
    {"tiers": [{"min_quantity": 2, "percent": 5}, {"min_quantity": 2, "percent": 10}]},
])
def test_invalid_discounts(client, manager, data):
    assert client.post(f"{PREFIX}/admin/promotions", headers=manager, json=promotion_payload(**data)).status_code == 400


def test_expired_future_disabled_discounts_not_applied(app):
    today = datetime.now(VN_TIMEZONE).date()
    for start, end, enabled in ((-4, -1, True), (1, 4, True), (-1, 1, False)):
        db.session.add(ChuongTrinhGiamGia(TenChuongTrinh="Test", NgayBatDau=today + timedelta(days=start), NgayKetThuc=today + timedelta(days=end), DangApDung=enabled,
                                         chi_tiet=[ChiTietGiamGia(SoLuongToiThieu=1, PhanTramGiam=Decimal(99))]))
    db.session.commit()
    assert calculate_discount(20, 100000)["discount_amount"] == 0


def test_addresses_validate_provider_and_ownership(client, customers, monkeypatch):
    from app.services import location_service
    monkeypatch.setattr(location_service, "provinces", lambda: [{"code": 1, "name": "Test Province"}])
    monkeypatch.setattr(location_service, "wards", lambda code: [{"code": 10, "name": "Test Ward"}])
    first, second = customers[0][1], customers[1][1]
    assert client.get(f"{PREFIX}/locations/provinces").json[0]["code"] == 1
    payload = {"province_code": 1, "ward_code": 10, "detail": "Test Address", "is_default": True}
    created = client.post(f"{PREFIX}/account/addresses", headers=first, json=payload)
    assert created.status_code == 201
    aid = created.json["id"]
    assert client.get(f"{PREFIX}/account/addresses", headers=second).json == []
    assert client.put(f"{PREFIX}/account/addresses/{aid}", headers=second, json=payload).status_code == 404
    assert client.delete(f"{PREFIX}/account/addresses/{aid}", headers=second).status_code == 404
    assert client.post(f"{PREFIX}/account/addresses", headers=first, json={**payload, "ward_code": 99}).status_code == 400
    client.post(f"{PREFIX}/account/addresses", headers=first, json=payload)
    assert sum(row["is_default"] for row in client.get(f"{PREFIX}/account/addresses", headers=first).json) == 1
    assert client.delete(f"{PREFIX}/account/addresses/{aid}", headers=first).status_code == 204


@pytest.mark.parametrize("section,payload", [
    ("contacts", {"name": "Synthetic Contact", "phone": "0900000090", "relationship": "Test"}),
    ("conditions", {"name": "Synthetic Entry", "description": "Synthetic fixture", "priority": True}),
    ("medications", {"name": "Synthetic Entry", "start_date": "2026-01-01", "end_date": "2026-02-01"}),
    ("blood-groups", {"name": "O+"}),
])
def test_profile_sections_are_owned_by_usage(client, customers, usage_ids, section, payload):
    first, second = customers[0][1], customers[1][1]
    path = f"{PREFIX}/account/usages/{usage_ids[0]}/{section}"
    assert client.get(path, headers=second).status_code == 404
    assert client.post(path, headers=second, json=payload).status_code == 404
    created = client.post(path, headers=first, json={**payload, "verified": True})
    assert created.status_code == 201
    assert "Token" not in created.get_data(as_text=True)
    if section != "contacts":
        assert created.json["verified"] is False
    rid = created.json["id"]
    assert client.put(f"{path}/{rid}", headers=second, json=payload).status_code == 404
    wrong_usage = f"{PREFIX}/account/usages/{usage_ids[1]}/{section}/{rid}"
    assert client.put(wrong_usage, headers=second, json=payload).status_code == 404
    assert client.put(f"{path}/{rid}", headers=first, json=payload).status_code == 200
    assert client.delete(f"{path}/{rid}", headers=first).status_code == 204


def test_private_cloudinary_images_namespace_and_access(client, customers, usage_ids, monkeypatch):
    import cloudinary.uploader
    import cloudinary.utils
    for key in ("CLOUDINARY_CLOUD_NAME", "CLOUDINARY_API_KEY", "CLOUDINARY_API_SECRET"):
        monkeypatch.setenv(key, "test-placeholder")
    captured = []
    def upload(content, **options):
        captured.append(options)
        return {"public_id": options["public_id"], "format": "png"}
    monkeypatch.setattr(cloudinary.uploader, "upload", upload)
    monkeypatch.setattr(cloudinary.utils, "private_download_url", lambda *args, **kwargs: "https://example.com/private-test-preview")
    first, second = customers[0][1], customers[1][1]
    path = f"{PREFIX}/account/usages/{usage_ids[0]}"
    assert client.post(f"{path}/images", headers=second).status_code == 404
    result = client.post(f"{path}/images", headers=first, data={"file": (BytesIO(b"synthetic-image"), "test.png")})
    assert result.status_code == 201
    assert captured[0]["type"] == "authenticated"
    payload = {"name": "O+", "image_ref": result.json["reference"]}
    created = client.post(f"{path}/blood-groups", headers=first, json=payload)
    assert created.status_code == 201 and created.headers["Cache-Control"] == "no-store"
    other = f"{PREFIX}/account/usages/{usage_ids[1]}/blood-groups"
    assert client.post(other, headers=second, json=payload).status_code == 400
    assert client.post(f"{path}/blood-groups", headers=first, json={"name": "O+", "image_ref": "https://example.com/public.png"}).status_code == 400
