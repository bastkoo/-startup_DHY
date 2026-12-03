from functools import wraps

from flask import abort, current_app, g, request
from itsdangerous import BadSignature, SignatureExpired, URLSafeTimedSerializer

from app.extensions import db
from app.models import NguoiDung


def token_serializer():
    return URLSafeTimedSerializer(current_app.config["SECRET_KEY"], salt="admin-login-v1")


def issue_token(user):
    return token_serializer().dumps({"user_id": user.MaNguoiDung})


def require_user(manager=False):
    def decorate(view):
        @wraps(view)
        def wrapped(*args, **kwargs):
            scheme, _, token = request.headers.get("Authorization", "").partition(" ")
            if scheme.lower() != "bearer" or not token:
                abort(401, description="Vui lòng đăng nhập để tiếp tục.")
            try:
                payload = token_serializer().loads(token, max_age=8 * 60 * 60)
                user = db.session.get(NguoiDung, payload["user_id"])
            except (BadSignature, SignatureExpired, KeyError, TypeError):
                abort(401, description="Phiên đăng nhập hết hạn. Vui lòng đăng nhập lại.")
            if user is None or user.DangHoatDong:
                abort(401, description="Tài khoản không tồn tại hoặc đã bị khóa.")
            if manager and user.VaiTro != 1:
                abort(403, description="Chức năng này chỉ dành cho quản lý.")
            g.current_user = user
            return view(*args, **kwargs)
        return wrapped
    return decorate
