"""Application factory du Task Manager."""
import os, sys
import logging
import time

from flask import Flask
from sqlalchemy.exc import OperationalError

from app import models  # noqa: F401  (nécessaire pour que create_all() connaisse les tables)
from app.config import Config
from app.extensions import db
from app.logging_config import log_request, setup_logging
from app.metrics import record_request, start_timer
from app.routes.api import api_bp
from app.routes.system import system_bp
from app.routes.web import web_bp

logger = logging.getLogger(__name__)


def _init_database(attempts=5, delay=2):
    """Crée les tables, avec quelques tentatives si Postgres démarre encore (Docker Compose)."""
    for attempt in range(1, attempts + 1):
        try:
            db.create_all()
            return
        except OperationalError:
            logger.warning("Base indisponible (tentative %s/%s)", attempt, attempts)
            db.session.remove()
            if attempt == attempts:
                raise
            time.sleep(delay)


def create_app(config_object=None):
    """Crée et configure l'application Flask.

    config_object : classe ou objet de configuration (ex. config de test SQLite en mémoire).
    Par défaut, utilise app.config.Config (variables d'environnement).
    """
    app = Flask(__name__)
    app.config.from_object(config_object or Config)

    # .get() : une config de test sans LOG_LEVEL ne doit pas faire planter la factory
    setup_logging(app.config.get("LOG_LEVEL", "INFO"))

    db.init_app(app)

    app.before_request(start_timer)
    app.after_request(record_request)
    app.after_request(log_request)

    app.register_blueprint(system_bp)
    app.register_blueprint(api_bp)
    app.register_blueprint(web_bp)

    with app.app_context():
        _init_database()

    return app
