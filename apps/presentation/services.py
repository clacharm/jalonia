"""Composer un portfolio entreprise : ajouter une preuve validée, la reformuler, choisir ses fichiers, ordonner."""

from __future__ import annotations

from collections.abc import Sequence
from typing import Any

from django.db import transaction
from django.db.models import Q
from django.utils import timezone
from rest_framework.exceptions import PermissionDenied, ValidationError

from apps.core.models import User
from apps.pae.models import Proof
from apps.traces.models import TraceFile

from .models import PresentationComment, PresentationItem, PresentationPortfolio, PresentationSoftSkillItem


def validated_proofs(presentation: PresentationPortfolio) -> Any:
    """Preuves validées de l'étudiant, dans l'ordre du référentiel."""
    return (
        Proof.objects.filter(portfolio__student=presentation.student_id, state=Proof.State.VALIDATED)
        .select_related("portfolio__competence")
        .order_by("portfolio__competence__number", "order", "created_at")
    )


def visible_files() -> Any:
    """Fichiers d'une trace qui n'est pas supprimée : une trace supprimée ne se montre plus nulle part."""
    return TraceFile.objects.filter(trace__deleted_at__isnull=True).select_related("stored_file")


def proof_files(item: PresentationItem) -> Any:
    """Fichiers des traces de la preuve : seuls ceux-là peuvent être montrés."""
    return visible_files().filter(trace__proof_links__proof=item.proof_id)


def item_of(presentation: PresentationPortfolio, item_id: int) -> PresentationItem:
    item = presentation.items.select_related("proof__portfolio").filter(pk=item_id).first()
    if item is None:
        raise ValidationError({"item": ["Cet élément n'appartient pas à ce portfolio entreprise."]})
    return item


def _siblings(item: PresentationItem) -> list[PresentationItem]:
    """Éléments de la même compétence, dans l'ordre."""
    competence = item.proof.portfolio.competence_id
    return list(item.portfolio.items.filter(proof__portfolio__competence=competence).order_by("order", "pk"))


def renumber(items: Sequence[PresentationItem | PresentationSoftSkillItem]) -> None:
    for i, it in enumerate(items):
        if it.order != i:
            it.order = i
            it.save(update_fields=["order"])


@transaction.atomic
def add_item(presentation: PresentationPortfolio, proof_id: Any) -> PresentationItem:
    proof = validated_proofs(presentation).filter(pk=proof_id).first()
    if proof is None:
        raise ValidationError({"proof": ["Seules vos preuves validées entrent dans un portfolio entreprise."]})
    if presentation.items.filter(proof=proof).exists():
        raise ValidationError({"proof": ["Cette preuve est déjà dans ce portfolio entreprise."]})
    same = presentation.items.filter(proof__portfolio__competence=proof.portfolio.competence_id).count()
    return PresentationItem.objects.create(portfolio=presentation, proof=proof, title=proof.title, order=same)


@transaction.atomic
def update_item(item: PresentationItem, data: dict[str, Any]) -> None:
    item.title = data["title"].strip()
    item.text = data.get("text", "")
    item.save(update_fields=["title", "text"])
    if "files" in data:
        allowed = proof_files(item).filter(pk__in=data["files"])
        if allowed.count() != len(set(data["files"])):
            raise ValidationError({"files": ["Choisissez parmi les fichiers de la preuve."]})
        item.files.set(allowed)


@transaction.atomic
def move_item(item: PresentationItem, position: int) -> None:
    items = [it for it in _siblings(item) if it.pk != item.pk]
    items.insert(max(0, min(position, len(items))), item)
    renumber(items)


@transaction.atomic
def remove_item(item: PresentationItem) -> None:
    rest = [it for it in _siblings(item) if it.pk != item.pk]
    item.delete()
    renumber(rest)


def can_comment(user: User, presentation: PresentationPortfolio) -> bool:
    """Un lecteur de l'équipe (le portfolio est déjà dans son périmètre), pas l'étudiant lui-même."""
    return presentation.student_id != user.pk and not user.is_student


def add_comment(
    presentation: PresentationPortfolio,
    item: PresentationItem | PresentationSoftSkillItem,
    user: User,
    text: str,
) -> None:
    """Sur un élément de preuve ou un élément de savoir-être."""
    if not can_comment(user, presentation):
        raise PermissionDenied("Les commentaires viennent de l'équipe qui suit l'étudiant.")
    target = {"soft_skill_item": item} if isinstance(item, PresentationSoftSkillItem) else {"item": item}
    PresentationComment.objects.create(author=user, text=text.strip(), **target)


def resolve_comment(presentation: PresentationPortfolio, comment_id: int) -> None:
    mine = Q(item__portfolio=presentation) | Q(soft_skill_item__portfolio=presentation)
    comment = PresentationComment.objects.filter(mine, pk=comment_id).first()
    if comment is None:
        raise ValidationError({"comment": ["Ce commentaire n'appartient pas à ce portfolio entreprise."]})
    if comment.resolved_at is None:
        comment.resolved_at = timezone.now()
        comment.save(update_fields=["resolved_at"])
