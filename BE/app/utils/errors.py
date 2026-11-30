from flask import jsonify
from werkzeug.exceptions import HTTPException


def register_error_handlers(app):
    """Register global JSON error handlers on the Flask app."""

    @app.errorhandler(HTTPException)
    def handle_http_exception(error):
        return jsonify({
            "error": error.name,
            "message": error.description,
            "status_code": error.code,
        }), error.code

    @app.errorhandler(Exception)
    def handle_unexpected_exception(error):
        app.logger.exception("Unhandled exception: %s", error)
        return jsonify({
            "error": "Internal Server Error",
            "message": "An unexpected error occurred.",
            "status_code": 500,
        }), 500
