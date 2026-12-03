from flask import jsonify
from werkzeug.exceptions import HTTPException
from sqlalchemy.exc import SQLAlchemyError, OperationalError, TimeoutError as PoolTimeout
from app.extensions import db


def database_failure(error):
    """Classify without logging DSNs, parameters, credentials or driver error text."""
    original = getattr(error, 'orig', error)
    message = str(original).lower()
    sqlstate = getattr(original, 'sqlstate', None)
    if isinstance(error, PoolTimeout):
        return 'database_pool_timeout', 'Các kết nối dữ liệu đang bận. Vui lòng thử lại sau.'
    if sqlstate == '57014':
        return 'database_query_timeout', 'Truy vấn dữ liệu quá thời gian cho phép. Vui lòng thử lại.'
    if isinstance(error, OperationalError):
        if 'timeout' in message or 'timed out' in message or type(original).__name__ == 'ConnectionTimeout':
            return 'database_connection_timeout', 'Kết nối tới Neon bị hết thời gian chờ. Vui lòng kiểm tra kết nối mạng tới CSDL và thử lại.'
        if sqlstate == '28P01' or 'password authentication failed' in message:
            return 'database_authentication_failed', 'Máy chủ chưa xác thực được kết nối CSDL. Vui lòng liên hệ quản lý.'
        return 'database_connection_failed', 'Kết nối tới CSDL bị gián đoạn. Vui lòng thử lại sau.'
    return 'database_request_failed', 'Không thể truy cập dữ liệu. Vui lòng thử lại sau.'


def register_error_handlers(app):
    """Register global JSON error handlers on the Flask app."""

    @app.errorhandler(HTTPException)
    def handle_http_exception(error):
        db.session.rollback()
        return jsonify({
            "error": error.name,
            "message": error.description,
            "status_code": error.code,
        }), error.code

    @app.errorhandler(Exception)
    def handle_unexpected_exception(error):
        db.session.rollback()
        app.logger.error("Unhandled exception: %s", type(error).__name__)
        return jsonify({
            "error": "Internal Server Error",
            "message": "An unexpected error occurred.",
            "status_code": 500,
        }), 500
    @app.errorhandler(SQLAlchemyError)
    def handle_database_exception(error):
        db.session.rollback()
        code, message = database_failure(error)
        app.logger.error("Database request failed: %s code=%s", type(error).__name__, code)
        response = jsonify({"message": message, "code": code, "status_code": 503})
        response.status_code = 503
        response.headers['Cache-Control'] = 'no-store'
        response.headers['Retry-After'] = '5'
        return response
