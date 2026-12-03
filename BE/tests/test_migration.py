import importlib.util
from io import StringIO
from pathlib import Path

from alembic.migration import MigrationContext
from alembic.operations import Operations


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
