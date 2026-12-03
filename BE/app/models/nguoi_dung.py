from ..extensions import db


class NguoiDung(db.Model):
    __tablename__ = "NguoiDung"
    __table_args__ = (
        db.CheckConstraint('"VaiTro" IN (0, 1)', name="ck_nguoidung_vaitro"),
        db.CheckConstraint('"NamSinh" BETWEEN 1900 AND 9999', name="ck_nguoidung_namsinh"),
    )

    MaNguoiDung = db.Column(db.BigInteger, db.Identity(), primary_key=True)
    HoTen = db.Column(db.String(255), nullable=False)
    NamSinh = db.Column(db.SmallInteger, nullable=True)
    SDT = db.Column(db.String(255), nullable=False)
    VaiTro = db.Column(db.SmallInteger, nullable=False, default=0, server_default="0")
    NgayTao = db.Column(db.DateTime(timezone=True), nullable=False, server_default=db.func.now())
    DangHoatDong = db.Column(db.Boolean, nullable=False, default=False, server_default=db.false())

    dia_chi = db.relationship("DiaChi", back_populates="nguoi_dung")
    su_dung_vong = db.relationship("SuDungVong", back_populates="nguoi_dung", foreign_keys='SuDungVong.MaNguoiDung')
    hoa_don = db.relationship("HoaDonMuaVong", back_populates="nguoi_dung")
    gio_hang = db.relationship("GioHang", cascade="all, delete-orphan", uselist=False)
