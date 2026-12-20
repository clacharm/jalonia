"""Réglages des tests (PostgreSQL, comme en production)."""

from __future__ import annotations

from config.settings.base import *  # noqa: F403
from config.settings.env import env

SECRET_KEY = env("DJANGO_SECRET_KEY") or "test-only-not-a-secret"
ALLOWED_HOSTS = ["testserver", "localhost"]
PASSWORD_HASHERS = ["django.contrib.auth.hashers.MD5PasswordHasher"]

AUTHENTICATION_BACKENDS = [
    "apps.authz.backends.cas.JaloniaCASBackend",
    "rules.permissions.ObjectPermissionBackend",
    "django.contrib.auth.backends.ModelBackend",
]
CAS_SERVER_URL = "https://cas.example.org/cas/"

# Application factice des tests de permissions (aucune migration, jamais installée ailleurs).
INSTALLED_APPS = [*INSTALLED_APPS, "tests.authz.testapp"]  # noqa: F405

JALONIA_SERVE_PROTECTED_DIRECTLY = True
TASKS = {"default": {"BACKEND": "django.tasks.backends.immediate.ImmediateBackend"}}
