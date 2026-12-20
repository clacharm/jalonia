"""« Se connecter en tant que » : essayer l'application avec n'importe quel compte, en développement seulement.

Désactivé par défaut (``JALONIA_DEV_LOGIN``) : la page répond alors 404. Réservé à un super-utilisateur,
ou à la session qu'il a ouverte au nom d'un autre compte (pour revenir au sien).
"""

from __future__ import annotations

import uuid

from django.conf import settings
from django.contrib.auth import login
from django.http import Http404, HttpRequest, HttpResponse
from django.shortcuts import redirect, render
from django.views import View

from apps.core.models import User

SESSION_KEY = "jalonia_dev_login_by"
BACKEND = "django.contrib.auth.backends.ModelBackend"


def _operator(request: HttpRequest) -> User:
    """Le super-utilisateur aux commandes, ou 404."""
    if not settings.JALONIA_DEV_LOGIN or not request.user.is_authenticated:
        raise Http404
    if request.user.is_superuser:
        return request.user
    operator_pk = request.session.get(SESSION_KEY)
    operator = User.objects.filter(pk=operator_pk, is_superuser=True, is_active=True).first() if operator_pk else None
    if operator is None:
        raise Http404
    return operator


def _switch(request: HttpRequest, target: User, operator: User) -> None:
    login(request, target, backend=BACKEND)  # nouvelle session : l'ancienne est vidée
    if target.pk != operator.pk:
        request.session[SESSION_KEY] = operator.pk


class DevLoginView(View):
    def get(self, request: HttpRequest) -> HttpResponse:
        operator = _operator(request)
        users = User.objects.filter(is_active=True).order_by("last_name", "first_name")
        context = {
            "operator": operator,
            "current": request.user,
            "staff": users.filter(student_number__isnull=True),
            "students": users.filter(student_number__isnull=False),
        }
        return render(request, "authz/dev_login.html", context)

    def post(self, request: HttpRequest) -> HttpResponse:
        operator = _operator(request)
        try:
            target = User.objects.get(uuid=uuid.UUID(request.POST.get("user", "")), is_active=True)
        except (ValueError, User.DoesNotExist):
            raise Http404 from None
        _switch(request, target, operator)
        return redirect("/")
