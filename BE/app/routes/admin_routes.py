from flask import Blueprint, abort, g, jsonify, request
from sqlalchemy.orm import selectinload

from app.extensions import db
from app.models import HinhAnhVong, NguoiDung, Vong
from app.services.admin_service import (
    apply_bracelet, apply_user, body, bracelet_json, find_user_by_phone,
    paginate, phone_number, save_changes, user_json, user_statement,
)
from app.services.auth_service import issue_token, require_user
from app.services.dashboard_service import dashboard_data

admin_bp = Blueprint("admin", __name__)


@admin_bp.post("/auth/login")
def login():
    phone = phone_number(body())
    user = find_user_by_phone(phone)
    if user is None:
        return jsonify({"registration_required": True, "phone": phone})
    if user.DangHoatDong:
        abort(403, description="Tài khoản đã bị khóa. Vui lòng liên hệ quản lý.")
    return jsonify({"token": issue_token(user), "user": user_json(user)})


@admin_bp.get("/auth/me")
@require_user()
def me():
    return jsonify(user_json(g.current_user))


@admin_bp.get("/admin/dashboard")
@require_user(manager=True)
def dashboard():
    return jsonify(dashboard_data())


@admin_bp.get("/admin/bracelets")
@require_user(manager=True)
def bracelets():
    statement = db.select(Vong).options(selectinload(Vong.anh_dai_dien), selectinload(Vong.danh_sach_anh))
    query = request.args.get("q", "").strip()[:255]
    if query:
        statement = statement.where(Vong.TenVong.icontains(query, autoescape=True))
    return jsonify(paginate(statement.order_by(Vong.MaVong.desc()), bracelet_json))


@admin_bp.post("/admin/bracelets")
@require_user(manager=True)
def create_bracelet():
    item = Vong()
    apply_bracelet(item, body())
    save_changes()
    return jsonify(bracelet_json(item)), 201


@admin_bp.get("/admin/bracelets/<int:item_id>")
@require_user(manager=True)
def get_bracelet(item_id):
    return jsonify(bracelet_json(db.get_or_404(Vong, item_id)))


@admin_bp.put("/admin/bracelets/<int:item_id>")
@require_user(manager=True)
def update_bracelet(item_id):
    item = db.get_or_404(Vong, item_id)
    apply_bracelet(item, body())
    save_changes()
    return jsonify(bracelet_json(item))


@admin_bp.delete("/admin/bracelets/<int:item_id>")
@require_user(manager=True)
def delete_bracelet(item_id):
    item = db.get_or_404(Vong, item_id)
    if item.su_dung or item.chi_tiet:
        abort(409, description="Vòng đã có người sử dụng hoặc có trong hóa đơn, không thể xóa.")
    item.anh_dai_dien = None
    db.session.flush()
    for photo in db.session.scalars(db.select(HinhAnhVong).where(HinhAnhVong.MaVong == item_id)):
        db.session.delete(photo)
    db.session.flush()
    db.session.delete(item)
    save_changes()
    return "", 204


@admin_bp.get("/admin/users")
@require_user(manager=True)
def users():
    return jsonify(paginate(user_statement(), user_json))


@admin_bp.post("/admin/users")
@require_user(manager=True)
def create_user():
    user = NguoiDung()
    apply_user(user, body())
    db.session.add(user)
    save_changes()
    return jsonify(user_json(user)), 201


@admin_bp.put("/admin/users/<int:user_id>")
@require_user(manager=True)
def update_user(user_id):
    user = db.get_or_404(NguoiDung, user_id)
    data = body()
    if user_id == g.current_user.MaNguoiDung and (data.get("role", 0) != 1 or data.get("locked", False)):
        abort(409, description="Bạn không thể tự khóa hoặc hạ quyền tài khoản đang đăng nhập.")
    apply_user(user, data)
    save_changes()
    return jsonify(user_json(user))


@admin_bp.patch("/admin/users/<int:user_id>/lock")
@require_user(manager=True)
def lock_user(user_id):
    user = db.get_or_404(NguoiDung, user_id)
    locked = body().get("locked")
    if type(locked) is not bool:
        abort(400, description="Trạng thái khóa phải là true hoặc false.")
    if user_id == g.current_user.MaNguoiDung:
        abort(409, description="Bạn không thể tự khóa tài khoản đang đăng nhập.")
    user.DangHoatDong = locked
    save_changes()
    return jsonify(user_json(user))


@admin_bp.delete("/admin/users/<int:user_id>")
@require_user(manager=True)
def delete_user(user_id):
    user = db.get_or_404(NguoiDung, user_id)
    if user_id == g.current_user.MaNguoiDung:
        abort(409, description="Bạn không thể xóa tài khoản đang đăng nhập.")
    if user.hoa_don or user.su_dung_vong:
        abort(409, description="Tài khoản có hóa đơn hoặc đang sử dụng vòng. Hãy khóa thay vì xóa.")
    for address in user.dia_chi:
        db.session.delete(address)
    db.session.delete(user)
    save_changes()
    return "", 204


@admin_bp.post("/admin/images")
@require_user(manager=True)
def upload_image():
    from app.services.image_service import upload_bracelet_image
    return jsonify(upload_bracelet_image()), 201
