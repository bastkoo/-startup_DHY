import re
from urllib.parse import urlsplit

from flask import abort, request
from sqlalchemy import or_
from sqlalchemy.exc import IntegrityError

from app.extensions import db
from app.models import HinhAnhVong, NguoiDung, Vong


def body():
    data = request.get_json(silent=True)
    if not isinstance(data, dict):
        abort(400, description="Nội dung yêu cầu phải là đối tượng JSON.")
    return data


def text(data, key, label, limit=255):
    value = data.get(key)
    if not isinstance(value, str) or not value.strip() or len(value.strip()) > limit:
        abort(400, description=f"{label} phải có từ 1 đến {limit} ký tự.")
    return value.strip()


def phone_number(data):
    value = text(data, "phone", "Số điện thoại", 20)
    value = re.sub(r"[\s.\-]", "", value)
    if value.startswith("+84"):
        value = "0" + value[3:]
    if not re.fullmatch(r"0[35789]\d{8}", value):
        abort(400, description="Nhập số điện thoại Việt Nam hợp lệ gồm 10 chữ số.")
    return value


def user_json(user):
    return {"id": user.MaNguoiDung, "name": user.HoTen, "phone": user.SDT,
            "role": user.VaiTro, "locked": user.DangHoatDong, "birth_year": user.NamSinh,
            "created_at": user.NgayTao.isoformat() if user.NgayTao else None}


def bracelet_json(item):
    photos = sorted(item.danh_sach_anh, key=lambda photo: (photo.MaHinhAnh != item.HinhAnh, photo.MaHinhAnh))
    return {"id": item.MaVong, "name": item.TenVong, "description": item.MoTa,
            "price": item.Gia, "renewal_price": item.GiaGiaHan,
            "image_url": item.anh_dai_dien.DiaChiHinh if item.anh_dai_dien else "",
            "images": [{"id": photo.MaHinhAnh, "url": photo.DiaChiHinh} for photo in photos]}


def save_changes():
    try:
        db.session.commit()
    except IntegrityError:
        db.session.rollback()
        abort(409, description="Dữ liệu đang được sử dụng hoặc trùng lặp. Vui lòng tải lại và kiểm tra.")


def paginate(statement, serialize):
    page = request.args.get("page", "1")
    if not page.isdigit() or not 1 <= int(page) <= 100000:
        abort(400, description="Số trang không hợp lệ.")
    result = db.paginate(statement, page=int(page), per_page=10, error_out=False)
    return {"items": [serialize(item) for item in result.items], "total": result.total,
            "page": result.page, "pages": result.pages}


def find_user_by_phone(phone):
    # Historical data has no unique constraint on SDT: fail closed on duplicates.
    users = db.session.scalars(db.select(NguoiDung).where(NguoiDung.SDT == phone)).all()
    if len(users) > 1:
        abort(409, description="Số điện thoại trùng nhiều tài khoản. Liên hệ quản lý để kiểm tra.")
    return users[0] if users else None


def lock_phone(phone):
    # Preserve the existing schema while preventing concurrent duplicate writes.
    if db.engine.dialect.name == "postgresql":
        db.session.execute(db.text("SELECT pg_advisory_xact_lock(hashtext(:phone))"), {"phone": phone})


def apply_user(user, data):
    name = text(data, "name", "Họ tên")
    phone = phone_number(data)
    lock_phone(phone)
    role = data.get("role", 0)
    locked = data.get("locked", False)
    if type(role) is not int or role not in (0, 1) or type(locked) is not bool:
        abort(400, description="Vai trò hoặc trạng thái khóa không hợp lệ.")
    duplicate = db.session.scalar(db.select(NguoiDung).where(
        NguoiDung.SDT == phone, NguoiDung.MaNguoiDung != user.MaNguoiDung))
    if duplicate:
        abort(409, description="Số điện thoại đã được sử dụng.")
    user.HoTen, user.SDT, user.VaiTro, user.DangHoatDong = name, phone, role, locked


def apply_bracelet(item, data):
    item.TenVong = text(data, "name", "Tên vòng")
    item.MoTa = text(data, "description", "Mô tả", 10000)
    for field, column in (("price", "Gia"), ("renewal_price", "GiaGiaHan")):
        value = data.get(field)
        if type(value) is not int or not 0 <= value <= 9007199254740991:
            abort(400, description="Giá phải là số nguyên không âm và nằm trong phạm vi cho phép.")
        setattr(item, column, value)
    images = data.get("image_urls", [data["image_url"]] if data.get("image_url") else [])
    if not isinstance(images, list) or len(images) > 8:
        abort(400, description="Mỗi vòng có tối đa 8 hình ảnh.")
    urls = []
    for image in images:
        if not isinstance(image, str):
            abort(400, description="Đường dẫn hình ảnh không hợp lệ.")
        image = image.strip()
        try:
            parsed = urlsplit(image)
            valid = parsed.scheme in ("http", "https") and bool(parsed.hostname)
        except ValueError:
            valid = False
        if not image or len(image) > 255 or not valid:
            abort(400, description="Ảnh phải là URL http/https, tối đa 255 ký tự.")
        if image not in urls:
            urls.append(image)
    db.session.add(item)
    db.session.flush()
    existing = list(item.danh_sach_anh)
    item.anh_dai_dien = None
    db.session.flush()
    photos = []
    for image in urls:
        photo = next((photo for photo in existing if photo.DiaChiHinh == image), None)
        if photo is None:
            photo = HinhAnhVong(DiaChiHinh=image, vong=item)
            db.session.add(photo)
        photos.append(photo)
    for photo in existing:
        if photo not in photos:
            db.session.delete(photo)
    db.session.flush()
    item.anh_dai_dien = photos[0] if photos else None


def user_statement():
    statement = db.select(NguoiDung)
    query = request.args.get("q", "").strip()[:255]
    if query:
        statement = statement.where(or_(NguoiDung.HoTen.icontains(query, autoescape=True),
                                        NguoiDung.SDT.icontains(query, autoescape=True)))
    role = request.args.get("role", "")
    if role:
        if role not in ("0", "1"):
            abort(400, description="Bộ lọc vai trò không hợp lệ.")
        statement = statement.where(NguoiDung.VaiTro == int(role))
    locked = request.args.get("locked", "")
    if locked:
        if locked not in ("true", "false"):
            abort(400, description="Bộ lọc trạng thái không hợp lệ.")
        statement = statement.where(NguoiDung.DangHoatDong == (locked == "true"))
    return statement.order_by(NguoiDung.MaNguoiDung.desc())
