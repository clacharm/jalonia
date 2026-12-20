"""Vie d'une grille : la grille par défaut, la publication (qui fige), la nouvelle version (un brouillon recopié)."""

from __future__ import annotations

from django.db import IntegrityError, transaction
from django.utils import timezone
from rest_framework.exceptions import ValidationError

from apps.core.models import Department, User
from apps.organization.models import Semester
from apps.referentials.models import LearningOutcome
from apps.situations.models import Situation

from . import default
from .content import clean_content
from .models import Grid, GridVersion

EMPTY: dict[str, list[object]] = {"criteria": [], "dimensions": [], "observables": []}


def outcome_codes(department: Department) -> set[str]:
    """Codes des AC des référentiels du département : les seuls qu'un critère observable peut viser."""
    programmes = Semester.objects.filter(department=department).values("programme")
    return set(
        LearningOutcome.objects.filter(level__competence__programme__in=programmes).values_list("code", flat=True)
    )


def ensure_default_grid(department: Department) -> Grid:
    """La grille livrée avec Jalonia, créée à la première consultation, en version 1 publiée."""
    existing = Grid.objects.filter(department=department, is_default=True).first()
    if existing is not None:
        return existing
    try:
        with transaction.atomic():
            grid = Grid.objects.create(
                department=department, title=default.TITLE, description=default.DESCRIPTION, is_default=True
            )
            GridVersion.objects.create(
                grid=grid,
                number=1,
                content=clean_content(default.CONTENT),
                note=default.NOTE,
                published_at=timezone.now(),
            )
            return grid
    except IntegrityError:  # pragma: no cover - deux premières consultations simultanées
        return Grid.objects.get(department=department, is_default=True)


def first_version(grid: Grid, user: User, source: GridVersion | None) -> GridVersion:
    """Le brouillon de la version 1 : recopié de la version source, ou vide."""
    content = source.content if source is not None else EMPTY
    note = f"Dérivée de « {source.grid.title} », version {source.number}." if source is not None else ""
    return GridVersion.objects.create(grid=grid, number=1, content=content, note=note, created_by=user)


@transaction.atomic
def publish(version: GridVersion, user: User) -> GridVersion:
    version = GridVersion.objects.select_for_update().select_related("grid__department").get(pk=version.pk)
    content = clean_content(version.content, outcome_codes(version.grid.department))
    if not (content["criteria"] or content["dimensions"] or content["observables"]):
        raise ValidationError("Une grille vide ne se publie pas : ajoutez au moins un critère.")
    version.content = content
    version.published_at = timezone.now()
    version.published_by = user
    version.save(update_fields=["content", "published_at", "published_by", "updated_at"])
    return version


@transaction.atomic
def new_version(grid: Grid, user: User) -> GridVersion:
    """Un brouillon recopié de la dernière version publiée ; une seule version en brouillon à la fois."""
    grid = Grid.objects.select_for_update().get(pk=grid.pk)
    if grid.versions.filter(published_at__isnull=True).exists():
        raise ValidationError("Un brouillon de nouvelle version existe déjà : terminez-le ou abandonnez-le.")
    latest = grid.versions.order_by("-number")[0]  # une grille naît avec sa version 1
    return GridVersion.objects.create(grid=grid, number=latest.number + 1, content=latest.content, created_by=user)


def version_in_effect(department: Department, situation: Situation | None = None) -> GridVersion:
    """Grille en vigueur : la dernière version publiée d'une grille dérivée pour la SAÉ, sinon celle de la grille par
    défaut du département (créée au besoin)."""
    if situation is not None:
        own = (
            GridVersion.objects.filter(grid__situation=situation, published_at__isnull=False)
            .select_related("grid")
            .order_by("-published_at")
            .first()
        )
        if own is not None:
            return own
    grid = ensure_default_grid(department)
    return grid.versions.filter(published_at__isnull=False).order_by("-number")[0]
