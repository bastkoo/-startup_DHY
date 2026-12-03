from flask import Blueprint, jsonify

from app.models import HoaDonMuaVong
from app.services.admin_service import body, paginate, save_changes
from app.services.auth_service import require_user
from app.services.transaction_filters import filter_transactions
from app.services.order_service import checkout_preview, create_order, get_order, order_json, order_query, cancel_order, update_order_status

orders_bp = Blueprint("orders", __name__)


@orders_bp.after_request
def no_store(response):
    response.headers["Cache-Control"] = "no-store"
    response.vary.add("Authorization")
    return response


@orders_bp.get("/account/checkout")
@require_user()
def preview():
    return jsonify(checkout_preview())


@orders_bp.get("/account/orders")
@require_user()
def list_orders():
    return jsonify(paginate(filter_transactions(order_query()).order_by(HoaDonMuaVong.MaHoaDon.desc()), lambda order: order_json(order, detail=False)))


@orders_bp.post("/account/orders")
@require_user()
def place_order():
    order, created = create_order(body())
    save_changes()
    return jsonify(order_json(order)), 201 if created else 200


@orders_bp.get("/account/orders/<int:order_id>")
@require_user()
def show_order(order_id):
    return jsonify(order_json(get_order(order_id)))


@orders_bp.post("/account/orders/<int:order_id>/cancel")
@require_user()
def customer_cancel(order_id):
    order = get_order(order_id, lock=True)
    cancel_order(order)
    save_changes()
    return jsonify(order_json(order))


@orders_bp.get("/admin/orders")
@require_user(manager=True)
def admin_orders():
    return jsonify(paginate(filter_transactions(order_query(admin=True)).order_by(HoaDonMuaVong.MaHoaDon.desc()), lambda order: order_json(order, detail=False)))


@orders_bp.get("/admin/orders/<int:order_id>")
@require_user(manager=True)
def admin_show_order(order_id):
    return jsonify(order_json(get_order(order_id, admin=True)))


@orders_bp.patch("/admin/orders/<int:order_id>/status")
@require_user(manager=True)
def admin_status(order_id):
    order = get_order(order_id, admin=True, lock=True)
    update_order_status(order, body())
    save_changes()
    return jsonify(order_json(order))
