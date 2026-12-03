import importlib.util
from datetime import datetime, timedelta, timezone
from pathlib import Path

from sqlalchemy import text

from app.extensions import db
from app.models import HoaDonMuaVong, ChiTietHoaDon, SuDungVong
from tests.test_customer import customers, products


def test_existing_delivery_links_only_unambiguous_complete_units(app, customers, products):
    buyer = customers[0][0]['id']
    at = datetime.now(timezone.utc) - timedelta(days=10)
    def line(quantity, delivered_at):
        order = HoaDonMuaVong(MaNguoiDung=buyer, TrangThai=3, HinhThucThanhToan='COD', TrangThaiThanhToan=True,
                              NgayTao=delivered_at - timedelta(hours=1), NgayHoanTat=delivered_at, ThanhTien=quantity * 1000)
        order.chi_tiet = [ChiTietHoaDon(MaVong=products[0], SoLuong=quantity, DonGia=1000, ThanhTien=quantity * 1000)]
        db.session.add(order)
        db.session.flush()
        return order.chi_tiet[0]
    def usage(delivered_at):
        row = SuDungVong(MaNguoiDung=buyer, MaVong=products[0], TenNguoiDeo='Synthetic', NgayBatDau=delivered_at,
                         NgayHetHan=delivered_at + timedelta(days=60))
        db.session.add(row)
        return row
    complete = line(2, at)
    valid = [usage(at), usage(at)]
    partial_at = at + timedelta(hours=1)
    line(2, partial_at)
    partial = usage(partial_at)
    ambiguous_at = at + timedelta(hours=2)
    line(1, ambiguous_at)
    line(1, ambiguous_at)
    ambiguous = usage(ambiguous_at)
    unrelated = usage(at + timedelta(hours=3))
    db.session.commit()
    tokens = [row.Token for row in valid + [partial, ambiguous, unrelated]]
    path = Path(__file__).parents[1] / 'migrations/versions/f97a405c12de_order_usage_qr_links.py'
    spec = importlib.util.spec_from_file_location('qr_backfill', path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    db.session.execute(text(module.LINK_EXISTING_USAGES_SQL))
    db.session.commit()
    db.session.expire_all()
    assert all(row.MaChiTietHoaDon == complete.MaChiTiet for row in valid)
    assert all(row.MaChiTietHoaDon is None for row in [partial, ambiguous, unrelated])
    assert [row.Token for row in valid + [partial, ambiguous, unrelated]] == tokens
