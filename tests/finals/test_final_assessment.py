"""Évaluer le PAÉ final : une évaluation par compétence, commune au jury, publiée une fois."""

from __future__ import annotations

import uuid
from datetime import timedelta

import pytest
from django.utils import timezone

from apps.authz.roles import Role, ScopeType
from apps.finals.models import FinalAssessment, FinalRequest
from tests.factories import CompetenceFactory, EnrollmentFactory, LevelFactory, SemesterFactory

pytestmark = [pytest.mark.django_db, pytest.mark.api]

JURIES = "/api/v1/juries/"
FINALS = "/api/v1/finals/"
CRITERIA = ["result", "approach", "justification", "critical", "adaptation"]


def post(client, url, data=None):
    return client.post(url, data or {}, content_type="application/json")


def detail(response) -> str:
    """Message d'erreur d'une réponse, quelle que soit sa forme (texte ou liste)."""
    return str(response.json()["detail"])


def rated(level="acquired", axes=("Mieux justifier les choix.",)):
    return [{"criterion": c, "level": level, "axes": list(axes)} for c in CRITERIA]


def build(client, promo, semester_number: int):
    """Un PAÉ final remis, affecté à un jury de deux membres ; renvoie (url, partie, membres, étudiant, directeur)."""
    semester = SemesterFactory.create(department=promo.geii, number=semester_number, programme=promo.s3.programme)
    competence = CompetenceFactory.create(programme=semester.programme, number=1, short_name="C1")
    for n in (1, 2, 3):
        LevelFactory.create(competence=competence, number=n)
    request = FinalRequest.objects.create(
        department=promo.geii, semester=semester, due_at=timezone.now() + timedelta(days=10)
    )
    request.competences.set([competence])
    student = EnrollmentFactory.create(semester=semester).student
    director = promo.staff(Role.DIRECTOR)
    members = [promo.staff(Role.SITUATION_TEACHER, ScopeType.SITUATION, uuid.uuid4()) for _ in range(2)]

    client.force_login(director)
    jury = post(client, JURIES, {"request": str(request.pk), "name": "Jury A"}).json()
    client.put(
        f"{JURIES}{jury['uuid']}/members/",
        {"members": [str(m.uuid) for m in members]},
        content_type="application/json",
    )
    post(client, f"{JURIES}{jury['uuid']}/assign/", {"students": [str(student.uuid)]})

    client.force_login(student)
    final = client.get(FINALS).json()[0]
    url = f"{FINALS}{final['uuid']}/"
    part = final["parts"][0]["id"]
    post(client, f"{url}add-block/", {"part": part, "kind": "text", "text": "Ma démarche."})
    return url, part, members, student, director


def test_brouillon_commun_puis_publication_en_semestre_pair(client, promo):
    url, part, (first, second), student, director = build(client, promo, 4)

    # Pas encore remis : le jury ne le voit pas, ne l'évalue pas.
    client.force_login(first)
    assert post(client, f"{url}assess/", {"part": part, "text": "x"}).status_code == 404
    client.force_login(student)
    assert post(client, f"{url}submit/").status_code == 200
    assert post(client, f"{url}assess/", {"part": part, "text": "x"}).status_code == 403  # l'étudiant n'évalue pas

    client.force_login(first)
    final = client.get(url).json()
    assert final["can_assess"] is True and final["decides"] is True
    assert final["parts"][0]["assessment"] is None
    draft = post(client, f"{url}assess/", {"part": part, "criteria": rated()[:3], "text": "Bon début."})
    assert draft.status_code == 200, draft.content
    assessment = draft.json()["parts"][0]["assessment"]
    assert assessment["published_at"] is None
    assert [c["criterion"] for c in assessment["criteria"]] == CRITERIA[:3]

    # Le second membre complète le même brouillon.
    client.force_login(second)
    completed = post(client, f"{url}assess/", {"part": part, "criteria": rated()[3:], "decision": "A"}).json()
    assessment = completed["parts"][0]["assessment"]
    assert len(assessment["criteria"]) == 5 and assessment["text"] == "Bon début."
    assert FinalAssessment.objects.count() == 1

    # Le brouillon n'est visible que du jury.
    client.force_login(student)
    assert client.get(url).json()["parts"][0]["assessment"] is None
    client.force_login(director)
    assert client.get(url).json()["parts"][0]["assessment"] is None

    client.force_login(second)
    published = post(client, f"{url}publish-assessment/", {"part": part})
    assert published.status_code == 200, published.content
    assessment = published.json()["parts"][0]["assessment"]
    assert assessment["published_at"] is not None and assessment["decision"] == "A"
    assert assessment["published_by"]["uuid"] == str(second.uuid)
    assert "déjà publiée" in detail(post(client, f"{url}publish-assessment/", {"part": part}))
    assert "publiée" in detail(post(client, f"{url}assess/", {"part": part, "text": "autre"}))

    client.force_login(student)
    seen = client.get(url).json()["parts"][0]["assessment"]
    assert seen["decision"] == "A" and seen["criteria"][0]["axes"] == ["Mieux justifier les choix."]
    client.force_login(director)
    assert client.get(JURIES).json()[0]["finals"][0]["assessed"] == 1


def test_controles_de_publication(client, promo):
    url, part, (member, _), student, _ = build(client, promo, 4)
    client.force_login(student)
    post(client, f"{url}submit/")
    client.force_login(member)

    def publish_errors():
        return detail(post(client, f"{url}publish-assessment/", {"part": part}))

    assert "aucune évaluation" in detail(post(client, f"{url}publish-assessment/", {"part": part}))
    post(client, f"{url}assess/", {"part": part, "criteria": rated()[:4]})
    errors = publish_errors()
    assert "Capacité d'adaptation : non évalué" in errors
    assert "décision A ou NA" in errors and "texte" in errors

    criteria = rated()
    criteria[0] = {"criterion": "result", "level": "nacq", "axes": ["Un seul axe."]}
    criteria[1] = {"criterion": "approach", "level": "exceeded", "axes": ["En trop."]}
    post(client, f"{url}assess/", {"part": part, "criteria": criteria, "decision": "NA", "text": "À reprendre."})
    errors = publish_errors()
    assert "Résultat (non acquis) : 2 à 3 axe(s) attendu(s), 1 saisi(s)." in errors
    assert "Démarche (dépassé) : 0 axe(s) attendu(s), 1 saisi(s)." in errors

    invalid = post(client, f"{url}assess/", {"part": part, "decision": "peut-être"})
    assert invalid.status_code == 400
    assert post(client, f"{url}assess/", {"part": 999999, "text": "x"}).status_code == 400


def test_semestre_impair_sans_decision(client, promo):
    url, part, (member, _), student, _ = build(client, promo, 5)
    client.force_login(student)
    post(client, f"{url}submit/")
    client.force_login(member)
    assert client.get(url).json()["decides"] is False
    refused = post(client, f"{url}assess/", {"part": part, "decision": "A"})
    assert "semestre impair" in refused.json()["decision"][0]
    post(client, f"{url}assess/", {"part": part, "criteria": rated(), "text": "Démarche appropriée."})
    published = post(client, f"{url}publish-assessment/", {"part": part})
    assert published.status_code == 200, published.content
    assert published.json()["parts"][0]["assessment"]["decision"] == ""


def test_un_autre_jury_n_evalue_pas(client, promo):
    url, part, _, student, director = build(client, promo, 4)
    client.force_login(student)
    post(client, f"{url}submit/")
    outsider = promo.staff(Role.SITUATION_TEACHER, ScopeType.SITUATION, uuid.uuid4())
    client.force_login(outsider)
    assert post(client, f"{url}assess/", {"part": part, "text": "x"}).status_code == 404
    client.force_login(director)  # le directeur lit, mais n'évalue pas s'il n'est pas du jury
    assert client.get(url).json()["can_assess"] is False
    assert post(client, f"{url}assess/", {"part": part, "text": "x"}).status_code == 403
