"""Fixtures pytest partagées par tous les tests.

Chaque test reçoit une application neuve avec une base SQLite en mémoire :
aucun Postgres n'est nécessaire, et les tests sont isolés les uns des autres.
"""
import pytest

from app import create_app
from app.extensions import db


class TestConfig:
    """Configuration de test : SQLite en mémoire, logs réduits aux avertissements."""

    __test__ = False  # empêche pytest de collecter cette classe comme une classe de tests

    TESTING = True
    SECRET_KEY = "test-secret"
    SQLALCHEMY_DATABASE_URI = "sqlite:///:memory:"
    SQLALCHEMY_TRACK_MODIFICATIONS = False
    LOG_LEVEL = "WARNING"


@pytest.fixture()
def app():
    """Application Flask de test (tables créées par create_app, supprimées au teardown)."""
    flask_app = create_app(TestConfig)
    yield flask_app
    with flask_app.app_context():
        db.session.remove()
        db.drop_all()


@pytest.fixture()
def client(app):
    """Client HTTP de test Flask."""
    return app.test_client()
