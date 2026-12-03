from datetime import datetime, timedelta, timezone

from app.extensions import db
from app.models import HoaDonGiaHan, HoaDonMuaVong, NguoiDung, Vong, ThanhToanSePay
from app.services.admin_service import user_json
from app.services.payment_service import real_revenue_condition

VN_TIMEZONE = timezone(timedelta(hours=7))


def dashboard_data():
    today = datetime.now(VN_TIMEZONE)
    month_index = today.year * 12 + today.month - 1
    months = [divmod(month_index - offset, 12) for offset in range(5, -1, -1)]
    buckets = {f"{year}-{month + 1:02d}": {"month": f"{year}-{month + 1:02d}",
               "sales": 0, "renewals": 0} for year, month in months}
    start_year, start_month = months[0]
    start = datetime(start_year, start_month + 1, 1, tzinfo=VN_TIMEZONE)
    for model, date_column, field in (
        (HoaDonMuaVong, db.func.coalesce(db.select(ThanhToanSePay.NgayThanhToan).where(ThanhToanSePay.MaHoaDon == HoaDonMuaVong.MaHoaDon).scalar_subquery(), HoaDonMuaVong.NgayTao), "sales"),
        (HoaDonGiaHan, db.func.coalesce(HoaDonGiaHan.NgayThanhToan, HoaDonGiaHan.NgayBatDau), "renewals"),
    ):
        rows = db.session.execute(db.select(date_column, model.ThanhTien).where(
            model.TrangThaiThanhToan.is_(True), real_revenue_condition(model), date_column >= start, date_column <= today))
        for date, amount in rows:
            if date.tzinfo is None:
                date = date.replace(tzinfo=timezone.utc)
            key = date.astimezone(VN_TIMEZONE).strftime("%Y-%m")
            if key in buckets:
                buckets[key][field] += amount

    def count(model):
        return db.session.scalar(db.select(db.func.count()).select_from(model))

    def paid_sum(model):
        return db.session.scalar(db.select(db.func.coalesce(db.func.sum(model.ThanhTien), 0))
                                 .where(model.TrangThaiThanhToan.is_(True), real_revenue_condition(model)))

    current = buckets[today.strftime("%Y-%m")]
    return {
        "revenue": paid_sum(HoaDonMuaVong) + paid_sum(HoaDonGiaHan),
        "month_revenue": current["sales"] + current["renewals"],
        "bracelets": count(Vong), "users": count(NguoiDung),
        "orders": count(HoaDonMuaVong), "renewals": count(HoaDonGiaHan),
        "locked_users": db.session.scalar(db.select(db.func.count()).select_from(NguoiDung)
                                          .where(NguoiDung.DangHoatDong.is_(True))),
        "monthly": list(buckets.values()),
        "recent_users": [user_json(user) for user in db.session.scalars(
            db.select(NguoiDung).order_by(NguoiDung.NgayTao.desc(), NguoiDung.MaNguoiDung.desc()).limit(5))],
    }
