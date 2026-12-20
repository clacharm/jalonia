from __future__ import annotations

import uuid
from typing import Any, cast

from django.db.models import QuerySet
from drf_spectacular.types import OpenApiTypes
from drf_spectacular.utils import OpenApiParameter, extend_schema, extend_schema_view
from rest_framework import mixins
from rest_framework.decorators import action
from rest_framework.exceptions import NotFound
from rest_framework.request import Request
from rest_framework.response import Response

from apps.authz.api import ScopedModelViewSet, ScopedViewSet
from apps.authz.scoping import scope_queryset
from apps.core.models import Department, User
from apps.situations.models import Situation

from .access import author_departments
from .models import Grid, GridVersion
from .serializers import GridSerializer, GridVersionSerializer
from .services import ensure_default_grid, new_version, publish, version_in_effect


@extend_schema_view(
    list=extend_schema(
        parameters=[
            OpenApiParameter("department", OpenApiTypes.UUID, description="Département"),
            OpenApiParameter("situation", OpenApiTypes.UUID, description="Grilles dérivées pour cette SAÉ"),
            OpenApiParameter(
                "kind", str, enum=["department", "situation"], description="Grilles du département, ou de SAÉ"
            ),
        ]
    )
)
class GridViewSet(ScopedModelViewSet):
    """Grilles d'évaluation : celles du département et celles dérivées pour une SAÉ, avec l'historique des versions."""

    lookup_field = "uuid"
    serializer_class = GridSerializer
    pagination_class = None  # quelques grilles par département
    http_method_names = ["get", "post", "patch", "delete", "head", "options"]

    def base_queryset(self) -> QuerySet[Any]:
        qs = Grid.objects.select_related("situation", "author", "derived_from__grid").prefetch_related(
            "versions__created_by", "versions__published_by"
        )
        params = self.request.query_params
        for name, field in (("department", "department"), ("situation", "situation")):
            if value := params.get(name):
                try:
                    qs = qs.filter(**{field: uuid.UUID(value)})
                except ValueError:  # identifiant mal formé : aucun résultat
                    return qs.none()
        kind = params.get("kind")
        if kind in ("department", "situation"):
            qs = qs.filter(situation__isnull=kind == "department")
        return qs

    def list(self, request: Request, *args: Any, **kwargs: Any) -> Response:
        # La grille livrée avec Jalonia existe dès qu'un enseignant consulte les grilles de son département.
        for department in Department.objects.filter(pk__in=author_departments(cast(User, request.user))):
            ensure_default_grid(department)
        return super().list(request, *args, **kwargs)

    @extend_schema(request=None, responses=GridVersionSerializer)
    @action(detail=True, methods=["post"], url_path="new-version")
    def new_version(self, request: Request, uuid: str) -> Response:
        """Un brouillon de nouvelle version, recopié de la dernière : la version publiée, elle, ne change plus."""
        grid = self.get_object()  # droit de modifier la grille vérifié ici (requête d'écriture)
        version = new_version(grid, cast(User, request.user))
        return Response(GridVersionSerializer(version, context=self.get_serializer_context()).data, status=201)


class GridVersionViewSet(
    ScopedViewSet,  # en premier : contrôle des droits
    mixins.RetrieveModelMixin,
    mixins.UpdateModelMixin,
    mixins.DestroyModelMixin,
):
    """Une version de grille : on la lit (historique) ; un brouillon se modifie, se publie ou s'abandonne."""

    lookup_field = "uuid"
    serializer_class = GridVersionSerializer
    http_method_names = ["get", "post", "patch", "delete", "head", "options"]

    def base_queryset(self) -> QuerySet[Any]:
        return GridVersion.objects.select_related("grid__department", "created_by", "published_by")

    @extend_schema(
        parameters=[OpenApiParameter("situation", OpenApiTypes.UUID, required=True, description="SAÉ")],
        responses=GridVersionSerializer,
    )
    @action(detail=False, methods=["get"], url_path="in-effect")
    def in_effect(self, request: Request) -> Response:
        """Grille en vigueur pour une SAÉ : celle qu'une nouvelle évaluation utilisera."""
        situations = scope_queryset(request.user, Situation.objects.select_related("department"))
        try:
            situation = situations.get(pk=uuid.UUID(request.query_params.get("situation", "")))
        except (ValueError, Situation.DoesNotExist) as error:
            raise NotFound("SAÉ introuvable.") from error
        version = version_in_effect(situation.department, situation)
        if not self.get_queryset().filter(pk=version.pk).exists():
            raise NotFound("Grille introuvable.")
        return Response(GridVersionSerializer(version, context=self.get_serializer_context()).data)

    @extend_schema(request=None, responses=GridVersionSerializer)
    @action(detail=True, methods=["post"])
    def publish(self, request: Request, uuid: str) -> Response:
        """Publier fige la version : elle ne changera plus, et pourra servir aux évaluations."""
        version = self.get_object()  # un brouillon que l'utilisateur peut modifier (requête d'écriture)
        published = publish(version, cast(User, request.user))
        return Response(GridVersionSerializer(published, context=self.get_serializer_context()).data)
