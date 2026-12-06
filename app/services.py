"""Logique métier des tâches (CRUD + validation).

Cette couche n'importe RIEN de Flask (ni request, ni jsonify) : elle lève des
exceptions métier que les routes traduisent en codes HTTP. Elle peut donc être
testée directement avec pytest, sans passer par le client HTTP.
"""
from app.extensions import db
from app.models import TASK_STATUSES, Task

MAX_TITLE_LENGTH = 200

# Champs modifiables via update_task() (id et created_at ne le sont jamais)
UPDATABLE_FIELDS = ("title", "description", "status")


class ValidationError(Exception):
    """Données invalides (titre vide, statut inconnu...) : se traduit par un HTTP 400."""


class TaskNotFound(Exception):
    """Tâche inexistante : se traduit par un HTTP 404."""


def _clean_title(title):
    """Valide et nettoie le titre (obligatoire, non vide, 200 caractères max)."""
    if not isinstance(title, str):
        raise ValidationError("Le titre est obligatoire et doit être une chaîne de caractères")
    title = title.strip()
    if not title:
        raise ValidationError("Le titre ne peut pas être vide")
    if len(title) > MAX_TITLE_LENGTH:
        raise ValidationError(f"Le titre ne doit pas dépasser {MAX_TITLE_LENGTH} caractères")
    return title


def _clean_description(description):
    """Valide la description (optionnelle : None devient une chaîne vide)."""
    if description is None:
        return ""
    if not isinstance(description, str):
        raise ValidationError("La description doit être une chaîne de caractères")
    return description.strip()


def _check_status(status):
    """Vérifie que le statut appartient à TASK_STATUSES."""
    if status not in TASK_STATUSES:
        allowed = ", ".join(TASK_STATUSES)
        raise ValidationError(f"Statut invalide : les valeurs autorisées sont {allowed}")
    return status


def list_tasks():
    """Retourne toutes les tâches, triées par id croissant."""
    return db.session.execute(db.select(Task).order_by(Task.id)).scalars().all()


def get_task(task_id):
    """Retourne une tâche ou lève TaskNotFound."""
    task = db.session.get(Task, task_id)
    if task is None:
        raise TaskNotFound(f"Tâche {task_id} introuvable")
    return task


def create_task(title, description=""):
    """Crée une tâche (statut initial : todo) ou lève ValidationError."""
    task = Task(
        title=_clean_title(title),
        description=_clean_description(description),
        status="todo",
    )
    db.session.add(task)
    db.session.commit()
    return task


def update_task(task_id, **fields):
    """Met à jour partiellement une tâche (seuls les champs fournis changent).

    Lève TaskNotFound si la tâche n'existe pas, ValidationError si un champ est
    invalide ou si aucun champ modifiable n'est fourni. Tout est validé avant
    la moindre écriture : pas de mise à jour partielle en cas d'erreur.
    """
    task = get_task(task_id)
    updates = {key: value for key, value in fields.items() if key in UPDATABLE_FIELDS}
    if not updates:
        raise ValidationError("Aucun champ modifiable fourni (title, description, status)")

    if "title" in updates:
        updates["title"] = _clean_title(updates["title"])
    if "description" in updates:
        updates["description"] = _clean_description(updates["description"])
    if "status" in updates:
        updates["status"] = _check_status(updates["status"])

    for key, value in updates.items():
        setattr(task, key, value)
    db.session.commit()
    return task


def delete_task(task_id):
    """Supprime une tâche ou lève TaskNotFound."""
    task = get_task(task_id)
    db.session.delete(task)
    db.session.commit()
