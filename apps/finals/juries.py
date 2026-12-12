"""Jurys du PAÉ final : membres (rôle ``jury_member`` de périmètre ``jury``) et affectation des PAÉ finaux."""

from __future__ import annotations

from collections.abc import Iterable
from typing import Any
from uuid import UUID

from django.db import transaction
from django.db.models import QuerySet
from rest_framework.exceptions import ValidationError

from apps.authz.models import RoleAssignment, RoleAssignmentQuerySet
from apps.authz.roles import Role, ScopeType
from apps.core.models import User
from apps.organization.models import Enrollment

from .models import FinalPortfolio, Jury
from .services import ensure_final


def member_roles(jury: Jury) -> RoleAssignmentQuerySet:
    return RoleAssignment.objects.filter(
        role=Role.JURY_MEMBER, scope_type=ScopeType.JURY, scope_id=jury.pk, department=jury.department_id
    )


def members(jury: Jury) -> QuerySet[User]:
    return User.objects.filter(pk__in=member_roles(jury).active().values("user")).order_by("last_name", "first_name")


def staff_of(jury: Jury) -> QuerySet[User]:
    """Personnels proposables : un rôle en vigueur dans le département (autre que membre de jury)."""
    colleagues = RoleAssignment.objects.active().filter(department=jury.department_id).exclude(role=Role.JURY_MEMBER)
    return User.objects.filter(pk__in=colleagues.values("user"), is_active=True).order_by("last_name", "first_name")


@transaction.atomic
def set_members(jury: Jury, wanted: Iterable[UUID]) -> None:
    wanted = set(wanted)
    chosen = list(staff_of(jury).filter(uuid__in=wanted))
    if len(chosen) != len(wanted):
        raise ValidationError({"members": ["Chaque membre doit être un personnel du département."]})
    roles = member_roles(jury)
    roles.exclude(user__in=chosen).delete()
    present = set(roles.values_list("user_id", flat=True))
    RoleAssignment.objects.bulk_create(
        RoleAssignment(
            user=u, role=Role.JURY_MEMBER, department_id=jury.department_id, scope_type=ScopeType.JURY, scope_id=jury.pk
        )
        for u in chosen
        if u.pk not in present
    )


@transaction.atomic
def assign(jury: Jury, students: Iterable[UUID]) -> None:
    """Affecte au jury les PAÉ finaux de ces étudiants (créés au besoin) ; un PAÉ final déjà affecté est déplacé."""
    wanted = set(students)
    enrolled = list(
        User.objects.filter(
            uuid__in=wanted,
            enrollments__semester=jury.request.semester_id,
            enrollments__status=Enrollment.Status.ACTIVE,
        ).distinct()
    )
    if len(enrolled) != len(wanted):
        raise ValidationError({"students": ["Chaque étudiant doit être inscrit au semestre de la demande."]})
    finals = []
    for student in enrolled:
        final = ensure_final(jury.request, student)
        if final is None:
            raise ValidationError(
                {"students": [f"{student.first_name} {student.last_name} n'a aucune compétence demandée ouverte."]}
            )
        finals.append(final.pk)
    FinalPortfolio.objects.filter(pk__in=finals).update(jury=jury)


def unassign(jury: Jury, final: Any) -> None:
    updated = FinalPortfolio.objects.filter(pk=final, jury=jury).update(jury=None)
    if not updated:
        raise ValidationError({"final": ["Ce PAÉ final n'est pas affecté à ce jury."]})


@transaction.atomic
def delete_jury(jury: Jury) -> None:
    """Retire le rôle de ses membres, puis le jury ; ses PAÉ finaux n'ont plus de jury."""
    member_roles(jury).delete()
    jury.delete()
