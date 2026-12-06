"""Logs JSON structurés vers stdout (une ligne JSON par événement).

Docker capture stdout : aucun fichier de log n'est écrit.
"""
import json
import logging
import sys
import time
from datetime import datetime, timezone

from flask import g, request

# Chemins exclus des logs de requêtes (évite le bruit des scrapes Prometheus)
EXCLUDED_PATHS = ("/metrics",)

# Champs optionnels recopiés dans le JSON s'ils sont présents sur l'enregistrement
EXTRA_FIELDS = ("method", "path", "status", "duration_ms")

# Nom de notre handler : permet de le retrouver et de le remplacer (pas de doublon)
HANDLER_NAME = "json_stdout"

request_logger = logging.getLogger("app.request")


class JsonFormatter(logging.Formatter):
    """Formate chaque enregistrement de log en une seule ligne JSON."""

    def format(self, record):
        payload = {
            "timestamp": datetime.fromtimestamp(record.created, tz=timezone.utc).isoformat(),
            "level": record.levelname,
            "logger": record.name,
            "message": record.getMessage(),
        }
        for field in EXTRA_FIELDS:
            value = getattr(record, field, None)
            if value is not None:
                payload[field] = value
        if record.exc_info:
            payload["exception"] = self.formatException(record.exc_info)
        # ensure_ascii=True (défaut) : lignes toujours valides, même sur une console non UTF-8
        return json.dumps(payload)


def setup_logging(log_level="INFO"):
    """Configure le root logger : JSON sur stdout, niveau issu de LOG_LEVEL.

    Peut être appelée plusieurs fois (ex. create_app() dans les tests) sans
    empiler de handlers : l'ancien handler JSON est remplacé par un nouveau.
    """
    level = logging.getLevelName(str(log_level).upper())
    if not isinstance(level, int):
        level = logging.INFO

    handler = logging.StreamHandler(sys.stdout)
    handler.set_name(HANDLER_NAME)
    handler.setFormatter(JsonFormatter())

    root = logging.getLogger()
    for existing in list(root.handlers):
        if existing.get_name() == HANDLER_NAME:
            root.removeHandler(existing)
    root.addHandler(handler)
    root.setLevel(level)

    # Les accès HTTP sont déjà journalisés par log_request() : on évite le doublon
    logging.getLogger("werkzeug").setLevel(logging.WARNING)


def log_request(response):
    """Hook after_request : journalise chaque requête HTTP en JSON (sauf /metrics)."""
    if request.path in EXCLUDED_PATHS:
        return response

    start = g.get("start_time")
    duration_ms = None
    if start is not None:
        duration_ms = round((time.perf_counter() - start) * 1000, 2)

    status = response.status_code
    if status >= 500:
        level = logging.ERROR
    elif status >= 400:
        level = logging.WARNING
    else:
        level = logging.INFO

    request_logger.log(
        level,
        "%s %s %s",
        request.method,
        request.path,
        status,
        extra={
            "method": request.method,
            "path": request.path,
            "status": status,
            "duration_ms": duration_ms,
        },
    )
    return response
