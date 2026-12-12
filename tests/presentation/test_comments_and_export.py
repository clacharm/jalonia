"""Portfolio entreprise : commentaires de l'équipe qui suit l'étudiant, exports sans AC, SAÉ ni commentaire."""

from __future__ import annotations

import pytest
from django.core.files.uploadedfile import SimpleUploadedFile

from apps.authz.roles import Role, ScopeType
from apps.pae.models import Proof
from apps.traces.models import TraceFile
from apps.traces.services.storage import store_upload
from tests.fixtures import make_images as img
from tests.pae.world import portfolio, proof

pytestmark = [pytest.mark.django_db, pytest.mark.api]

URL = "/api/v1/presentations/"


def post(client, url, data):
    return client.post(url, data, content_type="application/json")


@pytest.fixture
def composed(client, world):
    """Alice compose un portfolio entreprise : deux preuves validées de Concevoir et Vérifier, une image montrée."""
    stored = store_upload(SimpleUploadedFile("banc.png", img.png_rgba()), user=world.alice)
    shown = TraceFile.objects.create(trace=world.trace, stored_file=stored, caption="Banc de test")
    design = proof(world, title="Preuve SAÉ 1.01", outcomes=[world.a1], state=Proof.State.VALIDATED)
    verify = proof(
        world,
        title="Mesures",
        outcomes=[world.b1],
        state=Proof.State.VALIDATED,
        portfolio=portfolio(world, competence=world.verify),
    )
    client.force_login(world.alice)
    url = (
        f"{URL}{post(client, URL, {'title': 'Candidature alternance', 'intro': 'Alternant en GEII.'}).json()['uuid']}/"
    )
    post(client, f"{url}add-item/", {"proof": str(design.uuid)})
    document = post(client, f"{url}add-item/", {"proof": str(verify.uuid)}).json()
    first, second = (g["items"][0]["id"] for g in document["competences"])
    post(
        client,
        f"{url}update-item/",
        {"item": first, "title": "Concevoir une alimentation", "text": "Du besoin au prototype.", "files": [shown.id]},
    )
    post(client, f"{url}update-item/", {"item": second, "title": "Mesurer et diagnostiquer", "text": "Oscilloscope."})
    return url, first, second, verify


def test_commentaires(client, world, composed):
    url, first, _, _ = composed
    assert client.get(url).json()["can_comment"] is False
    assert post(client, f"{url}comment/", {"item": first, "text": "Moi"}).status_code == 403

    ppp = world.promo.staff(Role.PPP_TEACHER, ScopeType.GROUP, world.promo.td1.uuid)
    client.force_login(ppp)
    assert client.get(url).json()["can_comment"] is True
    assert post(client, f"{url}comment/", {"item": first, "text": "  "}).status_code == 400
    assert post(client, f"{url}comment/", {"item": 999999, "text": "x"}).status_code == 400
    document = post(client, f"{url}comment/", {"item": first, "text": "Chiffrez le résultat."}).json()
    comment = document["competences"][0]["items"][0]["comments"][0]
    assert comment["text"] == "Chiffrez le résultat." and comment["resolved_at"] is None
    assert comment["author"]["last_name"] == ppp.last_name
    assert post(client, f"{url}resolve-comment/", {"comment": comment["id"]}).status_code == 403

    client.force_login(world.promo.staff(Role.PAE_REFERENT, ScopeType.GROUP, world.promo.td2.uuid))
    assert post(client, f"{url}comment/", {"item": first, "text": "x"}).status_code == 404

    client.force_login(world.alice)
    resolved = post(client, f"{url}resolve-comment/", {"comment": comment["id"]}).json()
    assert resolved["competences"][0]["items"][0]["comments"][0]["resolved_at"] is not None
    assert post(client, f"{url}resolve-comment/", {"comment": 999999}).status_code == 400


def test_exports(client, world, composed):
    url, first, _, verify = composed
    client.force_login(world.promo.staff(Role.PPP_TEACHER, ScopeType.GROUP, world.promo.td1.uuid))
    post(client, f"{url}comment/", {"item": first, "text": "Commentaire interne."})

    client.force_login(world.alice)
    response = client.get(f"{url}export/")
    assert response["Content-Type"].startswith("text/html")
    assert 'filename="portfolio-entreprise-' in response["Content-Disposition"]
    html = response.content.decode()
    assert "Candidature alternance" in html and "Alternant en GEII." in html
    assert "Concevoir une alimentation" in html and "Mesurer et diagnostiquer" in html
    assert html.index("Concevoir une alimentation") < html.index("Mesurer et diagnostiquer")
    assert "Banc de test" in html
    for hidden in ("AC11.01", "SAÉ 1.01", "Preuve SAÉ", "Commentaire interne."):
        assert hidden not in html

    markdown = client.get(f"{url}export/?as=markdown").content.decode()
    assert markdown.startswith("# Candidature alternance")
    assert "### Concevoir une alimentation" in markdown and "Commentaire interne." not in markdown

    # Une preuve qui n'est plus validée n'est pas exportée.
    Proof.objects.filter(pk=verify.pk).update(state=Proof.State.REWORK)
    assert "Mesurer et diagnostiquer" not in client.get(f"{url}export/").content.decode()

    assert client.get(f"{url}export/?as=docx").status_code == 400
    client.force_login(world.promo.bruno.student)
    assert client.get(f"{url}export/").status_code == 404
