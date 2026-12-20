"""Réglages de développement local."""

from __future__ import annotations

from config.settings.base import *  # noqa: F403
from config.settings.env import env, env_list

DEBUG = True
# Clé de développement : sans valeur secrète, ne sert qu'en local.
SECRET_KEY = env("DJANGO_SECRET_KEY") or "dev-only-not-a-secret"
ALLOWED_HOSTS = env_list("DJANGO_ALLOWED_HOSTS", ["localhost", "127.0.0.1"])
CSRF_TRUSTED_ORIGINS = env_list("DJANGO_CSRF_TRUSTED_ORIGINS", ["http://localhost:5175"])

# Connexion par mot de passe à l'admin Django, en développement seulement.
AUTHENTICATION_BACKENDS = [
    "apps.authz.backends.cas.JaloniaCASBackend",
    "rules.permissions.ObjectPermissionBackend",
    "django.contrib.auth.backends.ModelBackend",
]

JALONIA_SERVE_PROTECTED_DIRECTLY = True
JALONIA_DEV_LOGIN = True
