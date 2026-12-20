"""Backend CAS de Jalonia : uniquement des comptes existants, jamais de création."""

from __future__ import annotations

from typing import Any
from urllib.parse import parse_qs, urlencode, urlparse, urlunparse

from django.http import HttpRequest
from django_cas_ng.backends import CASBackend
from django_cas_ng.utils import get_cas_client

from apps.authz.identity import resolve_cas_identity
from apps.core.models import User


def clean_service_url(service: str) -> str:
    """URL de service sans le paramètre ``ticket`` (les autres, dont ``next``, sont conservés)."""
    parsed = urlparse(service)
    query = parse_qs(parsed.query, keep_blank_values=True)
    query.pop("ticket", None)
    return urlunparse((parsed.scheme, parsed.netloc, parsed.path, "", urlencode(query, doseq=True), ""))


class JaloniaCASBackend(CASBackend):
    """Valide le ticket CAS puis rattache l'identité à un compte existant.

    Les attributs CAS ne sont ni copiés sur le compte ni gardés en session.
    """

    def authenticate(  # type: ignore[override]
        self, request: HttpRequest | None, ticket: str, service: str, **kwargs: Any
    ) -> User | None:
        client = get_cas_client(service_url=clean_service_url(service), request=request)
        username, attributes, _pgtiou = client.verify_ticket(ticket)
        if not username:
            return None
        user = resolve_cas_identity(username, attributes)
        if user is None or not self.user_can_authenticate(user):
            return None
        return user
