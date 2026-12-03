from datetime import date, datetime
from decimal import Decimal, InvalidOperation, ROUND_HALF_UP

from flask import abort
from sqlalchemy.orm import selectinload

from app.extensions import db
from app.models import ChuongTrinhGiamGia, ChiTietGiamGia
from app.services.admin_service import text
from app.services.customer_service import boolean, integer, VN_TIMEZONE


def discount_json(program):
    today = datetime.now(VN_TIMEZONE).date()
    return {"id": program.MaChuongTrinh, "name": program.TenChuongTrinh,
            "start_date": program.NgayBatDau.isoformat(), "end_date": program.NgayKetThuc.isoformat(),
            "enabled": program.DangApDung,
            "active": program.DangApDung and program.NgayBatDau <= today <= program.NgayKetThuc,
            "tiers": [{"min_quantity": row.SoLuongToiThieu, "percent": float(row.PhanTramGiam)} for row in program.chi_tiet]}


def apply_discount(program, data):
    name = text(data, "name", "Tên chương trình")
    try:
        start = date.fromisoformat(data.get("start_date", ""))
        end = date.fromisoformat(data.get("end_date", ""))
    except (ValueError, TypeError):
        abort(400, description="Ngày bắt đầu/kết thúc phải có dạng YYYY-MM-DD.")
    if end < start:
        abort(400, description="Ngày kết thúc phải từ ngày bắt đầu trở đi.")
    enabled = boolean(data, "enabled", True)
    tiers = data.get("tiers")
    if not isinstance(tiers, list) or not 1 <= len(tiers) <= 30:
        abort(400, description="Mỗi chương trình cần từ 1 đến 30 mức giảm.")
    validated, thresholds = [], set()
    for row in tiers:
        if not isinstance(row, dict):
            abort(400, description="Mức giảm không hợp lệ.")
        quantity = integer(row, "min_quantity", "Số lượng tối thiểu", 1, 99900)
        try:
            percent = Decimal(str(row.get("percent", "")))
            if not percent.is_finite() or not 0 < percent <= 100 or percent != percent.quantize(Decimal("0.01")):
                raise ValueError()
        except (ValueError, InvalidOperation):
            abort(400, description="Phần trăm giảm phải lớn hơn 0, tối đa 100 và có tối đa 2 chữ số thập phân.")
        if quantity in thresholds:
            abort(400, description="Các mức giảm không được trùng số lượng tối thiểu.")
        thresholds.add(quantity)
        validated.append((quantity, percent))
    program.TenChuongTrinh, program.NgayBatDau, program.NgayKetThuc = name, start, end
    program.DangApDung = enabled
    program.chi_tiet.clear()
    if program.MaChuongTrinh:
        db.session.flush()  # Release old unique thresholds before inserting replacements.
    program.chi_tiet = [ChiTietGiamGia(SoLuongToiThieu=q, PhanTramGiam=p) for q, p in sorted(validated)]


def active_programs():
    today = datetime.now(VN_TIMEZONE).date()
    return db.session.scalars(db.select(ChuongTrinhGiamGia).options(selectinload(ChuongTrinhGiamGia.chi_tiet))
                              .where(ChuongTrinhGiamGia.DangApDung.is_(True),
                                     ChuongTrinhGiamGia.NgayBatDau <= today, ChuongTrinhGiamGia.NgayKetThuc >= today)
                              .order_by(ChuongTrinhGiamGia.MaChuongTrinh)).all()


def calculate_discount(quantity, subtotal):
    best, selected = Decimal(0), None
    for program in active_programs():
        for tier in program.chi_tiet:
            if quantity >= tier.SoLuongToiThieu and tier.PhanTramGiam > best:
                best, selected = tier.PhanTramGiam, program
    savings = int((Decimal(subtotal) * best / 100).quantize(Decimal(1), rounding=ROUND_HALF_UP))
    return {"discount_percent": float(best), "discount_amount": savings, "total": subtotal - savings,
            "promotion": {"id": selected.MaChuongTrinh, "name": selected.TenChuongTrinh} if selected else None}
