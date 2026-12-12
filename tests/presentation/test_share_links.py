"""Lien de partage du portfolio entreprise : lecture sans compte, jeton haché, expiration, révocation, vues."""

from __future__ import annotations

import hashlib
from datetime import timedelta

import pytest
from django.core.files.uploadedfile import SimpleUploadedFile
from django.utils import timezone

from apps.authz.roles import Role, ScopeType
from apps.pae.models import Proof
from apps.presentation.models import ShareLink
from apps.traces.models import Trace, TraceFile
from apps.traces.services.storage import store_upload
from tests.fixtures import make_images as img
from tests.pae.world import portfolio, proof

pytestmark = [pytest.mark.django_db, pytest.mark.api, pytest.mark.security]

URL = "/api/v1/presentations/"
SHARED = "/api/v1/shared/"


def post(client, url, data):
    return client.post(url, data, content_type="application/json")


@pytest.fixture
def shared(client, world):
    """Alice compose un portfolio (une image montrée, une autre non), puis crée un lien de partage."""
    shown = TraceFile.objects.create(
        trace=world.trace, stored_file=store_upload(SimpleUploadedFile("a.png", img.png_rgba(20, 20)), user=world.alice)
    )
    hidden = TraceFile.objects.create(
        trace=world.trace, stored_file=store_upload(SimpleUploadedFile("b.png", img.png_rgba(31, 31)), user=world.alice)
    )
    design = proof(world, outcomes=[world.a1], state=Proof.State.VALIDATED)
    verify = proof(
        world, outcomes=[world.b1], state=Proof.State.VALIDATED, portfolio=portfolio(world, competence=world.verify)
    )
    client.force_login(world.alice)
    url = f"{URL}{post(client, URL, {'title': 'Candidature alternance', 'intro': 'Alternant.'}).json()['uuid']}/"
    post(client, f"{url}add-item/", {"proof": str(design.uuid)})
    document = post(client, f"{url}add-item/", {"proof": str(verify.uuid)}).json()
    first, second = (g["items"][0]["id"] for g in document["competences"])
    post(client, f"{url}update-item/", {"item": first, "title": "Concevoir", "text": "Prototype.", "files": [shown.id]})
    post(client, f"{url}update-item/", {"item": second, "title": "Mesurer", "text": ""})
    created = post(client, f"{url}share/", {"label": "Entreprise Dupont", "days": 30})
    assert created.status_code == 201, created.content
    return url, created.json(), shown, hidden, verify


def test_creation_et_gestion_des_liens(client, world, shared):
    url, created, *_ = shared
    token = created["token"]
    assert len(token) >= 40 and created["label"] == "Entreprise Dupont" and created["active"] is True
    link = ShareLink.objects.get()
    assert link.token_hash == hashlib.sha256(token.encode()).hexdigest() and token not in link.token_hash
    assert timedelta(days=29) < link.expires_at - timezone.now() <= timedelta(days=30)

    links = client.get(url).json()["links"]
    assert [(lk["label"], lk["views"], lk["active"]) for lk in links] == [("Entreprise Dupont", 0, True)]
    assert "token" not in links[0] and "token_hash" not in links[0]

    for days in (0, 91):
        assert post(client, f"{url}share/", {"label": "x", "days": days}).status_code == 400

    reader = world.promo.staff(Role.PPP_TEACHER, ScopeType.GROUP, world.promo.td1.uuid)
    client.force_login(reader)
    assert "links" not in client.get(url).json()
    assert post(client, f"{url}share/", {"label": "x", "days": 10}).status_code == 403
    assert post(client, f"{url}revoke-link/", {"link": created["uuid"]}).status_code == 403

    client.force_login(world.alice)
    revoked = post(client, f"{url}revoke-link/", {"link": created["uuid"]}).json()["links"][0]
    assert revoked["active"] is False and revoked["revoked_at"] is not None
    assert post(client, f"{url}revoke-link/", {"link": "00000000-0000-0000-0000-000000000000"}).status_code == 400


def test_lecture_publique_sans_compte(client, world, shared):
    _, created, shown, hidden, verify = shared
    client.logout()
    base = f"{SHARED}{created['token']}/"

    response = client.get(base)
    assert response.status_code == 200
    for header, value in [
        ("Cache-Control", "no-store"),
        ("Referrer-Policy", "no-referrer"),
        ("X-Robots-Tag", "noindex, nofollow"),
    ]:
        assert response[header] == value
    document = response.json()
    assert document["title"] == "Candidature alternance"
    assert document["student"] == f"{world.alice.first_name} {world.alice.last_name}"
    assert [g["name"] for g in document["competences"]] == [world.design.name, world.verify.name]
    assert set(document) == {"template", "title", "student", "intro", "competences", "soft_skills", "expires_at"}
    item = document["competences"][0]["items"][0]
    assert set(item) == {"title", "text", "files"} and item["files"][0]["sha256"] == shown.stored_file.sha256
    assert ShareLink.objects.get().views == 1

    assert client.get(f"{base}files/{shown.stored_file.sha256}").status_code == 200
    assert client.get(f"{base}files/{shown.stored_file.sha256}/thumb/320").status_code == 200
    assert client.get(f"{base}files/{hidden.stored_file.sha256}").status_code == 404
    assert client.get(f"{base}export/?as=html").content.decode().count("Concevoir") >= 1
    assert client.get(f"{base}export/?as=docx").status_code == 400

    # Une trace supprimée ne montre plus ses fichiers, ni dans le lien ni dans le portfolio.
    Trace.objects.filter(pk=world.trace.pk).update(deleted_at=timezone.now())
    assert client.get(f"{base}files/{shown.stored_file.sha256}").status_code == 404
    assert client.get(base).json()["competences"][0]["items"][0]["files"] == []
    Trace.objects.filter(pk=world.trace.pk).update(deleted_at=None)

    # Une preuve qui n'est plus validée disparaît du lien.
    Proof.objects.filter(pk=verify.pk).update(state=Proof.State.REWORK)
    assert [g["name"] for g in client.get(base).json()["competences"]] == [world.design.name]

    # Jeton inconnu, expiré, révoqué : même réponse.
    assert client.get(f"{SHARED}{'x' * 43}/").status_code == 404
    assert client.get(f"{SHARED}court/").status_code == 404
    ShareLink.objects.update(expires_at=timezone.now() - timedelta(seconds=1))
    assert client.get(base).status_code == 404
    assert client.get(f"{base}files/{shown.stored_file.sha256}").status_code == 404
    ShareLink.objects.update(expires_at=timezone.now() + timedelta(days=1), revoked_at=timezone.now())
    assert client.get(base).status_code == 404
    assert client.get(f"{base}export/").status_code == 404


def test_un_utilisateur_connecte_lit_aussi_et_suppression(client, world, shared):
    url, created, *_ = shared
    client.force_login(world.promo.bruno.student)  # un autre étudiant, connecté : le lien suffit
    assert client.get(f"{SHARED}{created['token']}/").status_code == 200
    client.force_login(world.alice)
    assert client.delete(url).status_code == 204
    assert not ShareLink.objects.exists()
    assert client.get(f"{SHARED}{created['token']}/").status_code == 404


def test_debit_limite(client, settings, shared, monkeypatch):
    from django.core.cache import cache
    from rest_framework.throttling import ScopedRateThrottle

    _, created, *_ = shared
    cache.clear()
    monkeypatch.setattr(ScopedRateThrottle, "THROTTLE_RATES", {"shared": "2/min"})
    client.logout()
    codes = [client.get(f"{SHARED}{'y' * 43}/").status_code for _ in range(3)]
    assert codes == [404, 404, 429]  # même un jeton inconnu compte : pas d'essais à volonté
    cache.clear()
