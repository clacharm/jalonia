"""Lecture des fichiers protégés : droits vérifiés ici, envoi par Nginx en production."""

from __future__ import annotations

import uuid
from typing import Any, cast

from django.conf import settings
from django.db.models import Prefetch, Q, QuerySet
from django.http import FileResponse, Http404, HttpResponse, HttpResponseBase
from django.utils import timezone
from django.utils.http import content_disposition_header
from drf_spectacular.types import OpenApiTypes
from drf_spectacular.utils import OpenApiParameter, extend_schema, extend_schema_view
from rest_framework.exceptions import ValidationError
from rest_framework.parsers import JSONParser, MultiPartParser
from rest_framework.request import Request
from rest_framework.response import Response
from rest_framework.serializers import BaseSerializer
from rest_framework.views import APIView

from apps.authz.api import ScopedModelViewSet
from apps.core.models import User
from apps.traces.access import can_read_file
from apps.traces.models import StoredFile, Trace, TraceFile
from apps.traces.serializers import TraceCreateSerializer, TraceSerializer, TraceUpdateSerializer
from apps.traces.services.images import ImageRejected
from apps.traces.services.storage import protected_storage
from apps.traces.tasks import THUMBNAIL_SIZES, ensure_thumbnail


def readable_file(request: Request, sha: str) -> StoredFile:
    """Le fichier, ou 404 s'il n'existe pas ou n'est pas lisible : on ne distingue pas les deux cas."""
    stored = StoredFile.objects.filter(pk=sha).first()
    if stored is None or not can_read_file(request.user, stored):
        raise Http404
    return stored


def protected_response(storage_key: str, mime: str, filename: str) -> HttpResponseBase:
    response: HttpResponseBase
    if settings.JALONIA_SERVE_PROTECTED_DIRECTLY:
        response = FileResponse(protected_storage().open(storage_key, "rb"), content_type=mime)
    else:
        response = HttpResponse(content_type=mime)
        response["X-Accel-Redirect"] = f"{settings.PROTECTED_MEDIA_URL}{storage_key}"
    # Images affichées dans la page ; tout le reste (PDF, texte) en téléchargement.
    response["Content-Disposition"] = str(content_disposition_header(not mime.startswith("image/"), filename))
    response["X-Content-Type-Options"] = "nosniff"
    response["Cache-Control"] = "private, max-age=3600"
    return response


class FileView(APIView):
    """Contenu d'un fichier stocké."""

    @extend_schema(responses={(200, "*/*"): OpenApiTypes.BINARY})
    def get(self, request: Request, sha: str) -> HttpResponseBase:
        stored = readable_file(request, sha)
        # Nom neutre : le nom d'origine d'un autre utilisateur n'est jamais révélé.
        return protected_response(stored.storage_key, stored.mime, f"fichier-{sha[:12]}.{stored.extension}")


class ThumbnailView(APIView):
    """Vignette d'une image (320 ou 1024 px), produite à la demande si besoin."""

    @extend_schema(responses={(200, "image/*"): OpenApiTypes.BINARY})
    def get(self, request: Request, sha: str, size: int) -> HttpResponseBase:
        stored = readable_file(request, sha)
        if size not in THUMBNAIL_SIZES or not stored.is_image:
            raise Http404
        try:
            thumb = ensure_thumbnail(stored, size)
        except ImageRejected as exc:
            raise Http404 from exc
        mime = "image/png" if thumb.storage_key.endswith(".png") else "image/jpeg"
        ext = thumb.storage_key.rsplit(".", 1)[-1]
        return protected_response(thumb.storage_key, mime, f"vignette-{sha[:12]}-{size}.{ext}")


@extend_schema_view(
    list=extend_schema(
        parameters=[
            OpenApiParameter("situation", OpenApiTypes.UUID, description="Situation"),
            OpenApiParameter("student", OpenApiTypes.UUID, description="Étudiant (uuid)"),
            OpenApiParameter("outcome", OpenApiTypes.UUID, description="AC que la trace montre"),
            OpenApiParameter("kind", str, enum=Trace.Kind.values, description="Type"),
            OpenApiParameter("context_status", str, enum=Trace.ContextStatus.values, description="Contextualisation"),
            OpenApiParameter("q", str, description="Recherche dans le titre et le texte"),
            OpenApiParameter("used", OpenApiTypes.BOOL, description="Déjà utilisée comme preuve, ou non"),
        ]
    ),
    create=extend_schema(
        request={"multipart/form-data": TraceCreateSerializer},
        responses={200: TraceSerializer, 201: TraceSerializer},
    ),
    partial_update=extend_schema(request=TraceUpdateSerializer, responses=TraceSerializer),
)
class TraceViewSet(ScopedModelViewSet):
    """Traces : bibliothèque de l'étudiant, traces suivies par l'équipe."""

    lookup_field = "uuid"
    parser_classes = [JSONParser, MultiPartParser]
    http_method_names = ["get", "post", "patch", "delete", "head", "options"]

    def get_serializer_class(self) -> type[BaseSerializer[Any]]:
        if self.action == "create":
            return TraceCreateSerializer
        if self.action == "partial_update":
            return TraceUpdateSerializer
        return TraceSerializer

    def base_queryset(self) -> QuerySet[Any]:
        qs = Trace.objects.select_related("situation", "owner").prefetch_related(
            Prefetch("files", queryset=TraceFile.objects.select_related("stored_file")),
            "outcomes",
            "components",
            "professional_situations",
            "proofs__portfolio__competence",
        )
        params = self.request.query_params
        for name, field in (("situation", "situation"), ("student", "owner__uuid"), ("outcome", "outcomes")):
            if value := params.get(name):
                try:
                    qs = qs.filter(**{field: uuid.UUID(value)})
                except ValueError:  # identifiant mal formé : aucun résultat
                    return qs.none()
        if (kind := params.get("kind")) in Trace.Kind.values:
            qs = qs.filter(kind=kind)
        if (status := params.get("context_status")) in Trace.ContextStatus.values:
            qs = qs.filter(context_status=status)
        if q := params.get("q", "").strip():
            qs = qs.filter(Q(title__icontains=q) | Q(body__icontains=q))
        if (used := params.get("used")) in ("true", "false"):
            qs = qs.filter(proofs__isnull=used == "false").distinct()
        return qs

    def create(self, request: Request, *args: Any, **kwargs: Any) -> Response:
        # Envoi répété (même client_uuid) : on renvoie la trace déjà créée, sans doublon.
        client_uuid = cast(dict[str, Any], request.data).get("client_uuid")
        if client_uuid:
            try:
                owner = cast(User, request.user)
                existing = Trace.objects.filter(owner=owner, client_uuid=uuid.UUID(str(client_uuid))).first()
            except ValueError:
                existing = None
            if existing is not None:
                if existing.deleted_at is not None:
                    raise ValidationError({"client_uuid": "Cette trace a déjà été envoyée, puis supprimée."})
                return Response(TraceSerializer(existing, context=self.get_serializer_context()).data)
        return super().create(request, *args, **kwargs)

    def perform_destroy(self, instance: Trace) -> None:
        if instance.proofs.exists():
            raise ValidationError(
                "Cette trace sert de preuve dans un PAÉ : retirez d'abord la preuve, puis supprimez la trace."
            )
        # Suppression douce : la trace disparaît partout, ses fichiers restent pour le ménage.
        instance.deleted_at = timezone.now()
        instance.save(update_fields=["deleted_at", "updated_at"])
