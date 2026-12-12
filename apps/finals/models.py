"""PAÉ final : un document global par étudiant, une partie par compétence demandée, remis avant une échéance.

La demande peut ne porter que sur une partie des compétences (1/4, 2/4, 3/4…). Un étudiant en retard peut être
débloqué : il reçoit sa propre échéance, et un PAÉ déjà remis redevient modifiable.
"""

from __future__ import annotations

import uuid
from datetime import datetime

from django.conf import settings
from django.db import models
from django.utils import timezone

from apps.pae.models import Level
from apps.referentials.models import Competence


class Template(models.TextChoices):
    """Trame de sortie : la même matière (les blocs), mise en forme autrement."""

    GUIDED = "guided", "Document guidé"
    FREE = "free", "Document libre"


class FinalRequest(models.Model):
    """Demande de PAÉ final faite à un semestre : les compétences demandées et l'échéance."""

    class Templates(models.TextChoices):
        GUIDED = "guided", "Document guidé imposé"
        FREE = "free", "Document libre imposé"
        CHOICE = "choice", "Au choix de l'étudiant"

    uuid = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    department = models.ForeignKey("core.Department", on_delete=models.PROTECT, related_name="final_requests")
    semester = models.ForeignKey("organization.Semester", on_delete=models.PROTECT, related_name="final_requests")
    title = models.CharField("titre", max_length=120, default="PAÉ final")
    instructions = models.TextField("consignes", blank=True, max_length=5000)
    competences = models.ManyToManyField(
        Competence, related_name="final_requests", verbose_name="compétences demandées"
    )
    due_at = models.DateTimeField("échéance")
    templates = models.CharField("trames", max_length=10, choices=Templates.choices, default=Templates.GUIDED)
    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True, related_name="+"
    )
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        verbose_name = "demande de PAÉ final"
        verbose_name_plural = "demandes de PAÉ final"
        ordering = ["-due_at"]

    def __str__(self) -> str:
        return f"{self.title} · {self.semester}"


class Jury(models.Model):
    """Jury d'une demande de PAÉ final : ses membres (rôle ``jury_member`` de périmètre ``jury``) évaluent
    les PAÉ finaux qui lui sont affectés, tels que remis."""

    uuid = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    department = models.ForeignKey("core.Department", on_delete=models.PROTECT, related_name="juries")
    request = models.ForeignKey(FinalRequest, on_delete=models.CASCADE, related_name="juries", verbose_name="demande")
    name = models.CharField("nom", max_length=120)
    deadline = models.DateField("à évaluer avant le", null=True, blank=True)
    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True, related_name="+"
    )
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        verbose_name = "jury"
        verbose_name_plural = "jurys"
        ordering = ["name"]
        constraints = [models.UniqueConstraint(fields=["request", "name"], name="finals_jury_name_per_request")]

    def __str__(self) -> str:
        return f"{self.name} · {self.request}"


class FinalPortfolio(models.Model):
    """PAÉ final d'un étudiant pour une demande."""

    class State(models.TextChoices):
        DRAFT = "draft", "En cours"
        SUBMITTED = "submitted", "Remis"

    uuid = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    request = models.ForeignKey(FinalRequest, on_delete=models.CASCADE, related_name="finals", verbose_name="demande")
    student = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="finals")
    state = models.CharField("état", max_length=10, choices=State.choices, default=State.DRAFT)
    template = models.CharField("trame", max_length=10, choices=Template.choices, default=Template.GUIDED)
    submitted_at = models.DateTimeField("remis le", null=True, blank=True)
    extended_until = models.DateTimeField(
        "débloqué jusqu'au", null=True, blank=True, help_text="Échéance propre à l'étudiant, après un déblocage."
    )
    jury = models.ForeignKey(Jury, on_delete=models.SET_NULL, null=True, blank=True, related_name="finals")
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        verbose_name = "PAÉ final"
        verbose_name_plural = "PAÉ finaux"
        constraints = [models.UniqueConstraint(fields=["request", "student"], name="finals_one_per_request")]

    def __str__(self) -> str:
        return f"{self.student} · {self.request}"

    @property
    def deadline(self) -> datetime:
        """Échéance qui vaut pour l'étudiant : celle de la demande, ou plus tard après un déblocage."""
        if self.extended_until and self.extended_until > self.request.due_at:
            return self.extended_until
        return self.request.due_at

    @property
    def is_open(self) -> bool:
        """Modifiable : pas encore remis, et l'échéance n'est pas passée."""
        return self.state == self.State.DRAFT and timezone.now() <= self.deadline


class FinalPart(models.Model):
    """Partie du document consacrée à une compétence demandée."""

    final = models.ForeignKey(FinalPortfolio, on_delete=models.CASCADE, related_name="parts")
    competence = models.ForeignKey(Competence, on_delete=models.PROTECT, related_name="+")
    order = models.PositiveSmallIntegerField("ordre", default=0)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        verbose_name = "partie du PAÉ final"
        ordering = ["order"]
        constraints = [models.UniqueConstraint(fields=["final", "competence"], name="finals_one_part_per_competence")]

    def __str__(self) -> str:
        return f"{self.final} · {self.competence}"


class FinalBlock(models.Model):
    """Bloc d'une partie : titre, texte, citation, réponse à un critère, preuve, trace ou image."""

    class Kind(models.TextChoices):
        HEADING = "heading", "Titre"
        TEXT = "text", "Texte"
        QUOTE = "quote", "Citation"
        CRITERION = "criterion", "Critère"
        PROOF = "proof", "Preuve"
        TRACE = "trace", "Trace"
        IMAGE = "image", "Image"

    class Criterion(models.TextChoices):
        """Les 5 critères d'évaluation du PAÉ final (PN)."""

        RESULT = "result", "Résultat"
        APPROACH = "approach", "Démarche"
        JUSTIFICATION = "justification", "Justification"
        CRITICAL = "critical", "Retour critique"
        ADAPTATION = "adaptation", "Capacité d'adaptation"

    part = models.ForeignKey(FinalPart, on_delete=models.CASCADE, related_name="blocks")
    kind = models.CharField(max_length=10, choices=Kind.choices)
    order = models.PositiveIntegerField("ordre", default=0)
    text = models.TextField("texte", blank=True, max_length=20000)
    criterion = models.CharField("critère", max_length=15, choices=Criterion.choices, blank=True)
    proof = models.ForeignKey("pae.Proof", on_delete=models.CASCADE, null=True, blank=True, related_name="+")
    trace = models.ForeignKey("traces.Trace", on_delete=models.CASCADE, null=True, blank=True, related_name="+")
    stored_file = models.ForeignKey(
        "traces.StoredFile", on_delete=models.PROTECT, null=True, blank=True, related_name="final_blocks"
    )
    caption = models.CharField("légende", max_length=255, blank=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        verbose_name = "bloc du PAÉ final"
        ordering = ["order", "pk"]
        constraints = [
            models.UniqueConstraint(
                fields=["part", "criterion"], condition=~models.Q(criterion=""), name="finals_one_answer_per_criterion"
            )
        ]

    def __str__(self) -> str:
        return f"{self.get_kind_display()} · {self.part}"


class FinalEvent(models.Model):
    """Historique du PAÉ final : remises (avec leur instantané) et déblocages."""

    class Kind(models.TextChoices):
        SUBMITTED = "submitted", "Remis"
        UNLOCKED = "unlocked", "Débloqué"

    final = models.ForeignKey(FinalPortfolio, on_delete=models.CASCADE, related_name="events")
    kind = models.CharField(max_length=10, choices=Kind.choices)
    author = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, related_name="+")
    at = models.DateTimeField(default=timezone.now)
    until = models.DateTimeField("débloqué jusqu'au", null=True, blank=True)
    comment = models.TextField(blank=True, max_length=2000)
    snapshot = models.JSONField("instantané", default=dict, blank=True)

    class Meta:
        verbose_name = "événement du PAÉ final"
        ordering = ["at", "pk"]

    def __str__(self) -> str:
        return f"{self.get_kind_display()} · {self.final}"


class FinalAssessment(models.Model):
    """Évaluation d'une compétence du PAÉ final par son jury : commune aux membres, publiée une fois."""

    class Decision(models.TextChoices):
        ACQUIRED = "A", "A (acquis)"
        NOT_ACQUIRED = "NA", "NA (non acquis)"

    part = models.OneToOneField(FinalPart, on_delete=models.CASCADE, related_name="assessment")
    jury = models.ForeignKey(Jury, on_delete=models.SET_NULL, null=True, blank=True, related_name="assessments")
    decision = models.CharField(
        "décision", max_length=2, choices=Decision.choices, blank=True, help_text="Vide en semestre impair."
    )
    text = models.TextField("texte du jury", blank=True, max_length=10000)
    grade = models.DecimalField(
        "note", max_digits=6, decimal_places=2, null=True, blank=True, help_text="Si le département l'a activée."
    )
    published_at = models.DateTimeField("publiée le", null=True, blank=True)
    published_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True, related_name="+"
    )
    updated_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True, related_name="+"
    )
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        verbose_name = "évaluation du PAÉ final"
        verbose_name_plural = "évaluations du PAÉ final"

    def __str__(self) -> str:
        return f"Évaluation · {self.part}"

    @property
    def is_published(self) -> bool:
        return self.published_at is not None


class FinalCriterionRating(models.Model):
    """Un des 5 critères évalué par le jury : niveau et axes d'amélioration."""

    assessment = models.ForeignKey(FinalAssessment, on_delete=models.CASCADE, related_name="criteria")
    criterion = models.CharField("critère", max_length=15, choices=FinalBlock.Criterion.choices)
    level = models.CharField("niveau", max_length=12, choices=Level.choices)
    axes = models.JSONField("axes d'amélioration", default=list, blank=True)

    class Meta:
        verbose_name = "critère évalué"
        constraints = [
            models.UniqueConstraint(fields=["assessment", "criterion"], name="finals_one_rating_per_criterion")
        ]

    def __str__(self) -> str:
        return f"{self.get_criterion_display()} · {self.get_level_display()}"
