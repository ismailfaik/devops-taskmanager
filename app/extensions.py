"""Extensions Flask partagées (instanciées ici pour éviter les imports circulaires)."""
from flask_sqlalchemy import SQLAlchemy

db = SQLAlchemy()
