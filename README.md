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

> Statut : l'application est complète (v1) : interface web, API `/api/tasks`, `/health`, `/metrics`, logs JSON et tests de fumée. Le lancement avec conteneurs dépend du `docker-compose.yml` (Yassine).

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

### `GET /` (interface web)

Page HTML du gestionnaire de tâches (réponse `200`, `text/html`) : formulaire d'ajout, tâches réparties en trois colonnes (**À faire**, **En cours**, **Terminé**) avec compteurs, boutons pour changer le statut ou supprimer, et bandeau d'alerte en cas d'erreur de l'API.

- Tailwind CSS est chargé via CDN : le **navigateur** doit avoir accès à Internet.
- Toutes les actions de la page passent par `fetch` vers `/api/tasks` (JavaScript vanilla, DOM construit avec `textContent`, sans `innerHTML`). Chaque clic génère donc un log JSON et incrémente les métriques Prometheus, ce qui est pratique pour la démo.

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

### API REST `/api/tasks`

> **Contrat figé** : toute modification (URLs, noms de champs, codes HTTP, format d'erreur) doit être annoncée à l'équipe avant d'être mergée.

| Méthode | URL | Corps JSON | Succès | Erreurs |
|---|---|---|---|---|
| `GET` | `/api/tasks` | – | `200` + liste de tâches (triée par `id`) | – |
| `POST` | `/api/tasks` | `title` (obligatoire), `description` (optionnel) | `201` + tâche créée (statut `todo`) | `400` |
| `GET` | `/api/tasks/<id>` | – | `200` + tâche | `404` |
| `PUT` | `/api/tasks/<id>` | au moins un champ parmi `title`, `description`, `status` | `200` + tâche mise à jour | `400`, `404` |
| `DELETE` | `/api/tasks/<id>` | – | `204` (réponse vide) | `404` |

**Format d'une tâche (objet `Task`) :**

```json
{
  "id": 1,
  "title": "Écrire le rapport",
  "description": "Première version",
  "status": "todo",
  "created_at": "2026-12-06T10:15:30.123456+00:00"
}
```

`status` vaut `todo`, `in_progress` ou `done`. `created_at` est en ISO 8601, UTC.

**Règles de validation :**

- `title` : obligatoire, chaîne de caractères, espaces de début/fin supprimés, non vide, 200 caractères maximum.
- `description` : optionnelle (chaîne vide par défaut), chaîne de caractères.
- `status` : uniquement `todo`, `in_progress` ou `done` (à la création, le statut est toujours `todo`).
- `PUT` est une **mise à jour partielle** : seuls les champs fournis changent. Les clés inconnues (`id`, `created_at`...) sont ignorées ; si aucun champ modifiable n'est fourni, la réponse est `400`.
- Un corps absent, non JSON ou qui n'est pas un objet JSON renvoie `400` (pensez à l'en-tête `Content-Type: application/json`).

**Format des erreurs** (`400` et `404`) :

```json
{"error": "Le titre ne peut pas être vide"}
```

**Exemples `curl`** (adapter le port si besoin) :

```bash
# Créer une tâche (201)
curl -i -X POST http://localhost:5000/api/tasks \
  -H "Content-Type: application/json" \
  -d '{"title": "Write report", "description": "First draft"}'

# Lister les tâches (200)
curl -i http://localhost:5000/api/tasks

# Détail d'une tâche (200, ou 404 si elle n'existe pas)
curl -i http://localhost:5000/api/tasks/1

# Passer une tâche en cours (200)
curl -i -X PUT http://localhost:5000/api/tasks/1 \
  -H "Content-Type: application/json" \
  -d '{"status": "in_progress"}'

# Supprimer une tâche (204)
curl -i -X DELETE http://localhost:5000/api/tasks/1

# Erreur de validation (400) : statut inconnu
curl -i -X PUT http://localhost:5000/api/tasks/1 \
  -H "Content-Type: application/json" \
  -d '{"status": "blocked"}'
```

## Logs JSON (stdout)

L'application écrit **une ligne JSON par événement sur la sortie standard** (aucun fichier de log), que Docker capture directement (`docker logs`, Dozzle). Le niveau se règle avec la variable `LOG_LEVEL` (`INFO` par défaut).

| Champ | Présence | Description |
|---|---|---|
| `timestamp` | toujours | Date ISO 8601 en UTC |
| `level` | toujours | `DEBUG`, `INFO`, `WARNING`, `ERROR` |
| `logger` | toujours | Nom du logger (`app.request` pour les requêtes HTTP) |
| `message` | toujours | Message lisible |
| `method`, `path`, `status`, `duration_ms` | requêtes HTTP | Méthode, chemin, code de réponse, durée en millisecondes |
| `exception` | en cas d'erreur | Trace de l'exception |

Exemple de requête journalisée :

```json
{"timestamp": "2026-12-06T10:15:30.123456+00:00", "level": "INFO", "logger": "app.request", "message": "GET /api/tasks 200", "method": "GET", "path": "/api/tasks", "status": 200, "duration_ms": 3.42}
```

Niveau selon le code de réponse : `INFO` (< 400), `WARNING` (4xx), `ERROR` (5xx). `/metrics` n'est pas journalisé, pour éviter le bruit des scrapes Prometheus.

### Visualisation en temps réel avec Dozzle

Lorsque la stack `docker/docker-compose.yml` est lancée (`docker compose -f docker/docker-compose.yml up`), l'interface web de **Dozzle** est accessible sur `http://localhost:8888`.

- Dozzle collecte automatiquement les logs écrits sur `stdout` par les conteneurs (notamment le conteneur `app`) et permet de les afficher et de les filtrer en direct par niveau, chemin ou mot-clé — idéal pour suivre les requêtes JSON pendant la démonstration.
- **Note de sécurité** : Dozzle monte `/var/run/docker.sock` en lecture seule (`:ro`) pour lire les flux de logs des conteneurs ; il ne doit pas être exposé publiquement hors du réseau de démonstration.

## Tests, qualité et sécurité

```bash
pip install -r requirements-dev.txt   # pytest, pytest-cov, flake8, bandit (inclut requirements.txt)

pytest                                # lance les tests (base SQLite en mémoire, sans Postgres)
pytest --cov=app --cov-report=term-missing   # avec couverture de code
flake8 .                              # style de code (config dans .flake8)
bandit -r app                         # analyse de sécurité statique
```

**Pour écrire des tests** (`tests/conftest.py`) : la fixture `client` fournit un client HTTP Flask et la fixture `app` l'application de test (`TestConfig` : SQLite en mémoire, `LOG_LEVEL = WARNING`). La logique métier (`app/services.py`) se teste aussi directement :

```python
def test_create_task_service(app):
    from app.services import create_task

    with app.app_context():
        task = create_task("Write report")
        assert task.status == "todo"
```

Les tests de fumée sont dans `tests/test_smoke.py`. Les tests complets (services et API) sont ajoutés par Maroua.

## Contribution

Stratégie de branches (`main`, `dev`, `feature/<prénom>-<sujet>`) et règles de Pull Request : voir [CONTRIBUTING.md](CONTRIBUTING.md).
