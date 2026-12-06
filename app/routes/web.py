"""Pages HTML : interface web du gestionnaire de tâches."""
from flask import Blueprint, render_template

web_bp = Blueprint("web", __name__)


@web_bp.get("/")
def index():
    """Page d'accueil : l'interface appelle l'API /api/tasks via fetch."""
    return render_template("index.html")
