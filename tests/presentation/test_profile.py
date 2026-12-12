"""Profil de compétences (G8) : modèle choisi par portfolio et par lien ; titres seuls, ni texte, ni fichier."""

from __future__ import annotations

import pytest
from django.core.files.uploadedfile import SimpleUploadedFile

from apps.authz.roles import Role, ScopeType
from apps.pae.models import Proof
from apps.presentation.models import ShareLink, SoftSkill
from apps.traces.models import TraceFile
from apps.traces.services.storage import store_upload
from tests.fixtures import make_images as img
from tests.pae.world import portfolio, proof

pytestmark = [pytest.mark.django_db, pytest.mark.api]

URL = "/api/v1/presentations/"
SHARED = "/api/v1/shared/"


def post(client, url, data):
    return client.post(url, data, content_type="application/json")


@pytest.fixture
def composed(client, world):
    """Alice : deux preuves validées reformulées (une image montrée), un savoir-être montré."""
    shown = TraceFile.objects.create(
        trace=world.trace,
        stored_file=store_upload(SimpleUploadedFile("a.png", img.png_rgba(24, 24)), user=world.alice),
        caption="Banc",
    )
    design = proof(world, outcomes=[world.a1], state=Proof.State.VALIDATED)
    verify = proof(
        world, outcomes=[world.b1], state=Proof.State.VALIDATED, portfolio=portfolio(world, competence=world.verify)
    )
    rigour = SoftSkill.objects.create(department=world.promo.geii, name="Rigueur")
    rigour.traces.add(world.trace)
    client.force_login(world.alice)
    url = f"{URL}{post(client, URL, {'title': 'Alternance', 'intro': 'Technicien.'}).json()['uuid']}/"
    post(client, f"{url}add-item/", {"proof": str(design.uuid)})
    document = post(client, f"{url}add-item/", {"proof": str(verify.uuid)}).json()
    first, second = (g["items"][0]["id"] for g in document["competences"])
    post(
        client,
        f"{url}update-item/",
        {"item": first, "title": "Concevoir une alimentation", "text": "Secret.", "files": [shown.id]},
    )
    post(client, f"{url}update-item/", {"item": second, "title": "Mesurer au banc", "text": "Détail."})
    added = post(client, f"{url}add-soft-skill-item/", {"soft_skill": str(rigour.uuid), "trace": str(world.trace.uuid)})
    item = added.json()["soft_skills"][0]["items"][0]
    post(client, f"{url}update-soft-skill-item/", {"item": item["id"], "title": "Tracer ses mesures", "text": "Texte."})
    return url, shown


def test_choisir_le_modele(client, world, composed):
    url, _ = composed
    assert client.get(url).json()["template"] == "document"
    changed = client.patch(url, {"template": "profile"}, content_type="application/json")
    assert changed.status_code == 200 and changed.json()["template"] == "profile"
    assert client.patch(url, {"template": "cv"}, content_type="application/json").status_code == 400
    client.force_login(world.promo.staff(Role.PPP_TEACHER, ScopeType.GROUP, world.promo.td1.uuid))
    assert client.patch(url, {"template": "document"}, content_type="application/json").status_code == 403


def test_export_du_profil(client, world, composed):
    url, _ = composed
    html = client.get(f"{url}export/?as=html&template=profile")
    assert html.status_code == 200 and 'filename="profil-de-competences-' in html["Content-Disposition"]
    page = html.content.decode()
    for shown in ("Profil de compétences", world.design.name, "Concevoir une alimentation", "Mesurer au banc"):
        assert shown in page
    assert "Savoir-être" in page and "Rigueur" in page and "Tracer ses mesures" in page
    for hidden in ("Secret.", "Détail.", "Texte.", "AC11", "SAÉ", "<img", "Banc"):
        assert hidden not in page
    markdown = client.get(f"{url}export/?as=markdown&template=profile").content.decode()
    assert (
        "## Compétences" in markdown
        and "- Concevoir une alimentation" in markdown
        and "- Tracer ses mesures" in markdown
    )
    assert client.get(f"{url}export/?as=html&template=cv").status_code == 400

    # Sans paramètre : le modèle du portfolio.
    assert "Secret." in client.get(f"{url}export/?as=html").content.decode()
    client.patch(url, {"template": "profile"}, content_type="application/json")
    assert "Secret." not in client.get(f"{url}export/?as=html").content.decode()
    assert "Secret." in client.get(f"{url}export/?as=html&template=document").content.decode()


def test_lien_en_profil(client, world, composed):
    url, shown = composed
    document_link = post(client, f"{url}share/", {"label": "A", "days": 7}).json()
    profile_link = post(client, f"{url}share/", {"label": "B", "days": 7, "template": "profile"}).json()
    assert (document_link["template"], profile_link["template"]) == ("document", "profile")
    assert [lk["template"] for lk in client.get(url).json()["links"]] == ["profile", "document"]
    client.patch(url, {"template": "profile"}, content_type="application/json")
    assert post(client, f"{url}share/", {"label": "C", "days": 7}).json()["template"] == "profile"  # celui du portfolio
    assert ShareLink.objects.filter(template="profile").count() == 2

    client.logout()
    sha = shown.stored_file.sha256
    base = f"{SHARED}{profile_link['token']}/"
    shared = client.get(base).json()
    assert shared["template"] == "profile"
    assert shared["competences"][0]["items"] == [{"title": "Concevoir une alimentation", "text": "", "files": []}]
    assert shared["soft_skills"][0]["items"] == [{"title": "Tracer ses mesures", "text": "", "files": []}]
    assert client.get(f"{base}files/{sha}").status_code == 404
    assert client.get(f"{base}files/{sha}/thumb/320").status_code == 404
    page = client.get(f"{base}export/?as=html").content.decode()
    assert "Profil de compétences" in page and "Secret." not in page

    # Le lien en document garde le portfolio complet, même si le portfolio est passé en profil.
    full = f"{SHARED}{document_link['token']}/"
    assert client.get(full).json()["template"] == "document"
    assert client.get(full).json()["competences"][0]["items"][0]["text"] == "Secret."
    assert client.get(f"{full}files/{sha}").status_code == 200
