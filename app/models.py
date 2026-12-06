"""Modèles de données."""
from datetime import datetime, timezone

from app.extensions import db

# Statuts autorisés pour une tâche (utilisés aussi par la couche services à l'étape 5)
TASK_STATUSES = ("todo", "in_progress", "done")


def _utcnow():
    """Retourne la date/heure courante en UTC (avec fuseau)."""
    return datetime.now(timezone.utc)


class Task(db.Model):
    """Une tâche du gestionnaire (À faire, En cours, Terminé)."""

    __tablename__ = "tasks"

    id = db.Column(db.Integer, primary_key=True)
    title = db.Column(db.String(200), nullable=False)
    description = db.Column(db.Text, nullable=False, default="")
    status = db.Column(db.String(20), nullable=False, default="todo")
    created_at = db.Column(db.DateTime(timezone=True), nullable=False, default=_utcnow)

    def to_dict(self):
        """Sérialise la tâche en dictionnaire JSON-compatible (date en ISO 8601, UTC)."""
        created = self.created_at
        if created is not None and created.tzinfo is None:
            # SQLite renvoie des dates naïves : on les considère comme UTC
            created = created.replace(tzinfo=timezone.utc)
        return {
            "id": self.id,
            "title": self.title,
            "description": self.description,
            "status": self.status,
            "created_at": created.isoformat() if created else None,
        }
