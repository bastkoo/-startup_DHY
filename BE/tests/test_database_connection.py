import logging

from sqlalchemy.exc import OperationalError, TimeoutError as PoolTimeout

from app.config import database_engine_options
from app.extensions import db
from app.utils.errors import database_failure


def test_postgres_has_timeouts_without_breaking_sqlite_or_explicit_url(monkeypatch):
    monkeypatch.delenv('DATABASE_CONNECT_TIMEOUT', raising=False)
    monkeypatch.delenv('DATABASE_POOL_TIMEOUT', raising=False)
    options = database_engine_options('postgresql+psycopg://localhost/test')
    assert options['connect_args']['connect_timeout'] == 5
    assert options['pool_timeout'] == 5 and options['pool_pre_ping'] is True
    assert options['pool_recycle'] == 300
    assert database_engine_options('sqlite:///:memory:') == {'pool_pre_ping': True}
    assert 'connect_args' not in database_engine_options('postgresql://localhost/test?connect_timeout=12')


def test_readiness_checks_real_database_and_liveness_stays_separate(client):
    result = client.get('/api/v1/health/ready')
    assert result.status_code == 200 and result.json['database'] == 'ok'
    assert result.headers['Cache-Control'] == 'no-store'
    assert client.get('/api/v1/health').status_code == 200


def test_connection_timeout_reports_safe_reason_and_never_logs_driver_secrets(client, monkeypatch, caplog):
    def fail(*args, **kwargs):
        raise OperationalError('Synthetic SQL', {}, TimeoutError('connection timeout password=synthetic-private-value'))
    monkeypatch.setattr(db.session, 'execute', fail)
    with caplog.at_level(logging.ERROR):
        result = client.get('/api/v1/health/ready')
    assert result.status_code == 503 and result.json['code'] == 'database_connection_timeout'
    assert result.headers['Cache-Control'] == 'no-store'
    assert result.headers['Retry-After'] == '5'
    assert 'synthetic-private-value' not in result.get_data(as_text=True) + caplog.text
    assert 'database_connection_timeout' in caplog.text
    assert client.get('/api/v1/health').status_code == 200


def test_pool_and_auth_failures_have_distinct_safe_categories():
    assert database_failure(PoolTimeout('Synthetic'))[0] == 'database_pool_timeout'
    assert database_failure(OperationalError('', {}, Exception('password authentication failed')))[0] == 'database_authentication_failed'
