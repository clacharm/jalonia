"""Authentification de l'API par la session Django."""

from __future__ import annotations

from rest_framework.authentication import SessionAuthentication
from rest_framework.request import Request


class SessionAuthentication401(SessionAuthentication):
    """Authentification par session qui répond 401 (et non 403) à un utilisateur non connecté.

    DRF ne renvoie 401 que si la méthode d'authentification fournit un en-tête
    ``WWW-Authenticate``. Avec ce schéma, le front distingue « non connecté »
    (401 → redirection vers le CAS) et « connecté mais non autorisé » (403).
    """

    def authenticate_header(self, request: Request) -> str:
        """Renvoie le schéma annoncé dans l'en-tête ``WWW-Authenticate``."""
        return 'Session realm="jalonia"'
