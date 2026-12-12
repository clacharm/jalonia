"""Composer un portfolio entreprise : ajouter une preuve validée, la reformuler, choisir ses fichiers, ordonner."""

from __future__ import annotations

from typing import Any

from django.db import transaction
from rest_framework.exceptions import ValidationError

from apps.pae.models import Proof
from apps.traces.models import TraceFile

from .models import PresentationItem, PresentationPortfolio


def validated_proofs(presentation: PresentationPortfolio) -> Any:
    """Preuves validées de l'étudiant, dans l'ordre du référentiel."""
    return (
        Proof.objects.filter(portfolio__student=presentation.student_id, state=Proof.State.VALIDATED)
        .select_related("portfolio__competence")
        .order_by("portfolio__competence__number", "order", "created_at")
    )


def proof_files(item: PresentationItem) -> Any:
    """Fichiers des traces de la preuve : seuls ceux-là peuvent être montrés."""
    return TraceFile.objects.filter(trace__proof_links__proof=item.proof_id).select_related("stored_file")


def item_of(presentation: PresentationPortfolio, item_id: int) -> PresentationItem:
    item = presentation.items.select_related("proof__portfolio").filter(pk=item_id).first()
    if item is None:
        raise ValidationError({"item": ["Cet élément n'appartient pas à ce portfolio entreprise."]})
    return item


def _siblings(item: PresentationItem) -> list[PresentationItem]:
    """Éléments de la même compétence, dans l'ordre."""
    competence = item.proof.portfolio.competence_id
    return list(item.portfolio.items.filter(proof__portfolio__competence=competence).order_by("order", "pk"))


def _renumber(items: list[PresentationItem]) -> None:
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
    _renumber(items)


@transaction.atomic
def remove_item(item: PresentationItem) -> None:
    rest = [it for it in _siblings(item) if it.pk != item.pk]
    item.delete()
    _renumber(rest)
