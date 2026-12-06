"""API REST JSON des tâches : /api/tasks.

Les routes ne contiennent aucune logique : elles lisent la requête, appellent
app.services et traduisent les exceptions métier en codes HTTP.
"""
from flask import Blueprint, jsonify, request

from app.services import (
    UPDATABLE_FIELDS,
    TaskNotFound,
    ValidationError,
    create_task,
    delete_task,
    get_task,
    list_tasks,
    update_task,
)

api_bp = Blueprint("api", __name__, url_prefix="/api/tasks")


@api_bp.errorhandler(ValidationError)
def handle_validation_error(error):
    """ValidationError -> 400 avec un message JSON."""
    return jsonify({"error": str(error)}), 400


@api_bp.errorhandler(TaskNotFound)
def handle_task_not_found(error):
    """TaskNotFound -> 404 avec un message JSON."""
    return jsonify({"error": str(error)}), 404


def _json_body():
    """Lit le corps JSON ; lève ValidationError s'il est absent, invalide ou n'est pas un objet."""
    payload = request.get_json(silent=True)
    if not isinstance(payload, dict):
        raise ValidationError("Corps de requête JSON absent ou invalide (objet attendu)")
    return payload


@api_bp.get("")
def api_list_tasks():
    """Liste des tâches (200)."""
    return jsonify([task.to_dict() for task in list_tasks()]), 200


@api_bp.post("")
def api_create_task():
    """Crée une tâche (201) ou renvoie 400 si les données sont invalides."""
    payload = _json_body()
    task = create_task(payload.get("title"), payload.get("description", ""))
    return jsonify(task.to_dict()), 201


@api_bp.get("/<int:task_id>")
def api_get_task(task_id):
    """Détail d'une tâche (200) ou 404."""
    return jsonify(get_task(task_id).to_dict()), 200


@api_bp.put("/<int:task_id>")
def api_update_task(task_id):
    """Mise à jour partielle (200), 400 si invalide, 404 si inconnue."""
    payload = _json_body()
    # On ne transmet que les champs modifiables : les autres clés sont ignorées
    fields = {key: value for key, value in payload.items() if key in UPDATABLE_FIELDS}
    task = update_task(task_id, **fields)
    return jsonify(task.to_dict()), 200


@api_bp.delete("/<int:task_id>")
def api_delete_task(task_id):
    """Supprime une tâche (204, réponse vide) ou 404."""
    delete_task(task_id)
    return "", 204
