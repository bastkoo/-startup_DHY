from ..extensions import db


class ThuocDangDung(db.Model):
    __tablename__ = "ThuocDangDung"
    __table_args__ = (
        db.CheckConstraint('"NgayKetThuc" >= "NgayBatDau"', name="ck_thuoc_ngay"),
    )

    MaThuoc = db.Column(db.Integer, db.Identity(), primary_key=True)
    TenThuoc = db.Column(db.String(255), nullable=False)
    NgayBatDau = db.Column(db.DateTime(timezone=True), nullable=False)
    NgayKetThuc = db.Column(db.DateTime(timezone=True))
    MoTa = db.Column(db.Text)
    HinhAnhMinhChung = db.Column(db.Text)
    TrangThai = db.Column(db.Boolean, nullable=False, default=False, server_default=db.false())
    MaSuDung = db.Column(db.BigInteger, db.ForeignKey("SuDungVong.MaSuDung"), nullable=False, index=True)

    su_dung_vong = db.relationship("SuDungVong", back_populates="thuoc")
