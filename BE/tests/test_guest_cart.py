import uuid

from app.extensions import db
from app.models import GioHang, DongBoGioHang, Vong
from tests.test_customer import customers, products

PREFIX = "/api/v1"


def batch(items):
    return {"merge_id": str(uuid.uuid4()), "items": [{"product_id": pid, "quantity": quantity} for pid, quantity in items]}


def test_guest_quote_reads_current_price_without_creating_carts(app, client, products):
    result = client.post(f"{PREFIX}/cart/quote", json={"items": [{"product_id": products[0], "quantity": 2, "price": 1}]})
    assert result.status_code == 200
    assert result.json["subtotal"] == 200002
    assert db.session.scalar(db.select(db.func.count()).select_from(GioHang)) == 0
    assert db.session.scalar(db.select(db.func.count()).select_from(DongBoGioHang)) == 0
    assert client.post(f"{PREFIX}/cart/quote", json={"items": []}).json["quantity"] == 0


def test_guest_merge_is_authenticated_atomic_and_repeatable(client, customers, products):
    headers = customers[0][1]
    payload = batch([(products[0], 2), (products[1], 3)])
    assert client.post(f"{PREFIX}/account/cart/merge", json=payload).status_code == 401
    client.post(f"{PREFIX}/account/cart/items", headers=headers, json={"product_id": products[0], "quantity": 4})
    result = client.post(f"{PREFIX}/account/cart/merge", headers=headers, json=payload)
    assert result.status_code == 200
    assert result.json["merge_id"] == payload["merge_id"]
    assert result.json["cart"]["quantity"] == 9
    assert result.json["skipped_product_ids"] == []
    for _ in range(2):
        replay = client.post(f"{PREFIX}/account/cart/merge", headers=headers, json=payload)
        assert replay.json["cart"]["quantity"] == 9
    client.put(f"{PREFIX}/account/cart/items/{products[0]}", headers=headers, json={"quantity": 1})
    assert client.post(f"{PREFIX}/account/cart/merge", headers=headers, json=payload).json["cart"]["quantity"] == 4


def test_merge_nonce_cannot_be_reused_for_another_payload_or_account(client, customers, products):
    first, second = customers[0][1], customers[1][1]
    payload = batch([(products[0], 2)])
    assert client.post(f"{PREFIX}/account/cart/merge", headers=first, json=payload).status_code == 200
    changed = {**payload, "items": [{"product_id": products[0], "quantity": 3}]}
    assert client.post(f"{PREFIX}/account/cart/merge", headers=first, json=changed).status_code == 409
    assert client.post(f"{PREFIX}/account/cart/merge", headers=second, json=payload).status_code == 409
    assert client.get(f"{PREFIX}/account/cart", headers=second).json["quantity"] == 0
    assert client.get(f"{PREFIX}/account/cart", headers=first).json["quantity"] == 2


def test_batch_overflow_rolls_back_entire_merge(app, client, customers, products):
    headers = customers[0][1]
    client.post(f"{PREFIX}/account/cart/items", headers=headers, json={"product_id": products[1], "quantity": 999})
    payload = batch([(products[0], 5), (products[1], 1)])
    assert client.post(f"{PREFIX}/account/cart/merge", headers=headers, json=payload).status_code == 400
    cart = client.get(f"{PREFIX}/account/cart", headers=headers).json
    assert cart["quantity"] == 999 and len(cart["items"]) == 1
    assert db.session.get(DongBoGioHang, payload["merge_id"]) is None


def test_deleted_product_is_reported_and_other_lines_are_merged(app, client, customers, products):
    headers = customers[0][1]
    payload = batch([(products[0], 2), (products[1], 3)])
    db.session.delete(db.session.get(Vong, products[1]))
    db.session.commit()
    quote = client.post(f"{PREFIX}/cart/quote", json=payload).json
    assert quote["unavailable_product_ids"] == [products[1]]
    assert quote["items"][1]["unavailable"] is True
    assert quote["items"][1]["line_total"] is None
    result = client.post(f"{PREFIX}/account/cart/merge", headers=headers, json=payload)
    assert result.status_code == 200
    assert result.json["cart"]["quantity"] == 2
    assert result.json["skipped_product_ids"] == [products[1]]


def test_invalid_guest_payloads_are_rejected(client, customers, products):
    headers = customers[0][1]
    invalid = [None, {}, [{"product_id": products[0], "quantity": 0}], [{"product_id": True, "quantity": 1}],
               [{"product_id": products[0], "quantity": True}], [{"product_id": products[0], "quantity": 1}] * 2]
    for rows in invalid:
        assert client.post(f"{PREFIX}/cart/quote", json={"items": rows}).status_code == 400
        assert client.post(f"{PREFIX}/account/cart/merge", headers=headers, json={"merge_id": str(uuid.uuid4()), "items": rows}).status_code == 400
    assert client.post(f"{PREFIX}/account/cart/merge", headers=headers, json={"merge_id": "invalid", "items": []}).status_code == 400
