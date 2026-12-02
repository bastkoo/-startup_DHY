from ..extensions import db


class NhomMau(db.Model):
    __tablename__ = "NhomMau"

    MaNhomMau = db.Column(db.BigInteger, db.Identity(), primary_key=True)
    TenNhomMau = db.Column(db.String(10), nullable=False)
    TrangThai = db.Column(db.Boolean, nullable=False, default=False, server_default=db.false())
    HinhAnhMinhChung = db.Column(db.Text)
    MaSuDung = db.Column(db.BigInteger, db.ForeignKey("SuDungVong.MaSuDung"), nullable=False, index=True)

    su_dung_vong = db.relationship("SuDungVong", back_populates="nhom_mau")
