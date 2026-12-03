"""SePay payment ledger with isolated environments and unique settlement IDs."""
from alembic import op
import sqlalchemy as sa

revision = 'b45f813acd20'
down_revision = 'ac12bd903e45'
branch_labels = None
depends_on = None


def upgrade():
    op.create_table('ThanhToanSePay',
        sa.Column('MaThanhToan', sa.String(36), primary_key=True),
        sa.Column('MaThamChieu', sa.String(64), nullable=False),
        sa.Column('MaHoaDon', sa.BigInteger(), nullable=True),
        sa.Column('MaGiaHan', sa.BigInteger(), nullable=True),
        sa.Column('MoiTruong', sa.String(10), nullable=False),
        sa.Column('MerchantId', sa.String(100), nullable=False),
        sa.Column('SoTien', sa.BigInteger(), nullable=False),
        sa.Column('TienTe', sa.String(3), nullable=False, server_default='VND'),
        sa.Column('TrangThai', sa.String(16), nullable=False, server_default='pending'),
        sa.Column('MaDonSePay', sa.String(100)),
        sa.Column('MaGiaoDichSePay', sa.String(100)),
        sa.Column('NgayTao', sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        sa.Column('NgayThanhToan', sa.DateTime(timezone=True)),
        sa.Column('LyDoDoiSoat', sa.String(64)),
        sa.CheckConstraint('("MaHoaDon" IS NOT NULL AND "MaGiaHan" IS NULL) OR ("MaHoaDon" IS NULL AND "MaGiaHan" IS NOT NULL)', name='ck_sepay_one_invoice'),
        sa.CheckConstraint('"MoiTruong" IN (\'sandbox\', \'production\')', name='ck_sepay_environment'),
        sa.CheckConstraint('"SoTien" > 0 AND "TienTe" = \'VND\'', name='ck_sepay_amount'),
        sa.CheckConstraint('"TrangThai" IN (\'pending\', \'paid\', \'review\', \'void\')', name='ck_sepay_status'),
        sa.ForeignKeyConstraint(['MaHoaDon'], ['HoaDonMuaVong.MaHoaDon'], name='fk_sepay_order'),
        sa.ForeignKeyConstraint(['MaGiaHan'], ['HoaDonGiaHan.MaGiaHan'], name='fk_sepay_renewal'),
        sa.UniqueConstraint('MaThamChieu', name='uq_sepay_reference'),
        sa.UniqueConstraint('MaHoaDon', name='uq_sepay_order'),
        sa.UniqueConstraint('MaGiaHan', name='uq_sepay_renewal'),
        sa.UniqueConstraint('MoiTruong', 'MaGiaoDichSePay', name='uq_sepay_env_transaction'),
    )


def downgrade():
    op.drop_table('ThanhToanSePay')
