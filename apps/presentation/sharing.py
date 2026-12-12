"""Liens de partage du portfolio entreprise : création (jeton montré une fois), révocation, résolution publique.

Décision ``2026-12-12-portfolio-entreprise-decoupage-et-reponses`` (P1c). Le jeton porte 256 bits d'aléa ;
seule son empreinte SHA-256 est stockée. Un jeton mal formé, inconnu, expiré ou révoqué donne la même 404.
"""

from __future__ import annotations

import hashlib
import re
import secrets
from datetime import timedelta
from typing import Any

from django.db.models import F, Q
from django.http import Http404
from django.utils import timezone
from rest_framework.exceptions import ValidationError

from apps.core.models import User
from apps.pae.models import Proof
from apps.traces.models import StoredFile

from . import soft_skills
from .models import PresentationPortfolio, PresentationSoftSkillItem, ShareLink, Template

MAX_DAYS = 90
DEFAULT_DAYS = 30
TOKEN_FORMAT = re.compile(r"^[A-Za-z0-9_-]{43}$")  # secrets.token_urlsafe(32)


def digest(token: str) -> str:
    return hashlib.sha256(token.encode()).hexdigest()


def create_link(
    presentation: PresentationPortfolio, user: User, label: str, days: int, template: str | None = None
) -> tuple[ShareLink, str]:
    token = secrets.token_urlsafe(32)
    link = ShareLink.objects.create(
        portfolio=presentation,
        label=label.strip(),
        template=template or presentation.template,
        token_hash=digest(token),
        expires_at=timezone.now() + timedelta(days=days),
        created_by=user,
    )
    return link, token


def revoke_link(presentation: PresentationPortfolio, link_id: Any) -> None:
    link = presentation.links.filter(pk=link_id).first()
    if link is None:
        raise ValidationError({"link": ["Ce lien n'appartient pas à ce portfolio entreprise."]})
    if link.revoked_at is None:
        link.revoked_at = timezone.now()
        link.save(update_fields=["revoked_at"])


def active_link(token: str) -> ShareLink:
    """Le lien en vigueur pour ce jeton ; 404 sinon, sans dire pourquoi."""
    if not TOKEN_FORMAT.match(token):
        raise Http404
    link = (
        ShareLink.objects.select_related("portfolio__student")
        .filter(token_hash=digest(token), revoked_at__isnull=True, expires_at__gt=timezone.now())
        .first()
    )
    if link is None:
        raise Http404
    return link


def count_view(link: ShareLink) -> None:
    ShareLink.objects.filter(pk=link.pk).update(views=F("views") + 1, last_viewed_at=timezone.now())


def shown_file(link: ShareLink, sha: str) -> StoredFile:
    """Un fichier montré, d'une trace non supprimée, par un élément dont la preuve est validée ou par un
    savoir-être que la trace porte encore ; 404 sinon.

    Chaque branche dans une seule condition : elles portent sur la même ligne de jointure.
    Un lien en profil de compétences ne montre aucun fichier."""
    if link.template == Template.PROFILE:
        raise Http404
    shown_soft_skills = soft_skills.shown(PresentationSoftSkillItem.objects.filter(portfolio=link.portfolio_id))
    stored = (
        StoredFile.objects.filter(sha256=sha)
        .filter(
            Q(
                trace_files__presentation_items__portfolio=link.portfolio_id,
                trace_files__presentation_items__proof__state=Proof.State.VALIDATED,
                trace_files__trace__deleted_at__isnull=True,
            )
            | Q(
                trace_files__presentation_soft_skill_items__in=shown_soft_skills,
                trace_files__trace__deleted_at__isnull=True,
            )
        )
        .first()
    )
    if stored is None:
        raise Http404
    return stored


def _shared_item(item: dict[str, Any], profile: bool) -> dict[str, Any]:
    """En profil de compétences, le titre seul."""
    if profile:
        return {"title": item["title"], "text": "", "files": []}
    return {
        "title": item["title"],
        "text": item["text"],
        "files": [{k: f[k] for k in ("sha256", "mime", "caption")} for f in item["files"]],
    }


def public_document(data: dict[str, Any], link: ShareLink) -> dict[str, Any]:
    """Ce que lit le destinataire du lien : rien d'autre que l'export pour un recruteur."""
    student = data["student"]
    profile = link.template == Template.PROFILE
    return {
        "template": link.template,
        "title": data["title"],
        "student": f"{student['first_name']} {student['last_name']}".strip(),
        "intro": data.get("intro") or "",
        "expires_at": link.expires_at,
        "competences": [
            {
                "name": group["competence"]["name"] or group["competence"]["short_name"],
                "items": [_shared_item(item, profile) for item in group["items"] if item["validated"]],
            }
            for group in data["competences"]
            if any(item["validated"] for item in group["items"])
        ],
        "soft_skills": [
            {
                "name": group["soft_skill"]["name"],
                "description": "" if profile else group["soft_skill"]["description"],
                "items": [_shared_item(item, profile) for item in group["items"] if item["shown"]],
            }
            for group in data["soft_skills"]
            if any(item["shown"] for item in group["items"])
        ],
    }
