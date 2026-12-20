"""Modèles de base : utilisateur et département."""

from __future__ import annotations

import uuid

from django.contrib.auth.models import AbstractUser
from django.db import models


class User(AbstractUser):
    """Utilisateur de Jalonia.

    ``username`` est l'identifiant CAS. Les comptes ne sont jamais créés à la
    connexion : ils viennent de ScoDoc, d'un import CSV ou d'un administrateur.
    """

    uuid = models.UUIDField(default=uuid.uuid4, unique=True, editable=False)
    # Code NIP de l'étudiant (vide pour le personnel). Jamais exposé par l'API.
    student_number = models.CharField("numéro étudiant", max_length=20, null=True, blank=True, unique=True)

    class Meta:
        verbose_name = "utilisateur"
        verbose_name_plural = "utilisateurs"

    @property
    def is_student(self) -> bool:
        return self.student_number is not None


class Department(models.Model):
    """Département d'IUT (ex. GEII). Une instance de Jalonia peut en héberger plusieurs."""

    uuid = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    code = models.CharField(max_length=20, unique=True)
    name = models.CharField("nom", max_length=200)
    # Réglages du département (barème, axes d'amélioration…), validés par un schéma (J3+).
    settings = models.JSONField("réglages", default=dict, blank=True)

    class Meta:
        verbose_name = "département"
        ordering = ["code"]

    def __str__(self) -> str:
        return self.code
