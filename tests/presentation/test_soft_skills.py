"""Savoir-être (G9) : grille du département tenue par le directeur, étiquetage des traces par l'étudiant."""

from __future__ import annotations

import uuid

import pytest

from apps.authz.roles import Role, ScopeType
from apps.presentation.models import SoftSkill
from tests.factories import DepartmentFactory

pytestmark = [pytest.mark.django_db, pytest.mark.api]

URL = "/api/v1/soft-skills/"
TAGS = "/api/v1/trace-soft-skills/"


def post(client, url, data):
    return client.post(url, data, content_type="application/json")


def patch(client, url, data):
    return client.patch(url, data, content_type="application/json")


def test_grille_du_departement(client, world):
    promo = world.promo
    director = promo.staff(Role.DIRECTOR)
    client.force_login(director)
    team = post(
        client, URL, {"department": "GEII", "name": "Travail en équipe", "description": "Coopérer.", "order": 1}
    )
    assert team.status_code == 201, team.content
    rigour = post(client, URL, {"department": "GEII", "name": "Rigueur", "order": 0}).json()
    assert [s["name"] for s in client.get(f"{URL}?department=GEII").json()] == ["Rigueur", "Travail en équipe"]
    assert post(client, URL, {"department": "GEII", "name": "Rigueur"}).status_code == 400  # nom unique

    archived = patch(client, f"{URL}{rigour['uuid']}/", {"archived": True}).json()
    assert archived["archived_at"] is not None
    assert [s["name"] for s in client.get(URL).json()] == ["Travail en équipe"]
    assert len(client.get(f"{URL}?archived=true").json()) == 2
    assert client.delete(f"{URL}{rigour['uuid']}/").status_code == 405

    # Un autre directeur ne crée rien dans GEII ; un enseignant lit seulement.
    client.force_login(promo.staff(Role.DIRECTOR, department=promo.other))
    assert post(client, URL, {"department": "GEII", "name": "Autonomie"}).status_code == 403
    assert client.get(URL).json() == []
    teacher = promo.staff(Role.SITUATION_TEACHER, ScopeType.SITUATION, uuid.uuid4())
    client.force_login(teacher)
    assert [s["name"] for s in client.get(URL).json()] == ["Travail en équipe"]
    assert post(client, URL, {"department": "GEII", "name": "Autonomie"}).status_code == 403
    assert patch(client, f"{URL}{team.json()['uuid']}/", {"name": "x"}).status_code == 403

    client.force_login(world.alice)
    assert [s["name"] for s in client.get(URL).json()] == ["Travail en équipe"]
    client.force_login(promo.foreign.student)
    assert client.get(URL).json() == []


def test_etiqueter_ses_traces(client, world):
    promo = world.promo
    team = SoftSkill.objects.create(department=promo.geii, name="Travail en équipe", order=0)
    rigour = SoftSkill.objects.create(department=promo.geii, name="Rigueur", order=1)
    foreign = SoftSkill.objects.create(department=DepartmentFactory.create(code="GMP"), name="Autre")
    url = f"{TAGS}{world.trace.uuid}/"

    client.force_login(world.alice)
    tags = client.get(url).json()
    assert tags["soft_skills"] == [] and [s["name"] for s in tags["available"]] == ["Travail en équipe", "Rigueur"]
    tagged = client.put(url, {"soft_skills": [str(team.uuid), str(rigour.uuid)]}, content_type="application/json")
    assert tagged.status_code == 200, tagged.content
    assert [s["name"] for s in tagged.json()["soft_skills"]] == ["Travail en équipe", "Rigueur"]
    refused = client.put(url, {"soft_skills": [str(foreign.uuid)]}, content_type="application/json")
    assert "grille" in str(refused.json())

    # Archivé : plus proposé, mais l'étiquette posée reste ; on ne le pose plus à nouveau.
    SoftSkill.objects.filter(pk=rigour.pk).update(archived_at=world.trace.created_at)
    tags = client.get(url).json()
    assert [s["name"] for s in tags["available"]] == ["Travail en équipe"]
    assert [s["name"] for s in tags["soft_skills"]] == ["Travail en équipe", "Rigueur"]
    kept = client.put(url, {"soft_skills": [str(team.uuid), str(rigour.uuid)]}, content_type="application/json")
    assert kept.status_code == 200
    client.put(url, {"soft_skills": [str(team.uuid)]}, content_type="application/json")
    again = client.put(url, {"soft_skills": [str(team.uuid), str(rigour.uuid)]}, content_type="application/json")
    assert again.status_code == 400

    referent = promo.staff(Role.PAE_REFERENT, ScopeType.GROUP, promo.td1.uuid)
    client.force_login(referent)
    assert [s["name"] for s in client.get(url).json()["soft_skills"]] == ["Travail en équipe"]
    assert client.put(url, {"soft_skills": []}, content_type="application/json").status_code == 403

    client.force_login(promo.bruno.student)
    assert client.get(url).status_code == 404
