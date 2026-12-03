"""Use sharing as the single owner access control, preserving blocked links."""
from alembic import op
import sqlalchemy as sa

revision = 'd65be08731af'
down_revision = 'c04f7a213b98'
branch_labels = None
depends_on = None


def upgrade():
    # A previously locked bracelet stays unavailable after removing its lock flag.
    op.execute(sa.text('UPDATE "SuDungVong" SET "ChiaSeCongKhai" = false WHERE "BiKhoa" = true'))
    op.drop_column('SuDungVong', 'BiKhoa')


def downgrade():
    op.add_column('SuDungVong', sa.Column('BiKhoa', sa.Boolean(), nullable=False, server_default=sa.false()))
