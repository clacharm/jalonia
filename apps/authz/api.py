"""Vues de base de l'API : toute donnée servie passe par un filtre de périmètre."""

from __future__ import annotations

from typing import Any, final

from django.db import transaction
from django.db.models import Model, QuerySet
from rest_framework import mixins, viewsets
from rest_framework.exceptions import PermissionDenied
from rest_framework.permissions import SAFE_METHODS, BasePermission, IsAuthenticated
from rest_framework.request import Request
from rest_framework.serializers import BaseSerializer

from .scoping import scope_queryset

# Vues de /api/v1/ dispensées de ScopedViewSet, avec leur justification.
UNSCOPED_VIEWS_ALLOWED: dict[str, str] = {
    "apps.core.views.HealthView": "santé de l'API, anonyme, ne sert aucune donnée",
    "apps.core.api.MeView": "ne sert que l'utilisateur connecté lui-même",
    "apps.traces.api.FileView": "accès vérifié fichier par fichier par can_read_file (référents de fichiers)",
    "apps.traces.api.ThumbnailView": "accès vérifié fichier par fichier par can_read_file (référents de fichiers)",
    "apps.organization.api.StudentImportView": "ne sert aucun modèle ; réservée au directeur des études du département",
    "apps.organization.api.StudentImportTemplateView": "modèle vide à remplir ; réservé au directeur des études",
    "apps.organization.api.MyGroupsView": "ne sert que les groupes suivis par l'utilisateur connecté lui-même",
    "apps.presentation.public.SharedPresentationView": "lien de partage : accès par jeton haché (sharing.active_link)",
    "apps.presentation.public.SharedFileView": "lien de partage : fichiers montrés du portfolio du jeton seulement",
    "apps.presentation.public.SharedThumbnailView": "lien de partage : vignettes des fichiers montrés seulement",
    "apps.presentation.public.SharedExportView": "lien de partage : export du portfolio du jeton seulement",
    "apps.finals.api.JuryGradeView": "réglage du département (aucun modèle) ; écriture réservée au directeur des études",
}


def permission_name(model: type[Model], action: str) -> str:
    """Nom de permission django-rules : ``<app>.<action>_<modèle>``."""
    return f"{model._meta.app_label}.{action}_{model._meta.model_name}"


class ScopedPermission(BasePermission):
    """Écritures soumises aux règles django-rules de l'objet (``change_…``, ``delete_…``, ``add_…``)."""

    def has_object_permission(self, request: Request, view: Any, obj: Model) -> bool:
        if request.method in SAFE_METHODS:
            return True  # la lecture est déjà bornée par le périmètre
        action = "delete" if request.method == "DELETE" else "change"
        return bool(request.user.has_perm(permission_name(type(obj), action), obj))


class ScopedViewSet(viewsets.GenericViewSet):
    """Base de toute vue de l'API qui sert un modèle.

    Les sous-classes définissent ``base_queryset()`` ; ``get_queryset()`` applique
    toujours le périmètre et ne peut pas être redéfini. Un objet hors périmètre
    renvoie donc 404, sans révéler qu'il existe.
    """

    permission_classes = [IsAuthenticated, ScopedPermission]

    def __init_subclass__(cls, **kwargs: Any) -> None:
        super().__init_subclass__(**kwargs)
        if "get_queryset" in cls.__dict__:
            raise TypeError(f"{cls.__name__} ne doit pas redéfinir get_queryset : définir base_queryset.")
        # Les contrôles de création et de modification ne doivent pas être masqués
        # (ex. un mixin DRF placé avant ScopedViewSet).
        if cls.perform_create is not ScopedViewSet.perform_create:
            raise TypeError(f"{cls.__name__} masque le contrôle de création : placer ScopedViewSet en premier.")
        if cls.perform_update is not ScopedViewSet.perform_update:
            raise TypeError(f"{cls.__name__} masque le contrôle de modification : placer ScopedViewSet en premier.")

    def base_queryset(self) -> QuerySet[Any]:
        raise NotImplementedError("Définir base_queryset() dans la vue.")

    @final
    def get_queryset(self) -> QuerySet[Any]:
        return scope_queryset(self.request.user, self.base_queryset())

    def perform_create(self, serializer: BaseSerializer[Any]) -> None:
        # On crée, puis on vérifie la règle sur l'objet réel ; un refus annule tout.
        with transaction.atomic():
            instance = serializer.save()
            if not self.request.user.has_perm(permission_name(type(instance), "add"), instance):
                raise PermissionDenied("Vous ne pouvez pas créer cet objet ici.")

    def perform_update(self, serializer: BaseSerializer[Any]) -> None:
        # La règle a été vérifiée sur l'objet d'origine ; on la revérifie sur l'objet modifié,
        # pour qu'une modification ne le déplace pas hors du périmètre de l'utilisateur.
        with transaction.atomic():
            instance = serializer.save()
            if not self.request.user.has_perm(permission_name(type(instance), "change"), instance):
                raise PermissionDenied("Vous ne pouvez pas placer cet objet ici.")


class ScopedModelViewSet(
    ScopedViewSet,  # en premier : son perform_create (contrôle des droits) doit l'emporter
    mixins.ListModelMixin,
    mixins.RetrieveModelMixin,
    mixins.CreateModelMixin,
    mixins.UpdateModelMixin,
    mixins.DestroyModelMixin,
):
    """``ScopedViewSet`` avec les cinq actions habituelles."""
