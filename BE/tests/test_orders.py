import uuid
from datetime import datetime, timedelta
from decimal import Decimal

import pytest
from sqlalchemy.exc import OperationalError

from app.extensions import db
from app.models import DiaChi, HoaDonMuaVong, Vong, ChuongTrinhGiamGia, ChiTietGiamGia
from app.services.customer_service import VN_TIMEZONE
from tests.test_customer import customers, products
from tests.test_admin import manager

PREFIX = "/api/v1"


@pytest.fixture
def addresses(app, customers):
    rows = [DiaChi(MaNguoiDung=user["id"], Tinh="Test Province", Phuong="Test Ward", DiaChiCuThe="Test Address", LoaiDiaChi=True) for user, _ in customers]
    db.session.add_all(rows)
    db.session.commit()
    return [row.MaDiaChi for row in rows]


def prepare(client, headers, products, address_id):
    for pid in products:
        assert client.post(f"{PREFIX}/account/cart/items", headers=headers, json={"product_id": pid, "quantity": 2}).status_code == 200
    preview = client.get(f"{PREFIX}/account/checkout", headers=headers)
    assert preview.status_code == 200
    return {"address_id": address_id, "recipient_name": "Synthetic Recipient", "recipient_phone": "0900000080",
            "note": "Synthetic delivery note", "payment_method": "cod", "quote_id": preview.json["quote_id"], "request_id": str(uuid.uuid4())}


def place(client, headers, payload):
    return client.post(f"{PREFIX}/account/orders", headers=headers, json=payload)


def test_checkout_creates_unpaid_order_and_immutable_snapshots(app, client, customers, products, addresses):
    headers = customers[0][1]
    payload = prepare(client, headers, products, addresses[0])
    result = place(client, headers, {**payload, "total": 1, "paid": True})
    assert result.status_code == 201
    order = result.json
    assert order["status"] == 0 and order["paid"] is False
    assert order["payment_method"] == "cod" and order["shipping_fee"] is None
    assert order["total"] == 600002 and order["subtotal"] == 600002
    assert order["note"] == payload["note"] and order["recipient_name"] == payload["recipient_name"]
    assert order["tracking"]["steps"][0]["state"] == "current"
    assert client.get(f"{PREFIX}/account/cart", headers=headers).json["quantity"] == 0
    original_name = order["items"][0]["name"]
    original_address = order["address"]
    db.session.get(Vong, products[0]).Gia = 9
    db.session.get(Vong, products[0]).TenVong = "Changed Product"
    address = db.session.get(DiaChi, addresses[0])
    address.DiaChiCuThe = "Changed Address"
    db.session.commit()
    fetched = client.get(f"{PREFIX}/account/orders/{order['id']}", headers=headers).json
    assert fetched["items"][0]["name"] == original_name
    assert fetched["address"] == original_address
    assert fetched["items"][0]["price"] == 100001
    assert fetched["total"] == 600002
    assert result.headers["Cache-Control"] == "no-store"


def test_checkout_retries_do_not_create_duplicate_orders(app, client, customers, products, addresses):
    headers = customers[0][1]
    payload = prepare(client, headers, products[:1], addresses[0])
    first = place(client, headers, payload)
    again = place(client, headers, payload)
    assert first.status_code == 201 and again.status_code == 200
    assert first.json["id"] == again.json["id"]
    assert db.session.scalar(db.select(db.func.count()).select_from(HoaDonMuaVong)) == 1
    assert place(client, headers, {**payload, "note": "Changed"}).status_code == 409


def test_customer_cannot_access_or_cancel_another_order(client, customers, products, addresses):
    first, second = customers[0][1], customers[1][1]
    payload = prepare(client, first, products[:1], addresses[0])
    created = place(client, first, payload).json
    oid = created["id"]
    assert client.get(f"{PREFIX}/account/orders/{oid}", headers=second).status_code == 404
    assert client.post(f"{PREFIX}/account/orders/{oid}/cancel", headers=second).status_code == 404
    assert client.get(f"{PREFIX}/account/orders", headers=second).json["total"] == 0
    assert place(client, second, payload).status_code == 409
    assert client.get(f"{PREFIX}/account/orders/{oid}").status_code == 401
    assert client.get(f"{PREFIX}/admin/orders", headers=first).status_code == 403


def test_checkout_rejects_foreign_address_qr_or_changed_quote_without_clearing_cart(app, client, customers, products, addresses):
    headers = customers[0][1]
    payload = prepare(client, headers, products[:1], addresses[0])
    assert place(client, headers, {**payload, "address_id": addresses[1]}).status_code == 404
    assert place(client, headers, {**payload, "payment_method": "qr"}).status_code == 400
    assert client.get(f"{PREFIX}/account/cart", headers=headers).json["quantity"] == 2
    db.session.get(Vong, products[0]).Gia += 100
    db.session.commit()
    assert place(client, headers, payload).status_code == 409
    assert client.get(f"{PREFIX}/account/cart", headers=headers).json["quantity"] == 2
    assert db.session.scalar(db.select(db.func.count()).select_from(HoaDonMuaVong)) == 0


def test_discount_snapshot_and_cancellation_rules(app, client, manager, customers, products, addresses):
    today = datetime.now(VN_TIMEZONE).date()
    db.session.add(ChuongTrinhGiamGia(TenChuongTrinh="Test Discount", NgayBatDau=today, NgayKetThuc=today + timedelta(days=1), DangApDung=True,
                                     chi_tiet=[ChiTietGiamGia(SoLuongToiThieu=2, PhanTramGiam=Decimal(10))]))
    db.session.commit()
    headers = customers[0][1]
    payload = prepare(client, headers, products[:1], addresses[0])
    order = place(client, headers, payload).json
    assert order["subtotal"] == 200002 and order["discount_amount"] == 20000 and order["total"] == 180002
    oid = order["id"]
    assert client.patch(f"{PREFIX}/admin/orders/{oid}/status", headers=manager, json={"status": 1}).status_code == 200
    cancelled = client.post(f"{PREFIX}/account/orders/{oid}/cancel", headers=headers)
    assert cancelled.status_code == 200
    assert cancelled.json["status"] == 4 and cancelled.json["cancelled_at"]
    assert cancelled.json["can_cancel"] is False and cancelled.json["tracking"]["stopped"] is True
    assert client.post(f"{PREFIX}/account/orders/{oid}/cancel", headers=headers).status_code == 200
    assert client.patch(f"{PREFIX}/admin/orders/{oid}/status", headers=manager, json={"status": 2, "shipping_fee": 0}).status_code == 409


def test_status_shipping_payment_and_no_cancel_after_dispatch(app, client, manager, customers, products, addresses):
    headers = customers[0][1]
    payload = prepare(client, headers, products[:1], addresses[0])
    order = place(client, headers, payload).json
    oid = order["id"]
    path = f"{PREFIX}/admin/orders/{oid}/status"
    assert client.patch(path, headers=manager, json={"status": 3}).status_code == 409
    assert client.patch(path, headers=manager, json={"status": 1, "paid": True}).status_code == 400
    assert client.patch(path, headers=manager, json={"status": 1}).status_code == 200
    assert client.patch(path, headers=manager, json={"status": 2}).status_code == 400
    shipped = client.patch(path, headers=manager, json={"status": 2, "shipping_fee": 20000})
    assert shipped.status_code == 200 and shipped.json["total"] == order["total"] + 20000
    assert shipped.json["tracking"]["current_index"] == 2
    assert client.post(f"{PREFIX}/account/orders/{oid}/cancel", headers=headers).status_code == 409
    delivered = client.patch(path, headers=manager, json={"status": 3})
    assert delivered.status_code == 200 and delivered.json["paid"] is False
    assert all(step["state"] == "complete" for step in delivered.json["tracking"]["steps"])
    paid = client.patch(path, headers=manager, json={"status": 3, "paid": True})
    assert paid.status_code == 200 and paid.json["paid"] is True
    assert client.get(f"{PREFIX}/admin/dashboard", headers=manager).json["revenue"] == paid.json["total"]


def test_failed_commit_keeps_cart_and_does_not_leave_order(app, client, customers, products, addresses, monkeypatch):
    headers = customers[0][1]
    payload = prepare(client, headers, products[:1], addresses[0])
    def fail():
        raise OperationalError("Synthetic database failure", {}, Exception("Synthetic"))
    with monkeypatch.context() as scoped:
        scoped.setattr(db.session, "commit", fail)
        assert place(client, headers, payload).status_code == 503
    assert client.get(f"{PREFIX}/account/cart", headers=headers).json["quantity"] == 2
    assert db.session.scalar(db.select(db.func.count()).select_from(HoaDonMuaVong)) == 0


def test_checkout_empty_cart_or_missing_fields_does_not_create_order(client, customers, products, addresses):
    headers = customers[0][1]
    assert client.get(f"{PREFIX}/account/checkout").status_code == 401
    preview = client.get(f"{PREFIX}/account/checkout", headers=headers).json
    payload = {"address_id": addresses[0], "recipient_name": "Synthetic", "recipient_phone": "0900000080", "note": "", "payment_method": "cod", "quote_id": preview["quote_id"], "request_id": str(uuid.uuid4())}
    assert place(client, headers, payload).status_code == 409
    assert place(client, headers, {**payload, "recipient_phone": "bad"}).status_code == 400
    assert place(client, headers, {**payload, "request_id": "bad"}).status_code == 400
