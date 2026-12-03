import calendar
from datetime import datetime, timezone
from zoneinfo import ZoneInfo

from app.extensions import db
from app.models import SuDungVong


def initial_expiry(start):
    return add_calendar_months(start, 2)


def add_calendar_months(start, months):
    """Add calendar months, retaining local time and clamping month end."""
    local = start.astimezone(ZoneInfo("Asia/Ho_Chi_Minh"))
    year, month = divmod(local.year * 12 + local.month - 1 + months, 12)
    month += 1
    return local.replace(year=year, month=month,
                         day=min(local.day, calendar.monthrange(year, month)[1])).astimezone(timezone.utc)


def activate_delivered_order(order, delivered_at):
    # Called only for the locked 2 -> 3 transition. Status and usages commit together.
    end = initial_expiry(delivered_at)
    for line in order.chi_tiet:
        for _ in range(line.SoLuong):
            db.session.add(SuDungVong(MaNguoiDung=order.MaNguoiDung, MaVong=line.MaVong, MaChiTietHoaDon=line.MaChiTiet,
                                     TenNguoiDeo=order.nguoi_dung.HoTen, NgayBatDau=delivered_at,
                                     NgayHetHan=end, TrangThai=0))


def usage_json(row):
    def iso(value):
        return (value if value.tzinfo else value.replace(tzinfo=timezone.utc)).isoformat() if value else None
    expired = bool(row.NgayHetHan and datetime.fromisoformat(iso(row.NgayHetHan)) <= datetime.now(timezone.utc))
    return {"id": row.MaSuDung, "wearer_name": row.TenNguoiDeo, "product_name": row.vong.TenVong,
            "start_date": iso(row.NgayBatDau), "end_date": iso(row.NgayHetHan), "status": row.TrangThai, "expired": expired,
            "admin_locked": row.KhoaBoiQuanLy, "admin_lock_reason": (row.LyDoKhoa or '') if row.KhoaBoiQuanLy else ''}
