from datetime import datetime, timezone

from flask import abort, g

from app.models import NguoiLienHe, NhomMau, ThuocDangDung, TienSuBenhDiUng
from app.services.admin_service import text, phone_number
from app.services.customer_service import boolean, optional_text
from app.services.profile_images import image_preview, validate_image_reference

SECTIONS = {
    "contacts": (NguoiLienHe, "MaLienHe"),
    "conditions": (TienSuBenhDiUng, "MaLoai"),
    "medications": (ThuocDangDung, "MaThuoc"),
    "blood-groups": (NhomMau, "MaNhomMau"),
}


def section_info(section):
    if section not in SECTIONS:
        abort(404)
    return SECTIONS[section]


def record_json(section, record):
    _, primary_key = section_info(section)
    data = {"id": getattr(record, primary_key), "usage_id": record.MaSuDung}
    if section == "contacts":
        return {**data, "name": record.TenNguoiThan, "phone": record.SDTNguoiThan, "relationship": record.QuanHe}
    reference = record.HinhAnhMinhChung or ""
    data.update({"image_ref": reference if reference.startswith("cloudinary-auth:") else "",
                 "image_url": image_preview(reference, g.current_user.MaNguoiDung, record.MaSuDung),
                 "verified": record.TrangThai})
    if section == "conditions":
        return {**data, "name": record.TenBenh, "description": record.MoTa or "", "priority": record.UuTien}
    if section == "medications":
        return {**data, "name": record.TenThuoc, "description": record.MoTa or "",
                "start_date": record.NgayBatDau.date().isoformat(),
                "end_date": record.NgayKetThuc.date().isoformat() if record.NgayKetThuc else ""}
    return {**data, "name": record.TenNhomMau}


def apply_record(section, record, data):
    if section == "contacts":
        record.TenNguoiThan = text(data, "name", "Tên người liên hệ")
        record.SDTNguoiThan = phone_number(data)
        record.QuanHe = text(data, "relationship", "Mối quan hệ", 100)
        return
    reference = optional_text(data, "image_ref", 500)
    validate_image_reference(reference, g.current_user.MaNguoiDung, record.MaSuDung)
    record.HinhAnhMinhChung = reference or None
    # Customers may edit the information, but cannot self-verify medical records.
    record.TrangThai = False
    if section == "blood-groups":
        name = text(data, "name", "Nhóm máu", 10)
        if name not in ("A", "B", "AB", "O", "A+", "A-", "B+", "B-", "AB+", "AB-", "O+", "O-"):
            abort(400, description="Vui lòng chọn nhóm máu hợp lệ.")
        record.TenNhomMau = name
        return
    name = text(data, "name", "Tên thông tin")
    description = optional_text(data, "description")
    if section == "conditions":
        record.TenBenh, record.MoTa = name, description
        record.UuTien = boolean(data, "priority")
    else:
        try:
            start = datetime.strptime(data.get("start_date", ""), "%Y-%m-%d").replace(tzinfo=timezone.utc)
            end = datetime.strptime(data["end_date"], "%Y-%m-%d").replace(tzinfo=timezone.utc) if data.get("end_date") else None
        except (ValueError, TypeError):
            abort(400, description="Ngày dùng thuốc phải có dạng YYYY-MM-DD.")
        if end and end < start:
            abort(400, description="Ngày kết thúc phải từ ngày bắt đầu trở đi.")
        record.TenThuoc, record.MoTa, record.NgayBatDau, record.NgayKetThuc = name, description, start, end
