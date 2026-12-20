"""Grilles d'évaluation : une grille a des versions ; une version publiée ne change plus jamais.

Le contenu d'une version (critères, dimensions de lecture des AC, critères observables) est un document JSON validé
par ``apps.grids.content`` : une version se lit d'un bloc, telle qu'elle a servi.
"""

from __future__ import annotations

import uuid

from django.conf import settings
from django.db import models


class Grid(models.Model):
    """Grille du département, ou grille dérivée pour une SAÉ (``situation``)."""

    uuid = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    department = models.ForeignKey("core.Department", on_delete=models.CASCADE, related_name="grids")
    situation = models.ForeignKey(
        "situations.Situation",
        on_delete=models.CASCADE,
        null=True,
        blank=True,
        related_name="grids",
        verbose_name="SAÉ",
        help_text="Vide : grille du département.",
    )
    title = models.CharField("titre", max_length=200)
    description = models.TextField("description", blank=True, max_length=2000)
    author = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.PROTECT,
        null=True,
        blank=True,
        related_name="grids",
        verbose_name="auteur",
        help_text="Vide : grille livrée avec Jalonia.",
    )
    is_default = models.BooleanField("grille par défaut du département", default=False)
    derived_from = models.ForeignKey(
        "GridVersion",
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="derived_grids",
        verbose_name="dérivée de",
    )
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        verbose_name = "grille"
        ordering = ["-is_default", "situation__title", "title"]
        constraints = [
            models.UniqueConstraint(
                fields=["department"], condition=models.Q(is_default=True), name="grids_one_default_per_department"
            )
        ]

    def __str__(self) -> str:
        return self.title


class GridVersion(models.Model):
    """Version d'une grille : brouillon modifiable, puis publiée et figée à jamais."""

    uuid = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    grid = models.ForeignKey(Grid, on_delete=models.CASCADE, related_name="versions", verbose_name="grille")
    number = models.PositiveSmallIntegerField("numéro")
    content = models.JSONField("contenu", default=dict)
    note = models.TextField("ce qui change", blank=True, max_length=2000)
    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.PROTECT, null=True, blank=True, related_name="+", verbose_name="par"
    )
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    published_at = models.DateTimeField("publiée le", null=True, blank=True)
    published_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.PROTECT,
        null=True,
        blank=True,
        related_name="+",
        verbose_name="publiée par",
    )

    class Meta:
        verbose_name = "version de grille"
        verbose_name_plural = "versions de grille"
        ordering = ["grid", "number"]
        constraints = [models.UniqueConstraint(fields=["grid", "number"], name="grids_version_number_unique")]

    def __str__(self) -> str:
        return f"{self.grid} — v{self.number}"

    @property
    def is_draft(self) -> bool:
        return self.published_at is None
