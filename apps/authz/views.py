"""Connexion et déconnexion par le CAS."""

from __future__ import annotations

from django.core.exceptions import PermissionDenied
from django.http import HttpRequest, HttpResponse
from django.shortcuts import render
from django.utils.http import url_has_allowed_host_and_scheme
from django_cas_ng import views as cas_views


def safe_next(request: HttpRequest, value: str | None) -> str:
    """Chemin de retour après connexion : seulement un chemin local, sinon ``/``."""
    if (
        value
        and value.startswith("/")
        and not value.startswith("//")
        and url_has_allowed_host_and_scheme(
            value, allowed_hosts={request.get_host()}, require_https=request.is_secure()
        )
    ):
        return value
    return "/"


class LoginView(cas_views.LoginView):
    """Redirige vers le CAS, puis, au retour avec un ticket, ouvre la session.

    Le CAS renvoie sur cette même URL : elle sert aussi de « callback ».
    """

    def get(self, request: HttpRequest) -> HttpResponse:
        params = request.GET.copy()
        params["next"] = safe_next(request, params.get("next"))
        # django-cas-ng lit « next » dans request.GET : on lui passe la valeur assainie.
        request.GET = params  # type: ignore[assignment]
        try:
            return super().get(request)
        except PermissionDenied:
            return render(request, "authz/compte_non_ouvert.html", status=403)


class LogoutView(cas_views.LogoutView):
    """Ferme la session Jalonia, puis la session CAS."""
