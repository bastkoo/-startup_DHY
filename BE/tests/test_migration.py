import importlib.util
from io import StringIO
from pathlib import Path

from alembic.migration import MigrationContext
from alembic.operations import Operations


def test_admin_restrictions_migration_preserves_existing_sharing_and_dates():
    path = Path(__file__).parents[1] / 'migrations/versions/ac12bd903e45_admin_usage_restrictions.py'
    spec = importlib.util.spec_from_file_location('admin_restrictions_schema', path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    output = StringIO()
    context = MigrationContext.configure(dialect_name='postgresql', opts={'as_sql': True, 'output_buffer': output})
    with Operations.context(context):
        module.upgrade()
    sql = output.getvalue()
    assert sql.count('ADD COLUMN') == 4
    assert '"KhoaBoiQuanLy" BOOLEAN DEFAULT false NOT NULL' in sql
    assert 'fk_sudung_admin_lock_actor' in sql
    assert not any(word in sql for word in ('UPDATE ', 'DELETE ', 'DROP '))


def test_order_qr_link_migration_has_named_fk_and_conservative_backfill():
    path = Path(__file__).parents[1] / 'migrations/versions/f97a405c12de_order_usage_qr_links.py'
    spec = importlib.util.spec_from_file_location('order_qr_links_schema', path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    output = StringIO()
    context = MigrationContext.configure(dialect_name='postgresql', opts={'as_sql': True, 'output_buffer': output})
    with Operations.context(context):
        module.upgrade()
    sql = output.getvalue()
    assert 'fk_sudung_chitiethoadon' in sql and 'ix_SuDungVong_MaChiTietHoaDon' in sql
    assert 'HAVING COUNT(*) = MAX("SoLuong") AND MAX(match_count) = 1' in sql
    assert sql.index('ADD COLUMN') < sql.index('WITH candidates')
    assert 'Token' not in sql and 'DELETE ' not in sql and 'DROP ' not in sql


def test_renewal_reactivation_consent_is_private_by_default_for_existing_invoices():
    path = Path(__file__).parents[1] / 'migrations/versions/e48a062bd937_renewal_reactivation_consent.py'
    spec = importlib.util.spec_from_file_location('renewal_reactivation_schema', path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    output = StringIO()
    context = MigrationContext.configure(dialect_name='postgresql', opts={'as_sql': True, 'output_buffer': output})
    with Operations.context(context):
        module.upgrade()
    sql = output.getvalue()
    assert '"DongYMoChiaSe" BOOLEAN DEFAULT false NOT NULL' in sql
    assert not any(word in sql for word in ('UPDATE ', 'DELETE ', 'DROP '))


def test_consolidating_sharing_preserves_every_previously_blocked_link():
    from sqlalchemy import create_engine, text, inspect
    path = Path(__file__).parents[1] / 'migrations/versions/d65be08731af_consolidate_bracelet_sharing.py'
    spec = importlib.util.spec_from_file_location('single_sharing_schema', path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    engine = create_engine('sqlite://')
    with engine.begin() as connection:
        connection.execute(text('CREATE TABLE "SuDungVong" (id INTEGER PRIMARY KEY, "ChiaSeCongKhai" BOOLEAN NOT NULL, "BiKhoa" BOOLEAN NOT NULL)'))
        connection.execute(text('INSERT INTO "SuDungVong" VALUES (1, true, true), (2, false, false), (3, true, false), (4, false, true)'))
        with Operations.context(MigrationContext.configure(connection)):
            module.upgrade()
        assert connection.execute(text('SELECT "ChiaSeCongKhai" FROM "SuDungVong" ORDER BY id')).scalars().all() == [0, 0, 1, 0]
        assert 'BiKhoa' not in {column['name'] for column in inspect(connection).get_columns('SuDungVong')}
    engine.dispose()


def test_lock_and_renewal_migration_is_additive_and_named():
    path = Path(__file__).parents[1] / 'migrations/versions/c04f7a213b98_owner_bracelet_lock.py'
    spec = importlib.util.spec_from_file_location('lock_renewals_schema', path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    output = StringIO()
    context = MigrationContext.configure(dialect_name='postgresql', opts={'as_sql': True, 'output_buffer': output})
    with Operations.context(context):
        module.upgrade()
    sql = output.getvalue()
    assert sql.count('ADD COLUMN') == 6
    assert '"BiKhoa" BOOLEAN DEFAULT false NOT NULL' in sql
    assert 'uq_giahan_mayeucau' in sql
    assert not any(word in sql for word in ('UPDATE ', 'DELETE ', 'DROP '))
    output.seek(0)
    output.truncate(0)
    with Operations.context(context):
        module.downgrade()
    assert 'DROP CONSTRAINT uq_giahan_mayeucau' in output.getvalue()


def test_public_sharing_migration_defaults_existing_profiles_to_private():
    path = Path(__file__).parents[1] / 'migrations/versions/a91d637ef204_public_bracelet_consent.py'
    spec = importlib.util.spec_from_file_location('public_sharing_schema', path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    output = StringIO()
    context = MigrationContext.configure(dialect_name='postgresql', opts={'as_sql': True, 'output_buffer': output})
    with Operations.context(context):
        module.upgrade()
    sql = output.getvalue()
    assert 'ADD COLUMN "ChiaSeCongKhai" BOOLEAN DEFAULT false NOT NULL' in sql
    assert not any(word in sql for word in ('UPDATE ', 'DELETE ', 'DROP '))


def test_initial_postgres_migration_creates_cover_fk_after_both_tables():
    path = Path(__file__).parents[1] / "migrations/versions/07b2395a2264_initial_bracelet_and_user_schema.py"
    spec = importlib.util.spec_from_file_location("initial_schema", path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    output = StringIO()
    context = MigrationContext.configure(dialect_name="postgresql", opts={"as_sql": True, "output_buffer": output})
    with Operations.context(context):
        module.upgrade()
    sql = output.getvalue()
    assert sql.count("CREATE TABLE") == 12
    assert sql.index('CREATE TABLE "HinhAnhVong"') < sql.index('ALTER TABLE "Vong" ADD CONSTRAINT fk_vong_anh_dai_dien')
    output.truncate(0)
    output.seek(0)
    with Operations.context(context):
        module.downgrade()
    sql = output.getvalue()
    assert sql.index('ALTER TABLE "Vong" DROP CONSTRAINT') < sql.index('DROP TABLE "HinhAnhVong"')


def test_customer_migration_is_additive_and_compiles_for_postgres():
    path = Path(__file__).parents[1] / "migrations/versions/474f7b6846b5_customer_birth_year_cart_and_quantity_.py"
    spec = importlib.util.spec_from_file_location("customer_schema", path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    output = StringIO()
    context = MigrationContext.configure(dialect_name="postgresql", opts={"as_sql": True, "output_buffer": output})
    with Operations.context(context):
        module.upgrade()
    sql = output.getvalue()
    assert sql.count("CREATE TABLE") == 4
    assert 'ADD COLUMN "NamSinh"' in sql
    assert 'ck_nguoidung_namsinh' in sql
    assert 'DROP TABLE' not in sql and 'DROP COLUMN' not in sql
    assert 'MaSuDung' not in sql  # Existing profile FKs already point to SuDungVong.
    output.truncate(0)
    output.seek(0)
    with Operations.context(context):
        module.downgrade()
    sql = output.getvalue()
    assert sql.count('DROP TABLE') == 4


def test_guest_merge_receipt_migration_is_additive():
    path = Path(__file__).parents[1] / "migrations/versions/27dfc47f2feb_guest_cart_merge_receipts.py"
    spec = importlib.util.spec_from_file_location("guest_cart_schema", path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    output = StringIO()
    context = MigrationContext.configure(dialect_name="postgresql", opts={"as_sql": True, "output_buffer": output})
    with Operations.context(context):
        module.upgrade()
    sql = output.getvalue()
    assert sql.count("CREATE TABLE") == 1
    assert '"DongBoGioHang"' in sql
    assert 'PRIMARY KEY ("MaDongBo")' in sql
    assert 'REFERENCES "GioHang"' in sql
    assert 'DROP TABLE' not in sql and 'DROP COLUMN' not in sql


def test_checkout_migration_preserves_old_orders_and_has_named_unique_key():
    path = Path(__file__).parents[1] / "migrations/versions/bf2cb0bf30ff_checkout_order_snapshots_and_tracking.py"
    spec = importlib.util.spec_from_file_location("checkout_schema", path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    output = StringIO()
    context = MigrationContext.configure(dialect_name="postgresql", opts={"as_sql": True, "output_buffer": output})
    with Operations.context(context):
        module.upgrade()
    sql = output.getvalue()
    assert sql.count('ADD COLUMN') == 17
    assert 'uq_hoadon_mayeucau' in sql
    assert 'DROP TABLE' not in sql and 'DROP COLUMN' not in sql
    assert 'UPDATE ' not in sql and 'DELETE ' not in sql
    output.truncate(0)
    output.seek(0)
    with Operations.context(context):
        module.downgrade()
    assert 'DROP CONSTRAINT uq_hoadon_mayeucau' in output.getvalue()
