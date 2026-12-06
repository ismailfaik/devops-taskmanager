"""Endpoints techniques : /health (sonde) et /metrics (Prometheus)."""
import logging

from flask import Blueprint, Response, jsonify
from prometheus_client import CONTENT_TYPE_LATEST, generate_latest
from sqlalchemy import text
from sqlalchemy.exc import SQLAlchemyError

from app.extensions import db
from app.metrics import update_tasks_gauge

logger = logging.getLogger(__name__)

system_bp = Blueprint("system", __name__)


@system_bp.get("/health")
def health():
    """Teste la connexion à la base : 200 si OK, 503 sinon."""
    try:
        db.session.execute(text("SELECT 1"))
    except SQLAlchemyError:
        db.session.rollback()
        logger.error("Health check en échec : base de données injoignable")
        return jsonify({"status": "error", "db": "down"}), 503
    return jsonify({"status": "ok", "db": "up"}), 200


@system_bp.get("/metrics")
def metrics():
    """Expose les métriques au format texte Prometheus."""
    update_tasks_gauge()
    return Response(generate_latest(), content_type=CONTENT_TYPE_LATEST)
