from flask import Blueprint, abort, g, jsonify, request
from sqlalchemy.orm import selectinload

from app.extensions import db
from app.models import NguoiDung, Vong, DiaChi, SuDungVong, ChiTietGioHang, ChuongTrinhGiamGia
from app.services.admin_service import (body, text, phone_number, user_json, bracelet_json, paginate,
                                        save_changes, lock_phone, find_user_by_phone)
from app.services.auth_service import issue_token, require_user
from app.services.customer_service import birth_year, integer, boolean, owned_usage, owned_record
from app.services.cart_service import get_cart, cart_json, set_quantity, guest_quote, merge_guest_cart
from app.services.discount_service import active_programs, discount_json, apply_discount
from app.services import location_service
from app.services.profile_service import section_info, record_json, apply_record
from app.services.profile_images import upload_profile_image

customer_bp = Blueprint("customer", __name__)


@customer_bp.after_request
def protect_private_responses(response):
    if request.path.startswith("/api/v1/account") or request.path.startswith("/api/v1/auth"):
        response.headers["Cache-Control"] = "no-store"
        response.vary.add("Authorization")
    return response


@customer_bp.post("/auth/register")
def register():
    data = body()
    phone = phone_number(data)
    name, year = text(data, "name", "Họ tên"), birth_year(data)
    lock_phone(phone)
    if find_user_by_phone(phone):
        abort(409, description="Số điện thoại đã có tài khoản. Vui lòng quay lại đăng nhập.")
    user = NguoiDung(HoTen=name, SDT=phone, NamSinh=year, VaiTro=0, DangHoatDong=False)
    db.session.add(user)
    save_changes()
    return jsonify({"token": issue_token(user), "user": user_json(user)}), 201


@customer_bp.get("/products")
def products():
    statement = db.select(Vong).options(selectinload(Vong.anh_dai_dien), selectinload(Vong.danh_sach_anh))
    query = request.args.get("q", "").strip()[:255]
    if query:
        statement = statement.where(Vong.TenVong.icontains(query, autoescape=True))
    return jsonify(paginate(statement.order_by(Vong.MaVong.desc()), bracelet_json))


@customer_bp.get("/products/<int:product_id>")
def product(product_id):
    return jsonify(bracelet_json(db.get_or_404(Vong, product_id)))


@customer_bp.get("/promotions")
def public_promotions():
    return jsonify([discount_json(program) for program in active_programs()])


@customer_bp.get("/admin/promotions")
@require_user(manager=True)
def list_promotions():
    statement = db.select(ChuongTrinhGiamGia).options(selectinload(ChuongTrinhGiamGia.chi_tiet)).order_by(ChuongTrinhGiamGia.MaChuongTrinh.desc())
    return jsonify(paginate(statement, discount_json))


@customer_bp.route("/admin/promotions", methods=["POST"])
@customer_bp.route("/admin/promotions/<int:program_id>", methods=["PUT", "DELETE"])
@require_user(manager=True)
def edit_promotion(program_id=None):
    program = db.get_or_404(ChuongTrinhGiamGia, program_id) if program_id else ChuongTrinhGiamGia()
    if request.method == "DELETE":
        db.session.delete(program)
        save_changes()
        return "", 204
    apply_discount(program, body())
    db.session.add(program)
    save_changes()
    return jsonify(discount_json(program)), 201 if request.method == "POST" else 200


@customer_bp.get("/account/cart")
@require_user()
def show_cart():
    return jsonify(cart_json(get_cart()))


@customer_bp.post("/cart/quote")
def quote_guest_cart():
    # Read-only: guest item IDs/quantities are never persisted here.
    return jsonify(guest_quote(body()))


@customer_bp.post("/account/cart/merge")
@require_user()
def merge_cart():
    cart, missing, merge_id = merge_guest_cart(body())
    save_changes()
    return jsonify({"cart": cart_json(cart), "merge_id": merge_id, "skipped_product_ids": missing})


@customer_bp.post("/account/cart/items")
@require_user()
def add_cart_item():
    data = body()
    cart = set_quantity(integer(data, "product_id", "Mã vòng", 1, 9007199254740991), integer(data, "quantity", "Số lượng"), add=True)
    save_changes()
    return jsonify(cart_json(cart))


@customer_bp.route("/account/cart/items/<int:product_id>", methods=["PUT", "DELETE"])
@require_user()
def change_cart_item(product_id):
    if request.method == "PUT":
        cart = set_quantity(product_id, integer(body(), "quantity", "Số lượng"))
    else:
        cart = get_cart(lock=True)
        if cart:
            line = db.session.scalar(db.select(ChiTietGioHang).where(ChiTietGioHang.MaGioHang == cart.MaGioHang, ChiTietGioHang.MaVong == product_id))
            if line:
                db.session.delete(line)
    save_changes()
    return jsonify(cart_json(cart))


@customer_bp.put("/account/profile")
@require_user()
def update_profile():
    data = body()
    g.current_user.HoTen = text(data, "name", "Họ tên")
    g.current_user.NamSinh = birth_year(data)
    save_changes()
    return jsonify(user_json(g.current_user))


@customer_bp.get("/locations/provinces")
def get_provinces():
    return jsonify(location_service.provinces())


@customer_bp.get("/locations/provinces/<int:province_code>/wards")
def get_wards(province_code):
    return jsonify(location_service.wards(province_code))


def address_json(address):
    return {"id": address.MaDiaChi, "province": address.Tinh, "ward": address.Phuong,
            "detail": address.DiaChiCuThe, "is_default": address.LoaiDiaChi}


@customer_bp.get("/account/addresses")
@require_user()
def list_addresses():
    rows = db.session.scalars(db.select(DiaChi).where(DiaChi.MaNguoiDung == g.current_user.MaNguoiDung)
                              .order_by(DiaChi.LoaiDiaChi.desc(), DiaChi.MaDiaChi))
    return jsonify([address_json(row) for row in rows])


@customer_bp.route("/account/addresses", methods=["POST"])
@customer_bp.route("/account/addresses/<int:address_id>", methods=["PUT", "DELETE"])
@require_user()
def edit_address(address_id=None):
    uid = g.current_user.MaNguoiDung
    db.session.execute(db.select(NguoiDung.MaNguoiDung).where(NguoiDung.MaNguoiDung == uid).with_for_update())
    address = db.first_or_404(db.select(DiaChi).where(DiaChi.MaDiaChi == address_id, DiaChi.MaNguoiDung == uid)) if address_id else DiaChi(MaNguoiDung=uid)
    if request.method == "DELETE":
        db.session.delete(address)
        save_changes()
        return "", 204
    data = body()
    province, ward = location_service.resolve_address(integer(data, "province_code", "Mã tỉnh", 1, 999), integer(data, "ward_code", "Mã phường", 1, 999999))
    detail, is_default = text(data, "detail", "Địa chỉ cụ thể"), boolean(data, "is_default")
    if is_default:
        db.session.execute(db.update(DiaChi).where(DiaChi.MaNguoiDung == uid).values(LoaiDiaChi=False))
    address.Tinh, address.Phuong, address.DiaChiCuThe, address.LoaiDiaChi = province, ward, detail, is_default
    db.session.add(address)
    save_changes()
    return jsonify(address_json(address)), 201 if request.method == "POST" else 200


@customer_bp.get("/account/usages")
@require_user()
def list_usages():
    rows = db.session.scalars(db.select(SuDungVong).options(selectinload(SuDungVong.vong))
                              .where(SuDungVong.MaNguoiDung == g.current_user.MaNguoiDung).order_by(SuDungVong.MaSuDung))
    return jsonify([{"id": row.MaSuDung, "wearer_name": row.TenNguoiDeo, "product_name": row.vong.TenVong,
                     "start_date": row.NgayBatDau.isoformat() if row.NgayBatDau else None,
                     "end_date": row.NgayHetHan.isoformat() if row.NgayHetHan else None} for row in rows])


@customer_bp.put("/account/usages/<int:usage_id>")
@require_user()
def edit_usage(usage_id):
    usage = owned_usage(usage_id)
    usage.TenNguoiDeo = text(body(), "wearer_name", "Tên người đeo")
    save_changes()
    return jsonify({"id": usage.MaSuDung, "wearer_name": usage.TenNguoiDeo})


@customer_bp.route("/account/usages/<int:usage_id>/<section>", methods=["GET", "POST"])
@require_user()
def usage_records(usage_id, section):
    owned_usage(usage_id)
    model, key = section_info(section)
    if request.method == "GET":
        return jsonify([record_json(section, row) for row in db.session.scalars(db.select(model).where(model.MaSuDung == usage_id).order_by(getattr(model, key)))])
    record = model(MaSuDung=usage_id)
    apply_record(section, record, body())
    db.session.add(record)
    save_changes()
    return jsonify(record_json(section, record)), 201


@customer_bp.route("/account/usages/<int:usage_id>/<section>/<int:record_id>", methods=["PUT", "DELETE"])
@require_user()
def edit_usage_record(usage_id, section, record_id):
    owned_usage(usage_id)
    model, key = section_info(section)
    record = owned_record(model, getattr(model, key), record_id)
    if record.MaSuDung != usage_id:
        abort(404)
    if request.method == "DELETE":
        db.session.delete(record)
        save_changes()
        return "", 204
    apply_record(section, record, body())
    save_changes()
    return jsonify(record_json(section, record))


@customer_bp.post("/account/usages/<int:usage_id>/images")
@require_user()
def upload_medical_image(usage_id):
    owned_usage(usage_id)
    return jsonify(upload_profile_image(g.current_user.MaNguoiDung, usage_id)), 201
