"""PAÉ final : documents des étudiants, remise figée, déblocage individuel."""

from __future__ import annotations

import json
from datetime import datetime
from typing import Any

from django.core.serializers.json import DjangoJSONEncoder
from django.db import transaction
from django.db.models import QuerySet
from django.utils import timezone
from rest_framework.exceptions import ValidationError

from apps.core.models import User
from apps.organization.models import Enrollment
from apps.pae.models import Proof
from apps.pae.services import open_competences
from apps.traces.models import Trace
from apps.traces.services.storage import UploadRejected, store_upload

from .models import FinalBlock, FinalEvent, FinalPart, FinalPortfolio, FinalRequest, Template


def enrollment_for(request: FinalRequest, student: User) -> Enrollment | None:
    return (
        Enrollment.objects.filter(student=student, semester=request.semester_id, status=Enrollment.Status.ACTIVE)
        .select_related("semester__programme")
        .first()
    )


def requested_for(request: FinalRequest, enrollment: Enrollment) -> list[Any]:
    """Compétences demandées que l'étudiant a ouvertes (selon son parcours), dans l'ordre du référentiel."""
    opened = set(open_competences(enrollment).values_list("pk", flat=True))
    return [c for c in request.competences.order_by("number") if c.pk in opened]


def ensure_final(request: FinalRequest, student: User) -> FinalPortfolio | None:
    """Le PAÉ final de l'étudiant pour la demande, créé à la première consultation avec ses parties."""
    final = FinalPortfolio.objects.filter(request=request, student=student).first()
    if final is not None:
        return final
    enrollment = enrollment_for(request, student)
    competences = requested_for(request, enrollment) if enrollment else []
    if not competences:
        return None
    with transaction.atomic():
        template = Template.FREE if request.templates == FinalRequest.Templates.FREE else Template.GUIDED
        final, created = FinalPortfolio.objects.get_or_create(
            request=request, student=student, defaults={"template": template}
        )
        if created:  # pragma: no branch - deux premières consultations simultanées
            FinalPart.objects.bulk_create(
                FinalPart(final=final, competence=c, order=rank) for rank, c in enumerate(competences)
            )
    return final


def requests_for(student: User) -> QuerySet[FinalRequest]:
    semesters = Enrollment.objects.filter(student=student, status=Enrollment.Status.ACTIVE).values("semester")
    return FinalRequest.objects.filter(semester__in=semesters)


def ensure_finals(student: User) -> None:
    for request in requests_for(student):
        ensure_final(request, student)


def check_open(final: FinalPortfolio) -> None:
    if final.state == FinalPortfolio.State.SUBMITTED:
        raise ValidationError("Votre PAÉ final est remis : il ne se modifie plus, sauf déblocage.")
    if not final.is_open:
        raise ValidationError(
            "L'échéance est passée : demandez à votre référent PAÉ de débloquer votre PAÉ final pour le terminer."
        )


def snapshot(final: FinalPortfolio) -> dict[str, Any]:
    """Ce que le jury lira : la trame et les blocs, preuves et traces comprises, tels qu'au moment de la remise."""
    from .serializers import FinalPartSerializer

    parts = FinalPartSerializer(final.parts.all(), many=True, context={"final": final}).data
    for part in parts:
        part.pop("jury", None)  # recalculée à la lecture (apps/finals/jury.py)
        part.pop("assessment", None)  # l'évaluation du jury vit à part
    return {"template": final.template, "parts": json.loads(json.dumps(parts, cls=DjangoJSONEncoder))}


def has_content(block: FinalBlock) -> bool:
    return bool(block.proof_id or block.trace_id or block.stored_file_id or block.text.strip())


@transaction.atomic
def submit(final: FinalPortfolio, by: User) -> FinalPortfolio:
    check_open(final)
    if not any(has_content(b) for b in FinalBlock.objects.filter(part__final=final)):
        raise ValidationError("Composez au moins une partie avant de remettre votre PAÉ final.")
    final.state = FinalPortfolio.State.SUBMITTED
    final.submitted_at = timezone.now()
    final.save(update_fields=["state", "submitted_at", "updated_at"])
    FinalEvent.objects.create(final=final, kind=FinalEvent.Kind.SUBMITTED, author=by, snapshot=snapshot(final))
    return final


@transaction.atomic
def unlock(final: FinalPortfolio, until: datetime, by: User, comment: str = "") -> FinalPortfolio:
    """Donne à l'étudiant sa propre échéance ; un PAÉ final remis redevient modifiable."""
    if until <= timezone.now():
        raise ValidationError({"until": ["Choisissez une date à venir."]})
    final.extended_until = until
    final.state = FinalPortfolio.State.DRAFT
    final.save(update_fields=["extended_until", "state", "updated_at"])
    FinalEvent.objects.create(final=final, kind=FinalEvent.Kind.UNLOCKED, author=by, until=until, comment=comment)
    return final


def part_of(final: FinalPortfolio, part_id: int) -> FinalPart:
    part = final.parts.select_related("competence").filter(pk=part_id).first()
    if part is None:
        raise ValidationError({"part": ["Cette partie n'appartient pas à votre PAÉ final."]})
    return part


def block_of(final: FinalPortfolio, block_id: int) -> FinalBlock:
    block = FinalBlock.objects.filter(part__final=final, pk=block_id).select_related("part").first()
    if block is None:
        raise ValidationError({"block": ["Ce bloc n'appartient pas à votre PAÉ final."]})
    return block


def _next_order(part: FinalPart) -> int:
    last = part.blocks.order_by("-order").values_list("order", flat=True).first()
    return 0 if last is None else last + 1


def add_block(final: FinalPortfolio, part: FinalPart, kind: str, data: dict[str, Any]) -> FinalBlock:
    """Ajoute un bloc en fin de partie : titre, texte ou citation (texte requis), preuve validée ou trace."""
    check_open(final)
    block = FinalBlock(part=part, kind=kind, order=_next_order(part))
    if kind in (FinalBlock.Kind.HEADING, FinalBlock.Kind.TEXT, FinalBlock.Kind.QUOTE):
        block.text = (data.get("text") or "").strip()
        if not block.text:
            raise ValidationError({"text": ["Écrivez le texte du bloc."]})
    elif kind == FinalBlock.Kind.PROOF:
        proof = Proof.objects.filter(
            pk__in=[data["proof"]] if data.get("proof") else [],
            portfolio__student=final.student_id,
            portfolio__competence=part.competence_id,
            state=Proof.State.VALIDATED,
        ).first()
        if proof is None:
            raise ValidationError(
                {"proof": ["Seules vos preuves validées de cette compétence peuvent figurer dans cette partie."]}
            )
        if part.blocks.filter(proof=proof).exists():
            raise ValidationError({"proof": ["Cette preuve figure déjà dans la partie."]})
        block.proof = proof
    else:  # trace (le sérialiseur borne les types)
        trace = Trace.objects.filter(
            pk__in=[data["trace"]] if data.get("trace") else [], owner=final.student_id, deleted_at__isnull=True
        ).first()
        if trace is None:
            raise ValidationError({"trace": ["Choisissez une de vos traces."]})
        block.trace = trace
    block.save()
    return block


def set_criterion(final: FinalPortfolio, part: FinalPart, criterion: str, text: str) -> None:
    """Réponse à un critère : créée, modifiée, ou retirée si elle est vide."""
    check_open(final)
    block = part.blocks.filter(criterion=criterion).first()
    if not text.strip():
        if block is not None:
            block.delete()
        return
    if block is None:
        block = FinalBlock(part=part, kind=FinalBlock.Kind.CRITERION, criterion=criterion, order=_next_order(part))
    block.text = text
    block.save()


def add_image(final: FinalPortfolio, part: FinalPart, upload: Any, caption: str, user: User) -> FinalBlock:
    check_open(final)
    try:
        stored = store_upload(upload, user=user)
    except UploadRejected as exc:
        raise ValidationError({"file": [str(exc)]}) from exc
    if not stored.is_image:
        raise ValidationError({"file": ["Envoyez une image (JPEG, PNG ou WebP)."]})
    return FinalBlock.objects.create(
        part=part, kind=FinalBlock.Kind.IMAGE, stored_file=stored, caption=caption, order=_next_order(part)
    )


def update_block(final: FinalPortfolio, block: FinalBlock, data: dict[str, Any]) -> None:
    check_open(final)
    if "text" in data:
        if block.kind not in (
            FinalBlock.Kind.HEADING,
            FinalBlock.Kind.TEXT,
            FinalBlock.Kind.QUOTE,
            FinalBlock.Kind.CRITERION,
        ):
            raise ValidationError({"text": ["Ce bloc n'a pas de texte à modifier."]})
        if not data["text"].strip():
            raise ValidationError({"text": ["Le texte ne peut pas être vide : supprimez plutôt le bloc."]})
        block.text = data["text"]
    if "caption" in data:
        block.caption = data["caption"]
    block.save()


def remove_block(final: FinalPortfolio, block: FinalBlock) -> None:
    check_open(final)
    block.delete()


def move_block(final: FinalPortfolio, block: FinalBlock, position: int) -> None:
    """Place le bloc au rang donné dans sa partie (borné), et renumérote."""
    check_open(final)
    blocks = [b for b in block.part.blocks.all() if b.pk != block.pk]
    blocks.insert(max(0, min(position, len(blocks))), block)
    for rank, b in enumerate(blocks):
        b.order = rank
    FinalBlock.objects.bulk_update(blocks, ["order"])


def set_template(final: FinalPortfolio, template: str) -> None:
    check_open(final)
    if final.request.templates != FinalRequest.Templates.CHOICE and template != final.request.templates:
        raise ValidationError({"template": ["La trame est imposée par la demande."]})
    final.template = template
    final.save(update_fields=["template", "updated_at"])
