"""Savoir-être (G9) : grille du département, étiquetage des traces par leur propriétaire.

Décision ``2026-12-12-g8-g9-decoupage-et-reponses``.
"""

from __future__ import annotations

from collections.abc import Iterable
from typing import Any

from django.db.models import Q, QuerySet
from rest_framework.exceptions import ValidationError

from apps.authz.models import RoleAssignment
from apps.core.models import User
from apps.organization.models import Enrollment
from apps.traces.models import Trace

from .models import SoftSkill


def scope_soft_skills(user: User, qs: QuerySet[Any]) -> QuerySet[Any]:
    """Tout rôle du département, et les étudiants qui y sont inscrits."""
    departments = RoleAssignment.objects.active().filter(user=user).values("department")
    enrolled = Enrollment.objects.filter(student=user).values("semester__department")
    return qs.filter(Q(department__in=departments) | Q(department__in=enrolled))


def available_for(trace: Trace) -> QuerySet[SoftSkill]:
    """Savoir-être proposés pour une trace : ceux, non archivés, du département de sa situation."""
    return SoftSkill.objects.filter(department=trace.situation.department_id, archived_at__isnull=True)


def tag(trace: Trace, chosen: Iterable[Any]) -> None:
    """Pose exactement ces savoir-être ; un savoir-être archivé déjà posé peut rester, pas revenir."""
    wanted = set(chosen)
    allowed = available_for(trace) | trace.soft_skills.all()
    found = list(SoftSkill.objects.filter(pk__in=allowed.values("pk")).filter(pk__in=wanted))
    if len(found) != len(wanted):
        raise ValidationError({"soft_skills": ["Choisissez parmi les savoir-être de la grille du département."]})
    trace.soft_skills.set(found)
