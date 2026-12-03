import pytest
from sqlalchemy import BigInteger, event
from sqlalchemy.ext.compiler import compiles
from app import create_app
from app.extensions import db


@compiles(BigInteger, "sqlite")
def sqlite_bigint(element, compiler, **kwargs):
    # SQLite only autoincrements an INTEGER primary key; production stays BIGINT.
    return "INTEGER"


@pytest.fixture
def app():
    """Create application for testing."""
    app = create_app("testing")
    with app.app_context():
        @event.listens_for(db.engine, "connect")
        def enable_foreign_keys(connection, _):
            connection.execute("PRAGMA foreign_keys=ON")

        db.create_all()
        yield app
        db.session.remove()
        db.drop_all()


@pytest.fixture
def client(app):
    """Return Flask test client."""
    return app.test_client()
