"""Base de démonstration (M9) : commande `demo_data` et parcours de bout en bout."""

from __future__ import annotations

import io
from datetime import date

import pytest
from django.core.files.uploadedfile import SimpleUploadedFile
from django.core.management import CommandError, call_command
from django.db.models import Count
from django.utils import timezone
from rest_framework.test import APIClient

from apps.authz.models import RoleAssignment
from apps.core.models import Department, User
from apps.demo.images import breadboard, jpeg
from apps.finals.models import FinalBlock, FinalPortfolio, FinalRequest
from apps.logbook.models import Task
from apps.organization.models import Group
from apps.pae.models import Assessment, Positioning, Proof
from apps.presentation.models import PresentationPortfolio, SoftSkill
from apps.referentials.models import ProfessionalSituation
from apps.situations.models import Situation
from apps.traces.models import Trace

pytestmark = [pytest.mark.django_db, pytest.mark.integration, pytest.mark.slow]


def run(*args: str) -> str:
    out = io.StringIO()
    call_command("demo_data", *args, stdout=out)
    return out.getvalue()


def counts() -> dict[str, int]:
    return {
        "étudiants": User.objects.filter(student_number__startswith="99000").count(),
        "équipe": User.objects.filter(username__startswith="demo.").count(),
        "rôles": RoleAssignment.objects.count(),
        "situations": Situation.objects.count(),
        "traces": Trace.objects.count(),
        "preuves": Proof.objects.count(),
        "positionnements": Positioning.objects.count(),
        "évaluations": Assessment.objects.count(),
        "publiées": Assessment.objects.filter(published_at__isnull=False).count(),
        "tâches": Task.objects.count(),
        "savoir-être": SoftSkill.objects.count(),
        "étiquettes": SoftSkill.traces.through.objects.count(),
        "portfolios entreprise": PresentationPortfolio.objects.count(),
        "demandes de PAÉ final": FinalRequest.objects.count(),
        "blocs de PAÉ final": FinalBlock.objects.count(),
    }


def test_refusee_sans_debug():
    with pytest.raises(CommandError, match="DEBUG"):
        run()
    assert not Department.objects.exists()
    assert not User.objects.exists()


def test_operateur_inconnu(debug):
    with pytest.raises(CommandError, match="Compte inconnu : personne"):
        run("--operateur", "personne")
    assert not Department.objects.exists()


def test_base_complete_et_rejouable(debug):
    out = run()
    assert "36 ligne(s)" in out
    assert "demo.admin." in out
    expected = {
        "étudiants": 36,
        "équipe": 9,
        "rôles": 9,
        "situations": 5,
        "traces": 18,
        "preuves": 13,
        "positionnements": 8,
        "évaluations": 8,
        "publiées": 7,
        "tâches": 7,
        "savoir-être": 4,
        "étiquettes": 8,
        "portfolios entreprise": 1,
        "demandes de PAÉ final": 1,
        "blocs de PAÉ final": 3,
    }
    assert counts() == expected
    # Le circuit des preuves : soumises, une validée par l'enseignante de TP, une à retravailler.
    states = dict(Proof.objects.values_list("state").annotate(n=Count("pk")))
    assert states == {"draft": 9, "submitted": 2, "validated": 1, "rework": 1}
    api = APIClient()
    api.force_authenticate(User.objects.get(username="demo.tp301"))
    queue = api.get("/api/v1/proofs/", {"state": "submitted", "followed": "true"}).json()["results"]
    assert [(p["title"], p["can_review"]) for p in queue] == [("Comparatif des microcontrôleurs", True)]
    franck = User.objects.get(student_number="99000101")
    assert not User.objects.get(username="demo.sae102").has_usable_password()
    # Une régression attend la décision du responsable de « Vérifier ».
    api = APIClient()
    api.force_authenticate(User.objects.get(username="demo.verifier"))
    pending = api.get("/api/v1/regressions/", {"pending": "true"}).json()["results"]
    assert [(r["student"]["last_name"], r["outcome"]["code"], r["can_decide"]) for r in pending] == [
        ("Breton", "AC12.01", True)
    ]
    assert Trace.objects.filter(owner=franck, files__isnull=False).distinct().count() == 3
    # La régression de Nathan (BUT2) a été annulée par le responsable de « Vérifier ».
    decided = api.get("/api/v1/regressions/", {"pending": "false"}).json()["results"]
    assert [(r["student"]["last_name"], r["outcome"]["code"], r["regression_decision"]) for r in decided] == [
        ("Lambert", "AC22.01", "overruled")
    ]
    # Traces reliées au référentiel, dont les situations professionnelles ajoutées localement.
    nathan = User.objects.get(student_number="99000201")
    flash = Trace.objects.get(owner=nathan, title__startswith="Flashage")
    assert [o.code for o in flash.outcomes.order_by("code")] == ["AC24.01ESE", "AC24.02ESE"]
    assert [p.code for p in flash.professional_situations.all()] == ["SP4.1"]
    assert ProfessionalSituation.objects.filter(source="local").count() == 3
    # La SAÉ 3.02 ne s'adresse qu'au TP3A et à Théo Guérin.
    sae302 = Situation.objects.get(title__startswith="SAÉ 3.02")
    assert [g.name for g in sae302.audience_groups.all()] == ["TP3A"]
    assert [u.student_number for u in sae302.audience_students.all()] == ["99000205"]
    assert Trace.objects.get(owner=franck, title__startswith="Prototype").captured_at.date().isoformat() == "2026-10-09"
    # Le carnet de Nathan : les quatre colonnes du Kanban, avec les dates réelles.
    tasks = Task.objects.filter(owner=nathan_of())
    assert sorted({t.status for t in tasks}) == ["abandoned", "doing", "done", "todo"]
    assert tasks.get(title="Choisir le microcontrôleur").done_on == date(2026, 10, 6)
    late = tasks.get(title="Écrire le plan de tests")  # en retard sur le prévu, pour le Gantt
    assert (late.started_on, late.planned_end, late.done_on) == (
        date(2026, 10, 12),
        date(2026, 10, 20),
        date(2026, 10, 23),
    )
    assert tasks.get(status="abandoned").done_on == date(2026, 10, 9)
    # Planning initial figé le 22 septembre : le plan de tests a glissé, l'autonomie est venue en cours de route.
    assert {t.baseline_frozen_at.date() for t in tasks if t.baseline_frozen_at} == {date(2026, 9, 22)}
    assert (late.baseline_start, late.baseline_end) == (date(2026, 10, 13), date(2026, 10, 16))
    assert tasks.get(title="Mesurer l'autonomie sur batterie").baseline_frozen_at is None
    assert tasks.get(title="Préparer la soutenance").baseline_end == date(2027, 1, 15)
    assert [t.title for t in tasks.get(title="Valider la mesure sur 24 h").traces.all()] == [
        "Validation sur 24 h : courbe de température"
    ]
    dates = Assessment.objects.filter(student=nathan_of(), published_at__isnull=False).order_by("published_at")
    assert [timezone.localtime(a.published_at).date().isoformat() for a in dates] == [
        "2026-10-23",
        "2026-11-27",
        "2026-12-04",
    ]

    # Le portfolio entreprise de Nathan : la preuve validée, puis trois savoir-être de la grille.
    api = APIClient()
    api.force_authenticate(nathan_of())
    document = api.get("/api/v1/presentations/").json()[0]
    assert [i["title"] for g in document["competences"] for i in g["items"]] == [
        "Valider un système de mesure, du plan de tests à la mise en service"
    ]
    assert len(document["competences"][0]["items"][0]["files"]) == 2
    shown = [
        (g["soft_skill"]["name"], [(i["title"], len(i["files"])) for i in g["items"]]) for g in document["soft_skills"]
    ]
    assert shown == [
        (
            "Rigueur",
            [
                ("Mener une validation sur 24 heures", 1),
                ("Écrire un plan de tests qui couvre tout le cahier des charges", 0),
            ],
        ),
        ("Autonomie", [("Diagnostiquer seul une erreur de version", 1)]),
        ("Communication", [("Défendre un choix technique en revue", 1)]),
    ]
    assert [t["soft_skill_name"] for t in document["available_soft_skill_traces"]] == ["Autonomie"]  # la courbe

    # Le PAÉ final du S3 : échéance à venir, et le brouillon de Nathan dans sa partie « Vérifier ».
    request = FinalRequest.objects.get()
    assert request.due_at > timezone.now()
    assert request.semester.number == 3
    final = FinalPortfolio.objects.get(request=request)
    assert final.student.student_number == "99000201"
    blocks = FinalBlock.objects.filter(part__final=final)
    assert {b.part.competence.short_name for b in blocks} == {"Vérifier"}
    assert sorted(b.kind for b in blocks) == ["criterion", "criterion", "proof"]

    assert "rien de nouveau" in run()
    assert counts() == expected


def nathan_of() -> User:
    return User.objects.get(student_number="99000201")


def test_operateur_devient_directeur(debug):
    presenter = User.objects.create(username="presentateur")
    run("--operateur", "presentateur")
    presenter.refresh_from_db()
    assert presenter.is_superuser and presenter.is_staff
    assert RoleAssignment.objects.filter(user=presenter, role="director", department__code="GEII").exists()
    # Référent PAÉ du TD3 : celui de Nathan, dont il suit le portfolio entreprise.
    referent = RoleAssignment.objects.get(user=presenter, role="pae_referent")
    assert referent.scope_type == "group" and referent.scope_id is not None
    assert Group.objects.filter(pk=referent.scope_id, name="TD3", semester__number=3).exists()
    api = APIClient()
    api.force_authenticate(presenter)
    followed = api.get("/api/v1/presentations/").json()
    assert [(p["student"]["last_name"], p["can_comment"]) for p in followed] == [("Lambert", True)]
    assert "rien de nouveau" in run("--operateur", "presentateur")


def test_parcours_de_bout_en_bout(debug):
    """Sur la base de démo : l'étudiante dépose, prouve et se positionne ; la responsable évalue ; tous voient."""
    run()
    sophie = User.objects.get(student_number="99000104")
    marcelle = User.objects.get(student_number="99000103")
    lead = User.objects.get(username="demo.sae102")
    sae = Situation.objects.get(title__startswith="SAÉ 1.02")
    api = APIClient()

    # L'étudiante dépose une photo dans la SAÉ et la contextualise.
    api.force_authenticate(sophie)
    titles = [s["title"] for s in api.get("/api/v1/situations/").json()["results"]]
    assert sae.title in titles
    photo = SimpleUploadedFile("banc.jpg", jpeg(breadboard))
    response = api.post(
        "/api/v1/traces/",
        {"situation": str(sae.pk), "title": "Relevé au banc n° 2", "body": "Ondulation : 42 mV.", "files": [photo]},
        format="multipart",
    )
    assert response.status_code == 201, response.content
    trace = response.json()["uuid"]
    context = {"who": "Seule.", "when": "27 novembre.", "what": "Procédure n° 3.", "where": "Banc n° 2."}
    response = api.patch(f"/api/v1/traces/{trace}/", {"contextualization": context}, format="json")
    assert response.json()["context_status"] == "done"

    # Elle en fait une preuve dans son PAÉ « Vérifier », puis se positionne.
    portfolio = next(
        p for p in api.get("/api/v1/portfolios/").json()["results"] if p["competence"]["short_name"] == "Vérifier"
    )
    detail = api.get(f"/api/v1/portfolios/{portfolio['uuid']}/").json()
    ac = next(o for o in detail["outcomes"] if o["code"] == "AC12.01")
    analysis = {"why": "42 mV < 50 mV.", "how": "Couplage AC.", "mine": "J'ai réglé l'oscilloscope."}
    response = api.post(
        "/api/v1/proofs/",
        {"portfolio": detail["uuid"], "traces": [trace], "outcomes": [ac["uuid"]], "analysis": analysis},
        format="json",
    )
    assert response.status_code == 201, response.content
    proof = response.json()
    assert proof["status"] == "complete"
    response = api.post(
        "/api/v1/positionings/", {"outcome": ac["uuid"], "value": "acquired", "situation": str(sae.pk)}, format="json"
    )
    assert response.status_code == 201

    # La responsable de la SAÉ la voit « à évaluer », évalue avec un axe et publie.
    api.force_authenticate(lead)
    roster = api.get("/api/v1/assessments/roster/", {"situation": str(sae.pk)}).json()
    entry = next(r for r in roster if r["student"]["uuid"] == str(sophie.uuid))
    assert entry["assessment"] is None
    payload = {
        "student": str(sophie.uuid),
        "situation": str(sae.pk),
        "outcomes": [
            {"outcome": ac["uuid"], "level": "acquired", "comment": "Mesure juste.", "proofs": [proof["uuid"]]}
        ],
        "axes": [{"text": "Noter la sonde utilisée.", "outcomes": [ac["uuid"]]}],
    }
    response = api.post("/api/v1/assessments/", payload, format="json")
    assert response.status_code == 201, response.content
    assessment = response.json()["uuid"]
    response = api.post(f"/api/v1/assessments/{assessment}/publish/", {"confirm_regression": False}, format="json")
    assert response.status_code == 200, response.content

    # L'étudiante voit l'évaluation dans son PAÉ : niveau, lieu, date, axe.
    api.force_authenticate(sophie)
    detail = api.get(f"/api/v1/portfolios/{portfolio['uuid']}/").json()
    line = next(o for o in detail["outcomes"] if o["code"] == "AC12.01")
    assert line["current"]["level"] == "acquired"
    assert [v["situation"] for v in line["validations"]] == [sae.title]
    assert line["positioning"]["value"] == "acquired"
    assert line["axes"] == ["Noter la sonde utilisée."]

    # La direction et la référente PAÉ du TD1 voient son travail ; une autre étudiante, non.
    for username in ("demo.direction", "demo.referent"):
        api.force_authenticate(User.objects.get(username=username))
        traces = api.get("/api/v1/traces/", {"student": str(sophie.uuid)}).json()["results"]
        assert [t["title"] for t in traces] == ["Relevé au banc n° 2"]
        published = api.get("/api/v1/assessments/", {"student": str(sophie.uuid)}).json()["results"]
        assert [a["uuid"] for a in published] == [assessment]
    api.force_authenticate(marcelle)
    assert api.get("/api/v1/assessments/", {"student": str(sophie.uuid)}).json()["results"] == []


def test_echec_d_un_appel_annule_tout(debug, monkeypatch):
    """Un refus de l'API (ici un AC de niveau 2, fermé en S1) arrête la commande sans rien laisser."""
    from apps.demo import content

    monkeypatch.setattr(content, "POSITIONINGS", [("99000101", "AC21.01", "acquired", None)])
    with pytest.raises(CommandError, match="POST /api/v1/positionings/ → 400"):
        run()
    assert not Department.objects.exists()
    assert not Trace.objects.exists()
