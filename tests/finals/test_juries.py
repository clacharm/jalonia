"""Jurys du PAÉ final : le directeur les constitue et leur affecte des PAÉ finaux ; un membre ne lit que les siens."""

from __future__ import annotations

import uuid
from datetime import timedelta

import pytest
from django.core.files.uploadedfile import SimpleUploadedFile
from django.utils import timezone

from apps.authz.models import RoleAssignment
from apps.authz.roles import Role, ScopeType
from apps.finals.models import FinalBlock, FinalPortfolio, FinalRequest, Jury
from tests.factories import CompetenceFactory, EnrollmentFactory, LevelFactory
from tests.fixtures import make_images as img

pytestmark = [pytest.mark.django_db, pytest.mark.api]

JURIES = "/api/v1/juries/"
FINALS = "/api/v1/finals/"


def post(client, url, data=None):
    return client.post(url, data or {}, content_type="application/json")


def put(client, url, data):
    return client.put(url, data, content_type="application/json")


@pytest.fixture
def session(promo):
    """Une demande de PAÉ final en S3, deux étudiants, un directeur et deux collègues du département."""
    competence = CompetenceFactory.create(programme=promo.s3.programme, number=1, short_name="C1")
    LevelFactory.create(competence=competence, number=1)
    LevelFactory.create(competence=competence, number=2)
    request = FinalRequest.objects.create(
        department=promo.geii, semester=promo.s3, due_at=timezone.now() + timedelta(days=10), title="PAÉ final S3"
    )
    request.competences.set([competence])
    hugo = EnrollmentFactory.create(semester=promo.s3).student
    return {
        "request": request,
        "chloe": promo.chloe.student,
        "hugo": hugo,
        "director": promo.staff(Role.DIRECTOR),
        "colleague": promo.staff(Role.PAE_REFERENT, ScopeType.SEMESTER, promo.s1.pk),
        # Enseignant d'une autre SAÉ : il ne suit aucun de ces étudiants par ailleurs.
        "other": promo.staff(Role.SITUATION_TEACHER, ScopeType.SITUATION, uuid.uuid4()),
    }


def create_jury(client, s, name="Jury A"):
    client.force_login(s["director"])
    response = post(client, JURIES, {"request": str(s["request"].pk), "name": name, "deadline": "2027-01-20"})
    assert response.status_code == 201, response.content
    return response.json()


def test_constituer_un_jury(client, promo, session):
    s = session
    client.force_login(s["colleague"])
    refused = post(client, JURIES, {"request": str(s["request"].pk), "name": "Jury X"})
    assert refused.status_code == 403

    jury = create_jury(client, s)
    assert jury["can_edit"] is True
    assert jury["members"] == [] and jury["finals"] == []
    candidates = {c["uuid"] for c in jury["candidates"]}
    assert {str(s["colleague"].uuid), str(s["other"].uuid)} <= candidates
    assert str(s["chloe"].uuid) not in candidates  # un étudiant n'est pas un personnel

    url = f"{JURIES}{jury['uuid']}/"
    members = put(client, f"{url}members/", {"members": [str(s["colleague"].uuid), str(s["other"].uuid)]})
    assert members.status_code == 200, members.content
    assert len(members.json()["members"]) == 2
    roles = RoleAssignment.objects.filter(role=Role.JURY_MEMBER, scope_type=ScopeType.JURY, scope_id=jury["uuid"])
    assert set(roles.values_list("user", flat=True)) == {s["colleague"].pk, s["other"].pk}

    student = put(client, f"{url}members/", {"members": [str(s["chloe"].uuid)]})
    assert "personnel" in student.json()["members"][0]
    put(client, f"{url}members/", {"members": [str(s["colleague"].uuid)]})
    assert list(roles.values_list("user", flat=True)) == [s["colleague"].pk]

    renamed = client.patch(url, {"name": "Jury BUT2 A"}, content_type="application/json")
    assert renamed.json()["name"] == "Jury BUT2 A"
    moved = client.patch(
        url,
        {
            "request": str(
                FinalRequest.objects.create(department=promo.geii, semester=promo.s1, due_at=timezone.now()).pk
            )
        },
        content_type="application/json",
    )
    assert "ne change pas de demande" in moved.json()["request"][0]

    assert client.delete(url).status_code == 204
    assert not roles.exists()


def test_affecter_deplacer_retirer(client, session):
    s = session
    first = create_jury(client, s, "Jury A")
    second = create_jury(client, s, "Jury B")
    assigned = post(
        client, f"{JURIES}{first['uuid']}/assign/", {"students": [str(s["chloe"].uuid), str(s["hugo"].uuid)]}
    )
    assert assigned.status_code == 200, assigned.content
    assert sorted(f["state"] for f in assigned.json()["finals"]) == ["draft", "draft"]
    assert FinalPortfolio.objects.filter(jury_id=first["uuid"]).count() == 2  # créés au besoin

    # Un PAÉ final n'a qu'un jury : l'affecter ailleurs l'y déplace.
    post(client, f"{JURIES}{second['uuid']}/assign/", {"students": [str(s["hugo"].uuid)]})
    hugo = FinalPortfolio.objects.get(student=s["hugo"])
    assert str(hugo.jury_id) == second["uuid"]
    roster = client.get(f"/api/v1/final-requests/{s['request'].pk}/roster/").json()
    assert {r["student"]["uuid"]: r["jury_name"] for r in roster} == {
        str(s["chloe"].uuid): "Jury A",
        str(s["hugo"].uuid): "Jury B",
    }

    removed = post(client, f"{JURIES}{second['uuid']}/unassign/", {"final": str(hugo.pk)})
    assert removed.json()["finals"] == []
    hugo.refresh_from_db()
    assert hugo.jury_id is None

    outsider = EnrollmentFactory.create().student  # pas inscrit au semestre de la demande
    refused = post(client, f"{JURIES}{first['uuid']}/assign/", {"students": [str(outsider.uuid)]})
    assert refused.status_code == 400


def test_un_membre_ne_lit_que_les_paes_remis_de_ses_jurys(client, session):
    s = session
    jury = create_jury(client, s)
    put(client, f"{JURIES}{jury['uuid']}/members/", {"members": [str(s["other"].uuid)]})
    post(client, f"{JURIES}{jury['uuid']}/assign/", {"students": [str(s["chloe"].uuid)]})
    unassigned = create_jury(client, s, "Jury B")  # noqa: F841  (le membre n'en fait pas partie)

    # Chloé compose (texte, image) et remet ; Hugo n'est affecté à aucun jury.
    client.force_login(s["chloe"])
    final = client.get(FINALS).json()[0]
    url = f"{FINALS}{final['uuid']}/"
    part = final["parts"][0]["id"]
    post(client, f"{url}add-block/", {"part": part, "kind": "text", "text": "Ma démarche."})
    image = client.post(f"{url}add-image/", {"part": part, "file": SimpleUploadedFile("c.png", img.png_rgba())})
    sha = image.json()["parts"][0]["blocks"][1]["image"]["sha256"]

    client.force_login(s["other"])
    queue = client.get(JURIES).json()
    assert [j["name"] for j in queue] == ["Jury A"]
    assert queue[0]["finals"][0]["state"] == "draft"
    assert queue[0]["finals"][0]["readable"] is False
    assert queue[0]["candidates"] == [] and queue[0]["can_edit"] is False
    assert client.get(url).status_code == 404  # pas encore remis

    client.force_login(s["chloe"])
    assert post(client, f"{url}submit/").status_code == 200
    FinalBlock.objects.filter(kind="text").update(text="Modifié après la remise.")

    client.force_login(s["other"])
    read = client.get(url).json()
    assert read["read_from"] == "snapshot"
    assert read["parts"][0]["blocks"][0]["text"] == "Ma démarche."
    assert client.get(f"/api/v1/files/{sha}").status_code == 200
    assert client.get(f"{url}export/?view=jury").status_code == 200
    assert client.get(JURIES).json()[0]["finals"][0]["readable"] is True
    assert [f["uuid"] for f in client.get(FINALS).json()] == [final["uuid"]]

    # Rien d'autre de l'étudiant ni des autres.
    assert client.get(f"/api/v1/portfolios/?student={s['chloe'].uuid}").json()["count"] == 0
    hugo_final = FinalPortfolio.objects.create(request=s["request"], student=s["hugo"])
    assert client.get(f"{FINALS}{hugo_final.pk}/").status_code == 404
    assert client.patch(f"{JURIES}{jury['uuid']}/", {"name": "x"}, content_type="application/json").status_code == 403

    # Débloqué, le PAÉ final sort de la file jusqu'à sa nouvelle remise.
    client.force_login(s["director"])
    until = (timezone.now() + timedelta(days=3)).isoformat()
    assert post(client, f"{url}unlock/", {"until": until}).status_code == 200
    client.force_login(s["other"])
    assert client.get(url).status_code == 404


def test_jury_dans_l_admin_et_texte(session):
    jury = Jury.objects.create(request=session["request"], department=session["request"].department, name="Jury A")
    assert str(jury) == "Jury A · PAÉ final S3 · " + str(session["request"].semester)
