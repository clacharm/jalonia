"""Portfolio entreprise (portfolio de présentation) : des preuves validées, reformulées pour un recruteur.

Distinct du PAÉ (spécification G2) : il s'abstrait des SAÉ et présente des acquis par compétence.
"""

from __future__ import annotations

import uuid

from django.conf import settings
from django.db import models

from apps.pae.models import Proof
from apps.traces.models import TraceFile


class Template(models.TextChoices):
    """Modèle de sortie du portfolio entreprise (spécification G8)."""

    DOCUMENT = "document", "Portfolio complet"
    PROFILE = "profile", "Profil de compétences"


class PresentationPortfolio(models.Model):
    """Un portfolio entreprise de l'étudiant (ex. candidature en alternance) ; il peut en avoir plusieurs."""

    uuid = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    student = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="presentations", verbose_name="étudiant"
    )
    title = models.CharField("titre", max_length=200)
    intro = models.TextField("présentation", blank=True, max_length=5000)
    template = models.CharField("modèle", max_length=20, choices=Template.choices, default=Template.DOCUMENT)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        verbose_name = "portfolio entreprise"
        verbose_name_plural = "portfolios entreprise"
        ordering = ["-updated_at"]

    def __str__(self) -> str:
        return f"{self.title} · {self.student}"


class PresentationItem(models.Model):
    """Une preuve validée, reformulée pour un recruteur, avec les fichiers que l'étudiant choisit de montrer."""

    portfolio = models.ForeignKey(PresentationPortfolio, on_delete=models.CASCADE, related_name="items")
    proof = models.ForeignKey(Proof, on_delete=models.CASCADE, related_name="presentation_items")
    title = models.CharField("titre reformulé", max_length=200)
    text = models.TextField("texte reformulé", blank=True, max_length=10000)
    files = models.ManyToManyField(TraceFile, blank=True, related_name="presentation_items", verbose_name="fichiers")
    order = models.PositiveSmallIntegerField("ordre", default=0)

    class Meta:
        verbose_name = "élément du portfolio entreprise"
        ordering = ["order", "pk"]
        constraints = [models.UniqueConstraint(fields=["portfolio", "proof"], name="presentation_one_item_per_proof")]

    def __str__(self) -> str:
        return self.title


class PresentationComment(models.Model):
    """Commentaire de l'équipe qui suit l'étudiant (référent PAÉ, enseignant de PPP) pour l'aider à reformuler,
    sur un élément de preuve ou un élément de savoir-être.

    L'étudiant le marque traité. Jamais exporté.
    """

    item = models.ForeignKey(PresentationItem, on_delete=models.CASCADE, related_name="comments", null=True, blank=True)
    soft_skill_item = models.ForeignKey(
        "PresentationSoftSkillItem", on_delete=models.CASCADE, related_name="comments", null=True, blank=True
    )
    author = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, related_name="+")
    text = models.TextField("commentaire", max_length=5000)
    created_at = models.DateTimeField(auto_now_add=True)
    resolved_at = models.DateTimeField("traité le", null=True, blank=True)

    class Meta:
        verbose_name = "commentaire du portfolio entreprise"
        ordering = ["created_at", "pk"]
        constraints = [
            models.CheckConstraint(
                condition=models.Q(item__isnull=False, soft_skill_item__isnull=True)
                | models.Q(item__isnull=True, soft_skill_item__isnull=False),
                name="presentation_comment_one_target",
            )
        ]

    def __str__(self) -> str:
        return f"{self.author} · {self.item or self.soft_skill_item}"


class ShareLink(models.Model):
    """Lien de lecture sans compte (spécification G3). Le jeton n'est jamais stocké : seule son empreinte SHA-256."""

    uuid = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    portfolio = models.ForeignKey(PresentationPortfolio, on_delete=models.CASCADE, related_name="links")
    label = models.CharField("libellé", max_length=100, blank=True)
    template = models.CharField(
        "modèle", max_length=20, choices=Template.choices, default=Template.DOCUMENT, help_text="Fixé à la création."
    )
    token_hash = models.CharField(max_length=64, unique=True)
    expires_at = models.DateTimeField("expire le")
    revoked_at = models.DateTimeField("révoqué le", null=True, blank=True)
    views = models.PositiveIntegerField("vues", default=0)
    last_viewed_at = models.DateTimeField("dernière vue", null=True, blank=True)
    created_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, related_name="+")
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        verbose_name = "lien de partage"
        verbose_name_plural = "liens de partage"
        ordering = ["-created_at"]

    def __str__(self) -> str:
        return f"{self.label or 'Lien'} · {self.portfolio}"

    @property
    def is_active(self) -> bool:
        from django.utils import timezone

        return self.revoked_at is None and self.expires_at > timezone.now()


class SoftSkill(models.Model):
    """Savoir-être de la grille complémentaire du département (spécification G9).

    L'étudiant en étiquette ses traces ; ils ne servent qu'au portfolio entreprise, jamais à l'évaluation des AC.
    """

    uuid = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    department = models.ForeignKey("core.Department", on_delete=models.CASCADE, related_name="soft_skills")
    name = models.CharField("nom", max_length=100)
    description = models.TextField("description", blank=True, max_length=1000)
    order = models.PositiveSmallIntegerField("ordre", default=0)
    archived_at = models.DateTimeField("archivé le", null=True, blank=True)
    traces = models.ManyToManyField("traces.Trace", blank=True, related_name="soft_skills", verbose_name="traces")
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        verbose_name = "savoir-être"
        verbose_name_plural = "savoir-être"
        ordering = ["order", "name"]
        constraints = [models.UniqueConstraint(fields=["department", "name"], name="presentation_soft_skill_name")]

    def __str__(self) -> str:
        return f"{self.name} · {self.department}"


class PresentationSoftSkillItem(models.Model):
    """Une trace étiquetée d'un savoir-être, reformulée pour un recruteur (spécification G9).

    Montrée seulement tant que la trace n'est pas supprimée et porte encore ce savoir-être."""

    portfolio = models.ForeignKey(PresentationPortfolio, on_delete=models.CASCADE, related_name="soft_skill_items")
    soft_skill = models.ForeignKey(SoftSkill, on_delete=models.CASCADE, related_name="presentation_items")
    trace = models.ForeignKey("traces.Trace", on_delete=models.CASCADE, related_name="presentation_soft_skill_items")
    title = models.CharField("titre reformulé", max_length=200)
    text = models.TextField("texte reformulé", blank=True, max_length=10000)
    files = models.ManyToManyField(
        TraceFile, blank=True, related_name="presentation_soft_skill_items", verbose_name="fichiers"
    )
    order = models.PositiveSmallIntegerField("ordre", default=0)

    class Meta:
        verbose_name = "savoir-être du portfolio entreprise"
        verbose_name_plural = "savoir-être du portfolio entreprise"
        ordering = ["order", "pk"]
        constraints = [
            models.UniqueConstraint(
                fields=["portfolio", "soft_skill", "trace"], name="presentation_one_soft_skill_item_per_trace"
            )
        ]

    def __str__(self) -> str:
        return self.title
