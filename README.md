# DevOps Task Manager

Application web de gestion de tâches (Flask + PostgreSQL) servant de support à un **pipeline CI/CD complet** dans un environnement **multi-conteneurs**. Projet universitaire DevOps réalisé en équipe de 4.

> L'application est volontairement simple : l'objectif principal est de démontrer l'automatisation de bout en bout, du `git push` au déploiement en direct.

## Objectif

À chaque `git push`, le pipeline GitHub Actions doit automatiquement :

1. exécuter les tests et mesurer la couverture ;
2. lancer l'analyse de qualité et de sécurité ;
3. construire l'image Docker et la pousser sur Docker Hub ;
4. déployer sur une VM Ubuntu pour que la modification apparaisse en direct.

## Stack technique

| Domaine | Outils |
|---|---|
| Application | Python 3.12, Flask, Flask-SQLAlchemy, Tailwind CSS (CDN) |
| Base de données | PostgreSQL |
| Tests & qualité | pytest, pytest-cov, flake8 |
| Sécurité | Bandit (SAST), Gitleaks (secrets), Trivy (image Docker) |
| CI/CD | GitHub Actions |
| Conteneurisation | Docker, Docker Compose, Docker Hub |
| Déploiement | VM Ubuntu avec Docker Compose |
| Supervision & logs | Logs JSON sur stdout, Dozzle, Prometheus, Grafana |

## Architecture

```
 git push
    │
    ▼
┌──────────────────────── GitHub Actions ────────────────────────┐
│  Tests/Lint  ─►  Sécurité  ─►  Build image  ─►  Push Docker Hub │
└─────────────────────────────────────────────────┬──────────────┘
                                                   │ déploiement (CD)
                                                   ▼
┌──────────────────── VM Ubuntu (Docker Compose) ────────────────┐
│  ┌────────────┐   ┌────────────┐   ┌────────┐                  │
│  │ App Flask  │──►│ PostgreSQL │   │ Dozzle │  (logs)          │
│  │ /health    │   └────────────┘   └────────┘                  │
│  │ /metrics   │──────────────► Prometheus ──► Grafana          │
│  └────────────┘                                                 │
└─────────────────────────────────────────────────────────────────┘
```

## Équipe et rôles

| Membre | Responsabilités |
|---|---|
| **Ismail** | Application Flask + PostgreSQL, structure du dépôt et branches, `/health`, `/metrics`, logs JSON, intégration Dozzle, README |
| **Maroua** | Tests (pytest), couverture, flake8, sécurité (Bandit, Gitleaks, Trivy), jobs CI, rapport final |
| **Yassine** | Dockerfile, docker-compose.yml, squelette du workflow, build & push Docker Hub, secrets GitHub |
| **Safaa** | VM Ubuntu, déploiement continu (CD), Prometheus + Grafana, alertes, scénario de démo |

## Structure du dépôt

```
devops-taskmanager/
├── .github/workflows/   # Pipeline CI/CD (ci-cd.yml)
├── app/                 # Application Flask (factory, services, routes, templates)
├── tests/               # Tests pytest
├── docker/              # Fichiers Docker
├── monitoring/          # Prometheus, Grafana
├── wsgi.py              # Point d'entrée gunicorn
├── requirements.txt     # Dépendances de production
├── requirements-dev.txt # Dépendances de développement
├── .env.example         # Variables d'environnement (valeurs factices)
├── .flake8              # Configuration du linter
├── CONTRIBUTING.md      # Stratégie de branches et règles de PR
└── README.md
```

## Installation et lancement local

> Statut : l'application dispose du squelette (modèle `Task`, `/health`, `/metrics`). L'API `/api/tasks` et l'interface HTML arrivent aux étapes 5 et 6.

**Prérequis :** Python 3.12, Git, Docker (pour PostgreSQL et Docker Compose).

```bash
# 1. Cloner le dépôt
git clone <URL_DU_REPO>
cd devops-taskmanager

# 2. (Optionnel) Configuration locale
#    Sans fichier .env, l'application utilise SQLite (instance/local.db) : aucun Postgres requis.
#    Si vous copiez .env.example, DATABASE_URL pointe vers l'hôte Docker "db" : en lancement
#    hors Docker, remplacez-le par sqlite:///local.db ou par postgresql://...@localhost:5432/...
cp .env.example .env

# 3. Environnement virtuel et dépendances
python -m venv .venv
source .venv/bin/activate        # Windows : .venv\Scripts\activate
pip install -r requirements.txt -r requirements-dev.txt

# 4. Lancer l'application en développement
flask --app wsgi run --port 5000
```

Lancement complet avec conteneurs (une fois le `docker-compose.yml` disponible) :

```bash
docker compose up --build
```

## Lancement en production (Gunicorn)

```bash
gunicorn --workers 1 --threads 4 --bind 0.0.0.0:5000 wsgi:app
```

**Pourquoi `--workers 1` est indispensable :** la bibliothèque `prometheus_client` stocke les métriques en mémoire du processus. Avec plusieurs workers, chaque scrape de `/metrics` interrogerait un worker différent et les compteurs seraient incohérents (valeurs qui montent et descendent). La concurrence est assurée par `--threads 4`, ce qui suffit largement pour ce projet.

Le bind `0.0.0.0` est volontairement dans la commande gunicorn (donc dans le Dockerfile), jamais dans le code Python (règle Bandit B104).

## Variables d'environnement

| Variable | Description | Exemple |
|---|---|---|
| `FLASK_ENV` | Mode de l'application | `production` |
| `APP_PORT` | Port d'écoute | `5000` |
| `SECRET_KEY` | Clé de session Flask | `change-me` |
| `DATABASE_URL` | Connexion PostgreSQL | `postgresql://taskuser:taskpass@db:5432/taskdb` |
| `LOG_LEVEL` | Niveau de logs | `INFO` |

Aucun secret réel n'est versionné : voir `.env.example` et `CONTRIBUTING.md`.

## Endpoints

L'application écoute sur le port **5000**.

### `GET /health`
Sonde de santé : exécute `SELECT 1` sur la base. Utilisable comme healthcheck Docker et sonde de supervision.

| Cas | Code HTTP | Réponse JSON |
|---|---|---|
| Base accessible | `200` | `{"status": "ok", "db": "up"}` |
| Base injoignable | `503` | `{"status": "error", "db": "down"}` |

### `GET /metrics`
Métriques au format texte Prometheus (`Content-Type: text/plain; version=0.0.4; charset=utf-8`), toujours en `200`, même si la base est indisponible. L'endpoint `/metrics` n'est pas compté dans ses propres métriques.

| Métrique | Type | Labels | Description |
|---|---|---|---|
| `http_requests_total` | Counter | `method`, `endpoint`, `status` | Nombre de requêtes HTTP |
| `http_request_duration_seconds` | Histogram | `method`, `endpoint` | Durée de traitement des requêtes |
| `tasks_total` | Gauge | `status` (`todo`, `in_progress`, `done`) | Nombre de tâches par statut |

Le label `endpoint` contient le motif de route (ex. `/api/tasks/<int:task_id>`), ou `unmatched` pour une URL inconnue.

Exemple de configuration de scrape Prometheus :

```yaml
scrape_configs:
  - job_name: "taskmanager"
    metrics_path: /metrics
    static_configs:
      - targets: ["app:5000"]
```

Les endpoints `/api/tasks` seront documentés à l'étape 5.

## Qualité et sécurité

```bash
flake8 .          # style de code
bandit -r app     # analyse de sécurité statique
pytest --cov=app  # tests et couverture
```

## Contribution

Stratégie de branches (`main`, `dev`, `feature/<prénom>-<sujet>`) et règles de Pull Request : voir [CONTRIBUTING.md](CONTRIBUTING.md).
