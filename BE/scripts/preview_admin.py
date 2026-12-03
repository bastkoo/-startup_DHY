"""Isolated local UI verification server. Never connects to Neon or persists data."""
from sqlalchemy import BigInteger, event
from sqlalchemy.ext.compiler import compiles

from app import create_app
from app.extensions import db
from app.models import NguoiDung


@compiles(BigInteger, "sqlite")
def sqlite_bigint(element, compiler, **kwargs):
    return "INTEGER"


app = create_app("testing")
with app.app_context():
    @event.listens_for(db.engine, "connect")
    def enable_foreign_keys(connection, _):
        connection.execute("PRAGMA foreign_keys=ON")

    db.create_all()
    db.session.add(NguoiDung(HoTen="Quản lý kiểm thử", SDT="0900000001", VaiTro=1))
    db.session.commit()

if __name__ == "__main__":
    app.run(host="127.0.0.1", port=5000, debug=False)
