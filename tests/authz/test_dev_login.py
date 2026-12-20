"""« Se connecter en tant que » (développement seulement)."""

from __future__ import annotations

import pytest
from django.core.management import call_command
from django.core.management.base import SystemCheckError
from django.test import override_settings

from apps.authz.checks import dev_login_only_in_debug
from apps.authz.dev_login import SESSION_KEY
from tests.factories import StudentFactory, UserFactory

pytestmark = [pytest.mark.django_db, pytest.mark.security]

URL = "/auth/dev/"
dev = override_settings(JALONIA_DEV_LOGIN=True, DEBUG=True)


def test_desactive_par_defaut_404(client):
    client.force_login(UserFactory.create(is_superuser=True))
    assert client.get(URL).status_code == 404
    assert client.get("/api/v1/me").json()["dev_login"] is False


@dev
def test_reserve_au_super_utilisateur(client):
    assert client.get(URL).status_code == 404  # anonyme
    client.force_login(UserFactory.create())
    assert client.get(URL).status_code == 404
    target = StudentFactory.create()
    assert client.post(URL, {"user": str(target.uuid)}).status_code == 404
    assert client.get("/api/v1/me").json()["dev_login"] is False


@dev
def test_changer_de_compte_puis_revenir(client):
    admin = UserFactory.create(is_superuser=True, first_name="Cédric")
    student = StudentFactory.create(first_name="Alice", last_name="Martin")
    client.force_login(admin)
    page = client.get(URL)
    assert page.status_code == 200
    assert "Martin Alice" in page.content.decode()
    assert client.get("/api/v1/me").json()["dev_login"] is True

    response = client.post(URL, {"user": str(student.uuid)})
    assert response.status_code == 302
    me = client.get("/api/v1/me").json()
    assert me["uuid"] == str(student.uuid)
    assert me["dev_login"] is True  # session ouverte par le super-utilisateur
    assert client.session[SESSION_KEY] == admin.pk
    assert "Revenir à mon compte" in client.get(URL).content.decode()

    client.post(URL, {"user": str(admin.uuid)})
    assert client.get("/api/v1/me").json()["uuid"] == str(admin.uuid)
    assert SESSION_KEY not in client.session


@dev
def test_compte_inconnu_ou_inactif_404(client):
    client.force_login(UserFactory.create(is_superuser=True))
    assert client.post(URL, {"user": "pas-un-uuid"}).status_code == 404
    inactive = StudentFactory.create(is_active=False)
    assert client.post(URL, {"user": str(inactive.uuid)}).status_code == 404


@dev
def test_session_d_un_ancien_super_utilisateur_404(client):
    admin = UserFactory.create(is_superuser=True)
    student = StudentFactory.create()
    client.force_login(admin)
    client.post(URL, {"user": str(student.uuid)})
    admin.is_superuser = False
    admin.save()
    assert client.get(URL).status_code == 404


def test_verification_refuse_hors_debug():
    with override_settings(JALONIA_DEV_LOGIN=True, DEBUG=False):
        errors = dev_login_only_in_debug(None)
        assert [e.id for e in errors] == ["jalonia.E001"]
        with pytest.raises(SystemCheckError):
            call_command("check")
    with override_settings(JALONIA_DEV_LOGIN=True, DEBUG=True):
        assert dev_login_only_in_debug(None) == []
    assert dev_login_only_in_debug(None) == []
