"""API publique du lien de partage : sans session, débit limité, ne sert que le portfolio du lien.

Vues inscrites dans ``UNSCOPED_VIEWS_ALLOWED`` : l'accès est vérifié par le jeton (``sharing.active_link``).
"""

from __future__ import annotations

from typing import Any

from django.http import HttpResponse, HttpResponseBase
from drf_spectacular.types import OpenApiTypes
from drf_spectacular.utils import OpenApiParameter, extend_schema
from rest_framework import serializers
from rest_framework.exceptions import ValidationError
from rest_framework.permissions import AllowAny
from rest_framework.request import Request
from rest_framework.response import Response
from rest_framework.throttling import ScopedRateThrottle
from rest_framework.views import APIView

from apps.pae.pdf import PdfUnavailable
from apps.traces.api import protected_response
from apps.traces.services.images import ImageRejected
from apps.traces.tasks import THUMBNAIL_SIZES, ensure_thumbnail

from . import sharing
from .export import FORMATS, render_presentation
from .models import ShareLink, Template
from .serializers import PresentationSerializer

PUBLIC_HEADERS = {
    "Cache-Control": "no-store",
    "Referrer-Policy": "no-referrer",
    "X-Robots-Tag": "noindex, nofollow",
    "X-Content-Type-Options": "nosniff",
}


def _public(response: HttpResponseBase) -> HttpResponseBase:
    for header, value in PUBLIC_HEADERS.items():
        response[header] = value
    return response


def _data(link: ShareLink) -> dict[str, Any]:
    return dict(PresentationSerializer(link.portfolio).data)


class SharedFileSerializer(serializers.Serializer[dict[str, Any]]):
    sha256 = serializers.CharField()
    mime = serializers.CharField()
    caption = serializers.CharField()


class SharedItemSerializer(serializers.Serializer[dict[str, Any]]):
    title = serializers.CharField()
    text = serializers.CharField()
    files = SharedFileSerializer(many=True)


class SharedCompetenceSerializer(serializers.Serializer[dict[str, Any]]):
    name = serializers.CharField()
    items = SharedItemSerializer(many=True)


class SharedSoftSkillSerializer(serializers.Serializer[dict[str, Any]]):
    name = serializers.CharField()
    description = serializers.CharField(help_text="Vide en profil de compétences.")
    items = SharedItemSerializer(many=True)


class SharedPresentationSerializer(serializers.Serializer[dict[str, Any]]):
    template = serializers.ChoiceField(
        choices=Template.choices, help_text="En profil de compétences, les éléments n'ont ni texte ni fichier."
    )
    title = serializers.CharField()
    student = serializers.CharField(help_text="Prénom et nom.")
    intro = serializers.CharField()
    expires_at = serializers.DateTimeField()
    competences = SharedCompetenceSerializer(many=True)
    soft_skills = SharedSoftSkillSerializer(many=True)


class _SharedView(APIView):
    authentication_classes: list[Any] = []  # aucune session : le jeton est la seule clé
    permission_classes = [AllowAny]
    throttle_classes = [ScopedRateThrottle]
    throttle_scope = "shared"


class SharedPresentationView(_SharedView):
    """Portfolio entreprise lu par le destinataire d'un lien de partage."""

    @extend_schema(responses=SharedPresentationSerializer)
    def get(self, request: Request, token: str) -> HttpResponseBase:
        link = sharing.active_link(token)
        sharing.count_view(link)
        document = sharing.public_document(_data(link), link)
        return _public(Response(SharedPresentationSerializer(document).data))


class SharedFileView(_SharedView):
    """Un fichier montré dans le portfolio partagé ; aucun autre."""

    @extend_schema(responses={(200, "*/*"): OpenApiTypes.BINARY})
    def get(self, request: Request, token: str, sha: str) -> HttpResponseBase:
        stored = sharing.shown_file(sharing.active_link(token), sha)
        return _public(protected_response(stored.storage_key, stored.mime, f"fichier-{sha[:12]}.{stored.extension}"))


class SharedThumbnailView(_SharedView):
    @extend_schema(responses={(200, "image/*"): OpenApiTypes.BINARY})
    def get(self, request: Request, token: str, sha: str, size: int) -> HttpResponseBase:
        stored = sharing.shown_file(sharing.active_link(token), sha)
        if size not in THUMBNAIL_SIZES or not stored.is_image:
            return _public(HttpResponse(status=404))
        try:
            thumb = ensure_thumbnail(stored, size)
        except ImageRejected:
            return _public(HttpResponse(status=404))
        mime = "image/png" if thumb.storage_key.endswith(".png") else "image/jpeg"
        ext = thumb.storage_key.rsplit(".", 1)[-1]
        return _public(protected_response(thumb.storage_key, mime, f"vignette-{sha[:12]}-{size}.{ext}"))


class SharedExportView(_SharedView):
    """Le portfolio partagé à télécharger (PDF, HTML ou Markdown), dans le modèle du lien."""

    throttle_scope = "shared_export"  # le PDF passe par Gotenberg : débit plus serré

    @extend_schema(
        parameters=[OpenApiParameter("as", str, enum=[*FORMATS], default="pdf", description="html, markdown ou pdf")],
        responses={
            (200, "application/pdf"): OpenApiTypes.BINARY,
            (200, "text/html"): OpenApiTypes.STR,
            (200, "text/markdown"): OpenApiTypes.STR,
            (503, "application/json"): OpenApiTypes.OBJECT,
        },
    )
    def get(self, request: Request, token: str) -> HttpResponseBase:
        link = sharing.active_link(token)
        kind = request.query_params.get("as", "pdf")
        if kind not in FORMATS:
            raise ValidationError({"as": f"Format inconnu : choisir parmi {', '.join(FORMATS)}."})
        try:
            content, content_type, filename = render_presentation(_data(link), kind, link.template)
        except PdfUnavailable as error:
            return _public(Response({"detail": str(error)}, status=503))
        response = HttpResponse(content, content_type=content_type)
        response["Content-Disposition"] = f'attachment; filename="{filename}"'
        return _public(response)
