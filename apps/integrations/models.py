"""Connecteurs vers les systèmes de l'établissement (ScoDoc 9) et journal de leurs synchronisations.

Aucun identifiant de connexion n'est stocké ici : ``secret_ref`` nomme les variables d'environnement
``<REF>_USERNAME`` et ``<REF>_PASSWORD`` qui les portent.
"""

from __future__ import annotations

import os
import re
import uuid

from django.conf import settings
from django.core.exceptions import ValidationError
from django.db import models

from apps.core.models import Department

SECRET_REF_RE = re.compile(r"^[A-Z][A-Z0-9_]{1,63}$")


def validate_secret_ref(value: str) -> None:
    if not SECRET_REF_RE.fullmatch(value):
        raise ValidationError("Préfixe de variables d'environnement : majuscules, chiffres et _ (ex. SCODOC_GEII).")


def validate_track_map(value: object) -> None:
    if not isinstance(value, dict) or not all(isinstance(k, str) and isinstance(v, str) for k, v in value.items()):
        raise ValidationError('Correspondance attendue : {"code ScoDoc": "code Jalonia"}, par exemple {"AII": "ARI"}.')


class Connector(models.Model):
    class Kind(models.TextChoices):
        SCODOC = "scodoc", "ScoDoc 9"

    uuid = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    department = models.ForeignKey(Department, on_delete=models.PROTECT, related_name="connectors")
    kind = models.CharField("type", max_length=10, choices=Kind.choices, default=Kind.SCODOC)
    base_url = models.URLField("URL de base", help_text="Par exemple https://scodoc.univ-exemple.fr/ScoDoc")
    remote_department = models.CharField(
        "département dans ScoDoc", max_length=50, help_text="Acronyme du département côté ScoDoc (ex. GEII)."
    )
    secret_ref = models.CharField(
        "préfixe des identifiants",
        max_length=64,
        validators=[validate_secret_ref],
        help_text="Les identifiants sont lus dans les variables d'environnement <PRÉFIXE>_USERNAME et "
        "<PRÉFIXE>_PASSWORD, jamais en base.",
    )
    track_map = models.JSONField(
        "correspondance des parcours",
        default=dict,
        blank=True,
        validators=[validate_track_map],
        help_text='Code de parcours ScoDoc → code Jalonia, ex. {"AII": "ARI", "EME": "EGE"}. Sans entrée, le code '
        "est repris tel quel.",
    )
    enabled = models.BooleanField("actif", default=True)

    class Meta:
        verbose_name = "connecteur"
        constraints = [models.UniqueConstraint(fields=["department", "kind"], name="integrations_connector_unique")]
        ordering = ["department__code", "kind"]

    def __str__(self) -> str:
        return f"{self.get_kind_display()} · {self.department}"

    def credentials(self) -> tuple[str, str] | None:
        """Identifiants lus dans l'environnement, ou None s'ils manquent."""
        username = os.environ.get(f"{self.secret_ref}_USERNAME", "")
        password = os.environ.get(f"{self.secret_ref}_PASSWORD", "")
        return (username, password) if username and password else None


class SyncRun(models.Model):
    class Status(models.TextChoices):
        RUNNING = "running", "En cours"
        SUCCESS = "success", "Terminée"
        FAILED = "failed", "Échec"

    uuid = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    connector = models.ForeignKey(Connector, on_delete=models.CASCADE, related_name="runs")
    triggered_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="+",
        verbose_name="lancée par",
    )
    dry_run = models.BooleanField("simulation", default=False)
    status = models.CharField("statut", max_length=10, choices=Status.choices, default=Status.RUNNING)
    started_at = models.DateTimeField("début", auto_now_add=True)
    ended_at = models.DateTimeField("fin", null=True, blank=True)
    report = models.JSONField("rapport", default=dict, blank=True)

    class Meta:
        verbose_name = "synchronisation"
        ordering = ["-started_at"]
        constraints = [
            # Une seule synchronisation en cours par connecteur.
            models.UniqueConstraint(
                fields=["connector"], condition=models.Q(status="running"), name="integrations_one_running_sync"
            )
        ]

    def __str__(self) -> str:
        return f"{self.connector} · {self.started_at:%Y-%m-%d %H:%M} · {self.get_status_display()}"
