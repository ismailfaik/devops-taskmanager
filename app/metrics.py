"""Métriques Prometheus et helpers d'instrumentation Flask.

Les compteurs sont stockés en mémoire du processus : c'est pourquoi gunicorn
doit tourner avec --workers 1 (voir README).
"""
import logging
import time

from flask import g, request
from prometheus_client import Counter, Gauge, Histogram
from sqlalchemy import func
from sqlalchemy.exc import SQLAlchemyError

from app.extensions import db
from app.models import TASK_STATUSES, Task

logger = logging.getLogger(__name__)

# Chemins exclus de l'instrumentation (évite que /metrics se compte lui-même)
EXCLUDED_PATHS = ("/metrics",)

REQUEST_COUNT = Counter(
    "http_requests_total",
    "Nombre total de requêtes HTTP",
    ["method", "endpoint", "status"],
)
REQUEST_LATENCY = Histogram(
    "http_request_duration_seconds",
    "Durée de traitement des requêtes HTTP en secondes",
    ["method", "endpoint"],
)
TASKS_GAUGE = Gauge(
    "tasks_total",
    "Nombre de tâches par statut",
    ["status"],
)


def start_timer():
    """Hook before_request : mémorise l'heure de début de la requête."""
    g.start_time = time.perf_counter()


def record_request(response):
    """Hook after_request : enregistre compteur et durée (sauf chemins exclus)."""
    if request.path in EXCLUDED_PATHS:
        return response
    start = g.get("start_time")
    # On utilise la route (ex. /api/tasks/<int:task_id>) et non l'URL réelle,
    # pour limiter le nombre de séries de métriques.
    endpoint = request.url_rule.rule if request.url_rule else "unmatched"
    REQUEST_COUNT.labels(request.method, endpoint, str(response.status_code)).inc()
    if start is not None:
        REQUEST_LATENCY.labels(request.method, endpoint).observe(time.perf_counter() - start)
    return response


def update_tasks_gauge():
    """Met à jour le gauge tasks_total depuis la base (0 pour les statuts absents)."""
    try:
        rows = db.session.query(Task.status, func.count(Task.id)).group_by(Task.status).all()
    except SQLAlchemyError:
        db.session.rollback()
        logger.warning("Impossible de mettre à jour tasks_total : base indisponible")
        return
    counts = dict(rows)
    for status in TASK_STATUSES:
        TASKS_GAUGE.labels(status=status).set(counts.get(status, 0))
