from ..extensions import db
import secrets

class SuDungVong(db.Model):
    __tablename__ = "SuDungVong"
    __table_args__ = (
        db.CheckConstraint('"TrangThai" IN (0, 1, 2, 3)', name="ck_sudung_trangthai"),
        db.CheckConstraint('"NgayHetHan" >= "NgayBatDau"', name="ck_sudung_ngay"),
    )

    MaSuDung = db.Column(db.BigInteger, db.Identity(), primary_key=True)
    MaNguoiDung = db.Column(db.BigInteger, db.ForeignKey("NguoiDung.MaNguoiDung"), nullable=False, index=True)
    MaVong = db.Column(db.BigInteger, db.ForeignKey("Vong.MaVong"), nullable=False, index=True)
    MaChiTietHoaDon = db.Column(db.BigInteger, db.ForeignKey('ChiTietHoaDon.MaChiTiet', name='fk_sudung_chitiethoadon'), nullable=True, index=True)
    TenNguoiDeo = db.Column(db.String(255), nullable=False)
    NgayBatDau = db.Column(db.DateTime(timezone=True))
    NgayHetHan = db.Column(db.DateTime(timezone=True))
    Token = db.Column(db.String(255), nullable=False, unique=True, default=lambda: secrets.token_urlsafe(32))
    ChiaSeCongKhai = db.Column(db.Boolean, nullable=False, default=False, server_default=db.false())
    KhoaBoiQuanLy = db.Column(db.Boolean, nullable=False, default=False, server_default=db.false())
    LyDoKhoa = db.Column(db.String(500))
    NgayCapNhatKhoa = db.Column(db.DateTime(timezone=True))
    MaNguoiCapNhatKhoa = db.Column(db.BigInteger, db.ForeignKey('NguoiDung.MaNguoiDung', name='fk_sudung_admin_lock_actor'))
    TrangThai = db.Column(db.SmallInteger, nullable=False, default=0, server_default="0")

    nguoi_dung = db.relationship("NguoiDung", back_populates="su_dung_vong", foreign_keys=[MaNguoiDung])
    nguoi_cap_nhat_khoa = db.relationship('NguoiDung', foreign_keys=[MaNguoiCapNhatKhoa])
    vong = db.relationship("Vong", back_populates="su_dung")
    nguoi_lien_he = db.relationship("NguoiLienHe", back_populates="su_dung_vong")
    nhom_mau = db.relationship("NhomMau", back_populates="su_dung_vong")
    tien_su = db.relationship("TienSuBenhDiUng", back_populates="su_dung_vong")
    thuoc = db.relationship("ThuocDangDung", back_populates="su_dung_vong")
    gia_han = db.relationship("HoaDonGiaHan", back_populates="su_dung_vong")
