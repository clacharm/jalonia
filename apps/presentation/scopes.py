"""Qui lit un portfolio entreprise : l'étudiant, son référent PAÉ, son enseignant de PPP, le directeur des études."""

from __future__ import annotations

from typing import Any

from django.db.models import Q, QuerySet

from apps.authz.roles import Role
from apps.core.models import User
from apps.organization.scopes import followed_enrollments
from apps.traces.models import StoredFile

from .models import PresentationPortfolio

READERS = (Role.PAE_REFERENT, Role.PPP_TEACHER)


def scope_presentations(user: User, qs: QuerySet[Any]) -> QuerySet[Any]:
    """Décision ``2026-12-12-portfolio-entreprise-decoupage-et-reponses``."""
    followed = followed_enrollments(user, READERS).values("student")
    return qs.filter(Q(student=user) | Q(student__in=followed))


def presentation_file_referent(user: User, stored: StoredFile) -> bool:
    """Fichiers montrés dans un portfolio entreprise : lisibles par qui le lit (pas les autres fichiers de la preuve
    ni de la trace)."""
    shown = PresentationPortfolio.objects.filter(
        Q(items__files__stored_file=stored) | Q(soft_skill_items__files__stored_file=stored)
    )
    return bool(scope_presentations(user, shown).exists())
