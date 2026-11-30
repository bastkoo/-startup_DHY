from flask import Blueprint

from app.routes.health_routes import health_bp

api_bp = Blueprint("api", __name__, url_prefix="/api/v1")
api_bp.register_blueprint(health_bp)


def register_routes(app):
    """Register all application blueprints."""
    app.register_blueprint(api_bp)
