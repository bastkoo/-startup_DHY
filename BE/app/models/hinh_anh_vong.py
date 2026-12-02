from ..extensions import db


class HinhAnhVong(db.Model):
    __tablename__ = "HinhAnhVong"

    MaHinhAnh = db.Column(db.BigInteger, db.Identity(), primary_key=True)
    DiaChiHinh = db.Column(db.String(255), nullable=False)
    MaVong = db.Column(db.BigInteger, db.ForeignKey("Vong.MaVong"), nullable=False, index=True)

    vong = db.relationship("Vong", foreign_keys=[MaVong], back_populates="danh_sach_anh")
