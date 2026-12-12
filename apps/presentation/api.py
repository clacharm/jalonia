from __future__ import annotations

from typing import Any, cast

from django.db.models import QuerySet
from django.http import HttpResponse
from drf_spectacular.types import OpenApiTypes
from drf_spectacular.utils import OpenApiParameter, extend_schema
from rest_framework.decorators import action
from rest_framework.exceptions import ValidationError
from rest_framework.permissions import IsAuthenticated
from rest_framework.request import Request
from rest_framework.response import Response

from apps.authz.api import ScopedModelViewSet, ScopedViewSet
from apps.core.models import User
from apps.pae.pdf import PdfUnavailable
from apps.traces.models import Trace

from . import services, sharing, soft_skills
from .export import FORMATS, render_presentation
from .models import PresentationPortfolio, SoftSkill, Template
from .serializers import (
    CommentRefSerializer,
    CommentSerializer,
    CreatedShareLinkSerializer,
    ItemRefSerializer,
    LinkRefSerializer,
    MoveItemSerializer,
    PresentationSerializer,
    ProofRefSerializer,
    ShareSerializer,
    SoftSkillSerializer,
    SoftSkillTraceRefSerializer,
    TagSoftSkillsSerializer,
    TraceSoftSkillsSerializer,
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
        return PresentationPortfolio.objects.select_related("student").prefetch_related("links")

    def _data(self, presentation: PresentationPortfolio, touch: bool = True) -> dict[str, Any]:
        if touch:
            presentation.save(update_fields=["updated_at"])
        fresh = self.base_queryset().get(pk=presentation.pk)  # sans les relations préchargées avant l'action
        return dict(PresentationSerializer(fresh, context=self.get_serializer_context()).data)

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

    @extend_schema(request=SoftSkillTraceRefSerializer, responses=PresentationSerializer)
    @action(detail=True, methods=["post"], url_path="add-soft-skill-item")
    def add_soft_skill_item(self, request: Request, uuid: str | None = None) -> Response:
        """Montre une de ses traces étiquetées pour ce savoir-être ; son titre est repris, à reformuler."""
        presentation, data = self._payload(SoftSkillTraceRefSerializer)
        soft_skills.add_item(presentation, data["soft_skill"], data["trace"])
        return Response(self._data(presentation))

    @extend_schema(request=UpdateItemSerializer, responses=PresentationSerializer)
    @action(detail=True, methods=["post"], url_path="update-soft-skill-item")
    def update_soft_skill_item(self, request: Request, uuid: str | None = None) -> Response:
        """Titre et texte reformulés, fichiers de la trace à montrer."""
        presentation, data = self._payload(UpdateItemSerializer)
        soft_skills.update_item(soft_skills.item_of(presentation, data["item"]), data)
        return Response(self._data(presentation))

    @extend_schema(request=MoveItemSerializer, responses=PresentationSerializer)
    @action(detail=True, methods=["post"], url_path="move-soft-skill-item")
    def move_soft_skill_item(self, request: Request, uuid: str | None = None) -> Response:
        """Déplace l'élément dans son savoir-être."""
        presentation, data = self._payload(MoveItemSerializer)
        soft_skills.move_item(soft_skills.item_of(presentation, data["item"]), data["position"])
        return Response(self._data(presentation))

    @extend_schema(request=ItemRefSerializer, responses=PresentationSerializer)
    @action(detail=True, methods=["post"], url_path="remove-soft-skill-item")
    def remove_soft_skill_item(self, request: Request, uuid: str | None = None) -> Response:
        presentation, data = self._payload(ItemRefSerializer)
        soft_skills.remove_item(soft_skills.item_of(presentation, data["item"]))
        return Response(self._data(presentation))

    @extend_schema(request=ShareSerializer, responses={201: CreatedShareLinkSerializer})
    @action(detail=True, methods=["post"])
    def share(self, request: Request, uuid: str | None = None) -> Response:
        """Crée un lien de lecture sans compte ; son jeton n'est montré qu'ici, une seule fois."""
        presentation, data = self._payload(ShareSerializer)
        user = cast(User, request.user)
        link, token = sharing.create_link(presentation, user, data["label"], data["days"], data.get("template"))
        link.token = token  # type: ignore[attr-defined]
        return Response(CreatedShareLinkSerializer(link).data, status=201)

    @extend_schema(request=LinkRefSerializer, responses=PresentationSerializer)
    @action(detail=True, methods=["post"], url_path="revoke-link")
    def revoke_link(self, request: Request, uuid: str | None = None) -> Response:
        presentation, data = self._payload(LinkRefSerializer)
        sharing.revoke_link(presentation, data["link"])
        return Response(self._data(presentation, touch=False))

    # Le lecteur de l'équipe n'écrit pas le portfolio : la règle d'écriture ne s'applique pas,
    # le service vérifie qu'il n'est pas l'étudiant (le périmètre a déjà filtré le portfolio).
    @extend_schema(request=CommentSerializer, responses=PresentationSerializer)
    @action(detail=True, methods=["post"], permission_classes=[IsAuthenticated])
    def comment(self, request: Request, uuid: str | None = None) -> Response:
        """Commentaire de l'équipe sur un élément de preuve ou de savoir-être, pour aider l'étudiant à reformuler."""
        presentation, data = self._payload(CommentSerializer)
        item: Any = (
            services.item_of(presentation, data["item"])
            if "item" in data
            else soft_skills.item_of(presentation, data["soft_skill_item"])
        )
        services.add_comment(presentation, item, cast(User, request.user), data["text"])
        return Response(self._data(presentation, touch=False))

    @extend_schema(request=CommentRefSerializer, responses=PresentationSerializer)
    @action(detail=True, methods=["post"], url_path="resolve-comment")
    def resolve_comment(self, request: Request, uuid: str | None = None) -> Response:
        """L'étudiant marque un commentaire comme traité."""
        presentation, data = self._payload(CommentRefSerializer)
        services.resolve_comment(presentation, data["comment"])
        return Response(self._data(presentation, touch=False))

    @extend_schema(
        parameters=[
            OpenApiParameter("as", str, enum=[*FORMATS], default="html", description="Format : html, markdown ou pdf"),
            OpenApiParameter(
                "template", str, enum=Template.values, description="Modèle : par défaut celui du portfolio"
            ),
        ],
        responses={
            (200, "text/html"): OpenApiTypes.STR,
            (200, "text/markdown"): OpenApiTypes.STR,
            (200, "application/pdf"): OpenApiTypes.BINARY,
            (503, "application/json"): OpenApiTypes.OBJECT,
        },
    )
    @action(detail=True, methods=["get"])
    def export(self, request: Request, uuid: str | None = None) -> HttpResponse | Response:
        """Le portfolio entreprise pour un recruteur : sans AC, SAÉ ni commentaire ; savoir-être montrés compris."""
        kind = request.query_params.get("as", "html")
        if kind not in FORMATS:
            raise ValidationError({"as": f"Format inconnu : choisir parmi {', '.join(FORMATS)}."})
        template = request.query_params.get("template")
        if template is not None and template not in Template.values:
            raise ValidationError({"template": f"Modèle inconnu : choisir parmi {', '.join(Template.values)}."})
        data = self._data(self.get_object(), touch=False)
        try:
            content, content_type, filename = render_presentation(data, kind, template or data["template"])
        except PdfUnavailable as error:
            return Response({"detail": str(error)}, status=503)
        response = HttpResponse(content, content_type=content_type)
        response["Content-Disposition"] = f'attachment; filename="{filename}"'
        response["X-Content-Type-Options"] = "nosniff"
        return response


class SoftSkillViewSet(ScopedModelViewSet):
    """Grille de savoir-être du département : tenue par le directeur des études, lue par le département.
    Pas de suppression : on archive."""

    lookup_field = "uuid"
    serializer_class = SoftSkillSerializer
    pagination_class = None
    http_method_names = ["get", "post", "patch", "head", "options"]

    @extend_schema(
        parameters=[
            OpenApiParameter("department", str, description="Code du département"),
            OpenApiParameter("archived", bool, description="Inclure les savoir-être archivés"),
        ]
    )
    def list(self, request: Request, *args: Any, **kwargs: Any) -> Response:
        return super().list(request, *args, **kwargs)

    def base_queryset(self) -> QuerySet[Any]:
        qs = SoftSkill.objects.select_related("department")
        params = self.request.query_params
        if code := params.get("department"):
            qs = qs.filter(department__code=code)
        if self.action == "list" and params.get("archived") != "true":
            qs = qs.filter(archived_at__isnull=True)
        return qs.order_by("department__code", "order", "name")


class TraceSoftSkillViewSet(ScopedViewSet):
    """Savoir-être d'une trace : lus par qui lit la trace, posés par son propriétaire (règle ``change_trace``)."""

    lookup_field = "uuid"
    serializer_class = TraceSoftSkillsSerializer

    def base_queryset(self) -> QuerySet[Any]:
        return Trace.objects.select_related("situation").prefetch_related("soft_skills")

    def _data(self, trace: Trace) -> dict[str, Any]:
        tagged = trace.soft_skills.order_by("order", "name")
        data = {"soft_skills": tagged, "available": soft_skills.available_for(trace)}
        return dict(TraceSoftSkillsSerializer(data).data)

    def retrieve(self, request: Request, uuid: str | None = None) -> Response:
        return Response(self._data(self.get_object()))

    @extend_schema(request=TagSoftSkillsSerializer, responses=TraceSoftSkillsSerializer)
    def update(self, request: Request, uuid: str | None = None) -> Response:
        trace = self.get_object()  # PUT : règle traces.change_trace (propriétaire)
        payload = TagSoftSkillsSerializer(data=request.data)
        payload.is_valid(raise_exception=True)
        soft_skills.tag(trace, payload.validated_data["soft_skills"])
        return Response(self._data(trace))
