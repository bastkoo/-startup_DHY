from ..extensions import db


class HoaDonGiaHan(db.Model):
    __tablename__ = "HoaDonGiaHan"
    __table_args__ = (
        db.CheckConstraint('"TrangThai" BETWEEN 0 AND 4', name="ck_giahan_trangthai"),
        db.CheckConstraint('"SoThangThanhToan" > 0 AND "ThanhTien" >= 0', name="ck_giahan_giatri"),
        db.CheckConstraint('"NgayHetHan" >= "NgayBatDau"', name="ck_giahan_ngay"),
        db.UniqueConstraint('MaYeuCau', name='uq_giahan_mayeucau'),
    )

    MaGiaHan = db.Column(db.BigInteger, db.Identity(), primary_key=True)
    NgayBatDau = db.Column(db.DateTime(timezone=True), nullable=False)
    NgayHetHan = db.Column(db.DateTime(timezone=True), nullable=False)
    TrangThai = db.Column(db.SmallInteger, nullable=False, default=0, server_default="0")
    TrangThaiThanhToan = db.Column(db.Boolean, nullable=False, default=False, server_default=db.false())
    SoThangThanhToan = db.Column(db.Integer, nullable=False)
    ThanhTien = db.Column(db.BigInteger, nullable=False)
    MaSuDung = db.Column(db.BigInteger, db.ForeignKey("SuDungVong.MaSuDung"), nullable=False, index=True)
    NgayTao = db.Column(db.DateTime(timezone=True), server_default=db.func.now())
    DonGia = db.Column(db.BigInteger)
    MaYeuCau = db.Column(db.String(36))
    MaNoiDungYeuCau = db.Column(db.String(64))
    NgayThanhToan = db.Column(db.DateTime(timezone=True))
    DongYMoChiaSe = db.Column(db.Boolean, nullable=False, default=False, server_default=db.false())

    su_dung_vong = db.relationship("SuDungVong", back_populates="gia_han")
    thanh_toan_sepay = db.relationship('ThanhToanSePay', back_populates='gia_han', uselist=False)
