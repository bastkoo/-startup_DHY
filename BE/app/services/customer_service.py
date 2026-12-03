from datetime import datetime, timedelta, timezone

from flask import abort, g

from app.extensions import db
from app.models import SuDungVong

VN_TIMEZONE = timezone(timedelta(hours=7))


def integer(data, field, label, minimum=1, maximum=999):
    value = data.get(field)
    if type(value) is not int or not minimum <= value <= maximum:
        abort(400, description=f"{label} phải là số nguyên từ {minimum} đến {maximum}.")
    return value


def birth_year(data):
    return integer(data, "birth_year", "Năm sinh", 1900, datetime.now(VN_TIMEZONE).year)


def boolean(data, field, default=False):
    value = data.get(field, default)
    if type(value) is not bool:
        abort(400, description="Trạng thái phải là true hoặc false.")
    return value


def optional_text(data, field, limit=10000):
    value = data.get(field, "")
    if not isinstance(value, str) or len(value) > limit:
        abort(400, description=f"Nội dung không hợp lệ hoặc vượt quá {limit} ký tự.")
    return value.strip()


def owned_usage(usage_id):
    return db.first_or_404(db.select(SuDungVong).where(
        SuDungVong.MaSuDung == usage_id, SuDungVong.MaNguoiDung == g.current_user.MaNguoiDung))


def owned_record(model, key, record_id):
    return db.first_or_404(db.select(model).join(SuDungVong, model.MaSuDung == SuDungVong.MaSuDung)
                          .where(key == record_id, SuDungVong.MaNguoiDung == g.current_user.MaNguoiDung))
