"""Connexion CAS de bout en bout (serveur CAS simulé)."""

from __future__ import annotations

from unittest import mock

import pytest

from apps.authz.backends.cas import clean_service_url
from apps.core.models import User
from tests.factories import StudentFactory

pytestmark = [pytest.mark.django_db, pytest.mark.integration]


def _cas_returns(username, attributes=None):
    client = mock.Mock()
    client.verify_ticket.return_value = (username, attributes or {}, None)
    return mock.patch("apps.authz.backends.cas.get_cas_client", return_value=client)


def test_connexion_sans_ticket_redirige_vers_cas(client):
    response = client.get("/auth/login", {"next": "/pae"})
    assert response.status_code == 302
    assert response["Location"].startswith("https://cas.example.org/cas/login?service=")
    assert "next%3D%252Fpae" in response["Location"] or "next%3D%2Fpae" in response["Location"]


def test_connexion_cas_ouvre_session(client):
    student = StudentFactory.create(student_number="99100100")
    with _cas_returns("p99100100", {"name": "Dupont"}) as get_client:
        response = client.get("/auth/login", {"next": "/pae/competence-1", "ticket": "ST-factice"})
    assert response.status_code == 302
    assert response["Location"] == "/pae/competence-1"
    assert client.session["_auth_user_id"] == str(student.pk)
    # Le ticket est retiré de l'URL de service validée ; « next » est conservé.
    service = get_client.call_args.kwargs["service_url"]
    assert "ticket=" not in service and "next=" in service
    # Les attributs CAS ne sont pas gardés en session.
    assert "attributes" not in client.session


@pytest.mark.security
@pytest.mark.parametrize("dangerous", ["https://exemple.org", "//exemple.org/x", "javascript:alert(1)", "pae"])
def test_next_externe_ignore(client, dangerous):
    StudentFactory.create(student_number="99100101")
    with _cas_returns("p99100101"):
        response = client.get("/auth/login", {"next": dangerous, "ticket": "ST-factice"})
    assert response.status_code == 302
    assert response["Location"] == "/"


@pytest.mark.security
def test_connexion_inconnue_refusee_sans_creation(client):
    before = User.objects.count()
    with _cas_returns("p99000999"):
        response = client.get("/auth/login", {"ticket": "ST-factice"})
    assert response.status_code == 403
    assert "pas encore ouvert" in response.content.decode()
    assert User.objects.count() == before
    assert "_auth_user_id" not in client.session


def test_ticket_invalide_refuse(client):
    with _cas_returns(None):
        response = client.get("/auth/login", {"ticket": "ST-invalide"})
    assert response.status_code == 403


def test_deconnexion_ferme_la_session(client):
    student = StudentFactory.create()
    client.force_login(student)
    response = client.get("/auth/logout")
    assert response.status_code == 302
    assert response["Location"].startswith("https://cas.example.org/cas/logout")
    assert "_auth_user_id" not in client.session


def test_nettoyage_url_service():
    url = "https://jalonia.example.org/auth/login?next=%2Fpae&ticket=ST-1"
    assert clean_service_url(url) == "https://jalonia.example.org/auth/login?next=%2Fpae"
