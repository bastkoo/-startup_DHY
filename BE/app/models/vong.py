from ..extensions import db


class Vong(db.Model):
    __tablename__ = "Vong"
    __table_args__ = (
        db.CheckConstraint('"Gia" >= 0 AND "GiaGiaHan" >= 0', name="ck_vong_gia"),
    )

    MaVong = db.Column(db.BigInteger, db.Identity(), primary_key=True)
    TenVong = db.Column(db.String(255), nullable=False)
    MoTa = db.Column(db.Text, nullable=False)
    HinhAnh = db.Column(db.BigInteger, db.ForeignKey("HinhAnhVong.MaHinhAnh", name="fk_vong_anh_dai_dien", use_alter=True), nullable=True)
    Gia = db.Column(db.BigInteger, nullable=False)
    GiaGiaHan = db.Column(db.BigInteger, nullable=False)

    anh_dai_dien = db.relationship("HinhAnhVong", foreign_keys=[HinhAnh], post_update=True)
    danh_sach_anh = db.relationship("HinhAnhVong", foreign_keys="HinhAnhVong.MaVong", back_populates="vong")
    su_dung = db.relationship("SuDungVong", back_populates="vong")
    chi_tiet = db.relationship("ChiTietHoaDon", back_populates="vong")
