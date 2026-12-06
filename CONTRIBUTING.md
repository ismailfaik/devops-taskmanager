# Guide de contribution

Ce document décrit comment travailler ensemble sur le dépôt. Il s'applique à toute l'équipe : Ismail, Maroua, Yassine, Safaa.

## 1. Stratégie de branches

| Branche | Rôle | Qui y écrit ? |
|---|---|---|
| `main` | Production. Toujours stable et déployable. Le pipeline CD déploie depuis cette branche. | Uniquement via Pull Request depuis `dev` |
| `dev` | Intégration. Toutes les fonctionnalités terminées s'y rejoignent. | Uniquement via Pull Request depuis une `feature/*` |
| `feature/<prénom>-<sujet>` | Une branche par tâche, courte durée de vie. | Son auteur |

Exemples de noms : `feature/ismail-health-endpoint`, `feature/maroua-pytest-api`, `feature/yassine-dockerfile`, `feature/safaa-prometheus`.

**Règle d'or : personne ne pousse directement sur `main` ni sur `dev`.**

## 2. Workflow quotidien

1. Se mettre à jour : `git checkout dev && git pull origin dev`
2. Créer sa branche : `git checkout -b feature/<prénom>-<sujet>`
3. Coder, puis commiter souvent (petits commits).
4. Avant de pousser, vérifier la qualité en local :
   - `flake8 .`
   - `bandit -r app`
   - `pytest` (dès que les tests existent)
5. Pousser : `git push -u origin feature/<prénom>-<sujet>`
6. Ouvrir une Pull Request vers `dev` sur GitHub.
7. Après review et CI verte, fusionner (« Squash and merge »), puis supprimer la branche.
8. Pour livrer une version stable : Pull Request `dev` → `main` (« Create a merge commit »), à valider en équipe.

## 3. Règles de Pull Request

- Cible : `dev` pour une feature, `main` uniquement pour une release depuis `dev`.
- Titre clair et à l'impératif, ex. : `Add /health endpoint`.
- Description : ce qui change, comment le tester, qui est impacté dans l'équipe.
- Petites PRs fréquentes plutôt qu'une grosse PR finale.
- Au moins 1 review d'un autre membre avant de fusionner.
- La CI doit être verte avant de fusionner (une fois le pipeline en place).
- Conflits : l'auteur de la PR les résout en fusionnant `dev` dans sa branche.

## 4. Convention de commits

Format : `type: description courte` (en anglais, à l'impératif).

Types : `feat` (fonctionnalité), `fix` (correction), `docs` (documentation), `test` (tests), `ci` (pipeline), `chore` (maintenance), `refactor`.

Exemples : `feat: add task creation service`, `fix: return 404 on unknown task`, `ci: add flake8 job`.

## 5. Règles de sécurité

- **Aucun secret dans le code ni dans Git** : mots de passe, tokens, clés. Tout passe par des variables d'environnement.
- `.env` est ignoré par Git ; seul `.env.example` (valeurs factices) est versionné.
- Les vrais secrets (Docker Hub, accès VM, etc.) sont stockés dans les **GitHub Secrets**.
- Si un secret est poussé par erreur : prévenir l'équipe immédiatement, le révoquer/changer, puis nettoyer l'historique.

## 6. Contrats entre membres

Ne jamais modifier sans prévenir le groupe : URLs et réponses de l'API, noms de champs JSON, port, noms des variables d'environnement, format de `/health` et `/metrics`.

## 7. Dossiers par responsable

| Dossier / fichier | Responsable |
|---|---|
| `app/`, `wsgi.py`, `requirements*.txt`, `README.md` | Ismail |
| `tests/`, jobs qualité/sécurité du workflow | Maroua |
| `docker/`, `docker-compose.yml`, squelette du workflow, build & push | Yassine |
| `monitoring/`, job de déploiement (CD) | Safaa |

Besoin de modifier un fichier d'un autre membre ? Le prévenir et ouvrir une PR plutôt que de l'éditer directement.
