"""Savoir-être (G9) : grille du département, étiquetage des traces par leur propriétaire,
et section « Savoir-être » du portfolio entreprise.

Décision ``2026-12-12-g8-g9-decoupage-et-reponses``.
"""

from __future__ import annotations

from collections.abc import Iterable
from typing import Any

from django.db import transaction
from django.db.models import F, Q, QuerySet
from rest_framework.exceptions import ValidationError

from apps.authz.models import RoleAssignment
from apps.core.models import User
from apps.organization.models import Enrollment
from apps.traces.models import Trace

from .models import PresentationPortfolio, PresentationSoftSkillItem, SoftSkill
from .services import renumber, visible_files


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


def shown(qs: QuerySet[PresentationSoftSkillItem]) -> QuerySet[PresentationSoftSkillItem]:
    """Éléments montrés à un recruteur : trace non supprimée, qui porte encore ce savoir-être."""
    return qs.filter(trace__deleted_at__isnull=True, trace__soft_skills=F("soft_skill"))


def is_shown(item: PresentationSoftSkillItem) -> bool:
    return shown(PresentationSoftSkillItem.objects.filter(pk=item.pk)).exists()


def tagged_traces(presentation: PresentationPortfolio) -> QuerySet[Any]:
    """Étiquettes (savoir-être, trace) posées sur les traces non supprimées de l'étudiant, ordre de la grille."""
    return (
        SoftSkill.traces.through.objects.filter(trace__owner=presentation.student_id, trace__deleted_at__isnull=True)
        .select_related("softskill", "trace")
        .order_by("softskill__order", "softskill__name", "trace__created_at")
    )


def item_of(presentation: PresentationPortfolio, item_id: int) -> PresentationSoftSkillItem:
    item = presentation.soft_skill_items.filter(pk=item_id).first()
    if item is None:
        raise ValidationError({"item": ["Cet élément n'appartient pas à ce portfolio entreprise."]})
    return item


def _siblings(item: PresentationSoftSkillItem) -> list[PresentationSoftSkillItem]:
    return list(item.portfolio.soft_skill_items.filter(soft_skill=item.soft_skill_id).order_by("order", "pk"))


@transaction.atomic
def add_item(presentation: PresentationPortfolio, soft_skill_id: Any, trace_id: Any) -> PresentationSoftSkillItem:
    tag = tagged_traces(presentation).filter(softskill=soft_skill_id, trace=trace_id).first()
    if tag is None:
        raise ValidationError({"trace": ["Choisissez une de vos traces étiquetées de ce savoir-être."]})
    if presentation.soft_skill_items.filter(soft_skill=soft_skill_id, trace=trace_id).exists():
        raise ValidationError({"trace": ["Cette trace est déjà montrée pour ce savoir-être."]})
    same = presentation.soft_skill_items.filter(soft_skill=soft_skill_id).count()
    return PresentationSoftSkillItem.objects.create(
        portfolio=presentation, soft_skill=tag.softskill, trace=tag.trace, title=tag.trace.title, order=same
    )


@transaction.atomic
def update_item(item: PresentationSoftSkillItem, data: dict[str, Any]) -> None:
    item.title = data["title"].strip()
    item.text = data.get("text", "")
    item.save(update_fields=["title", "text"])
    if "files" in data:
        allowed = visible_files().filter(trace=item.trace_id, pk__in=data["files"])
        if allowed.count() != len(set(data["files"])):
            raise ValidationError({"files": ["Choisissez parmi les fichiers de la trace."]})
        item.files.set(allowed)


@transaction.atomic
def move_item(item: PresentationSoftSkillItem, position: int) -> None:
    items = [it for it in _siblings(item) if it.pk != item.pk]
    items.insert(max(0, min(position, len(items))), item)
    renumber(items)


@transaction.atomic
def remove_item(item: PresentationSoftSkillItem) -> None:
    rest = [it for it in _siblings(item) if it.pk != item.pk]
    item.delete()
    renumber(rest)
