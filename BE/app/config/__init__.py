import os
import secrets
from dotenv import load_dotenv
from sqlalchemy.engine import make_url

load_dotenv()


def database_engine_options(uri):
    options = {"pool_pre_ping": True}
    if uri and make_url(uri).get_backend_name() == 'postgresql':
        url = make_url(uri)
        # Keep an explicit timeout from DATABASE_URL; otherwise bound each host attempt.
        if 'connect_timeout' not in url.query:
            options['connect_args'] = {'connect_timeout': int(os.getenv('DATABASE_CONNECT_TIMEOUT', '5'))}
        options['pool_timeout'] = int(os.getenv('DATABASE_POOL_TIMEOUT', '5'))
        options['pool_recycle'] = 300
    return options


class BaseConfig:
    """Base configuration shared across all environments."""
    SECRET_KEY = os.getenv("SECRET_KEY") or secrets.token_hex(32)
    # Load the Neon connection string from .env.
    SQLALCHEMY_DATABASE_URI = os.getenv("DATABASE_URL")
    SQLALCHEMY_TRACK_MODIFICATIONS = False
    SQLALCHEMY_ENGINE_OPTIONS = database_engine_options(SQLALCHEMY_DATABASE_URI)
    JSON_SORT_KEYS = False
    MAX_CONTENT_LENGTH = 12 * 1024 * 1024


class DevelopmentConfig(BaseConfig):
    """Development environment configuration."""
    DEBUG = True


class TestingConfig(BaseConfig):
    """Testing environment configuration."""
    TESTING = True
    SQLALCHEMY_DATABASE_URI = "sqlite:///:memory:"
    SQLALCHEMY_ENGINE_OPTIONS = {"pool_pre_ping": True}


class ProductionConfig(BaseConfig):
    """Production environment configuration."""
    DEBUG = False


config_by_name = {
    "development": DevelopmentConfig,
    "testing": TestingConfig,
    "production": ProductionConfig,
}
