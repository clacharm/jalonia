"""Réglages communs à tous les environnements."""

from __future__ import annotations

from pathlib import Path

from dotenv import load_dotenv

from config.settings.env import env, env_list

BASE_DIR = Path(__file__).resolve().parent.parent.parent

# Fichier .env local (jamais versionné). En production, les variables viennent du service systemd.
load_dotenv(BASE_DIR / ".env", override=False)

SECRET_KEY = env("DJANGO_SECRET_KEY")
DEBUG = False
ALLOWED_HOSTS = env_list("DJANGO_ALLOWED_HOSTS")

INSTALLED_APPS = [
    "django.contrib.admin",
    "django.contrib.auth",
    "django.contrib.contenttypes",
    "django.contrib.sessions",
    "django.contrib.messages",
    "django.contrib.staticfiles",
    "rest_framework",
    "drf_spectacular",
    "django_cas_ng",
    "rules.apps.AutodiscoverRulesConfig",
    "apps.core",
    "apps.authz",
    "apps.referentials",
    "apps.organization",
    "apps.situations",
    "apps.traces",
    "apps.pae",
    "apps.logbook",
    "apps.grids",
    "apps.teams",
    "apps.finals",
    "apps.presentation",
    "apps.integrations",
    "apps.demo",
    "django_tasks_db",
]

MIDDLEWARE = [
    "django.middleware.security.SecurityMiddleware",
    "django.contrib.sessions.middleware.SessionMiddleware",
    "django.middleware.common.CommonMiddleware",
    "django.middleware.csrf.CsrfViewMiddleware",
    "django.contrib.auth.middleware.AuthenticationMiddleware",
    "django.contrib.messages.middleware.MessageMiddleware",
    "django.middleware.clickjacking.XFrameOptionsMiddleware",
]

ROOT_URLCONF = "config.urls"
WSGI_APPLICATION = "config.wsgi.application"
ASGI_APPLICATION = "config.asgi.application"

TEMPLATES = [
    {
        "BACKEND": "django.template.backends.django.DjangoTemplates",
        "DIRS": [BASE_DIR / "templates"],
        "APP_DIRS": True,
        "OPTIONS": {
            "context_processors": [
                "django.template.context_processors.request",
                "django.contrib.auth.context_processors.auth",
                "django.contrib.messages.context_processors.messages",
            ],
        },
    },
]

DATABASES = {
    "default": {
        "ENGINE": "django.db.backends.postgresql",
        "NAME": env("POSTGRES_DB", "jalonia"),
        "USER": env("POSTGRES_USER", "jalonia"),
        "PASSWORD": env("POSTGRES_PASSWORD", ""),
        "HOST": env("POSTGRES_HOST", "localhost"),
        "PORT": env("POSTGRES_PORT", "5433"),
        "CONN_MAX_AGE": 60,
        "CONN_HEALTH_CHECKS": True,
    }
}

DEFAULT_AUTO_FIELD = "django.db.models.BigAutoField"

AUTH_PASSWORD_VALIDATORS = [
    {"NAME": "django.contrib.auth.password_validation.UserAttributeSimilarityValidator"},
    {"NAME": "django.contrib.auth.password_validation.MinimumLengthValidator"},
    {"NAME": "django.contrib.auth.password_validation.CommonPasswordValidator"},
    {"NAME": "django.contrib.auth.password_validation.NumericPasswordValidator"},
]

LANGUAGE_CODE = "fr-fr"
TIME_ZONE = "Europe/Paris"
USE_I18N = True
USE_TZ = True

STATIC_URL = "static/"
STATIC_ROOT = BASE_DIR / "staticfiles"

SESSION_COOKIE_HTTPONLY = True
SESSION_COOKIE_SAMESITE = "Lax"
CSRF_COOKIE_SAMESITE = "Lax"
CSRF_TRUSTED_ORIGINS = env_list("DJANGO_CSRF_TRUSTED_ORIGINS")

REST_FRAMEWORK = {
    # Session Django seule (pas de jeton JWT) : décision « stack technique » du 2026-12-10.
    "DEFAULT_AUTHENTICATION_CLASSES": ["apps.core.authentication.SessionAuthentication401"],
    # Refus par défaut : toute vue doit être ouverte explicitement.
    "DEFAULT_PERMISSION_CLASSES": ["rest_framework.permissions.IsAuthenticated"],
    "DEFAULT_SCHEMA_CLASS": "drf_spectacular.openapi.AutoSchema",
    "DEFAULT_PAGINATION_CLASS": "rest_framework.pagination.PageNumberPagination",
    "PAGE_SIZE": 50,
    # Débit des vues publiques (lien de partage du portfolio entreprise), par adresse IP.
    # Derrière Nginx, régler NUM_PROXIES (1) pour que l'adresse du client ne puisse pas être falsifiée.
    "DEFAULT_THROTTLE_RATES": {"shared": "120/min", "shared_export": "10/min"},
}

SPECTACULAR_SETTINGS = {
    "TITLE": "Jalonia API",
    "DESCRIPTION": "API de Jalonia : démarche PAÉ et approche par compétences.",
    "VERSION": "0.1.0",
    "SERVE_INCLUDE_SCHEMA": False,
    # Le schéma décrit toute l'API : réservé aux utilisateurs connectés.
    "SERVE_PERMISSIONS": ["rest_framework.permissions.IsAuthenticated"],
    # Plusieurs champs « status » : chaque énumération reçoit un nom explicite.
    "ENUM_NAME_OVERRIDES": {
        "ProgrammeStatusEnum": "apps.referentials.models.Programme.Status",
        "TaskStatusEnum": "apps.logbook.models.Task.Status",
        "FinalCriterionEnum": "apps.finals.models.FinalBlock.Criterion",
        "FinalPortfolioStateEnum": "apps.finals.models.FinalPortfolio.State",
        "FinalDecisionEnum": "apps.finals.models.FinalAssessment.Decision",
        "EnrollmentStatusEnum": "apps.organization.models.Enrollment.Status",
        "GroupKindEnum": "apps.organization.models.Group.Kind",
        "SituationKindEnum": "apps.situations.models.Situation.Kind",
        "TraceKindEnum": "apps.traces.models.Trace.Kind",
        "AssessmentLevelEnum": "apps.pae.models.Level",
        "PositioningValueEnum": "apps.pae.models.Positioning.Value",
        "RegressionDecisionEnum": "apps.pae.models.RegressionDecision",
        "RegressionVerdictEnum": "apps.pae.models.REGRESSION_VERDICTS",
        "ProofStateEnum": "apps.pae.models.Proof.State",
        "TemplateEnum": "apps.finals.models.Template",
        "PresentationTemplateEnum": "apps.presentation.models.Template",
        "ProofEventKindEnum": "apps.pae.models.ProofEvent.Kind",
        "GridModeEnum": "apps.grids.content.MODES",
        "GridBlockEnum": "apps.grids.content.BLOCKS",
        "ProofReviewDecisionEnum": "apps.pae.models.PROOF_REVIEW_DECISIONS",
        "SyncRunStatusEnum": "apps.integrations.models.SyncRun.Status",
        "ConnectorKindEnum": "apps.integrations.models.Connector.Kind",
    },
}

LOGGING = {
    "version": 1,
    "disable_existing_loggers": False,
    "handlers": {"console": {"class": "logging.StreamHandler"}},
    "root": {"handlers": ["console"], "level": "INFO"},
}


# --- Authentification : CAS de l'université uniquement ---------------------------
AUTH_USER_MODEL = "core.User"
AUTHENTICATION_BACKENDS = [
    "apps.authz.backends.cas.JaloniaCASBackend",
    "rules.permissions.ObjectPermissionBackend",  # permissions objet (django-rules)
]
LOGIN_URL = "/auth/login"

CAS_SERVER_URL = env("CAS_SERVER_URL", "https://cas.univ-lyon1.fr/cas/")
CAS_VERSION = "3"
CAS_CREATE_USER = False  # jamais de compte créé à la connexion
CAS_APPLY_ATTRIBUTES_TO_USER = False
CAS_CHECK_NEXT = True
CAS_STORE_NEXT = False
CAS_REDIRECT_URL = "/"
CAS_LOGOUT_COMPLETELY = True
CAS_LOGOUT_NEXT_PAGE = "/"
CAS_LOGIN_MSG = None
CAS_LOGGED_MSG = None
# Identifiant CAS d'un étudiant : « p » suivi du NIP à Lyon 1. Adaptable par université.
CAS_STUDENT_USERNAME_PATTERN: str = env("CAS_STUDENT_USERNAME_PATTERN") or r"^p(\d+)$"


# --- Fichiers protégés (traces) -------------------------------------------------------
# Jamais servis par une URL statique : la vue vérifie les droits, puis Nginx envoie le fichier.
PROTECTED_MEDIA_ROOT = env("JALONIA_PROTECTED_MEDIA_ROOT") or str(BASE_DIR / "var" / "protected")
PROTECTED_MEDIA_URL = "/protected/"  # emplacement « internal » de Nginx (X-Accel-Redirect)
JALONIA_SERVE_PROTECTED_DIRECTLY = False  # True en développement : Django envoie lui-même le fichier
# « Se connecter en tant que » (/auth/dev/), pour essayer l'application sans CAS.
# Développement seulement : une vérification Django refuse de démarrer si DEBUG est faux.
JALONIA_DEV_LOGIN = False
STORAGES = {
    "default": {"BACKEND": "django.core.files.storage.FileSystemStorage"},
    "staticfiles": {"BACKEND": "django.contrib.staticfiles.storage.StaticFilesStorage"},
    "protected": {
        "BACKEND": "django.core.files.storage.FileSystemStorage",
        "OPTIONS": {"location": PROTECTED_MEDIA_ROOT, "base_url": PROTECTED_MEDIA_URL},
    },
}
JALONIA_MAX_UPLOAD_MB = int(env("JALONIA_MAX_UPLOAD_MB") or 25)
JALONIA_IMAGE_MAX_SIDE = 2560
JALONIA_IMAGE_MAX_PIXELS = 50_000_000  # au-delà : refus (protection contre les bombes de décompression)

# --- Export PDF (Gotenberg, service interne ; vide = export PDF désactivé) ----
GOTENBERG_URL: str = env("GOTENBERG_URL") or ""

# --- Tâches de fond (django.tasks, stockage en base, worker : manage.py db_worker) ----
TASKS = {"default": {"BACKEND": "django_tasks_db.DatabaseBackend"}}
