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
| Supervision & logs | Logs JSON sur stdout, Dozzle, Prometheus, Node Exporter, Blackbox Exporter, Grafana |

## Architecture

```
 git push (main)
    │
    ▼
┌────────────────────────────── GitHub Actions ───────────────────────────────┐
│  lint ─► test (cov>=90%) ─► sast ─► secrets ─► trivy ─► build & push Hub   │
│                                                              │              │
│  notify-success / notify-failure ◄── smoke-test ◄── deploy (Tailscale+SSH)  │
└──────────────────────────────────────────────────────────────┬──────────────┘
                                                               │
                                                               ▼
┌──────────────────────── VM Ubuntu (Docker Compose) ─────────────────────────┐
│  ┌────────────┐   ┌────────────┐   ┌────────┐                               │
│  │ App Flask  │──►│ PostgreSQL │   │ Dozzle │ (:8888, logs stdout)          │
│  │ :5000      │   └────────────┘   └────────┘                               │
│  │ /health    │◄── Blackbox Exporter ──┐                                    │
│  │ /metrics   │◄───────────────────────┼── Prometheus (:9090) ─► Grafana    │
│  └────────────┘   Node Exporter ───────┘                         (:3000)    │
└─────────────────────────────────────────────────────────────────────────────┘
```

## Équipe et rôles

| Membre | Responsabilités |
|---|---|
| **Ismail** | Application Flask + PostgreSQL, structure du dépôt et branches, `/health`, `/metrics`, logs JSON, intégration Dozzle, README |
| **Maroua** | Tests unitaires et API (pytest), couverture, flake8, sécurité (Bandit, Gitleaks, Trivy), jobs CI, rapport final |
| **Yassine** | Dockerfile, docker-compose.yml, squelette et orchestration du workflow, build & push Docker Hub, smoke-test & notifications, secrets GitHub |
| **Safaa** | VM Ubuntu, déploiement continu (`scripts/deploy.sh`, Tailscale/SSH), Prometheus, Node/Blackbox Exporters, Grafana (dashboard & alertes), démo |

## Structure du dépôt

```
devops-taskmanager/
├── .github/workflows/
│   └── ci-cd.yml            # Pipeline CI/CD complet (10 jobs)
├── app/                     # Application Flask (factory, services, routes, templates)
├── docker/
│   ├── Dockerfile           # Image multi-stage non-root (python:3.12-slim)
│   ├── docker-compose.yml   # Stack multi-conteneurs (7 services)
│   └── .env.example         # Variables d'environnement pour Docker Compose
├── monitoring/
│   ├── prometheus.yml       # Scrape app, node-exporter et blackbox-exporter
│   ├── blackbox.yml         # Sonde HTTP /health
│   └── grafana/
│       ├── dashboards/      # Dashboard JSON provisionné
│       └── provisioning/    # Datasource, dashboards et règles d'alertes
├── scripts/
│   └── deploy.sh            # Script de déploiement exécuté sur la VM Ubuntu
├── tests/                   # Tests pytest (smoke, services, api + conftest)
├── wsgi.py                  # Point d'entrée gunicorn
├── requirements.txt         # Dépendances de production (pinnées)
├── requirements-dev.txt     # Dépendances de développement et CI
├── .dockerignore            # Exclusions du contexte de build Docker
├── .env.example             # Variables pour lancement local hors Docker
├── .flake8                  # Configuration du linter
├── CONTRIBUTING.md          # Stratégie de branches et règles de PR
└── README.md
```

## Installation et lancement local

**Prérequis :** Python 3.12+, Git, Docker + Docker Compose (pour la stack complète).

### Mode développement local (Flask sans Docker)

```bash
# 1. Cloner le dépôt
git clone <URL_DU_REPO>
cd devops-taskmanager

# 2. (Optionnel) Configuration locale hors Docker
#    Sans fichier .env, l'application utilise SQLite (instance/local.db) : aucun Postgres requis.
#    Si vous copiez .env.example, adaptez DATABASE_URL (sqlite:///local.db ou localhost:5432).
cp .env.example .env

# 3. Environnement virtuel et dépendances
python -m venv .venv
source .venv/bin/activate        # Windows PowerShell : .venv\Scripts\Activate.ps1
pip install -r requirements-dev.txt

# 4. Lancer l'application en développement
flask --app wsgi run --port 5000
```

### Lancement complet avec Docker Compose (7 services)

```bash
# 1. Créer le fichier d'environnement dédié à Docker Compose
cp docker/.env.example docker/.env
# Adapter les mots de passe, SECRET_KEY, GRAFANA_ADMIN_PASSWORD et DOCKERHUB_USERNAME

# 2. Construire et démarrer toute la stack
docker compose -f docker/docker-compose.yml --env-file docker/.env up --build
```

## Lancement en production (Gunicorn)

```bash
gunicorn --workers 1 --threads 4 --bind 0.0.0.0:5000 wsgi:app
```

**Pourquoi `--workers 1` est indispensable :** la bibliothèque `prometheus_client` stocke les métriques en mémoire du processus. Avec plusieurs workers, chaque scrape de `/metrics` interrogerait un worker différent et les compteurs seraient incohérents (valeurs qui montent et descendent). La concurrence est assurée par `--threads 4`, ce qui suffit largement pour ce projet.

Le bind `0.0.0.0` est volontairement dans la commande gunicorn (donc dans le `Dockerfile`), jamais dans le code Python (règle Bandit B104).

## Variables d'environnement

Le dépôt fournit deux fichiers d'exemple selon le mode d'exécution :

1. **[`.env.example`](.env.example)** (à la racine) — pour lancer **Flask directement en local** :

| Variable | Description | Exemple |
|---|---|---|
| `FLASK_ENV` | Mode de l'application | `production` |
| `APP_PORT` | Port d'écoute | `5000` |
| `SECRET_KEY` | Clé de session Flask | `change-me` |
| `DATABASE_URL` | URI SQLAlchemy (PostgreSQL ou SQLite) | `postgresql://taskuser:taskpass@db:5432/taskdb` |
| `LOG_LEVEL` | Niveau de logs | `INFO` |

2. **[`docker/.env.example`](docker/.env.example)** — pour lancer la stack **`docker/docker-compose.yml`** (`docker/.env` sur la VM) :

| Variable | Description | Exemple |
|---|---|---|
| `POSTGRES_USER` | Utilisateur PostgreSQL | `taskuser` |
| `POSTGRES_PASSWORD` | Mot de passe PostgreSQL | `taskpass` |
| `POSTGRES_DB` | Nom de la base PostgreSQL | `taskdb` |
| `SECRET_KEY` | Clé de session Flask | `change-me` |
| `DOCKERHUB_USERNAME` | Compte Docker Hub portant l'image | `your-dockerhub-username` |
| `FLASK_ENV` | Mode Flask | `production` |
| `LOG_LEVEL` | Niveau de logs | `INFO` |
| `GRAFANA_ADMIN_PASSWORD` | Mot de passe du compte `admin` Grafana | `change-me` |
| `APP_IMAGE_TAG` | Tag de l'image déployée (`latest` ou SHA 40 car.) | `latest` |

Aucun secret réel n'est versionné : `.env` et `docker/.env` sont ignorés par Git (voir [CONTRIBUTING.md](CONTRIBUTING.md)).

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

Lorsque la stack `docker/docker-compose.yml` est lancée, l'interface web de **Dozzle** est accessible sur `http://localhost:8888`.

- Dozzle collecte automatiquement les logs écrits sur `stdout` par les conteneurs (notamment le conteneur `app`) et permet de les afficher et de les filtrer en direct par niveau, chemin ou mot-clé — idéal pour suivre les requêtes JSON pendant la démonstration.
- **Note de sécurité** : Dozzle monte `/var/run/docker.sock` en lecture seule (`:ro`) pour lire les flux de logs des conteneurs ; il ne doit pas être exposé publiquement hors du réseau de démonstration.

## Pipeline CI/CD (`.github/workflows/ci-cd.yml`)

Le workflow se déclenche sur `push` et `pull_request` vers `dev` et `main`, avec **10 jobs séquentiels** :

1. **`lint`** : contrôle du style et de la complexité (`flake8 .`).
2. **`test`** : exécution des tests unitaires et API avec couverture minimale exigée (`pytest --cov=app --cov-report=term-missing --cov-fail-under=90`).
3. **`sast`** : analyse statique de sécurité (`bandit -r app`).
4. **`secrets-scan`** : détection de fuites de secrets dans l'historique (`gitleaks/gitleaks-action@v2`, `fetch-depth: 0`).
5. **`trivy`** : build de test et scan de l'image Docker (`aquasecurity/trivy-action`, vulnérabilités `HIGH,CRITICAL` fixées bloquantes).
6. **`build-push`** : build Buildx et publication sur Docker Hub (`<DOCKERHUB_USERNAME>/devops-taskmanager:latest` et `:<SHA>`) **uniquement sur `push` vers `main`**.
7. **`deploy`** : déploiement automatique sur la VM Ubuntu (sur `push` vers `main`).
8. **`smoke-test`** : vérification post-déploiement sur `http://<VM_HOST>:5000/health` (HTTP `200` attendu sur 12 tentatives).
9. **`notify-success`** : email de confirmation si tout le pipeline sur `main` réussit (optionnel si `MAIL_USERNAME` est défini).
10. **`notify-failure`** : email d'alerte dès qu'un job échoue.

**Secrets GitHub requis** : `DOCKERHUB_USERNAME`, `DOCKERHUB_TOKEN`, `TS_OAUTH_CLIENT_ID`, `TS_OAUTH_SECRET`, `VM_HOST`, `VM_USER`, `VM_SSH_KEY`, `VM_KNOWN_HOSTS` (et `MAIL_USERNAME`, `MAIL_PASSWORD`, `MAIL_TO` pour les notifications).

## Déploiement continu sur VM Ubuntu

Le job `deploy` établit une connexion au réseau privé via **Tailscale** (`tailscale/github-action@v4`), puis se connecte en **SSH** à la VM en passant uniquement le SHA du commit (`$GITHUB_SHA`).

Sur la VM, la clé SSH autorisée déclenche [`scripts/deploy.sh`](scripts/deploy.sh) :

- valide que le tag reçu est bien un SHA Git de 40 caractères hexadécimaux ;
- exécute `docker compose pull app` et `docker compose up -d --no-build --no-deps app` depuis `docker/` (en conservant `db` et la stack de supervision en ligne) ;
- vérifie que `http://localhost:5000/health` répond `200`, puis met à jour `APP_IMAGE_TAG` dans `docker/.env`.

## Stack d'observabilité

Tous les services communiquent sur le réseau Docker interne `appnet` :

| Service | Port | Rôle |
|---|---|---|
| **Dozzle** | `8888` (`8080` interne) | Visualisation en direct des logs JSON `stdout` |
| **Prometheus** | `127.0.0.1:9090` | Collecte toutes les 15 s de `app:5000/metrics`, `node-exporter:9100` et des sondes `blackbox-exporter:9115` sur `http://app:5000/health` |
| **Node Exporter** | interne (`9100`) | Métriques système de la VM (CPU, RAM) |
| **Blackbox Exporter** | interne (`9115`) | Sonde HTTP `http_2xx` (`monitoring/blackbox.yml`) |
| **Grafana** | `127.0.0.1:3000` | Datasource, dashboard 7 panels (`monitoring/grafana/dashboards/taskmanager-dashboard.json`) et 3 règles d'alertes (`target-down`, `application-down`, `high-http-error-rate`) provisionnés automatiquement |

> **Accès à Prometheus et Grafana** : ces deux services étant liés à `127.0.0.1` sur la VM, accédez-y localement depuis la VM ou via un tunnel SSH (`ssh -L 3000:127.0.0.1:3000 -L 9090:127.0.0.1:9090 <user>@<vm>`).

## Tests, qualité et sécurité

```bash
pip install -r requirements-dev.txt   # pytest, pytest-cov, flake8, bandit (inclut requirements.txt)

pytest                                # lance les 59 tests (base SQLite en mémoire, sans Postgres)
pytest --cov=app --cov-report=term-missing   # avec couverture de code (seuil CI : 90 %)
flake8 .                              # style de code (config dans .flake8)
bandit -r app                         # analyse de sécurité statique
```

**Suite de tests** (`tests/`) : `tests/conftest.py` fournit les fixtures `app` et `client` (`TestConfig` : SQLite en mémoire, `LOG_LEVEL = WARNING`) utilisées par `tests/test_smoke.py` (3 tests), `tests/test_services.py` (tests unitaires de `app/services.py`) et `tests/test_api.py` (tests d'intégration `/api/tasks`).

## Contribution

Stratégie de branches (`main`, `dev`, `feature/<prénom>-<sujet>`) et règles de Pull Request : voir [CONTRIBUTING.md](CONTRIBUTING.md).
