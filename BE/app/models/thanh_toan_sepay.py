from ..extensions import db


class ThanhToanSePay(db.Model):
    __tablename__ = 'ThanhToanSePay'
    __table_args__ = (
        db.CheckConstraint('("MaHoaDon" IS NOT NULL AND "MaGiaHan" IS NULL) OR ("MaHoaDon" IS NULL AND "MaGiaHan" IS NOT NULL)', name='ck_sepay_one_invoice'),
        db.CheckConstraint('"MoiTruong" IN (\'sandbox\', \'production\')', name='ck_sepay_environment'),
        db.CheckConstraint('"SoTien" > 0 AND "TienTe" = \'VND\'', name='ck_sepay_amount'),
        db.CheckConstraint('"TrangThai" IN (\'pending\', \'paid\', \'review\', \'void\')', name='ck_sepay_status'),
        db.UniqueConstraint('MaThamChieu', name='uq_sepay_reference'),
        db.UniqueConstraint('MaHoaDon', name='uq_sepay_order'),
        db.UniqueConstraint('MaGiaHan', name='uq_sepay_renewal'),
        db.UniqueConstraint('MoiTruong', 'MaGiaoDichSePay', name='uq_sepay_env_transaction'),
    )
    MaThanhToan = db.Column(db.String(36), primary_key=True)
    MaThamChieu = db.Column(db.String(64), nullable=False)
    MaHoaDon = db.Column(db.BigInteger, db.ForeignKey('HoaDonMuaVong.MaHoaDon', name='fk_sepay_order'))
    MaGiaHan = db.Column(db.BigInteger, db.ForeignKey('HoaDonGiaHan.MaGiaHan', name='fk_sepay_renewal'))
    MoiTruong = db.Column(db.String(10), nullable=False)
    MerchantId = db.Column(db.String(100), nullable=False)
    SoTien = db.Column(db.BigInteger, nullable=False)
    TienTe = db.Column(db.String(3), nullable=False, default='VND', server_default='VND')
    TrangThai = db.Column(db.String(16), nullable=False, default='pending', server_default='pending')
    MaDonSePay = db.Column(db.String(100))
    MaGiaoDichSePay = db.Column(db.String(100))
    NgayTao = db.Column(db.DateTime(timezone=True), nullable=False, server_default=db.func.now())
    NgayThanhToan = db.Column(db.DateTime(timezone=True))
    LyDoDoiSoat = db.Column(db.String(64))
    hoa_don = db.relationship('HoaDonMuaVong', back_populates='thanh_toan_sepay')
    gia_han = db.relationship('HoaDonGiaHan', back_populates='thanh_toan_sepay')
    bien_nhan = db.relationship('BienNhanSePay', back_populates='thanh_toan')


class BienNhanSePay(db.Model):
    __tablename__ = 'BienNhanSePay'
    __table_args__ = (db.UniqueConstraint('MoiTruong', 'MaGiaoDich', 'LoaiThongBao', name='uq_sepay_receipt_event'),)
    MaBienNhan = db.Column(db.String(36), primary_key=True)
    MaThanhToan = db.Column(db.String(36), db.ForeignKey('ThanhToanSePay.MaThanhToan', name='fk_sepay_receipt_payment'), nullable=False, index=True)
    MoiTruong = db.Column(db.String(10), nullable=False)
    MaGiaoDich = db.Column(db.String(100), nullable=False)
    LoaiThongBao = db.Column(db.String(32), nullable=False)
    SoTien = db.Column(db.BigInteger, nullable=False)
    NgayNhan = db.Column(db.DateTime(timezone=True), nullable=False, server_default=db.func.now())
    thanh_toan = db.relationship('ThanhToanSePay', back_populates='bien_nhan')
