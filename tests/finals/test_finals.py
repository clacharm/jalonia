"""PAÉ final : une demande (compétences, échéance), un document par étudiant, remise figée, déblocage."""

from __future__ import annotations

from datetime import timedelta

import pytest
from django.utils import timezone

from apps.authz.roles import Role, ScopeType
from apps.finals.models import FinalEvent, FinalPart, FinalPortfolio, FinalRequest
from tests.factories import CompetenceFactory, EnrollmentFactory, LevelFactory, ProgrammeFactory, TrackFactory

pytestmark = [pytest.mark.django_db, pytest.mark.api]

REQUESTS = "/api/v1/final-requests/"
FINALS = "/api/v1/finals/"


def post(client, url, data=None):
    return client.post(url, data or {}, content_type="application/json")


def competence(programme, number, track=None):
    c = CompetenceFactory.create(programme=programme, number=number, short_name=f"C{number}", track=track)
    LevelFactory.create(competence=c, number=1)
    LevelFactory.create(competence=c, number=2)
    return c


@pytest.fixture
def setup(promo):
    programme = promo.s3.programme
    comps = [competence(programme, n) for n in (1, 2, 3, 4)]
    competence(programme, 5, track=TrackFactory.create(programme=programme))  # parcours que Chloé ne suit pas
    director = promo.staff(Role.DIRECTOR)
    referent = promo.staff(Role.PAE_REFERENT, ScopeType.SEMESTER, promo.s3.pk)
    return comps, director, referent


def make_request(promo, comps, due=None, **extra):
    request = FinalRequest.objects.create(
        department=promo.geii, semester=promo.s3, due_at=due or timezone.now() + timedelta(days=30), **extra
    )
    request.competences.set(comps)
    return request


def test_le_directeur_demande_une_partie_des_competences(client, promo, setup):
    comps, director, referent = setup
    client.force_login(director)
    targets = client.get(f"{REQUESTS}targets/").json()
    s3 = next(t for t in targets if t["semester"] == str(promo.s3.pk))
    assert [c["short_name"] for c in s3["competences"]] == ["C1", "C2", "C3", "C4", "C5"]
    assert (s3["competences"][0]["track"], s3["competences"][4]["track"]) == (
        None,
        "Électronique et systèmes embarqués",
    )

    due = (timezone.now() + timedelta(days=30)).isoformat()
    body = {"semester": str(promo.s3.pk), "competences": [str(comps[2].pk), str(comps[0].pk)], "due_at": due}
    created = post(client, REQUESTS, body)
    assert created.status_code == 201, created.content
    data = created.json()
    assert (data["title"], data["can_edit"], data["semester_label"]) == ("PAÉ final", True, "GEII S3 2026-2027")
    assert [c["short_name"] for c in data["competence_details"]] == ["C1", "C3"]

    # Une demande vide, ou hors du référentiel du semestre, est refusée.
    assert post(client, REQUESTS, {**body, "competences": []}).status_code == 400
    alien = CompetenceFactory.create(programme=ProgrammeFactory.create(code="MMI"))
    refused = post(client, REQUESTS, {**body, "competences": [str(alien.pk)]})
    assert "référentiel du semestre" in refused.json()["competences"][0]
    moved = client.patch(f"{REQUESTS}{data['uuid']}/", {"semester": str(promo.s1.pk)}, content_type="application/json")
    assert moved.status_code == 400

    # Le référent lit la demande sans pouvoir la créer ni la modifier.
    client.force_login(referent)
    assert client.get(REQUESTS).json()[0]["can_edit"] is False
    assert post(client, REQUESTS, body).status_code == 403
    assert client.get(f"{REQUESTS}targets/").json() == []


def test_l_etudiant_redige_et_remet_son_pae_final(client, promo, setup):
    comps, _, _ = setup
    chloe = promo.chloe.student
    make_request(promo, [comps[3], comps[1]], instructions="Deux compétences cette année.")
    make_request(promo, comps[:1]).semester = promo.s1  # la demande reste en S3
    other_semester = FinalRequest.objects.create(department=promo.geii, semester=promo.s1, due_at=timezone.now())
    other_semester.competences.set(comps[:1])

    client.force_login(chloe)
    finals = client.get(FINALS).json()
    assert len(finals) == 2  # deux demandes en S3, aucune du S1
    final = next(f for f in finals if f["request"]["instructions"])
    assert [p["competence"]["short_name"] for p in final["parts"]] == ["C2", "C4"]
    assert (final["state"], final["is_open"], final["can_edit"], final["can_unlock"]) == ("draft", True, True, False)
    assert len(client.get(FINALS).json()) == 2  # idempotent

    url = f"{FINALS}{final['uuid']}/"
    assert post(client, f"{url}submit/").status_code == 400  # rien de rédigé
    assert final["template"] == final["templates"] == "guided"
    part = final["parts"][0]["id"]
    saved = post(client, f"{url}set-criterion/", {"part": part, "criterion": "approach", "text": "Ma démarche en C2."})
    assert saved.status_code == 200, saved.content
    assert saved.json()["parts"][0]["blocks"][0]["text"] == "Ma démarche en C2."

    submitted = post(client, f"{url}submit/")
    assert submitted.status_code == 200
    assert (submitted.json()["state"], submitted.json()["can_edit"]) == ("submitted", False)
    event = FinalEvent.objects.get(kind=FinalEvent.Kind.SUBMITTED)
    assert event.snapshot["template"] == "guided"
    assert event.snapshot["parts"][0]["competence"]["short_name"] == "C2"
    assert event.snapshot["parts"][0]["blocks"][0]["criterion"] == "approach"
    frozen = post(client, f"{url}set-criterion/", {"part": part, "criterion": "approach", "text": "Après coup"})
    assert "remis" in frozen.json()[0]

    # Un autre étudiant ne voit pas ce PAÉ final ; le filtre par demande fonctionne.
    client.force_login(promo.alice.student)
    assert client.get(url).status_code == 404
    client.force_login(chloe)
    assert len(client.get(FINALS, {"request": final["request"]["uuid"]}).json()) == 1
    assert client.get(FINALS, {"request": "pas-un-uuid"}).json() == []


def test_le_referent_debloque_un_etudiant_en_retard(client, promo, setup):
    comps, director, referent = setup
    chloe = promo.chloe.student
    late = EnrollmentFactory.create(semester=promo.s3).student
    request = make_request(promo, comps[:2], due=timezone.now() - timedelta(days=1))

    client.force_login(chloe)
    final = client.get(FINALS).json()[0]
    assert (final["is_open"], final["can_edit"]) == (False, False)
    url = f"{FINALS}{final['uuid']}/"
    part = final["parts"][0]["id"]
    closed = post(client, f"{url}add-block/", {"part": part, "kind": "text", "text": "Trop tard"})
    assert "débloquer" in closed.json()[0]
    assert post(client, f"{url}unlock/", {"until": (timezone.now() + timedelta(days=3)).isoformat()}).status_code == 403

    # Le référent voit qui est en retard, et débloque Chloé jusqu'à une nouvelle date.
    client.force_login(referent)
    roster = client.get(f"{REQUESTS}{request.pk}/roster/").json()
    assert {(r["student"]["uuid"], r["status"], r["late"], r["can_unlock"]) for r in roster} == {
        (str(chloe.uuid), "draft", True, True),
        (str(late.uuid), "not_started", True, True),
    }
    assert (
        post(client, f"{url}unlock/", {"until": (timezone.now() - timedelta(hours=1)).isoformat()}).status_code == 400
    )
    until = timezone.now() + timedelta(days=3)
    unlocked = post(client, f"{url}unlock/", {"until": until.isoformat(), "comment": "Arrêt maladie"})
    assert unlocked.status_code == 200, unlocked.content
    assert (unlocked.json()["is_open"], unlocked.json()["can_unlock"]) == (True, True)
    assert unlocked.json()["events"][0]["comment"] == "Arrêt maladie"

    # Le référent débloque aussi un étudiant qui n'avait pas commencé : son document est créé.
    opened = post(client, f"{REQUESTS}{request.pk}/unlock/", {"student": str(late.uuid), "until": until.isoformat()})
    assert opened.status_code == 200, opened.content
    assert [p["competence"]["short_name"] for p in opened.json()["parts"]] == ["C1", "C2"]
    assert {f["student"]["uuid"] for f in client.get(FINALS).json()} == {str(chloe.uuid), str(late.uuid)}
    client.force_login(director)
    assert client.get(f"{REQUESTS}{request.pk}/roster/").json() != []  # le directeur suit tout le département

    client.force_login(chloe)
    assert post(client, f"{url}add-block/", {"part": part, "kind": "text", "text": "Rattrapé"}).status_code == 200
    assert post(client, f"{url}submit/").status_code == 200

    # Un PAÉ remis peut être rouvert par un déblocage.
    client.force_login(referent)
    reopened = post(client, f"{url}unlock/", {"until": (until + timedelta(days=1)).isoformat()})
    assert reopened.json()["state"] == "draft"
    roster = {r["student"]["uuid"]: r for r in client.get(f"{REQUESTS}{request.pk}/roster/").json()}
    assert roster[str(chloe.uuid)]["late"] is False


def test_deblocage_reserve(client, promo, setup):
    comps, _, _ = setup
    request = make_request(promo, comps[:1], due=timezone.now() - timedelta(days=1))
    until = (timezone.now() + timedelta(days=2)).isoformat()
    chloe = promo.chloe.student

    # Un enseignant d'un autre semestre ne débloque pas Chloé et ne la voit pas dans la liste.
    client.force_login(promo.staff(Role.PAE_REFERENT, ScopeType.SEMESTER, promo.s1.pk))
    assert client.get(f"{REQUESTS}{request.pk}/roster/").json() == []
    refused = post(client, f"{REQUESTS}{request.pk}/unlock/", {"student": str(chloe.uuid), "until": until})
    assert refused.status_code == 403

    # Un étudiant sans compétence demandée ouverte n'a pas de PAÉ final.
    director = promo.staff(Role.DIRECTOR)
    client.force_login(director)
    s1_request = FinalRequest.objects.create(department=promo.geii, semester=promo.s1, due_at=timezone.now())
    s1_request.competences.set([competence(promo.s3.programme, 6)])
    LevelFactory._meta.model.objects.filter(competence__number=6, number=1).delete()  # niveau 2 seulement
    alice = promo.alice.student
    none = post(client, f"{REQUESTS}{s1_request.pk}/unlock/", {"student": str(alice.uuid), "until": until})
    assert "Aucune compétence" in none.json()["student"][0]


def test_modifier_et_supprimer_une_demande(client, promo, setup):
    comps, director, _ = setup
    client.force_login(director)
    request = make_request(promo, comps[:2])
    url = f"{REQUESTS}{request.pk}/"
    changed = client.patch(url, {"competences": [str(comps[2].pk)]}, content_type="application/json")
    assert changed.status_code == 200, changed.content

    FinalPortfolio.objects.create(request=request, student=promo.chloe.student)
    same = client.patch(url, {"competences": [str(comps[2].pk)], "title": "PAÉ BUT2"}, content_type="application/json")
    assert same.json()["title"] == "PAÉ BUT2"
    frozen = client.patch(url, {"competences": [str(comps[0].pk)]}, content_type="application/json")
    assert "ne changent plus" in frozen.json()["competences"][0]
    assert client.delete(url).status_code == 400

    renamed = client.patch(url, {"instructions": "Une page par compétence."}, content_type="application/json")
    assert renamed.json()["instructions"] == "Une page par compétence."
    empty = make_request(promo, comps[:1])
    assert client.delete(f"{REQUESTS}{empty.pk}/").status_code == 204

    request.refresh_from_db()
    final = FinalPortfolio.objects.get()
    part = FinalPart(final=final, competence=comps[0])
    event = FinalEvent(final=final, kind=FinalEvent.Kind.UNLOCKED)
    assert str(request) == f"PAÉ BUT2 · {promo.s3}"
    assert (str(final), str(part), str(event)) == (
        f"{final.student} · {request}",
        f"{final} · {comps[0]}",
        f"Débloqué · {final}",
    )


def test_trame_imposee_apres_coup(client, promo, setup):
    """Une trame imposée après coup s'applique aux PAÉ finaux en cours ; un PAÉ final remis garde la sienne."""
    comps, director, _ = setup
    client.force_login(director)
    request = make_request(promo, comps[:1], templates=FinalRequest.Templates.CHOICE)
    url = f"{REQUESTS}{request.pk}/"
    assert client.get(url).json()["started"] is False

    drafting = FinalPortfolio.objects.create(request=request, student=promo.chloe.student, template="free")
    submitted = FinalPortfolio.objects.create(
        request=request,
        student=EnrollmentFactory.create(semester=promo.s3).student,
        template="free",
        state=FinalPortfolio.State.SUBMITTED,
    )
    assert client.get(url).json()["started"] is True
    assert client.get(REQUESTS).json()[0]["started"] is True

    changed = client.patch(
        url,
        {"templates": "guided", "due_at": (timezone.now() + timedelta(days=5)).isoformat()},
        content_type="application/json",
    )
    assert changed.status_code == 200, changed.content
    drafting.refresh_from_db()
    submitted.refresh_from_db()
    assert drafting.template == "guided"
    assert submitted.template == "free"

    # Revenir au choix ne change rien : chacun garde la trame qu'il a.
    client.patch(url, {"templates": "choice"}, content_type="application/json")
    drafting.refresh_from_db()
    assert drafting.template == "guided"


def test_lecture_par_l_etudiant_des_demandes(client, promo, setup):
    comps, _, _ = setup
    make_request(promo, comps[:1])
    client.force_login(promo.chloe.student)
    assert len(client.get(REQUESTS).json()) == 1
    client.force_login(promo.alice.student)
    assert client.get(REQUESTS).json() == []
