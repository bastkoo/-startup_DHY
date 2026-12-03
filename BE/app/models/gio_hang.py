from ..extensions import db


class GioHang(db.Model):
    __tablename__ = "GioHang"
    MaGioHang = db.Column(db.BigInteger, db.Identity(), primary_key=True)
    MaNguoiDung = db.Column(db.BigInteger, db.ForeignKey("NguoiDung.MaNguoiDung", ondelete="CASCADE"), nullable=False, unique=True)
    chi_tiet = db.relationship("ChiTietGioHang", cascade="all, delete-orphan", back_populates="gio_hang")


class DongBoGioHang(db.Model):
    """Durable receipt: retrying a guest cart transfer must not add it twice."""
    __tablename__ = "DongBoGioHang"
    MaDongBo = db.Column(db.String(36), primary_key=True)
    MaGioHang = db.Column(db.BigInteger, db.ForeignKey("GioHang.MaGioHang", ondelete="CASCADE"), nullable=False, index=True)
    MaNoiDung = db.Column(db.String(64), nullable=False)
    SanPhamKhongCon = db.Column(db.JSON, nullable=False, default=list)


class ChiTietGioHang(db.Model):
    __tablename__ = "ChiTietGioHang"
    __table_args__ = (
        db.UniqueConstraint("MaGioHang", "MaVong", name="uq_giohang_vong"),
        db.CheckConstraint('"SoLuong" BETWEEN 1 AND 999', name="ck_giohang_soluong"),
    )
    MaChiTiet = db.Column(db.BigInteger, db.Identity(), primary_key=True)
    MaGioHang = db.Column(db.BigInteger, db.ForeignKey("GioHang.MaGioHang", ondelete="CASCADE"), nullable=False, index=True)
    MaVong = db.Column(db.BigInteger, db.ForeignKey("Vong.MaVong", ondelete="CASCADE"), nullable=False, index=True)
    SoLuong = db.Column(db.Integer, nullable=False)
    gio_hang = db.relationship("GioHang", back_populates="chi_tiet")
    vong = db.relationship("Vong")
