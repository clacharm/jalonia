# Jalonia

[![CI](https://github.com/clacharm/jalonia/actions/workflows/ci.yml/badge.svg?branch=main)](https://github.com/clacharm/jalonia/actions/workflows/ci.yml)

**La plateforme de la démarche PAÉ et de l'approche par compétences pour les IUT.**

Jalonia accompagne la démarche **PAÉ (portfolio d'apprentissage et
d'évaluation)** du BUT, telle que la décrit le programme national 2027 :

- **collecter** des traces dans chaque situation : SAÉ, stage, alternance,
  jeu sérieux, séance, situation personnelle ;
- **construire** un PAÉ par compétence, en transformant les traces en preuves
  grâce à des questions guides (contextualiser, prouver) et à des méthodes
  d'analyse de pratique (Gibbs, 5 Pourquoi, GEASE, CODEV…) ;
- **évaluer** : évaluation des apprentissages critiques par les enseignants,
  avec axes d'amélioration, puis PAÉ final figé et évalué par un jury selon
  les cinq critères du PN.

Jalonia est conçu pour être installé **une fois par IUT** (plusieurs
départements par instance). Il est relié à ScoDoc 9 (lecture seule) et au CAS
de l'université.

> **État : conception.** Le projet en est à la spécification. Le pilote est
> prévu dans le département GEII de l'IUT Lyon 1 à la rentrée 2027.

## Documentation

| Document | Contenu |
|---|---|
| [`docs/specs/01-specification.md`](docs/specs/01-specification.md) | Spécification produit : contexte, personas, modèle métier, user stories, critères d'acceptation |
| [`docs/specs/02-plan-technique.md`](docs/specs/02-plan-technique.md) | Plan technique : architecture, données, permissions, API, tests, jalons |
| [`docs/guide/methodes-analyse-reflexive.md`](docs/guide/methodes-analyse-reflexive.md) | Méthodes d'analyse réflexive proposées dans Jalonia |
| [`docs/guide/synchronisation-pae-sae.md`](docs/guide/synchronisation-pae-sae.md) | Synchronisation PAÉ / SAÉ : calendrier de l'année, rôles, grilles (proposition à valider) |

## Stack prévue

Django 6 + Django REST Framework, PostgreSQL, React 19 + TypeScript + Vite
(PWA), Gotenberg pour les PDF, Docker Compose pour l'installation.

## Développement

Prérequis : [uv](https://docs.astral.sh/uv/), Docker, Node LTS (pour le front).

```bash
cp .env.example .env                       # puis choisir un mot de passe PostgreSQL local
docker compose --env-file .env -f docker/compose.dev.yml up -d   # PostgreSQL sur le port 5433
uv sync                                    # dépendances Python
uv tool install pre-commit && pre-commit install   # contrôles avant commit (secrets, lint…)
uv run pytest -n 4                         # tests
uv run python manage.py runserver 8030     # API sur http://localhost:8030/api/v1/health
uv run python manage.py db_worker          # tâches de fond (vignettes…), dans un autre terminal
```

Front (React, port 5175, proxy vers l'API) :

```bash
cd frontend && npm ci && npm run dev       # http://localhost:5175
npm run lint && npm run typecheck && npm test && npm run build
../scripts/export-openapi.sh               # après un changement d'API : schéma + client généré
```

Base de données : `uv run python manage.py migrate`, puis le référentiel GEII
(pré-version du PN 2027) : `uv run python manage.py load_referential apps/referentials/data/geii_pn2027.yaml`. La connexion passe par le
CAS (`CAS_SERVER_URL`) ; aucun compte n'est créé à la connexion. En développement,
créer un compte avec `uv run python manage.py createsuperuser` pour l'admin
Django (`/admin/`, mot de passe accepté en développement seulement). Se connecter sur
http://localhost:5175/admin/ ouvre aussi la session du front (même origine via le proxy).
Un super-utilisateur peut ensuite **se connecter en tant que** n'importe quel compte, étudiant
compris, sur http://localhost:5175/auth/dev/ (lien « Changer de compte (dév.) » dans l'en-tête).
Cet outil n'existe qu'en développement (`JALONIA_DEV_LOGIN`) : Django refuse de démarrer s'il est
activé sans `DEBUG`.

Étudiants (en attendant ScoDoc) : créer le département `GEII` dans l'admin, puis
`uv run python manage.py import_students docs/exemples/etudiants.csv --departement GEII --annee 2026-2027`
(`--simulation` pour vérifier sans rien écrire). Le directeur des études peut aussi
déposer le fichier sur la page `/etudiants`. Les rôles (directeur, référent PAÉ…)
s'attribuent dans l'admin Django, avec un semestre ou un groupe comme périmètre.

Démonstration : `uv run python manage.py demo_data --operateur <identifiant>` construit une base
factice complète (30 étudiants, équipe, deux SAÉ, traces, preuves, évaluations), en développement
seulement et sans doublon si on la relance. Scénario : [docs/guide/demo.md](docs/guide/demo.md).

Contrôles : `uv run ruff check .`, `uv run ruff format --check .`,
`uv run mypy .`, `uv run bandit -c pyproject.toml -r apps config`.

Contribuer : [CONTRIBUTING.md](CONTRIBUTING.md). Signaler une faille : [SECURITY.md](SECURITY.md).

## Licence

[MIT](LICENSE).
