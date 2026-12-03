"""Separate administrator restrictions from the owner's sharing preference."""
from alembic import op
import sqlalchemy as sa

revision = 'ac12bd903e45'
down_revision = 'f97a405c12de'
branch_labels = None
depends_on = None


def upgrade():
    op.add_column('SuDungVong', sa.Column('KhoaBoiQuanLy', sa.Boolean(), nullable=False, server_default=sa.false()))
    op.add_column('SuDungVong', sa.Column('LyDoKhoa', sa.String(500)))
    op.add_column('SuDungVong', sa.Column('NgayCapNhatKhoa', sa.DateTime(timezone=True)))
    op.add_column('SuDungVong', sa.Column('MaNguoiCapNhatKhoa', sa.BigInteger()))
    op.create_foreign_key('fk_sudung_admin_lock_actor', 'SuDungVong', 'NguoiDung', ['MaNguoiCapNhatKhoa'], ['MaNguoiDung'])


def downgrade():
    op.drop_constraint('fk_sudung_admin_lock_actor', 'SuDungVong', type_='foreignkey')
    for column in ('MaNguoiCapNhatKhoa', 'NgayCapNhatKhoa', 'LyDoKhoa', 'KhoaBoiQuanLy'):
        op.drop_column('SuDungVong', column)
