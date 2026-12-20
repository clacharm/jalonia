"""Tests des réglages : langue, fuseau, secrets obligatoires en production."""

from __future__ import annotations

import importlib
import sys

import pytest
from django.conf import settings
from django.core.exceptions import ImproperlyConfigured

pytestmark = pytest.mark.unit


def test_reglages_fuseau_et_langue():
    assert settings.TIME_ZONE == "Europe/Paris"
    assert settings.LANGUAGE_CODE == "fr-fr"
    assert settings.USE_TZ is True


def _load_prod_settings():
    sys.modules.pop("config.settings.prod", None)
    return importlib.import_module("config.settings.prod")


@pytest.mark.security
def test_prod_refuse_secret_absent(monkeypatch):
    monkeypatch.setenv("DJANGO_SECRET_KEY", "")
    monkeypatch.setenv("DJANGO_ALLOWED_HOSTS", "jalonia.example.org")
    with pytest.raises(ImproperlyConfigured, match="DJANGO_SECRET_KEY"):
        _load_prod_settings()


@pytest.mark.security
def test_prod_refuse_hotes_absents(monkeypatch):
    monkeypatch.setenv("DJANGO_SECRET_KEY", "valeur-de-test")
    monkeypatch.setenv("DJANGO_ALLOWED_HOSTS", "")
    with pytest.raises(ImproperlyConfigured, match="DJANGO_ALLOWED_HOSTS"):
        _load_prod_settings()


@pytest.mark.security
def test_prod_refuse_cas_absent(monkeypatch):
    monkeypatch.setenv("DJANGO_SECRET_KEY", "valeur-de-test")
    monkeypatch.setenv("DJANGO_ALLOWED_HOSTS", "jalonia.example.org")
    monkeypatch.setenv("CAS_SERVER_URL", "")
    with pytest.raises(ImproperlyConfigured, match="CAS_SERVER_URL"):
        _load_prod_settings()


@pytest.mark.security
def test_prod_cookies_securises(monkeypatch):
    monkeypatch.setenv("DJANGO_SECRET_KEY", "valeur-de-test")
    monkeypatch.setenv("DJANGO_ALLOWED_HOSTS", "jalonia.example.org")
    monkeypatch.setenv("CAS_SERVER_URL", "https://cas.example.org/cas/")
    prod = _load_prod_settings()
    assert prod.DEBUG is False
    assert prod.SESSION_COOKIE_SECURE is True
    assert prod.CSRF_COOKIE_SECURE is True
    assert prod.SESSION_COOKIE_HTTPONLY is True
    assert prod.SECURE_HSTS_SECONDS > 0
    assert prod.CAS_CREATE_USER is False
    assert "django.contrib.auth.backends.ModelBackend" not in prod.AUTHENTICATION_BACKENDS


@pytest.mark.unit
def test_env_helpers(monkeypatch):
    from config.settings.env import env, env_bool, env_list

    monkeypatch.setenv("JALONIA_TEST_LIST", "a, b,,c")
    monkeypatch.setenv("JALONIA_TEST_BOOL", "oui")
    monkeypatch.delenv("JALONIA_TEST_ABSENT", raising=False)
    assert env_list("JALONIA_TEST_LIST") == ["a", "b", "c"]
    assert env_bool("JALONIA_TEST_BOOL") is True
    assert env_bool("JALONIA_TEST_ABSENT", default=True) is True
    assert env("JALONIA_TEST_ABSENT", "défaut") == "défaut"
    with pytest.raises(ImproperlyConfigured):
        env("JALONIA_TEST_ABSENT", required=True)
