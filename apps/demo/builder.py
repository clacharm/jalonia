"""Construction de la base de démonstration (développement seulement).

Le travail des étudiants et de l'équipe passe par l'API, avec les mêmes contrôles
que l'interface. Tout est rejouable : ce qui existe déjà n'est pas recréé.
"""

from __future__ import annotations

import uuid
from collections import Counter
from dataclasses import dataclass, field
from datetime import datetime, time, timedelta
from pathlib import Path
from typing import Any
from zoneinfo import ZoneInfo

from django.conf import settings
from django.core.files.uploadedfile import SimpleUploadedFile
from django.db import transaction
from django.utils import timezone
from rest_framework.test import APIClient

from apps.authz.models import RoleAssignment
from apps.authz.roles import Role
from apps.core.models import Department, User
from apps.finals.models import FinalRequest
from apps.logbook.models import Task
from apps.organization.importer import import_students
from apps.organization.models import FollowedGroup, Group, Semester
from apps.pae.models import Assessment, OutcomeAssessment, Positioning, Proof
from apps.presentation.models import PresentationPortfolio, SoftSkill
from apps.referentials.loader import load_referential
from apps.referentials.models import Competence, EssentialComponent, LearningOutcome, ProfessionalSituation, Programme
from apps.situations.models import Situation
from apps.traces.models import Trace

from . import content

DATA = Path(__file__).resolve().parent / "data"
REFERENTIAL = Path(settings.BASE_DIR) / "apps" / "referentials" / "data" / "geii_pn2027.yaml"
PARIS = ZoneInfo("Europe/Paris")
# Identifiants de dépôt fixes : renvoyer une trace déjà déposée ne la duplique pas.
NAMESPACE = uuid.UUID("6f1d3c52-0000-4000-8000-000000002027")


class DemoError(Exception):
    """La base de démonstration ne peut pas être construite."""


@dataclass
class DemoReport:
    students: str = ""
    created: Counter[str] = field(default_factory=Counter)

    def __str__(self) -> str:
        made = ", ".join(f"{n} {what}" for what, n in self.created.items() if n) or "rien de nouveau"
        return f"Étudiants : {self.students}\nCréé : {made}."


class _Api:
    """Appels à l'API au nom d'un utilisateur, comme le ferait le front."""

    def __init__(self) -> None:
        hosts = [h for h in settings.ALLOWED_HOSTS if h and not h.startswith(".") and h != "*"]
        self.client = APIClient(HTTP_HOST=next(iter(hosts), "localhost"))

    def as_user(self, user: User) -> _Api:
        self.client.force_authenticate(user)
        return self

    def call(
        self, method: str, path: str, data: Any = None, *, expected: tuple[int, ...] = (200,), fmt: str = "json"
    ) -> Any:
        response = getattr(self.client, method)(f"/api/v1/{path}", data, format=fmt)
        if response.status_code not in expected:
            raise DemoError(f"{method.upper()} /api/v1/{path} → {response.status_code} : {response.content[:300]!r}")
        return response


def build_demo(operator: str | None = None) -> DemoReport:
    if not settings.DEBUG:
        raise DemoError("Données de démonstration refusées : DEBUG est faux (jamais en production).")
    operator_user = None
    if operator:
        operator_user = User.objects.filter(username=operator).first()
        if operator_user is None:
            raise DemoError(f"Compte inconnu : {operator}.")
    with transaction.atomic():
        return _Builder(operator_user).run()


class _Builder:
    def __init__(self, operator: User | None) -> None:
        self.operator = operator
        self.report = DemoReport()
        self.api = _Api()
        self.saes: dict[str, Situation] = {}
        self.traces: dict[str, Trace] = {}

    def run(self) -> DemoReport:
        self.department = self._department()
        self._referential()
        imported = import_students((DATA / "etudiants.csv").read_bytes(), self.department, content.YEAR)
        if imported.rejected:  # pragma: no cover - fichier du dépôt, vérifié par les tests
            raise DemoError(str(imported))
        self.report.students = str(imported)
        self.semesters = {
            s.number: s for s in Semester.objects.filter(department=self.department, academic_year__label=content.YEAR)
        }
        self.semester = self.semesters[content.SEMESTER]
        self.staff = {s.username: self._staff_account(s) for s in content.STAFF}
        self._role(self.staff[content.DIRECTOR], Role.DIRECTOR, "", None)
        self.students = {u.student_number: u for u in User.objects.filter(student_number__startswith="99000")}
        self._situations()
        for s in content.STAFF:
            if s.role != Role.DIRECTOR:
                self._role(self.staff[s.username], s.role, *self._scope(s.scope))
        for username, number, name in content.FOLLOWED_GROUPS:
            group = Group.objects.get(semester=self.semesters[number], name=name)
            FollowedGroup.objects.get_or_create(teacher=self.staff[username], group=group)
        if self.operator:
            self._operator(self.operator)
        self._professional_situations()
        self._personal_situation()
        for trace in content.TRACES:
            self._trace(trace)
        for proof in content.PROOFS:
            self._proof(proof)
        for order, task in enumerate(content.TASKS):
            self._task(task, order)
        self._freeze_plan(*content.PLAN_FROZEN)
        for positioning in content.POSITIONINGS:
            self._positioning(*positioning)
        for assessment in content.ASSESSMENTS:
            self._assessment(assessment)
        self._soft_skills()
        for key, names in content.SOFT_SKILL_TAGS:
            self._tag(key, names)
        self._presentation()
        self._final()
        return self.report

    # --- organisation ---------------------------------------------------------------------
    def _department(self) -> Department:
        code, name = content.DEPARTMENT
        department, created = Department.objects.get_or_create(code=code, defaults={"name": name})
        self.report.created["département"] += created
        return department

    def _referential(self) -> None:
        if not Programme.objects.filter(code=self.department.code).exists():
            load_referential(REFERENTIAL)
            self.report.created["référentiel"] += 1

    def _staff_account(self, staff: content.Staff) -> User:
        user, created = User.objects.get_or_create(
            username=staff.username,
            defaults={
                "first_name": staff.first_name,
                "last_name": staff.last_name,
                "email": f"{staff.username}@example.org",
            },
        )
        if created:
            user.set_unusable_password()  # on le rejoint par « Changer de compte (dév.) »
            user.save(update_fields=["password"])
        self.report.created["comptes d'équipe"] += created
        return user

    def _scope(self, scope: tuple[str, str]) -> tuple[str, uuid.UUID | None]:
        kind, key = scope
        if kind == "department":
            return "", None
        if kind == "situation":
            return "situation", self.saes[key].pk
        if kind == "competence":
            competence = Competence.objects.get(programme=self.semester.programme, number=int(key), track=None)
            return "competence", competence.pk
        return "group", Group.objects.get(semester=self.semester, name=key).pk

    def _role(self, user: User, role: str, scope_type: str, scope_id: uuid.UUID | None) -> None:
        _, created = RoleAssignment.objects.get_or_create(
            user=user, role=role, department=self.department, scope_type=scope_type, scope_id=scope_id
        )
        self.report.created["rôles"] += created

    def _operator(self, user: User) -> None:
        if not (user.is_superuser and user.is_staff):
            user.is_superuser = user.is_staff = True
            user.save(update_fields=["is_superuser", "is_staff"])
        self._role(user, Role.DIRECTOR, "", None)
        number, name = content.OPERATOR_REFERENT_GROUP
        group = Group.objects.get(semester=self.semesters[number], name=name)
        self._role(user, Role.PAE_REFERENT, "group", group.pk)

    # --- situations -----------------------------------------------------------------------
    def _situations(self) -> None:
        api = self.api.as_user(self.staff[content.DIRECTOR])
        for sae in content.SAES:
            semester = self.semesters[sae.semester]
            existing = Situation.objects.filter(semester=semester, title=sae.title).first()
            if existing is None:
                outcomes = self._outcomes(sae.outcomes)
                groups = Group.objects.filter(semester=semester, name__in=sae.audience_groups)
                payload = {
                    "kind": "sae",
                    "origin": "institutional",
                    "semester": str(semester.pk),
                    "title": sae.title,
                    "description": sae.description,
                    "starts_on": sae.starts_on.isoformat(),
                    "ends_on": sae.ends_on.isoformat(),
                    "targeted_outcomes": [str(o.pk) for o in outcomes.values()],
                    "audience_groups": [str(g.pk) for g in groups],
                    "audience_students": [str(self.students[n].uuid) for n in sae.audience_students],
                }
                uid = api.call("post", "situations/", payload, expected=(201,)).json()["uuid"]
                existing = Situation.objects.get(pk=uid)
                self.report.created["SAÉ"] += 1
            self.saes[sae.key] = existing

    def _personal_situation(self) -> None:
        p = content.PERSONAL
        owner = self.students[p["student"]]
        situation = Situation.objects.filter(owner=owner, title=p["title"]).first()
        if situation is None:
            payload = {k: v for k, v in p.items() if k != "student"} | {"kind": "personal", "origin": "personal"}
            uid = self.api.as_user(owner).call("post", "situations/", payload, expected=(201,)).json()["uuid"]
            situation = Situation.objects.get(pk=uid)
            self.report.created["situations personnelles"] += 1
        self.saes["perso"] = situation

    def _professional_situations(self) -> None:
        """Ajouts locaux au référentiel, saisis par l'administrateur dans le site."""
        api = self.api.as_user(self.staff[content.ADMIN])
        for short_name, code, text in content.PROFESSIONAL_SITUATIONS:
            competence = Competence.objects.get(programme=self.semester.programme, short_name=short_name)
            if ProfessionalSituation.objects.filter(competence=competence, code=code).exists():
                continue
            payload = {"competence": str(competence.pk), "code": code, "text": text}
            api.call("post", "referential/professional-situations/", payload, expected=(201,))
            self.report.created["situations professionnelles"] += 1

    def _outcomes(self, codes: tuple[str, ...]) -> dict[str, LearningOutcome]:
        found = LearningOutcome.objects.filter(
            code__in=codes, level__competence__programme=self.semester.programme
        ).select_related("level")
        return {o.code: o for o in found}

    # --- travail des étudiants ------------------------------------------------------------
    def _trace(self, t: content.TraceData) -> None:
        api = self.api.as_user(self.students[t.student])
        payload: dict[str, Any] = {
            "situation": str(self.saes[t.situation].pk),
            "title": t.title,
            "body": t.body,
            "client_uuid": str(uuid.uuid5(NAMESPACE, t.key)),
        }
        if t.url:
            payload["url"] = t.url
        programme = self.semester.programme
        if t.outcomes:
            payload["outcomes"] = [str(o.pk) for o in self._outcomes(t.outcomes).values()]
        if t.components:
            found = EssentialComponent.objects.filter(code__in=t.components, competence__programme=programme)
            payload["components"] = [str(c.pk) for c in found]
        if t.professional:
            pros = ProfessionalSituation.objects.filter(code__in=t.professional, competence__programme=programme)
            payload["professional_situations"] = [str(p.pk) for p in pros]
        if t.files:
            payload["files"] = [SimpleUploadedFile(a.name, a.content()) for a in t.files]
        response = api.call("post", "traces/", payload, expected=(200, 201), fmt="multipart")
        body = response.json()
        if response.status_code == 201:
            self.report.created["traces"] += 1
            patch: dict[str, Any] = {}
            if t.context:
                patch["contextualization"] = t.context
            if t.files:
                captions = zip(body["files"], t.files, strict=True)
                patch["captions"] = [{"id": f["id"], "caption": a.caption} for f, a in captions]
            if patch:
                api.call("patch", f"traces/{body['uuid']}/", patch)
            # La date de la séance, pas celle du chargement de la démo.
            Trace.objects.filter(pk=body["uuid"]).update(captured_at=t.when.replace(tzinfo=PARIS))
        self.traces[t.key] = Trace.objects.get(pk=body["uuid"])

    def _proof(self, p: content.ProofData) -> None:
        trace = self.traces[p.trace]
        traces = [trace, *(self.traces[k] for k in p.more_traces)]
        if trace.proofs.filter(portfolio__competence__short_name=p.competence).exists():
            return
        api = self.api.as_user(self.students[p.student])
        portfolios = api.call("get", "portfolios/").json()["results"]
        summary = next(x for x in portfolios if x["competence"]["short_name"] == p.competence)
        detail = api.call("get", f"portfolios/{summary['uuid']}/").json()
        payload = {
            "portfolio": detail["uuid"],
            "traces": [str(t.pk) for t in traces],
            **({"title": p.title} if p.title else {}),
            "outcomes": [o["uuid"] for o in detail["outcomes"] if o["code"] in p.outcomes],
            "components": [c["id"] for c in detail["components"] if c["code"] in p.components],
            "analysis": p.analysis,
        }
        proof = api.call("post", "proofs/", payload, expected=(201,)).json()["uuid"]
        self.report.created["preuves"] += 1
        if p.submitted:
            api.call("post", f"proofs/{proof}/submit/", {}, expected=(200,))
        if p.review:
            account, decision, comment = p.review
            payload = {"decision": decision, "comment": comment}
            self.api.as_user(self.staff[account]).call("post", f"proofs/{proof}/review/", payload, expected=(200,))

    def _task(self, t: content.TaskData, order: int) -> None:
        student, situation = self.students[t.student], self.saes[t.sae]
        if Task.objects.filter(owner=student, situation=situation, title=t.title).exists():
            return
        payload: dict[str, Any] = {
            "situation": str(situation.pk),
            "title": t.title,
            "notes": t.notes,
            "status": t.status,
            "order": order,
            "planned_start": t.start.isoformat() if t.start else None,
            "planned_end": t.end.isoformat() if t.end else None,
            "traces": [str(self.traces[k].pk) for k in t.traces],
        }
        api = self.api.as_user(student)
        body = api.call("post", "tasks/", payload, expected=(201,)).json()
        if t.started or t.done:  # les dates réelles, pas celle du chargement de la démo
            real = {"started_on": t.started and t.started.isoformat(), "done_on": t.done and t.done.isoformat()}
            api.call("patch", f"tasks/{body['uuid']}/", real, expected=(200,))
        self.report.created["tâches"] += 1

    def _freeze_plan(self, number: str, sae: str, when: datetime) -> None:
        """Planning initial figé par l'API, puis daté du début de la SAÉ ; les écarts de la démo y sont reportés."""
        student, situation = self.students[number], self.saes[sae]
        tasks = Task.objects.filter(owner=student, situation=situation)
        if tasks.filter(baseline_frozen_at__isnull=False).exists():
            return
        self.api.as_user(student).call("post", "tasks/freeze/", {"situation": str(situation.pk)})
        tasks.update(baseline_frozen_at=when.replace(tzinfo=PARIS))
        for t in content.TASKS:
            mine = tasks.filter(title=t.title)
            if t.added_later:
                mine.update(baseline_start=None, baseline_end=None, baseline_frozen_at=None)
            elif t.baseline:
                mine.update(baseline_start=t.baseline[0], baseline_end=t.baseline[1])

    def _positioning(self, student: str, code: str, value: str, sae: str | None) -> None:
        user = self.students[student]
        outcome = self._outcomes((code,))[code]
        if Positioning.objects.filter(student=user, outcome=outcome).exists():
            return
        payload = {"outcome": str(outcome.pk), "value": value}
        if sae:
            payload["situation"] = str(self.saes[sae].pk)
        self.api.as_user(user).call("post", "positionings/", payload, expected=(201,))
        self.report.created["positionnements"] += 1

    def _assessment(self, a: content.AssessmentData) -> None:
        student, situation = self.students[a.student], self.saes[a.sae]
        if Assessment.objects.filter(student=student, situation=situation, comment=a.comment).exists():
            return
        outcomes = self._outcomes(tuple(code for code, _, _ in a.outcomes))
        payload = {
            "student": str(student.uuid),
            "situation": str(situation.pk),
            "comment": a.comment,
            "outcomes": [{"outcome": str(outcomes[c].pk), "level": lvl, "comment": txt} for c, lvl, txt in a.outcomes],
            "criteria": [{"criterion": c, "level": lvl, "comment": txt} for c, lvl, txt in a.criteria],
            "axes": [{"text": text, "outcomes": [str(outcomes[c].pk) for c in codes]} for text, codes in a.axes],
        }
        api = self.api.as_user(self.staff[a.assessor])
        uid = api.call("post", "assessments/", payload, expected=(201,)).json()["uuid"]
        if a.publish:
            api.call("post", f"assessments/{uid}/publish/", {"confirm_regression": a.confirm_regression})
        if a.publish and a.published_on:
            when = datetime.combine(a.published_on, time(17, 0), tzinfo=PARIS)
            Assessment.objects.filter(pk=uid).update(published_at=when)
        if a.decision:
            username, verdict, note = a.decision
            judge = self.api.as_user(self.staff[username])
            for line in OutcomeAssessment.objects.filter(assessment_id=uid, regression=True):
                judge.call("post", f"regressions/{line.pk}/decide/", {"decision": verdict, "note": note})
                self.report.created["régressions tranchées"] += 1
        self.report.created["évaluations publiées" if a.publish else "brouillons d'évaluation"] += 1

    # --- portfolio entreprise et savoir-être ------------------------------------------------
    def _soft_skills(self) -> None:
        api = self.api.as_user(self.staff[content.DIRECTOR])
        for order, (name, description) in enumerate(content.SOFT_SKILLS):
            if SoftSkill.objects.filter(department=self.department, name=name).exists():
                continue
            payload = {"department": self.department.code, "name": name, "description": description, "order": order}
            api.call("post", "soft-skills/", payload, expected=(201,))
            self.report.created["savoir-être"] += 1
        self.soft_skills = {s.name: s for s in SoftSkill.objects.filter(department=self.department)}

    def _tag(self, key: str, names: tuple[str, ...]) -> None:
        trace = self.traces[key]
        current = {str(pk) for pk in trace.soft_skills.values_list("pk", flat=True)}
        wanted = {str(self.soft_skills[name].pk) for name in names}
        if wanted <= current:
            return
        tags = {"soft_skills": sorted(current | wanted)}
        self.api.as_user(trace.owner).call("put", f"trace-soft-skills/{trace.pk}/", tags)
        self.report.created["étiquettes de savoir-être"] += len(wanted - current)

    def _final(self) -> None:
        """Demande de PAÉ final à échéance future, et le brouillon commencé par un étudiant."""
        f = content.FINAL
        semester = self.semesters[f.semester]
        if FinalRequest.objects.filter(semester=semester, title=f.title).exists():
            return
        competences = semester.programme.competences.filter(number__in=f.competences)
        due = datetime.combine(timezone.localdate() + timedelta(weeks=f.weeks), time(23, 59), tzinfo=PARIS)
        payload = {
            "semester": str(semester.uuid),
            "title": f.title,
            "competences": [str(c.uuid) for c in competences],
            "due_at": due.isoformat(),
            "templates": f.templates,
            "instructions": f.instructions,
        }
        made = self.api.as_user(self.staff[content.DIRECTOR]).call("post", "final-requests/", payload, expected=(201,))
        self.report.created["demandes de PAÉ final"] += 1
        student = self.students[f.student]
        api = self.api.as_user(student)
        final = next(d for d in api.call("get", "finals/").json() if d["request"]["uuid"] == made.json()["uuid"])
        part = next(p["id"] for p in final["parts"] if p["competence"]["short_name"] == f.competence)
        proof = Proof.objects.get(portfolio__student=student, title=f.proof)
        url = f"finals/{final['uuid']}/"
        api.call("post", f"{url}add-block/", {"part": part, "kind": "proof", "proof": str(proof.pk)})
        for criterion, text in f.criteria:
            api.call("post", f"{url}set-criterion/", {"part": part, "criterion": criterion, "text": text})

    def _presentation(self) -> None:
        number, title, intro = content.PRESENTATION
        student = self.students[number]
        if PresentationPortfolio.objects.filter(student=student, title=title).exists():
            return
        api = self.api.as_user(student)
        url = f"presentations/{api.call('post', 'presentations/', {'title': title, 'intro': intro}, expected=(201,)).json()['uuid']}/"
        for item in content.SHOWCASE:
            if item.soft_skill:
                skill, trace = str(self.soft_skills[item.soft_skill].pk), str(self.traces[item.source].pk)
                document = api.call("post", f"{url}add-soft-skill-item/", {"soft_skill": skill, "trace": trace}).json()
                group = next(g for g in document["soft_skills"] if g["soft_skill"]["uuid"] == skill)
                added = next(i for i in group["items"] if i["trace"] == trace)
                action = "update-soft-skill-item"
            else:
                proof = str(Proof.objects.get(portfolio__student=student, title=item.source).pk)
                document = api.call("post", f"{url}add-item/", {"proof": proof}).json()
                added = next(i for g in document["competences"] for i in g["items"] if i["proof"] == proof)
                action = "update-item"
            files = [f["id"] for f in added["available_files"]] if item.show_files else []
            payload = {"item": added["id"], "title": item.title, "text": item.text, "files": files}
            api.call("post", f"{url}{action}/", payload)
        self.report.created["portfolios entreprise"] += 1
