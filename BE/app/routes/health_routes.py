from flask import Blueprint, jsonify
from sqlalchemy import text
from app.extensions import db

from app.controllers.health_controller import get_health

health_bp = Blueprint("health", __name__)
health_bp.add_url_rule("/health", view_func=get_health, methods=["GET"])


@health_bp.get('/health/ready')
def readiness():
    db.session.execute(text('SELECT 1')).scalar_one()
    response = jsonify({'status': 'ok', 'service': 'backend-api', 'database': 'ok'})
    response.headers['Cache-Control'] = 'no-store'
    return response
