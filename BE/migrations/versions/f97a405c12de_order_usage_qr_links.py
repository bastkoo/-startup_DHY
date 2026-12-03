"""Link delivered bracelets to invoice lines for individual QR codes."""
from alembic import op
import sqlalchemy as sa

revision = 'f97a405c12de'
down_revision = 'e48a062bd937'
branch_labels = None
depends_on = None

LINK_EXISTING_USAGES_SQL = '''
WITH candidates AS (
    SELECT u."MaSuDung", ct."MaChiTiet", ct."SoLuong",
           COUNT(*) OVER (PARTITION BY u."MaSuDung") AS match_count
    FROM "SuDungVong" u
    JOIN "HoaDonMuaVong" h ON h."MaNguoiDung" = u."MaNguoiDung"
        AND h."NgayHoanTat" = u."NgayBatDau" AND h."TrangThai" = 3
    JOIN "ChiTietHoaDon" ct ON ct."MaHoaDon" = h."MaHoaDon" AND ct."MaVong" = u."MaVong"
    WHERE u."MaChiTietHoaDon" IS NULL AND h."NgayHoanTat" IS NOT NULL
), verified_lines AS (
    SELECT "MaChiTiet" FROM candidates GROUP BY "MaChiTiet"
    HAVING COUNT(*) = MAX("SoLuong") AND MAX(match_count) = 1
)
UPDATE "SuDungVong" AS u SET "MaChiTietHoaDon" = c."MaChiTiet"
FROM candidates c WHERE u."MaSuDung" = c."MaSuDung"
    AND c."MaChiTiet" IN (SELECT "MaChiTiet" FROM verified_lines)
'''


def upgrade():
    op.add_column('SuDungVong', sa.Column('MaChiTietHoaDon', sa.BigInteger(), nullable=True))
    op.create_foreign_key('fk_sudung_chitiethoadon', 'SuDungVong', 'ChiTietHoaDon', ['MaChiTietHoaDon'], ['MaChiTiet'])
    op.create_index('ix_SuDungVong_MaChiTietHoaDon', 'SuDungVong', ['MaChiTietHoaDon'])
    op.execute(sa.text(LINK_EXISTING_USAGES_SQL))


def downgrade():
    op.drop_index('ix_SuDungVong_MaChiTietHoaDon', table_name='SuDungVong')
    op.drop_constraint('fk_sudung_chitiethoadon', 'SuDungVong', type_='foreignkey')
    op.drop_column('SuDungVong', 'MaChiTietHoaDon')
