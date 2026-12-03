from flask import Blueprint

from app.routes.health_routes import health_bp
from app.routes.admin_routes import admin_bp
from app.routes.customer_routes import customer_bp
from app.routes.order_routes import orders_bp
from app.routes.public_bracelet_routes import public_bracelets_bp
from app.routes.renewal_routes import renewals_bp
from app.routes.medical_review_routes import medical_reviews_bp
from app.routes.admin_usage_routes import admin_usages_bp
from app.routes.payment_routes import payments_bp, payment_compat_bp

api_bp = Blueprint("api", __name__, url_prefix="/api/v1")
api_bp.register_blueprint(health_bp)
api_bp.register_blueprint(admin_bp)
api_bp.register_blueprint(customer_bp)
api_bp.register_blueprint(orders_bp)
api_bp.register_blueprint(public_bracelets_bp)
api_bp.register_blueprint(renewals_bp)
api_bp.register_blueprint(medical_reviews_bp)
api_bp.register_blueprint(admin_usages_bp)
api_bp.register_blueprint(payments_bp)


def register_routes(app):
    """Register all application blueprints."""
    app.register_blueprint(api_bp)
    app.register_blueprint(payment_compat_bp, url_prefix='/api')
