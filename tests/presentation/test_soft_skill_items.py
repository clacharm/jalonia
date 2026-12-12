"""Savoir-être dans le portfolio entreprise (G9b) : traces étiquetées montrées, exports, lien de partage."""

from __future__ import annotations

import pytest
from django.core.files.uploadedfile import SimpleUploadedFile
from django.utils import timezone

from apps.authz.roles import Role, ScopeType
from apps.presentation.models import SoftSkill
from apps.traces.models import Trace, TraceFile
from apps.traces.services.storage import store_upload
from tests.fixtures import make_images as img

pytestmark = [pytest.mark.django_db, pytest.mark.api]

URL = "/api/v1/presentations/"
SHARED = "/api/v1/shared/"


def post(client, url, data):
    return client.post(url, data, content_type="application/json")


def picture(world, trace, name, size, caption=""):
    stored = store_upload(SimpleUploadedFile(name, img.png_rgba(size, size)), user=trace.owner)
    return TraceFile.objects.create(trace=trace, stored_file=stored, caption=caption)


@pytest.fixture
def tagged(client, world):
    """Alice étiquette deux traces « Travail en équipe » (dont une avec deux images) et une « Rigueur »."""
    promo = world.promo
    team = SoftSkill.objects.create(department=promo.geii, name="Travail en équipe", description="Coopérer.", order=0)
    rigour = SoftSkill.objects.create(department=promo.geii, name="Rigueur", order=1)
    meeting = Trace.objects.create(owner=world.alice, situation=world.sae, title="Réunion du projet SAÉ 1.01")
    shown = picture(world, meeting, "a.png", 21, "Tableau de l'équipe")
    hidden = picture(world, meeting, "b.png", 22)
    team.traces.add(meeting, world.trace)
    rigour.traces.add(world.trace)
    client.force_login(world.alice)
    url = f"{URL}{post(client, URL, {'title': 'Candidature alternance'}).json()['uuid']}/"
    return url, team, rigour, meeting, shown, hidden


def test_composer_la_section_savoir_etre(client, world, tagged):
    url, team, rigour, meeting, shown, hidden = tagged
    document = client.get(url).json()
    assert document["soft_skills"] == []
    available = [(t["soft_skill"], t["title"]) for t in document["available_soft_skill_traces"]]
    assert available == [
        (str(team.uuid), "Prototype"),
        (str(team.uuid), "Réunion du projet SAÉ 1.01"),
        (str(rigour.uuid), "Prototype"),
    ]

    added = post(client, f"{url}add-soft-skill-item/", {"soft_skill": str(team.uuid), "trace": str(meeting.uuid)})
    assert added.status_code == 200, added.content
    post(client, f"{url}add-soft-skill-item/", {"soft_skill": str(team.uuid), "trace": str(world.trace.uuid)})
    document = post(
        client, f"{url}add-soft-skill-item/", {"soft_skill": str(rigour.uuid), "trace": str(world.trace.uuid)}
    ).json()
    assert [g["soft_skill"]["name"] for g in document["soft_skills"]] == ["Travail en équipe", "Rigueur"]
    first, second = document["soft_skills"][0]["items"]
    assert first["title"] == "Réunion du projet SAÉ 1.01" and first["shown"] is True
    assert {f["id"] for f in first["available_files"]} == {shown.id, hidden.id}
    assert document["available_soft_skill_traces"] == []

    # Refusés : doublon, trace non étiquetée de ce savoir-être, trace d'un autre étudiant, trace supprimée.
    again = post(client, f"{url}add-soft-skill-item/", {"soft_skill": str(team.uuid), "trace": str(meeting.uuid)})
    assert "déjà" in str(again.json())
    untagged = post(client, f"{url}add-soft-skill-item/", {"soft_skill": str(rigour.uuid), "trace": str(meeting.uuid)})
    assert untagged.status_code == 400
    bruno = world.promo.bruno.student
    other = Trace.objects.create(owner=bruno, situation=world.sae, title="De Bruno")
    team.traces.add(other)
    assert (
        post(client, f"{url}add-soft-skill-item/", {"soft_skill": str(team.uuid), "trace": str(other.uuid)}).status_code
        == 400
    )
    gone = Trace.objects.create(owner=world.alice, situation=world.sae, title="Supprimée", deleted_at=timezone.now())
    team.traces.add(gone)
    assert (
        post(client, f"{url}add-soft-skill-item/", {"soft_skill": str(team.uuid), "trace": str(gone.uuid)}).status_code
        == 400
    )

    # Reformuler, choisir les fichiers (seulement ceux de la trace), ordonner, retirer.
    reformulated = {"item": first["id"], "title": "Animer une équipe", "text": "Réunions hebdomadaires."}
    document = post(client, f"{url}update-soft-skill-item/", {**reformulated, "files": [shown.id]}).json()
    item = document["soft_skills"][0]["items"][0]
    assert (item["title"], item["text"], [f["id"] for f in item["files"]]) == (
        "Animer une équipe",
        "Réunions hebdomadaires.",
        [shown.id],
    )
    foreign_file = picture(world, world.trace, "c.png", 23)
    refused = post(client, f"{url}update-soft-skill-item/", {**reformulated, "files": [foreign_file.id]})
    assert "fichiers de la trace" in str(refused.json())
    moved = post(client, f"{url}move-soft-skill-item/", {"item": second["id"], "position": 0}).json()
    assert [i["id"] for i in moved["soft_skills"][0]["items"]] == [second["id"], first["id"]]
    removed = post(client, f"{url}remove-soft-skill-item/", {"item": second["id"]}).json()
    assert [i["id"] for i in removed["soft_skills"][0]["items"]] == [first["id"]]
    assert post(client, f"{url}remove-soft-skill-item/", {"item": 999999}).status_code == 400

    # Étiquette retirée : l'élément reste, signalé, et n'est plus montré.
    team.traces.remove(meeting)
    assert client.get(url).json()["soft_skills"][0]["items"][0]["shown"] is False


def test_lecture_par_l_equipe_et_droits(client, world, tagged):
    url, team, _, meeting, shown, hidden = tagged
    document = post(client, f"{url}add-soft-skill-item/", {"soft_skill": str(team.uuid), "trace": str(meeting.uuid)})
    item = document.json()["soft_skills"][0]["items"][0]
    post(client, f"{url}update-soft-skill-item/", {"item": item["id"], "title": "Animer", "files": [shown.id]})

    ppp = world.promo.staff(Role.PPP_TEACHER, ScopeType.GROUP, world.promo.td1.uuid)
    client.force_login(ppp)
    document = client.get(url).json()
    assert "available_soft_skill_traces" not in document
    assert document["soft_skills"][0]["items"][0]["title"] == "Animer"
    assert "available_files" not in document["soft_skills"][0]["items"][0]
    assert client.get(f"/api/v1/files/{shown.stored_file.sha256}").status_code == 200
    assert client.get(f"/api/v1/files/{hidden.stored_file.sha256}").status_code in (403, 404)
    for action, data in [
        ("add-soft-skill-item", {"soft_skill": str(team.uuid), "trace": str(world.trace.uuid)}),
        ("update-soft-skill-item", {"item": item["id"], "title": "x"}),
        ("remove-soft-skill-item", {"item": item["id"]}),
    ]:
        assert post(client, f"{url}{action}/", data).status_code == 403


def test_exports_et_lien_de_partage(client, world, tagged):
    url, team, rigour, meeting, shown, hidden = tagged
    item = post(
        client, f"{url}add-soft-skill-item/", {"soft_skill": str(team.uuid), "trace": str(meeting.uuid)}
    ).json()["soft_skills"][0]["items"][0]
    post(
        client,
        f"{url}update-soft-skill-item/",
        {"item": item["id"], "title": "Animer une équipe", "text": "Réunions.", "files": [shown.id]},
    )
    post(client, f"{url}add-soft-skill-item/", {"soft_skill": str(rigour.uuid), "trace": str(world.trace.uuid)})

    html = client.get(f"{url}export/?as=html").content.decode()
    assert "Savoir-être" in html and "Travail en équipe" in html and "Animer une équipe" in html
    assert "Coopérer." in html  # la description du savoir-être est exportée
    assert "SAÉ 1.01" not in html and "Aucun élément" not in html
    markdown = client.get(f"{url}export/?as=markdown").content.decode()
    assert "## Savoir-être" in markdown and "### Travail en équipe" in markdown and "#### Animer une équipe" in markdown
    assert "*Coopérer.*" in markdown

    token = post(client, f"{url}share/", {"label": "Dupont", "days": 7}).json()["token"]
    client.logout()
    base = f"{SHARED}{token}/"
    shared = client.get(base).json()
    assert [(s["name"], s["description"]) for s in shared["soft_skills"]] == [
        ("Travail en équipe", "Coopérer."),
        ("Rigueur", ""),
    ]
    assert shared["soft_skills"][0]["items"] == [
        {
            "title": "Animer une équipe",
            "text": "Réunions.",
            "files": [{"sha256": shown.stored_file.sha256, "mime": "image/png", "caption": "Tableau de l'équipe"}],
        }
    ]
    assert client.get(f"{base}files/{shown.stored_file.sha256}").status_code == 200
    assert client.get(f"{base}files/{shown.stored_file.sha256}/thumb/320").status_code == 200
    assert client.get(f"{base}files/{hidden.stored_file.sha256}").status_code == 404

    # Étiquette retirée, puis trace supprimée : plus rien de montré.
    team.traces.remove(meeting)
    assert [s["name"] for s in client.get(base).json()["soft_skills"]] == ["Rigueur"]
    assert client.get(f"{base}files/{shown.stored_file.sha256}").status_code == 404
    assert "Animer une équipe" not in client.get(f"{base}export/?as=html").content.decode()
    team.traces.add(meeting)
    Trace.objects.filter(pk=meeting.pk).update(deleted_at=timezone.now())
    assert client.get(f"{base}files/{shown.stored_file.sha256}").status_code == 404
    assert [s["name"] for s in client.get(base).json()["soft_skills"]] == ["Rigueur"]


def test_commentaires_de_l_equipe(client, world, tagged):
    url, team, _, meeting, _, _ = tagged
    added = post(client, f"{url}add-soft-skill-item/", {"soft_skill": str(team.uuid), "trace": str(meeting.uuid)})
    item = added.json()["soft_skills"][0]["items"][0]
    assert item["comments"] == []
    assert post(client, f"{url}comment/", {"soft_skill_item": item["id"], "text": "Moi"}).status_code == 403

    ppp = world.promo.staff(Role.PPP_TEACHER, ScopeType.GROUP, world.promo.td1.uuid)
    client.force_login(ppp)
    commented = post(client, f"{url}comment/", {"soft_skill_item": item["id"], "text": "Donnez un exemple."})
    assert commented.status_code == 200, commented.content
    comment = commented.json()["soft_skills"][0]["items"][0]["comments"][0]
    assert (comment["text"], comment["author"]["last_name"]) == ("Donnez un exemple.", ppp.last_name)
    # Exactement une cible ; un élément d'un autre portfolio est refusé.
    assert post(client, f"{url}comment/", {"text": "x"}).status_code == 400
    assert post(client, f"{url}comment/", {"item": 1, "soft_skill_item": item["id"], "text": "x"}).status_code == 400
    assert post(client, f"{url}comment/", {"soft_skill_item": 999999, "text": "x"}).status_code == 400

    client.force_login(world.alice)
    resolved = post(client, f"{url}resolve-comment/", {"comment": comment["id"]})
    assert resolved.json()["soft_skills"][0]["items"][0]["comments"][0]["resolved_at"] is not None
    # Jamais exporté.
    assert "Donnez un exemple." not in client.get(f"{url}export/?as=html").content.decode()
