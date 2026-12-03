"""Explicit consent for public emergency profiles.

Revision ID: a91d637ef204
Revises: bf2cb0bf30ff
"""
from alembic import op
import sqlalchemy as sa

revision = 'a91d637ef204'
down_revision = 'bf2cb0bf30ff'
branch_labels = None
depends_on = None


def upgrade():
    op.add_column('SuDungVong', sa.Column('ChiaSeCongKhai', sa.Boolean(), server_default=sa.false(), nullable=False))


def downgrade():
    op.drop_column('SuDungVong', 'ChiaSeCongKhai')
