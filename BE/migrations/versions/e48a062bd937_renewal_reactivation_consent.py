"""Record permission to reopen emergency sharing after a paid renewal."""
from alembic import op
import sqlalchemy as sa

revision = 'e48a062bd937'
down_revision = 'd65be08731af'
branch_labels = None
depends_on = None


def upgrade():
    op.add_column('HoaDonGiaHan', sa.Column('DongYMoChiaSe', sa.Boolean(), nullable=False, server_default=sa.false()))


def downgrade():
    op.drop_column('HoaDonGiaHan', 'DongYMoChiaSe')
