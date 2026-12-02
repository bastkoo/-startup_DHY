from ..extensions import db


class TienSuBenhDiUng(db.Model):
    __tablename__ = "TienSuBenhDiUng"

    MaLoai = db.Column(db.Integer, db.Identity(), primary_key=True)
    TenBenh = db.Column(db.String(255), nullable=False)
    MoTa = db.Column(db.Text)
    UuTien = db.Column(db.Boolean, nullable=False, default=False, server_default=db.false())
    HinhAnhMinhChung = db.Column(db.Text)
    TrangThai = db.Column(db.Boolean, nullable=False, default=False, server_default=db.false())
    MaSuDung = db.Column(db.BigInteger, db.ForeignKey("SuDungVong.MaSuDung"), nullable=False, index=True)

    su_dung_vong = db.relationship("SuDungVong", back_populates="tien_su")
