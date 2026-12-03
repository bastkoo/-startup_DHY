import click

from app.extensions import db
from app.models import NguoiDung
from app.services.admin_service import lock_phone
from sqlalchemy import inspect


def register_commands(app):
    @app.cli.command("seed-manager")
    @click.option("--phone", required=True, help="Vietnamese phone number (10 digits).")
    @click.option("--name", default="Quản lý", show_default=True)
    def seed_manager(phone, name):
        """Create the requested manager without changing database schema."""
        import re
        if not re.fullmatch(r"0[35789]\d{8}", phone) or not name.strip() or len(name.strip()) > 255:
            raise click.ClickException("Số điện thoại hoặc họ tên không hợp lệ.")
        if not inspect(db.engine).has_table("NguoiDung"):
            raise click.ClickException("Chưa có bảng NguoiDung. Cần áp dụng migration đã kiểm tra trước khi cấp tài khoản.")
        lock_phone(phone)
        matches = db.session.scalars(db.select(NguoiDung).where(NguoiDung.SDT == phone)).all()
        if len(matches) > 1:
            raise click.ClickException("Có nhiều tài khoản trùng số điện thoại; cần kiểm tra trước.")
        if matches:
            user = matches[0]
            user.VaiTro = 1
            user.DangHoatDong = False
        else:
            db.session.add(NguoiDung(HoTen=name.strip(), SDT=phone, VaiTro=1, DangHoatDong=False))
        db.session.commit()
        click.echo("Tài khoản quản lý đã sẵn sàng (vai trò 1, không bị khóa).")
