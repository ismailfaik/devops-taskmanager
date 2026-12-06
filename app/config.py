"""Configuration de l'application, lue depuis les variables d'environnement.

Aucun secret n'est codé en dur : les valeurs par défaut ci-dessous sont
inoffensives et uniquement destinées au développement local.
"""
import os

from dotenv import load_dotenv

# Charge un éventuel fichier .env local (sans écraser les variables déjà définies)
load_dotenv()


class Config:
    """Configuration par défaut, utilisée par create_app()."""

    SECRET_KEY = os.getenv("SECRET_KEY", "dev-only-change-me")
    # Repli sur SQLite local si DATABASE_URL n'est pas défini (dev et tests sans Postgres)
    SQLALCHEMY_DATABASE_URI = os.getenv("DATABASE_URL", "sqlite:///local.db")
    SQLALCHEMY_TRACK_MODIFICATIONS = False
    LOG_LEVEL = os.getenv("LOG_LEVEL", "INFO")
    APP_PORT = int(os.getenv("APP_PORT", "5000"))
