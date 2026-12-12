from __future__ import annotations

from typing import Any

from django.db.models import QuerySet
from drf_spectacular.utils import extend_schema
from rest_framework.decorators import action
from rest_framework.request import Request
from rest_framework.response import Response

from apps.authz.api import ScopedModelViewSet

from . import services
from .models import PresentationPortfolio
from .serializers import (
    ItemRefSerializer,
    MoveItemSerializer,
    PresentationSerializer,
    ProofRefSerializer,
    UpdateItemSerializer,
)


class PresentationViewSet(ScopedModelViewSet):
    """Portfolios entreprise : l'étudiant compose les siens ; son référent PAÉ, son enseignant de PPP
    et le directeur des études les lisent."""

    lookup_field = "uuid"
    serializer_class = PresentationSerializer
    pagination_class = None
    http_method_names = ["get", "post", "patch", "delete", "head", "options"]

    def base_queryset(self) -> QuerySet[Any]:
        return PresentationPortfolio.objects.select_related("student")

    def _data(self, presentation: PresentationPortfolio) -> dict[str, Any]:
        presentation.save(update_fields=["updated_at"])
        return dict(PresentationSerializer(presentation, context=self.get_serializer_context()).data)

    def _payload(self, serializer_class: type[Any]) -> tuple[PresentationPortfolio, dict[str, Any]]:
        presentation = self.get_object()  # écriture : règle change_presentationportfolio
        payload = serializer_class(data=self.request.data)
        payload.is_valid(raise_exception=True)
        return presentation, payload.validated_data

    @extend_schema(request=ProofRefSerializer, responses=PresentationSerializer)
    @action(detail=True, methods=["post"], url_path="add-item")
    def add_item(self, request: Request, uuid: str | None = None) -> Response:
        """Ajoute une preuve validée ; son titre est repris, à reformuler pour un recruteur."""
        presentation, data = self._payload(ProofRefSerializer)
        services.add_item(presentation, data["proof"])
        return Response(self._data(presentation))

    @extend_schema(request=UpdateItemSerializer, responses=PresentationSerializer)
    @action(detail=True, methods=["post"], url_path="update-item")
    def update_item(self, request: Request, uuid: str | None = None) -> Response:
        """Titre et texte reformulés, fichiers de la preuve à montrer."""
        presentation, data = self._payload(UpdateItemSerializer)
        services.update_item(services.item_of(presentation, data["item"]), data)
        return Response(self._data(presentation))

    @extend_schema(request=MoveItemSerializer, responses=PresentationSerializer)
    @action(detail=True, methods=["post"], url_path="move-item")
    def move_item(self, request: Request, uuid: str | None = None) -> Response:
        """Déplace l'élément dans sa compétence."""
        presentation, data = self._payload(MoveItemSerializer)
        services.move_item(services.item_of(presentation, data["item"]), data["position"])
        return Response(self._data(presentation))

    @extend_schema(request=ItemRefSerializer, responses=PresentationSerializer)
    @action(detail=True, methods=["post"], url_path="remove-item")
    def remove_item(self, request: Request, uuid: str | None = None) -> Response:
        presentation, data = self._payload(ItemRefSerializer)
        services.remove_item(services.item_of(presentation, data["item"]))
        return Response(self._data(presentation))
