# Story J0-01 : Socle du backend Django

**Estimation** : S
**Dépendances** : aucune

## Contexte architectural

Jalonia est une application Django 6 + DRF, avec PostgreSQL, gérée par `uv`.
L'organisation reprend celle de Pilotage IUT : `apps/` pour les applications
métier, `config/settings/{base,dev,prod,test}.py`, `tests/` à la racine.
Cette story pose un socle vide, outillé et testé. Le **modèle `User`
personnalisé** (J0-04) doit exister avant la première migration : **aucune
migration n'est créée ni appliquée dans cette story**.

- **Module concerné** : racine du dépôt, `config/`, `apps/core/` (vide)
- **Patterns à suivre** : `pyproject.toml` de Pilotage IUT (ruff 120,
  sélection E/W/F/I/B/UP/C4/SIM/DJ/S, exceptions S101, S105 et S106 dans les
  tests) ; `.pre-commit-config.yaml` déjà présent (gitleaks, bandit)
- **Points d'intégration** : CI (J0-03), front (J0-02, proxy `/api`)

## Fichiers concernés

| Fichier | Action | Description |
|---|---|---|
| `pyproject.toml` | CRÉER | Dépendances ; sections ruff, pytest, mypy, coverage, **bandit** |
| `uv.lock`, `.python-version` (`3.12`) | CRÉER | |
| `manage.py` | CRÉER | `config.settings.dev` par défaut |
| `config/settings/base.py` | CRÉER | Réglages communs, lus dans l'environnement |
| `config/settings/{dev,prod,test}.py` | CRÉER | Réglages par environnement |
| `config/urls.py`, `wsgi.py`, `asgi.py` | CRÉER | `/api/v1/`, `/api/schema/`, `/api/docs/`, `/api/redoc/` |
| `apps/__init__.py`, `apps/core/{__init__,apps,views,urls}.py` | CRÉER | `HealthView`, `SpectacularInlineView` |
| `.env.example` | CRÉER | Toutes les variables, **valeurs factices uniquement** |
| `docker/compose.dev.yml` | CRÉER | PostgreSQL 17, port hôte **5433**, mot de passe lu dans `.env` |
| `.pre-commit-config.yaml` | MODIFIER | Ajouter ruff-check, ruff-format, gitlint (`commit-msg`) |
| `.gitlint` | CRÉER | Conventional Commits |
| `tests/conftest.py`, `tests/test_health.py`, `tests/test_settings.py` | CRÉER | |
| `README.md` | MODIFIER | Section « Développement » |

## Implémentation

### Étape 1 : projet `uv`

- Python `>=3.12`. Dépendances : `django>=6.0,<6.1`,
  `djangorestframework`, `drf-spectacular`, `psycopg[binary]`.
- Développement : `ruff`, `mypy`, `django-stubs[compatible-mypy]`,
  `djangorestframework-stubs[compatible-mypy]`, `bandit[toml]`, `pytest`,
  `pytest-django`, `pytest-cov`, `pytest-xdist`, `factory-boy`.
- Vérifier la licence de chaque dépendance (aucune GPL, voir J0-03).

### Étape 2 : réglages

- Helper `env(name, default=None, required_in_prod=False)` dans `base.py`.
  En production, une variable obligatoire manquante lève
  `ImproperlyConfigured` avec un message clair. **Aucune valeur par défaut
  ne doit pouvoir servir de secret** (`SECRET_KEY` n'a pas de valeur par
  défaut hors `dev` et `test`).
- `LANGUAGE_CODE = "fr-fr"`, `TIME_ZONE = "Europe/Paris"`, `USE_TZ = True`.
- DRF : `SessionAuthentication` seule, `IsAuthenticated` par défaut (refus
  par défaut), drf-spectacular, pagination à 50.
- Production : cookies `Secure`, session `HttpOnly`,
  `SECURE_PROXY_SSL_HEADER`, HSTS, `CSRF_TRUSTED_ORIGINS`, journaux sans
  données personnelles.
- `test.py` : PostgreSQL (pas de SQLite) et hachage de mot de passe rapide.

### Étape 3 : URLs et santé

- `GET /api/v1/health` → `{"status": "ok", "database": "ok"}` (`SELECT 1`).
  C'est la seule vue anonyme (`AllowAny`). Elle ne renvoie ni version ni
  détail d'erreur.
- `/api/schema/`, `/api/docs/`, `/api/redoc/` réservés aux utilisateurs
  connectés en production.

### Étape 4 : outillage

- `[tool.ruff]` et `[tool.ruff.lint]` copiés de Pilotage IUT.
- `[tool.bandit]` : `exclude_dirs = ["tests", ".venv", "frontend"]`. C'est
  nécessaire au hook existant, qui lit `-c pyproject.toml`.
- `[tool.pytest.ini_options]` : `config.settings.test`, marqueurs `unit`,
  `integration`, `slow`, `api`, `security`, `--strict-markers`.
- `[tool.mypy]` : plugins django et drf.
- pre-commit : ajouter `ruff-check`, `ruff-format` et `gitlint` (hook
  `commit-msg`) **à côté** de gitleaks et bandit, sans les remplacer.

## Tests requis

| Test | Description | Fixture |
|---|---|---|
| `test_sante_repond_ok` | `GET /api/v1/health` renvoie 200 et `database: ok` | `client` |
| `test_sante_accessible_sans_connexion` | Accès anonyme autorisé pour la santé | `client` |
| `test_api_refuse_anonyme_par_defaut` | Une vue sans permission explicite renvoie 403 en anonyme | vue de test |
| `test_reglages_fuseau_et_langue` | `TIME_ZONE` et `LANGUAGE_CODE` corrects | — |
| `test_prod_refuse_secret_absent` | Charger les réglages de production sans `SECRET_KEY` lève `ImproperlyConfigured` | `monkeypatch` |
| `test_schema_openapi_genere` | `GET /api/schema/` renvoie un schéma valide à un utilisateur connecté | `admin_client` |

## Critères Done

- [ ] `uv run python manage.py check --deploy` est propre avec les réglages
      de production (variables factices)
- [ ] `uv run pytest -n 4` passe sur PostgreSQL (`docker/compose.dev.yml`)
- [ ] `ruff check`, `ruff format --check`, `mypy` et `bandit` sont propres
- [ ] `pre-commit run --all-files` passe, gitleaks compris
- [ ] `.env.example` ne contient que des valeurs factices, et `.env` reste
      ignoré par git
- [ ] Aucune migration n'est créée

## Notes

- Ne pas lancer `migrate` avant J0-04.
- Ports : back **8030**, PostgreSQL **5433**.
