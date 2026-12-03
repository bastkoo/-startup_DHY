"""Minimal authenticated gateway receipts without raw card/customer payloads."""
from alembic import op
import sqlalchemy as sa

revision = 'c76ec492a103'
down_revision = 'b45f813acd20'
branch_labels = None
depends_on = None


def upgrade():
    op.create_table('BienNhanSePay',
        sa.Column('MaBienNhan', sa.String(36), primary_key=True),
        sa.Column('MaThanhToan', sa.String(36), nullable=False),
        sa.Column('MoiTruong', sa.String(10), nullable=False),
        sa.Column('MaGiaoDich', sa.String(100), nullable=False),
        sa.Column('LoaiThongBao', sa.String(32), nullable=False),
        sa.Column('SoTien', sa.BigInteger(), nullable=False),
        sa.Column('NgayNhan', sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        sa.ForeignKeyConstraint(['MaThanhToan'], ['ThanhToanSePay.MaThanhToan'], name='fk_sepay_receipt_payment'),
        sa.UniqueConstraint('MoiTruong', 'MaGiaoDich', 'LoaiThongBao', name='uq_sepay_receipt_event'),
    )
    op.create_index('ix_BienNhanSePay_MaThanhToan', 'BienNhanSePay', ['MaThanhToan'])


def downgrade():
    op.drop_table('BienNhanSePay')
