"""Accès aux fichiers protégés."""

from __future__ import annotations

import datetime

import pytest
from django.utils import timezone

from apps.traces import access
from apps.traces.models import FileUpload
from apps.traces.services.storage import store_upload
from tests.factories import StudentFactory, UserFactory
from tests.fixtures import make_images as img

pytestmark = [pytest.mark.django_db, pytest.mark.security]


@pytest.fixture
def photo(upload):
    author = StudentFactory.create()
    return author, store_upload(upload(img.jpeg_with_gps(), "IMG_0042.jpg"), user=author)


def test_auteur_relit_son_envoi_recent(client, photo):
    author, stored = photo
    client.force_login(author)
    response = client.get(f"/api/v1/files/{stored.pk}")
    assert response.status_code == 200
    assert response["Content-Type"] == "image/jpeg"
    assert response["Content-Disposition"].startswith("inline")
    assert "IMG_0042" not in response["Content-Disposition"]  # nom neutre
    assert response["Cache-Control"] == "private, max-age=3600"
    assert b"".join(response.streaming_content).startswith(b"\xff\xd8")


def test_entete_nosniff(client, photo):
    author, stored = photo
    client.force_login(author)
    assert client.get(f"/api/v1/files/{stored.pk}")["X-Content-Type-Options"] == "nosniff"


def test_fichier_inaccessible_sans_referent(client, photo):
    _, stored = photo
    client.force_login(UserFactory.create())
    assert client.get(f"/api/v1/files/{stored.pk}").status_code == 404
    assert client.get(f"/api/v1/files/{stored.pk}/thumb/320").status_code == 404


def test_fenetre_auteur_expiree(client, photo):
    author, stored = photo
    FileUpload.objects.update(created_at=timezone.now() - datetime.timedelta(minutes=11))
    client.force_login(author)
    assert client.get(f"/api/v1/files/{stored.pk}").status_code == 404


def test_fichier_anonyme_refuse(client, photo):
    _, stored = photo
    assert client.get(f"/api/v1/files/{stored.pk}").status_code == 401


def test_inexistant_et_interdit_indiscernables(client, photo):
    _, stored = photo
    client.force_login(UserFactory.create())
    forbidden = client.get(f"/api/v1/files/{stored.pk}")
    missing = client.get(f"/api/v1/files/{'f' * 64}")
    assert (forbidden.status_code, forbidden.json()) == (missing.status_code, missing.json())


def test_referent_enregistre_donne_acces(client, photo, monkeypatch):
    _, stored = photo
    reader = UserFactory.create()
    monkeypatch.setattr(access, "_referents", [lambda user, f: user == reader and f == stored])
    client.force_login(reader)
    assert client.get(f"/api/v1/files/{stored.pk}").status_code == 200


def test_compte_desactive_refuse(photo):
    author, stored = photo
    author.is_active = False
    assert not access.can_read_file(author, stored)


def test_vignette(client, photo):
    author, stored = photo
    client.force_login(author)
    response = client.get(f"/api/v1/files/{stored.pk}/thumb/320")
    assert response.status_code == 200
    assert response["Content-Type"] == "image/jpeg"
    assert client.get(f"/api/v1/files/{stored.pk}/thumb/777").status_code == 404


def test_vignette_document_404(client, upload):
    author = StudentFactory.create()
    pdf = store_upload(upload(img.PDF), user=author)
    client.force_login(author)
    response = client.get(f"/api/v1/files/{pdf.pk}")
    assert response["Content-Disposition"].startswith("attachment")
    assert client.get(f"/api/v1/files/{pdf.pk}/thumb/320").status_code == 404


def test_vignette_image_abimee_404(client, photo, protected_media):
    author, stored = photo
    (protected_media / stored.storage_key).write_bytes(b"\xff\xd8\xff abime")
    client.force_login(author)
    assert client.get(f"/api/v1/files/{stored.pk}/thumb/1024").status_code == 404


def test_production_delegue_a_nginx(client, photo, settings):
    settings.JALONIA_SERVE_PROTECTED_DIRECTLY = False
    author, stored = photo
    client.force_login(author)
    response = client.get(f"/api/v1/files/{stored.pk}")
    assert response.status_code == 200
    assert response["X-Accel-Redirect"] == f"/protected/{stored.storage_key}"
    assert response.content == b""
    assert response["X-Content-Type-Options"] == "nosniff"


def test_aucune_url_statique(client, photo):
    _, stored = photo
    assert client.get(f"/protected/{stored.storage_key}").status_code == 404
    assert client.get(f"/media/{stored.storage_key}").status_code == 404


def test_enregistrer_un_referent(photo, monkeypatch):
    _, stored = photo
    monkeypatch.setattr(access, "_referents", [])
    reader = UserFactory.create()
    assert not access.can_read_file(reader, stored)
    access.register_file_referent(lambda user, f: user == reader)
    assert access.can_read_file(reader, stored)


def test_url_des_fichiers():
    from django.urls import reverse

    sha = "a" * 64
    assert reverse("file", args=[sha]) == f"/api/v1/files/{sha}"
    assert reverse("file-thumbnail", args=[sha, 320]) == f"/api/v1/files/{sha}/thumb/320"
