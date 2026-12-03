"""Owner lock and idempotent renewal payment records."""
from alembic import op
import sqlalchemy as sa

revision = 'c04f7a213b98'
down_revision = 'a91d637ef204'
branch_labels = None
depends_on = None


def upgrade():
    op.add_column('SuDungVong', sa.Column('BiKhoa', sa.Boolean(), nullable=False, server_default=sa.false()))
    op.add_column('HoaDonGiaHan', sa.Column('NgayTao', sa.DateTime(timezone=True)))
    op.alter_column('HoaDonGiaHan', 'NgayTao', server_default=sa.func.now())
    op.add_column('HoaDonGiaHan', sa.Column('DonGia', sa.BigInteger()))
    op.add_column('HoaDonGiaHan', sa.Column('MaYeuCau', sa.String(36)))
    op.add_column('HoaDonGiaHan', sa.Column('MaNoiDungYeuCau', sa.String(64)))
    op.add_column('HoaDonGiaHan', sa.Column('NgayThanhToan', sa.DateTime(timezone=True)))
    op.create_unique_constraint('uq_giahan_mayeucau', 'HoaDonGiaHan', ['MaYeuCau'])


def downgrade():
    op.drop_constraint('uq_giahan_mayeucau', 'HoaDonGiaHan', type_='unique')
    for name in ('NgayThanhToan', 'MaNoiDungYeuCau', 'MaYeuCau', 'DonGia', 'NgayTao'):
        op.drop_column('HoaDonGiaHan', name)
    op.drop_column('SuDungVong', 'BiKhoa')
