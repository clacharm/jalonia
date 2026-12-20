"""Admin Django : le périmètre d'un rôle se choisit dans une liste."""

from __future__ import annotations

import pytest

from apps.authz.forms import RoleAssignmentForm
from apps.authz.models import RoleAssignment
from apps.authz.roles import Role, ScopeType
from tests.factories import GroupFactory, SemesterFactory, UserFactory

pytestmark = [pytest.mark.django_db, pytest.mark.unit]


def form(promo, **data):
    base = {"user": UserFactory.create().pk, "role": Role.PAE_REFERENT, "department": promo.geii.pk}
    return RoleAssignmentForm(data={**base, **data})


def test_groupe_remplit_le_perimetre(promo):
    f = form(promo, scope_type=ScopeType.GROUP, scope_group=promo.td1.pk)
    assert f.is_valid(), f.errors
    assignment = f.save()
    assert assignment.scope_id == promo.td1.pk
    edit = RoleAssignmentForm(instance=assignment)
    assert edit.initial["scope_group"] == promo.td1.pk


def test_semestre_remplit_le_perimetre(promo):
    f = form(promo, scope_type=ScopeType.SEMESTER, scope_semester=promo.s3.pk)
    assert f.is_valid(), f.errors
    assignment = f.save()
    assert assignment.scope_id == promo.s3.pk
    assert RoleAssignmentForm(instance=assignment).initial["scope_semester"] == promo.s3.pk


@pytest.mark.security
def test_perimetre_d_un_autre_departement_refuse(promo):
    foreign_group = GroupFactory.create(semester=SemesterFactory.create(department=promo.other, number=2))
    f = form(promo, scope_type=ScopeType.GROUP, scope_group=foreign_group.pk)
    assert not f.is_valid()
    assert "autre département" in str(f.errors["scope_group"])
    foreign_semester = foreign_group.semester
    f = form(promo, scope_type=ScopeType.SEMESTER, scope_semester=foreign_semester.pk)
    assert "autre département" in str(f.errors["scope_semester"])


@pytest.mark.parametrize(
    ("scope_type", "field"), [(ScopeType.GROUP, "scope_group"), (ScopeType.SEMESTER, "scope_semester")]
)
def test_perimetre_manquant(promo, scope_type, field):
    f = form(promo, scope_type=scope_type)
    assert not f.is_valid()
    assert "Choisissez le périmètre" in str(f.errors[field])


def test_departement_entier_sans_identifiant(promo):
    f = form(promo, scope_type=ScopeType.DEPARTMENT)
    assert f.is_valid(), f.errors
    assert f.save().scope_id is None


def test_liste_affiche_le_perimetre_en_clair(admin_client, promo):
    RoleAssignment.objects.create(
        user=UserFactory.create(),
        role=Role.PAE_REFERENT,
        department=promo.geii,
        scope_type=ScopeType.GROUP,
        scope_id=promo.td1.pk,
    )
    RoleAssignment.objects.create(
        user=UserFactory.create(),
        role=Role.PAE_REFERENT,
        department=promo.geii,
        scope_type=ScopeType.SEMESTER,
        scope_id=promo.td1.pk,  # identifiant qui n'est pas un semestre
    )
    RoleAssignment.objects.create(
        user=UserFactory.create(),
        role=Role.SITUATION_LEAD,
        department=promo.geii,
        scope_type=ScopeType.SITUATION,
        scope_id=promo.td1.pk,
    )
    RoleAssignment.objects.create(user=UserFactory.create(), role=Role.DIRECTOR, department=promo.geii)
    page = admin_client.get("/admin/authz/roleassignment/").content.decode()
    assert str(promo.td1) in page
    assert "Semestre introuvable" in page
    assert "Situation introuvable" in page
    assert "Département entier" in page


@pytest.mark.parametrize(
    "url",
    [
        "/admin/organization/semester/",
        "/admin/organization/group/",
        "/admin/organization/enrollment/",
        "/admin/organization/academicyear/",
        "/admin/authz/roleassignment/add/",
    ],
)
def test_pages_d_admin(admin_client, promo, url):
    assert admin_client.get(url).status_code == 200


def test_situation_remplit_le_perimetre(promo):
    from apps.situations.models import Situation

    situation = Situation.objects.create(
        department=promo.geii, kind="sae", origin="institutional", semester=promo.s1, title="SAÉ 1.01"
    )
    f = form(promo, role=Role.SITUATION_LEAD, scope_type=ScopeType.SITUATION, scope_situation=situation.pk)
    assert f.is_valid(), f.errors
    assert f.save().scope_id == situation.pk
    # Sans département choisi, seule l'erreur du département est signalée.
    f = form(
        promo, role=Role.SITUATION_LEAD, department="", scope_type=ScopeType.SITUATION, scope_situation=situation.pk
    )
    assert not f.is_valid()
    assert set(f.errors) == {"department"}


def test_identifiant_saisi_a_la_main(promo):
    # Situation pas encore créée dans Jalonia : l'identifiant saisi est conservé.
    raw = "00000000-0000-4000-8000-000000000001"
    f = form(promo, role=Role.SITUATION_LEAD, scope_type=ScopeType.SITUATION, scope_id=raw)
    assert f.is_valid(), f.errors
    assert str(f.save().scope_id) == raw
