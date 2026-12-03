from flask import Blueprint

from app.routes.health_routes import health_bp
from app.routes.admin_routes import admin_bp
from app.routes.customer_routes import customer_bp

api_bp = Blueprint("api", __name__, url_prefix="/api/v1")
api_bp.register_blueprint(health_bp)
api_bp.register_blueprint(admin_bp)
api_bp.register_blueprint(customer_bp)


def register_routes(app):
    """Register all application blueprints."""
    app.register_blueprint(api_bp)
