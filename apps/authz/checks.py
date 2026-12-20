"""Vérifications au démarrage."""

from __future__ import annotations

from typing import Any

from django.conf import settings
from django.core.checks import Error, register


@register()
def dev_login_only_in_debug(app_configs: Any, **kwargs: Any) -> list[Error]:
    if getattr(settings, "JALONIA_DEV_LOGIN", False) and not settings.DEBUG:
        return [
            Error(
                "JALONIA_DEV_LOGIN est activé alors que DEBUG est faux.",
                hint="« Se connecter en tant que » est réservé au développement : désactivez JALONIA_DEV_LOGIN.",
                id="jalonia.E001",
            )
        ]
    return []
