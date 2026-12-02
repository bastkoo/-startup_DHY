from ..extensions import db


class DiaChi(db.Model):
    __tablename__ = "DiaChi"

    MaDiaChi = db.Column(db.BigInteger, db.Identity(), primary_key=True)
    Tinh = db.Column(db.String(100), nullable=False)
    Phuong = db.Column(db.String(100), nullable=False)
    DiaChiCuThe = db.Column(db.String(255), nullable=False)
    MaNguoiDung = db.Column(db.BigInteger, db.ForeignKey("NguoiDung.MaNguoiDung"), nullable=False, index=True)
    LoaiDiaChi = db.Column(db.Boolean, nullable=False, default=False, server_default=db.false())

    nguoi_dung = db.relationship("NguoiDung", back_populates="dia_chi")
