"""Portfolio entreprise : composé de preuves validées, reformulées, groupées par compétence, sans SAÉ."""

from __future__ import annotations

import uuid

import pytest
from django.core.files.uploadedfile import SimpleUploadedFile

from apps.authz.roles import Role, ScopeType
from apps.pae.models import Proof
from apps.traces.models import Trace, TraceFile
from apps.traces.services.storage import store_upload
from tests.fixtures import make_images as img
from tests.pae.world import World, portfolio, proof

pytestmark = [pytest.mark.django_db, pytest.mark.api]

URL = "/api/v1/presentations/"


def post(client, url, data):
    return client.post(url, data, content_type="application/json")


def picture(world: World, trace: Trace, name: str, size: int = 20) -> TraceFile:
    """Fichiers adressés par leur contenu : une taille différente donne un fichier différent."""
    stored = store_upload(SimpleUploadedFile(name, img.png_rgba(size, size)), user=world.alice)
    return TraceFile.objects.create(trace=trace, stored_file=stored, caption=name)


@pytest.fixture
def created(client, world):
    client.force_login(world.alice)
    response = post(client, URL, {"title": "Candidature alternance", "intro": "Étudiant en GEII."})
    assert response.status_code == 201, response.content
    return f"{URL}{response.json()['uuid']}/"


def test_composer_a_partir_des_preuves_validees(client, world, created):
    url = created
    shown = picture(world, world.trace, "banc.png")
    hidden = picture(world, world.trace, "brouillon.png", size=31)
    design = proof(world, title="Alimentation 5 V (SAÉ 1.01)", outcomes=[world.a1], state=Proof.State.VALIDATED)
    verify = proof(
        world,
        title="Mesures",
        outcomes=[world.b1],
        state=Proof.State.VALIDATED,
        portfolio=portfolio(world, competence=world.verify),
    )
    pending = proof(world, title="En attente", state=Proof.State.SUBMITTED)
    other = proof(
        world, title="Bruno", state=Proof.State.VALIDATED, portfolio=portfolio(world, student=world.promo.bruno.student)
    )

    document = client.get(url).json()
    assert document["title"] == "Candidature alternance" and document["can_edit"] is True
    assert [p["uuid"] for p in document["available_proofs"]] == [str(design.uuid), str(verify.uuid)]

    assert "validées" in str(post(client, f"{url}add-item/", {"proof": str(pending.uuid)}).json())
    assert post(client, f"{url}add-item/", {"proof": str(other.uuid)}).status_code == 400
    post(client, f"{url}add-item/", {"proof": str(verify.uuid)})
    document = post(client, f"{url}add-item/", {"proof": str(design.uuid)}).json()
    assert "déjà" in str(post(client, f"{url}add-item/", {"proof": str(design.uuid)}).json())
    assert document["available_proofs"] == []

    # Groupé par compétence, dans l'ordre du référentiel ; titre repris de la preuve, à reformuler.
    groups = document["competences"]
    assert [g["competence"]["short_name"] for g in groups] == ["Concevoir", "Vérifier"]
    item = groups[0]["items"][0]
    assert item["title"] == "Alimentation 5 V (SAÉ 1.01)" and item["text"] == "" and item["validated"] is True
    assert {f["caption"] for f in item["available_files"]} == {"banc.png", "brouillon.png"}

    # Reformulation, fichiers de la preuve seulement.
    foreign = picture(
        world, Trace.objects.create(owner=world.alice, situation=world.sae, title="Autre"), "autre.png", size=32
    )
    refused = post(client, f"{url}update-item/", {"item": item["id"], "title": "x", "text": "", "files": [foreign.id]})
    assert "fichiers de la preuve" in str(refused.json())
    assert post(client, f"{url}update-item/", {"item": item["id"], "title": " ", "text": ""}).status_code == 400
    updated = post(
        client,
        f"{url}update-item/",
        {
            "item": item["id"],
            "title": "Concevoir une alimentation",
            "text": "Cahier des charges client.",
            "files": [shown.id],
        },
    ).json()["competences"][0]["items"][0]
    assert (updated["title"], updated["text"]) == ("Concevoir une alimentation", "Cahier des charges client.")
    assert [f["id"] for f in updated["files"]] == [shown.id]
    assert hidden.id not in [f["id"] for f in updated["files"]]

    # Une preuve qui n'est plus validée reste, signalée.
    Proof.objects.filter(pk=design.pk).update(state=Proof.State.REWORK)
    assert client.get(url).json()["competences"][0]["items"][0]["validated"] is False

    # Ordre dans la compétence, puis retrait.
    second = proof(world, title="Filtre", outcomes=[world.a2], state=Proof.State.VALIDATED)
    post(client, f"{url}add-item/", {"proof": str(second.uuid)})
    items = client.get(url).json()["competences"][0]["items"]
    assert [i["title"] for i in items] == ["Concevoir une alimentation", "Filtre"]
    moved = post(client, f"{url}move-item/", {"item": items[1]["id"], "position": 0}).json()
    assert [i["title"] for i in moved["competences"][0]["items"]] == ["Filtre", "Concevoir une alimentation"]
    removed = post(client, f"{url}remove-item/", {"item": items[1]["id"]}).json()
    assert [i["title"] for i in removed["competences"][0]["items"]] == ["Concevoir une alimentation"]
    assert post(client, f"{url}remove-item/", {"item": 999999}).status_code == 400

    # Titre et présentation, puis la liste.
    assert client.patch(url, {"intro": "Alternant."}, content_type="application/json").json()["intro"] == "Alternant."
    assert [p["title"] for p in client.get(URL).json()] == ["Candidature alternance"]


def test_lecteurs_et_fichiers(client, world, created):
    url = created
    shown = picture(world, world.trace, "banc.png")
    design = proof(world, outcomes=[world.a1], state=Proof.State.VALIDATED)
    item = post(client, f"{url}add-item/", {"proof": str(design.uuid)}).json()["competences"][0]["items"][0]
    post(client, f"{url}update-item/", {"item": item["id"], "title": "Alimentation", "text": "", "files": [shown.id]})

    ppp = world.promo.staff(Role.PPP_TEACHER, ScopeType.GROUP, world.promo.td1.uuid)
    readers = [
        world.promo.staff(Role.PAE_REFERENT, ScopeType.GROUP, world.promo.td1.uuid),
        ppp,
        world.promo.staff(Role.DIRECTOR),
    ]
    for reader in readers:
        client.force_login(reader)
        document = client.get(url).json()
        assert document["can_edit"] is False and "available_proofs" not in document
        assert document["competences"][0]["items"][0]["title"] == "Alimentation"
        assert "available_files" not in document["competences"][0]["items"][0]
        assert post(client, f"{url}update-item/", {"item": item["id"], "title": "x", "text": ""}).status_code == 403
        assert client.delete(url).status_code == 403

    # L'enseignant de PPP lit les fichiers montrés, pas ceux d'une trace hors preuve.
    client.force_login(ppp)
    assert client.get(f"/api/v1/files/{shown.stored_file.sha256}").status_code == 200
    loose = picture(
        world, Trace.objects.create(owner=world.alice, situation=world.sae, title="Hors preuve"), "x.png", 33
    )
    assert client.get(f"/api/v1/files/{loose.stored_file.sha256}").status_code in (403, 404)

    outsiders = [
        world.promo.staff(Role.PAE_REFERENT, ScopeType.GROUP, world.promo.td2.uuid),
        world.promo.staff(Role.SITUATION_TEACHER, ScopeType.SITUATION, uuid.uuid4()),
        world.promo.bruno.student,
    ]
    for outsider in outsiders:
        client.force_login(outsider)
        assert client.get(url).status_code == 404
        assert client.get(URL).json() == []

    # Un enseignant ne crée pas de portfolio entreprise.
    client.force_login(ppp)
    assert post(client, URL, {"title": "x"}).status_code == 403

    client.force_login(world.alice)
    assert client.delete(url).status_code == 204
