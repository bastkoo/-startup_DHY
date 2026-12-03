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


def owned_usage(usage_id, lock=False):
    statement = db.select(SuDungVong).where(SuDungVong.MaSuDung == usage_id, SuDungVong.MaNguoiDung == g.current_user.MaNguoiDung)
    usage = db.first_or_404(statement.with_for_update() if lock else statement)
    if usage.NgayHetHan:
        end = usage.NgayHetHan if usage.NgayHetHan.tzinfo else usage.NgayHetHan.replace(tzinfo=timezone.utc)
        if end <= datetime.now(timezone.utc):
            abort(409, description="Vòng đã hết hạn và tự khóa. Vui lòng gia hạn trước khi cấu hình hoặc bật chia sẻ.")
    return usage


def owned_record(model, key, record_id):
    return db.first_or_404(db.select(model).join(SuDungVong, model.MaSuDung == SuDungVong.MaSuDung)
                          .where(key == record_id, SuDungVong.MaNguoiDung == g.current_user.MaNguoiDung))
