from ..extensions import db


class HoaDonMuaVong(db.Model):
    __tablename__ = "HoaDonMuaVong"
    __table_args__ = (
        db.CheckConstraint('"TrangThai" BETWEEN 0 AND 5', name="ck_hoadon_trangthai"),
        db.CheckConstraint('"ThanhTien" >= 0', name="ck_hoadon_tien"),
    )

    MaHoaDon = db.Column(db.BigInteger, db.Identity(), primary_key=True)
    TrangThai = db.Column(db.SmallInteger, nullable=False, default=0, server_default="0")
    HinhThucThanhToan = db.Column(db.String(100), nullable=False)
    TrangThaiThanhToan = db.Column(db.Boolean, nullable=False, default=False, server_default=db.false())
    NgayTao = db.Column(db.DateTime(timezone=True), nullable=False, server_default=db.func.now())
    MaNguoiDung = db.Column(db.BigInteger, db.ForeignKey("NguoiDung.MaNguoiDung"), nullable=False, index=True)
    ThanhTien = db.Column(db.BigInteger, nullable=False)

    nguoi_dung = db.relationship("NguoiDung", back_populates="hoa_don")
    chi_tiet = db.relationship("ChiTietHoaDon", back_populates="hoa_don")
