import os
from flask import Flask

from app.config import config_by_name
from app.extensions import cors, db, migrate
from app.routes import register_routes
from app.utils.errors import register_error_handlers


def create_app(config_name=None):
    """Application factory for the Flask backend."""
    if config_name is None:
        config_name = os.getenv("FLASK_ENV", "development")

    app = Flask(__name__)
    app.config.from_object(config_by_name.get(config_name, config_by_name["development"]))
    from app.services.sepay_gateway import load_config
    load_config(app)

    # Initialize extensions
    db.init_app(app)
    from app import models  # Register model metadata for migrations and queries.
    migrate.init_app(app, db)
    cors.init_app(app, resources={r"/api/*": {"origins": os.getenv("CORS_ORIGINS", "*")}})

    # Register routes and error handlers
    register_routes(app)
    register_error_handlers(app)

    from app.commands import register_commands
    register_commands(app)

    return app
