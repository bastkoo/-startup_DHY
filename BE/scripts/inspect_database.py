"""Read schema names only; never print connection credentials or user records."""
from sqlalchemy import inspect

from app import create_app
from app.extensions import db

app = create_app()
with app.app_context():
    inspector = inspect(db.engine)
    print("Default schema:", inspector.default_schema_name)
    print("Tables:", ", ".join(inspector.get_table_names()) or "(empty)")
    print("Expected tables:", ", ".join(sorted(db.metadata.tables)))
