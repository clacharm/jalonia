"""Qui voit les demandes et les PAÉ finaux."""

from __future__ import annotations

from typing import Any

from django.db.models import Q, QuerySet

from apps.authz.models import RoleAssignment
from apps.authz.roles import Role, ScopeType
from apps.core.models import User
from apps.organization.models import Enrollment
from apps.pae.scopes import followed_students
from apps.traces.models import StoredFile

from .models import FinalPortfolio


def scope_requests(user: User, qs: QuerySet[Any]) -> QuerySet[Any]:
    """Tout rôle du département ; l'étudiant, les demandes de ses semestres."""
    departments = RoleAssignment.objects.active().filter(user=user).values("department")
    semesters = Enrollment.objects.filter(student=user, status=Enrollment.Status.ACTIVE).values("semester")
    return qs.filter(Q(department__in=departments) | Q(semester__in=semesters))


def member_juries(user: User) -> QuerySet[Any]:
    """Identifiants des jurys dont l'utilisateur est membre (rôle en vigueur)."""
    return (
        RoleAssignment.objects.active()
        .filter(user=user, role=Role.JURY_MEMBER, scope_type=ScopeType.JURY)
        .values("scope_id")
    )


def scope_finals(user: User, qs: QuerySet[Any]) -> QuerySet[Any]:
    """L'étudiant, et qui suit son PAÉ ; un membre de jury, les PAÉ finaux remis affectés à ses jurys."""
    judged = Q(jury__in=member_juries(user), state=FinalPortfolio.State.SUBMITTED)
    return qs.filter(Q(student=user) | Q(student__in=followed_students(user)) | judged)


def scope_juries(user: User, qs: QuerySet[Any]) -> QuerySet[Any]:
    """Le directeur des études, les jurys de son département ; un membre, les siens."""
    directed = RoleAssignment.objects.active().filter(user=user, role=Role.DIRECTOR).values("department")
    return qs.filter(Q(department__in=directed) | Q(pk__in=member_juries(user)))


def final_file_referent(user: User, stored: StoredFile) -> bool:
    """Images d'un PAÉ final et fichiers de ses traces (directes ou dans ses preuves) : lisibles par qui le lit."""
    used = (
        Q(parts__blocks__stored_file=stored)
        | Q(parts__blocks__trace__files__stored_file=stored)
        | Q(parts__blocks__proof__traces__files__stored_file=stored)
    )
    return bool(scope_finals(user, FinalPortfolio.objects.filter(used)).exists())
