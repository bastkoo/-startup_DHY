from ..extensions import db


class ChiTietHoaDon(db.Model):
    __tablename__ = "ChiTietHoaDon"
    __table_args__ = (
        db.CheckConstraint('"SoLuong" > 0 AND "DonGia" >= 0 AND "ThanhTien" >= 0', name="ck_chitiet_giatri"),
    )

    MaChiTiet = db.Column(db.BigInteger, db.Identity(), primary_key=True)
    MaHoaDon = db.Column(db.BigInteger, db.ForeignKey("HoaDonMuaVong.MaHoaDon"), nullable=False, index=True)
    MaVong = db.Column(db.BigInteger, db.ForeignKey("Vong.MaVong"), nullable=False, index=True)
    SoLuong = db.Column(db.Integer, nullable=False)
    DonGia = db.Column(db.BigInteger, nullable=False)
    ThanhTien = db.Column(db.BigInteger, nullable=False)
    TenVong = db.Column(db.String(255))
    AnhVong = db.Column(db.Text)

    hoa_don = db.relationship("HoaDonMuaVong", back_populates="chi_tiet")
    vong = db.relationship("Vong", back_populates="chi_tiet")
