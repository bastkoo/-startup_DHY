import hashlib
import json
import uuid

from flask import abort, g
from sqlalchemy.orm import selectinload

from app.extensions import db
from app.models import GioHang, ChiTietGioHang, NguoiDung, Vong, DongBoGioHang
from app.services.admin_service import bracelet_json
from app.services.customer_service import integer
from app.services.discount_service import calculate_discount


def get_cart(lock=False, create=False):
    user_id = g.current_user.MaNguoiDung
    if lock:
        db.session.execute(db.select(NguoiDung.MaNguoiDung).where(NguoiDung.MaNguoiDung == user_id).with_for_update())
    cart = db.session.scalar(db.select(GioHang).where(GioHang.MaNguoiDung == user_id))
    if cart is None and create:
        cart = GioHang(MaNguoiDung=user_id)
        db.session.add(cart)
        db.session.flush()
    return cart


def cart_json(cart):
    lines = []
    if cart:
        entries = db.session.scalars(db.select(ChiTietGioHang).where(ChiTietGioHang.MaGioHang == cart.MaGioHang)
                                     .options(selectinload(ChiTietGioHang.vong).selectinload(Vong.danh_sach_anh),
                                              selectinload(ChiTietGioHang.vong).selectinload(Vong.anh_dai_dien))
                                     .order_by(ChiTietGioHang.MaChiTiet)).all()
        lines = [{"product": bracelet_json(line.vong), "quantity": line.SoLuong,
                  "line_total": line.SoLuong * line.vong.Gia} for line in entries]
    quantity = sum(line["quantity"] for line in lines)
    subtotal = sum(line["line_total"] for line in lines)
    return {"items": lines, "quantity": quantity, "subtotal": subtotal, **calculate_discount(quantity, subtotal)}


def set_quantity(product_id, quantity, add=False):
    db.get_or_404(Vong, product_id)
    cart = get_cart(lock=True, create=True)
    line = db.session.scalar(db.select(ChiTietGioHang).where(ChiTietGioHang.MaGioHang == cart.MaGioHang,
                                                          ChiTietGioHang.MaVong == product_id))
    amount = quantity + (line.SoLuong if line and add else 0)
    if amount > 999:
        abort(400, description="Mỗi mẫu vòng có tối đa 999 sản phẩm trong giỏ.")
    if line:
        line.SoLuong = amount
    else:
        if db.session.scalar(db.select(db.func.count()).select_from(ChiTietGioHang)
                             .where(ChiTietGioHang.MaGioHang == cart.MaGioHang)) >= 100:
            abort(400, description="Giỏ hàng có tối đa 100 mẫu vòng.")
        db.session.add(ChiTietGioHang(MaGioHang=cart.MaGioHang, MaVong=product_id, SoLuong=amount))
    return cart


def guest_items(data):
    items = data.get("items")
    if not isinstance(items, list) or len(items) > 100:
        abort(400, description="Giỏ hàng có tối đa 100 mẫu vòng.")
    result, seen = [], set()
    for item in items:
        if not isinstance(item, dict):
            abort(400, description="Sản phẩm trong giỏ hàng không hợp lệ.")
        product_id = integer(item, "product_id", "Mã vòng", 1, 9007199254740991)
        quantity = integer(item, "quantity", "Số lượng")
        if product_id in seen:
            abort(400, description="Các dòng trong giỏ hàng không được trùng mẫu vòng.")
        seen.add(product_id)
        result.append({"product_id": product_id, "quantity": quantity})
    return result


def guest_quote(data):
    items = guest_items(data)
    products = {row.MaVong: row for row in db.session.scalars(db.select(Vong)
                .where(Vong.MaVong.in_([item["product_id"] for item in items]))
                .options(selectinload(Vong.anh_dai_dien), selectinload(Vong.danh_sach_anh)))}
    lines, unavailable = [], []
    for item in items:
        product = products.get(item["product_id"])
        if product is None:
            unavailable.append(item["product_id"])
            lines.append({"product": {"id": item["product_id"], "name": "Mẫu vòng không còn trong danh mục", "price": None, "image_url": ""},
                          "quantity": item["quantity"], "line_total": None, "unavailable": True})
        else:
            lines.append({"product": bracelet_json(product), "quantity": item["quantity"],
                          "line_total": product.Gia * item["quantity"], "unavailable": False})
    subtotal = sum(line["line_total"] for line in lines if not line["unavailable"])
    available_quantity = sum(line["quantity"] for line in lines if not line["unavailable"])
    return {"items": lines, "quantity": sum(item["quantity"] for item in items), "subtotal": subtotal,
            "unavailable_product_ids": unavailable, **calculate_discount(available_quantity, subtotal)}


def merge_guest_cart(data):
    items = guest_items(data)
    try:
        merge_id = str(uuid.UUID(data.get("merge_id", "")))
    except (ValueError, TypeError, AttributeError):
        abort(400, description="Mã đồng bộ giỏ hàng không hợp lệ.")
    fingerprint = hashlib.sha256(json.dumps(sorted(items, key=lambda row: row["product_id"]), sort_keys=True).encode()).hexdigest()
    cart = get_cart(lock=True, create=True)
    receipt = db.session.get(DongBoGioHang, merge_id)
    if receipt:
        if receipt.MaGioHang != cart.MaGioHang or receipt.MaNoiDung != fingerprint:
            abort(409, description="Mã đồng bộ đã được sử dụng cho giỏ hàng khác. Vui lòng kiểm tra lại phiên giỏ hàng.")
        return cart, receipt.SanPhamKhongCon, merge_id
    available_ids = set(db.session.scalars(db.select(Vong.MaVong).where(Vong.MaVong.in_([item["product_id"] for item in items]))))
    missing = [item["product_id"] for item in items if item["product_id"] not in available_ids]
    existing = {row.MaVong: row for row in db.session.scalars(db.select(ChiTietGioHang).where(ChiTietGioHang.MaGioHang == cart.MaGioHang))}
    if len(set(existing) | available_ids) > 100:
        abort(400, description="Sau khi gộp, giỏ hàng vượt quá 100 mẫu vòng. Hãy gỡ bớt sản phẩm và thử lại.")
    updates = []
    for item in items:
        product_id = item["product_id"]
        if product_id not in available_ids:
            continue
        amount = item["quantity"] + (existing[product_id].SoLuong if product_id in existing else 0)
        if amount > 999:
            abort(400, description="Sau khi gộp, một mẫu vòng vượt quá 999 sản phẩm. Hãy giảm số lượng và thử lại.")
        updates.append((product_id, amount))
    # Validate the entire batch before writing; commit lines and receipt together.
    for product_id, amount in updates:
        if product_id in existing:
            existing[product_id].SoLuong = amount
        else:
            db.session.add(ChiTietGioHang(MaGioHang=cart.MaGioHang, MaVong=product_id, SoLuong=amount))
    db.session.add(DongBoGioHang(MaDongBo=merge_id, MaGioHang=cart.MaGioHang, MaNoiDung=fingerprint, SanPhamKhongCon=missing))
    return cart, missing, merge_id
