"""Rattachement d'une identité CAS à un compte Jalonia existant."""

from __future__ import annotations

import hashlib
import logging
import re
from collections.abc import Mapping
from typing import Any

from django.conf import settings

from apps.core.models import User

logger = logging.getLogger(__name__)


def hashed(identifier: str) -> str:
    """Empreinte courte d'un identifiant, pour journaliser sans donnée personnelle."""
    return hashlib.sha256(identifier.encode()).hexdigest()[:12]


def first_attribute(attributes: Mapping[str, Any] | None, *names: str) -> str:
    """Première valeur non vide parmi des attributs CAS (valeur simple ou liste)."""
    for name in names:
        value = (attributes or {}).get(name)
        if isinstance(value, list | tuple):
            value = value[0] if value else None
        if value:
            return str(value).strip()
    return ""


def student_number_from_username(username: str) -> str | None:
    """NIP extrait d'un identifiant étudiant (motif ``CAS_STUDENT_USERNAME_PATTERN``), sinon None."""
    pattern = str(settings.CAS_STUDENT_USERNAME_PATTERN)
    match = re.fullmatch(pattern, username, flags=re.IGNORECASE)
    if match is None:
        return None
    return match.group(1) if match.groups() else match.group(0)


def resolve_cas_identity(username: str, attributes: Mapping[str, Any] | None = None) -> User | None:
    """Renvoie le compte existant correspondant à l'identité CAS, ou None.

    Aucun compte n'est jamais créé ici : une identité inconnue est refusée.
    """
    username = (username or "").strip()
    if not username:
        return None

    user: User | None
    student_number = student_number_from_username(username)
    if student_number is not None:
        user = User.objects.filter(student_number=student_number).first()
    else:
        user = User.objects.filter(username__iexact=username).first()
        if user is None:
            email = first_attribute(attributes, "mail", "email")
            if email:
                matches = list(User.objects.filter(email__iexact=email)[:2])
                # Une adresse partagée par deux comptes ne permet pas de choisir : refus.
                user = matches[0] if len(matches) == 1 else None

    if user is None:
        logger.warning("CAS : identité inconnue refusée (id=%s)", hashed(username))
        return None
    if not user.is_active:
        logger.warning("CAS : compte désactivé refusé (id=%s)", hashed(username))
        return None

    if user.username != username and not User.objects.filter(username__iexact=username).exclude(pk=user.pk).exists():
        # On retient l'identifiant CAS pour les connexions suivantes.
        user.username = username
        user.save(update_fields=["username"])
    return user
