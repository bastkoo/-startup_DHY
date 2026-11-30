from flask import jsonify


def get_health():
    """Return service health status response."""
    return jsonify({
        "status": "ok",
        "service": "backend-api",
    }), 200
