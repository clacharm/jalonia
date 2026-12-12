"""Évaluation du PAÉ final par son jury : une par compétence, commune aux membres, publiée une fois.

Décision ``2026-12-12-j4-04-jury-decoupage-et-reponses`` : en semestre impair, critères et texte seulement.
"""

from __future__ import annotations

from typing import Any

from django.db import transaction
from django.utils import timezone
from rest_framework.exceptions import PermissionDenied, ValidationError

from apps.core.models import User
from apps.pae.assessment import axes_rule

from .models import FinalAssessment, FinalBlock, FinalCriterionRating, FinalPart, FinalPortfolio
from .scopes import member_juries


def decides(final: FinalPortfolio) -> bool:
    """Semestre pair : le jury rend une décision A / NA ; impair : appropriation de la démarche, sans décision."""
    return final.request.semester.number % 2 == 0


def is_jury_member(user: User, final: FinalPortfolio) -> bool:
    return final.jury_id is not None and member_juries(user).filter(scope_id=final.jury_id).exists()


def can_assess(user: User, final: FinalPortfolio) -> bool:
    """Un membre du jury auquel le PAÉ final est affecté, une fois le PAÉ final remis."""
    return final.state == FinalPortfolio.State.SUBMITTED and is_jury_member(user, final)


def _check(user: User, final: FinalPortfolio) -> None:
    if not can_assess(user, final):
        raise PermissionDenied("Seuls les membres du jury de ce PAÉ final l'évaluent, une fois remis.")


@transaction.atomic
def save_draft(final: FinalPortfolio, part: FinalPart, user: User, data: dict[str, Any]) -> FinalAssessment:
    """Crée ou complète le brouillon commun du jury : critères (niveau, axes), décision, texte."""
    _check(user, final)
    assessment, _ = FinalAssessment.objects.select_for_update().get_or_create(part=part, defaults={"jury": final.jury})
    if assessment.is_published:
        raise ValidationError({"detail": "Cette évaluation est publiée : elle ne se modifie plus."})
    if "decision" in data:
        if data["decision"] and not decides(final):
            raise ValidationError(
                {"decision": ["Pas de décision A / NA en semestre impair : évaluez les critères et rédigez le texte."]}
            )
        assessment.decision = data["decision"]
    if "text" in data:
        assessment.text = data["text"]
    for rating in data.get("criteria", []):
        axes = [a.strip() for a in rating.get("axes", []) if a.strip()]
        FinalCriterionRating.objects.update_or_create(
            assessment=assessment, criterion=rating["criterion"], defaults={"level": rating["level"], "axes": axes}
        )
    assessment.jury = final.jury
    assessment.updated_by = user
    assessment.save()
    return assessment


@transaction.atomic
def publish(final: FinalPortfolio, part: FinalPart, user: User) -> FinalAssessment:
    """Publie l'évaluation de la compétence, une seule fois, après tous les contrôles. Tout ou rien."""
    _check(user, final)
    assessment = FinalAssessment.objects.select_for_update().filter(part=part).first()
    if assessment is None:
        raise ValidationError({"detail": "Il n'y a encore aucune évaluation de cette compétence à publier."})
    if assessment.is_published:
        raise ValidationError({"detail": "Cette évaluation est déjà publiée."})
    errors: list[str] = []
    ratings = {r.criterion: r for r in assessment.criteria.all()}
    rule = axes_rule(final.request.department)
    for value, label in FinalBlock.Criterion.choices:
        rating = ratings.get(value)
        if rating is None:
            errors.append(f"{label} : non évalué.")
            continue
        low, high = rule[rating.level]
        count = len(rating.axes or [])
        if not low <= count <= high:
            expected = str(low) if low == high else f"{low} à {high}"
            errors.append(
                f"{label} ({rating.get_level_display().lower()}) : {expected} axe(s) attendu(s), {count} saisi(s)."
            )
    if decides(final) and not assessment.decision:
        errors.append("Rendez une décision A ou NA.")
    if not assessment.text.strip():
        errors.append("Rédigez le texte du jury (appréciation, conseil).")
    if errors:
        raise ValidationError({"detail": " ".join(errors)})
    assessment.published_at = timezone.now()
    assessment.published_by = user
    assessment.save(update_fields=["published_at", "published_by", "updated_at"])
    return assessment
