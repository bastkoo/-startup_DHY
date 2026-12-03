from flask import jsonify
from werkzeug.exceptions import HTTPException
from sqlalchemy.exc import SQLAlchemyError
from app.extensions import db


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
        app.logger.error("Database request failed: %s", type(error).__name__)
        return jsonify({"message": "Không thể truy cập dữ liệu. Vui lòng thử lại sau.",
                        "status_code": 503}), 503
