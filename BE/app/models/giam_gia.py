from ..extensions import db


class ChuongTrinhGiamGia(db.Model):
    __tablename__ = "ChuongTrinhGiamGia"
    __table_args__ = (db.CheckConstraint('"NgayKetThuc" >= "NgayBatDau"', name="ck_giamgia_ngay"),)
    MaChuongTrinh = db.Column(db.BigInteger, db.Identity(), primary_key=True)
    TenChuongTrinh = db.Column(db.String(255), nullable=False)
    NgayBatDau = db.Column(db.Date, nullable=False)
    NgayKetThuc = db.Column(db.Date, nullable=False)
    DangApDung = db.Column(db.Boolean, nullable=False, default=True, server_default=db.true())
    chi_tiet = db.relationship("ChiTietGiamGia", cascade="all, delete-orphan", back_populates="chuong_trinh", order_by="ChiTietGiamGia.SoLuongToiThieu")


class ChiTietGiamGia(db.Model):
    __tablename__ = "ChiTietGiamGia"
    __table_args__ = (
        db.UniqueConstraint("MaChuongTrinh", "SoLuongToiThieu", name="uq_giamgia_nguong"),
        db.CheckConstraint('"SoLuongToiThieu" > 0 AND "PhanTramGiam" > 0 AND "PhanTramGiam" <= 100', name="ck_giamgia_giatri"),
    )
    MaChiTiet = db.Column(db.BigInteger, db.Identity(), primary_key=True)
    MaChuongTrinh = db.Column(db.BigInteger, db.ForeignKey("ChuongTrinhGiamGia.MaChuongTrinh", ondelete="CASCADE"), nullable=False, index=True)
    SoLuongToiThieu = db.Column(db.Integer, nullable=False)
    PhanTramGiam = db.Column(db.Numeric(5, 2), nullable=False)
    chuong_trinh = db.relationship("ChuongTrinhGiamGia", back_populates="chi_tiet")
