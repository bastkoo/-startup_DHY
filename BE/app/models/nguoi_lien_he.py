from ..extensions import db


class NguoiLienHe(db.Model):
    __tablename__ = "NguoiLienHe"

    MaLienHe = db.Column(db.BigInteger, db.Identity(), primary_key=True)
    SDTNguoiThan = db.Column(db.String(255), nullable=False)
    TenNguoiThan = db.Column(db.String(255), nullable=False)
    QuanHe = db.Column(db.String(100), nullable=False)
    MaSuDung = db.Column(db.BigInteger, db.ForeignKey("SuDungVong.MaSuDung"), nullable=False, index=True)

    su_dung_vong = db.relationship("SuDungVong", back_populates="nguoi_lien_he")
