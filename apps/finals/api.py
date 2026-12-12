from __future__ import annotations

import uuid
from typing import Any, cast

from django.db import transaction
from django.db.models import Exists, OuterRef, Prefetch, QuerySet
from django.http import HttpResponse
from django.utils import timezone
from drf_spectacular.types import OpenApiTypes
from drf_spectacular.utils import OpenApiParameter, extend_schema, extend_schema_view
from rest_framework import mixins
from rest_framework.decorators import action
from rest_framework.exceptions import NotFound, PermissionDenied, ValidationError
from rest_framework.parsers import MultiPartParser
from rest_framework.permissions import IsAuthenticated
from rest_framework.request import Request
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.authz.api import ScopedModelViewSet, ScopedViewSet
from apps.authz.models import RoleAssignment
from apps.authz.roles import Role
from apps.core.models import Department, User
from apps.organization.models import Enrollment, Semester
from apps.organization.scopes import followed_enrollments
from apps.pae.pdf import PdfUnavailable

from . import assessment, juries, services
from .access import can_unlock
from .export import FORMATS, VIEWS, render_final
from .grading import grade_setting
from .models import FinalBlock, FinalPart, FinalPortfolio, FinalRequest, Jury
from .serializers import (
    AddBlockSerializer,
    AddImageSerializer,
    AssessSerializer,
    BlockRefSerializer,
    FinalPortfolioSerializer,
    FinalRequestSerializer,
    FinalRosterEntrySerializer,
    FinalTargetSerializer,
    JuryAssignSerializer,
    JuryGradeSettingSerializer,
    JuryMembersSerializer,
    JurySerializer,
    JuryUnassignSerializer,
    MoveBlockSerializer,
    PartRefSerializer,
    SetCriterionSerializer,
    SetTemplateSerializer,
    UnlockSerializer,
    UnlockStudentSerializer,
    UpdateBlockSerializer,
    semester_label,
)
from .services import ensure_final, ensure_finals, submit, unlock

BLOCKS = FinalBlock.objects.select_related("stored_file", "trace__situation", "proof").prefetch_related(
    "trace__files__stored_file",
    "proof__outcomes",
    "proof__links__trace__situation",
    "proof__links__trace__files__stored_file",
)


class FinalRequestViewSet(ScopedModelViewSet):
    """Demandes de PAÉ final : le directeur des études choisit le semestre, les compétences et l'échéance."""

    lookup_field = "uuid"
    serializer_class = FinalRequestSerializer
    pagination_class = None
    http_method_names = ["get", "post", "patch", "delete", "head", "options"]

    def base_queryset(self) -> QuerySet[Any]:
        return (
            FinalRequest.objects.select_related("semester__department", "semester__academic_year")
            .prefetch_related("competences__track")
            .annotate(started=Exists(FinalPortfolio.objects.filter(request=OuterRef("pk"))))
        )

    def perform_destroy(self, instance: FinalRequest) -> None:
        if instance.finals.exists():
            raise ValidationError("Des étudiants ont commencé leur PAÉ final : la demande ne se supprime plus.")
        with transaction.atomic():
            for jury in instance.juries.all():
                juries.delete_jury(jury)  # retire aussi le rôle de ses membres
            instance.delete()

    @extend_schema(responses=FinalTargetSerializer(many=True))
    @action(detail=False, methods=["get"], pagination_class=None)
    def targets(self, request: Request) -> Response:
        """Semestres où le lecteur peut demander un PAÉ final, avec les compétences de leur référentiel."""
        user = cast(User, request.user)
        directed = RoleAssignment.objects.active().filter(user=user, role=Role.DIRECTOR).values("department")
        semesters = (
            Semester.objects.filter(department__in=directed)
            .select_related("department", "academic_year", "programme")
            .order_by("-academic_year__start", "number")
        )
        data = [
            {
                "semester": s.uuid,
                "name": semester_label(s),
                "competences": s.programme.competences.select_related("track").order_by("number", "short_name"),
            }
            for s in semesters
        ]
        return Response(FinalTargetSerializer(data, many=True).data)  # type: ignore[arg-type]

    @extend_schema(responses=FinalRosterEntrySerializer(many=True))
    @action(detail=True, methods=["get"], pagination_class=None)
    def roster(self, request: Request, uuid: str | None = None) -> Response:
        """Étudiants du semestre que le lecteur suit, et où en est leur PAÉ final."""
        final_request = self.get_object()
        user = cast(User, request.user)
        enrollments = (
            followed_enrollments(user, (Role.PAE_REFERENT, Role.PPP_TEACHER))
            .filter(semester=final_request.semester_id, status=Enrollment.Status.ACTIVE)
            .select_related("student")
            .order_by("student__last_name", "student__first_name")
        )
        finals = {f.student_id: f for f in final_request.finals.select_related("request", "jury")}
        now = timezone.now()
        rows = []
        for enrollment in enrollments:
            final = finals.get(enrollment.student_id)
            deadline = final.deadline if final else final_request.due_at
            submitted = final is not None and final.state == FinalPortfolio.State.SUBMITTED
            probe = final or FinalPortfolio(request=final_request, student=enrollment.student)
            rows.append(
                {
                    "student": enrollment.student,
                    "final": final.uuid if final else None,
                    "status": final.state if final else "not_started",
                    "submitted_at": final.submitted_at if final else None,
                    "deadline": deadline,
                    "late": not submitted and now > deadline,
                    "can_unlock": can_unlock(user, probe),
                    "jury": final.jury_id if final else None,
                    "jury_name": final.jury.name if final and final.jury else "",
                }
            )
        return Response(FinalRosterEntrySerializer(rows, many=True).data)  # type: ignore[arg-type]

    @extend_schema(request=UnlockStudentSerializer, responses=FinalPortfolioSerializer)
    @action(detail=True, methods=["post"], permission_classes=[IsAuthenticated])
    def unlock(self, request: Request, uuid: str | None = None) -> Response:
        """Débloque le PAÉ final d'un étudiant, même pas commencé : il reçoit sa propre échéance."""
        final_request = self.get_object()
        payload = UnlockStudentSerializer(data=request.data)
        payload.is_valid(raise_exception=True)
        user = cast(User, request.user)
        student = payload.validated_data["student"]
        if not can_unlock(user, FinalPortfolio(request=final_request, student=student)):
            raise PermissionDenied("Seuls le directeur des études et le référent PAÉ de l'étudiant débloquent.")
        final = ensure_final(final_request, student)
        if final is None:
            raise ValidationError({"student": ["Aucune compétence demandée ne concerne cet étudiant."]})
        unlock(final, payload.validated_data["until"], user, payload.validated_data["comment"])
        return Response(FinalPortfolioSerializer(final, context=self.get_serializer_context()).data)


@extend_schema_view(
    list=extend_schema(parameters=[OpenApiParameter("request", OpenApiTypes.UUID, description="Demande")])
)
class FinalPortfolioViewSet(mixins.ListModelMixin, mixins.RetrieveModelMixin, ScopedViewSet):
    """PAÉ finaux : l'étudiant rédige le sien et le remet ; qui suit son PAÉ le lit et peut le débloquer."""

    lookup_field = "uuid"
    serializer_class = FinalPortfolioSerializer
    pagination_class = None

    def base_queryset(self) -> QuerySet[Any]:
        qs = FinalPortfolio.objects.select_related("request", "student").prefetch_related(
            Prefetch("parts", queryset=FinalPart.objects.select_related("competence__track")),
            Prefetch("parts__blocks", queryset=BLOCKS),
            "events__author",
        )
        if value := self.request.query_params.get("request"):
            try:
                qs = qs.filter(request=uuid.UUID(value))
            except ValueError:
                return qs.none()
        return qs.order_by("-request__due_at")

    def list(self, request: Request, *args: Any, **kwargs: Any) -> Response:
        if getattr(request.user, "is_student", False):
            ensure_finals(cast(User, request.user))  # ses documents existent dès la demande
        return super().list(request, *args, **kwargs)

    def _data(self, final: FinalPortfolio) -> dict[str, Any]:
        fresh = self.base_queryset().get(pk=final.pk)
        return dict(FinalPortfolioSerializer(fresh, context=self.get_serializer_context()).data)

    def _payload(self, serializer_class: type[Any]) -> tuple[FinalPortfolio, dict[str, Any]]:
        final = self.get_object()
        payload = serializer_class(data=self.request.data)
        payload.is_valid(raise_exception=True)
        return final, payload.validated_data

    @extend_schema(request=AddBlockSerializer, responses=FinalPortfolioSerializer)
    @action(detail=True, methods=["post"], url_path="add-block")
    def add_block(self, request: Request, uuid: str | None = None) -> Response:
        """Ajoute en fin de partie un titre, un texte, une citation, une preuve validée ou une trace."""
        final, data = self._payload(AddBlockSerializer)
        services.add_block(final, services.part_of(final, data["part"]), data["kind"], data)
        return Response(self._data(final))

    @extend_schema(request=SetCriterionSerializer, responses=FinalPortfolioSerializer)
    @action(detail=True, methods=["post"], url_path="set-criterion")
    def set_criterion(self, request: Request, uuid: str | None = None) -> Response:
        """Réponse à l'un des 5 critères pour une compétence ; vide, elle est retirée."""
        final, data = self._payload(SetCriterionSerializer)
        services.set_criterion(final, services.part_of(final, data["part"]), data["criterion"], data["text"])
        return Response(self._data(final))

    @extend_schema(request={"multipart/form-data": AddImageSerializer}, responses=FinalPortfolioSerializer)
    @action(detail=True, methods=["post"], url_path="add-image", parser_classes=[MultiPartParser])
    def add_image(self, request: Request, uuid: str | None = None) -> Response:
        final, data = self._payload(AddImageSerializer)
        part = services.part_of(final, data["part"])
        services.add_image(final, part, data["file"], data["caption"], cast(User, request.user))
        return Response(self._data(final))

    @extend_schema(request=UpdateBlockSerializer, responses=FinalPortfolioSerializer)
    @action(detail=True, methods=["post"], url_path="update-block")
    def update_block(self, request: Request, uuid: str | None = None) -> Response:
        final, data = self._payload(UpdateBlockSerializer)
        services.update_block(final, services.block_of(final, data["block"]), data)
        return Response(self._data(final))

    @extend_schema(request=BlockRefSerializer, responses=FinalPortfolioSerializer)
    @action(detail=True, methods=["post"], url_path="remove-block")
    def remove_block(self, request: Request, uuid: str | None = None) -> Response:
        final, data = self._payload(BlockRefSerializer)
        services.remove_block(final, services.block_of(final, data["block"]))
        return Response(self._data(final))

    @extend_schema(request=MoveBlockSerializer, responses=FinalPortfolioSerializer)
    @action(detail=True, methods=["post"], url_path="move-block")
    def move_block(self, request: Request, uuid: str | None = None) -> Response:
        """Place un bloc à un rang de sa partie (trame libre)."""
        final, data = self._payload(MoveBlockSerializer)
        services.move_block(final, services.block_of(final, data["block"]), data["position"])
        return Response(self._data(final))

    @extend_schema(request=SetTemplateSerializer, responses=FinalPortfolioSerializer)
    @action(detail=True, methods=["post"], url_path="set-template")
    def set_template(self, request: Request, uuid: str | None = None) -> Response:
        """Change de trame quand la demande la laisse au choix : rien n'est perdu."""
        final, data = self._payload(SetTemplateSerializer)
        services.set_template(final, data["template"])
        return Response(self._data(final))

    @extend_schema(request=None, responses=FinalPortfolioSerializer)
    @action(detail=True, methods=["post"])
    def submit(self, request: Request, uuid: str | None = None) -> Response:
        """Remise : le document est figé (instantané), il ne se modifie plus sauf déblocage."""
        final = self.get_object()
        submit(final, cast(User, request.user))
        return Response(self._data(final))

    @extend_schema(
        parameters=[
            OpenApiParameter("as", str, enum=[*FORMATS], default="html", description="Format : html, markdown ou pdf"),
            OpenApiParameter(
                "view", str, enum=[*VIEWS], default="template", description="Trame de l'étudiant ou vue jury"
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
        """Le PAÉ final tel que l'écran le montre (instantané s'il est remis), en document à télécharger."""
        kind = request.query_params.get("as", "html")
        view = request.query_params.get("view", "template")
        if kind not in FORMATS:
            raise ValidationError({"as": f"Format inconnu : choisir parmi {', '.join(FORMATS)}."})
        if view not in VIEWS:
            raise ValidationError({"view": f"Présentation inconnue : choisir parmi {', '.join(VIEWS)}."})
        data = self._data(self.get_object())
        try:
            content, content_type, filename = render_final(data, kind, view)
        except PdfUnavailable as error:
            return Response({"detail": str(error)}, status=503)
        response = HttpResponse(content, content_type=content_type)
        response["Content-Disposition"] = f'attachment; filename="{filename}"'
        response["X-Content-Type-Options"] = "nosniff"
        return response

    # Le jury n'est pas l'auteur du PAÉ final : la règle d'écriture du document ne s'applique pas,
    # can_assess est vérifié par le service (membre du jury, document remis).
    @extend_schema(request=AssessSerializer, responses=FinalPortfolioSerializer)
    @action(detail=True, methods=["post"], permission_classes=[IsAuthenticated])
    def assess(self, request: Request, uuid: str | None = None) -> Response:
        """Brouillon commun du jury pour une compétence : critères (niveau, axes), décision, texte."""
        final, data = self._payload(AssessSerializer)
        assessment.save_draft(final, services.part_of(final, data["part"]), cast(User, request.user), data)
        return Response(self._data(final))

    @extend_schema(request=PartRefSerializer, responses=FinalPortfolioSerializer)
    @action(detail=True, methods=["post"], url_path="publish-assessment", permission_classes=[IsAuthenticated])
    def publish_assessment(self, request: Request, uuid: str | None = None) -> Response:
        """Publie l'évaluation d'une compétence : l'étudiant la voit ; elle ne se modifie plus."""
        final, data = self._payload(PartRefSerializer)
        assessment.publish(final, services.part_of(final, data["part"]), cast(User, request.user))
        return Response(self._data(final))

    @extend_schema(request=UnlockSerializer, responses=FinalPortfolioSerializer)
    @action(detail=True, methods=["post"], permission_classes=[IsAuthenticated])
    def unlock(self, request: Request, uuid: str | None = None) -> Response:
        """Le directeur des études ou le référent PAÉ de l'étudiant lui donne une nouvelle échéance."""
        final = self.get_object()
        if not can_unlock(cast(User, request.user), final):
            raise PermissionDenied("Seuls le directeur des études et le référent PAÉ de l'étudiant débloquent.")
        payload = UnlockSerializer(data=request.data)
        payload.is_valid(raise_exception=True)
        unlock(final, payload.validated_data["until"], cast(User, request.user), payload.validated_data["comment"])
        return Response(self._data(final))


@extend_schema_view(
    list=extend_schema(parameters=[OpenApiParameter("request", OpenApiTypes.UUID, description="Demande")])
)
class JuryViewSet(ScopedModelViewSet):
    """Jurys : le directeur des études les constitue et leur affecte les PAÉ finaux ; un membre voit les siens."""

    lookup_field = "uuid"
    serializer_class = JurySerializer
    pagination_class = None
    http_method_names = ["get", "post", "put", "patch", "delete", "head", "options"]

    def base_queryset(self) -> QuerySet[Any]:
        qs = Jury.objects.select_related("request__semester", "department")
        if value := self.request.query_params.get("request"):
            try:
                qs = qs.filter(request=uuid.UUID(value))
            except ValueError:
                return qs.none()
        return qs.order_by("request__due_at", "name")

    def perform_destroy(self, instance: Jury) -> None:
        juries.delete_jury(instance)

    def _editable(self) -> Jury:
        jury = cast(Jury, self.get_object())
        if not self.request.user.has_perm("finals.change_jury", jury):
            raise PermissionDenied("Seul le directeur des études constitue les jurys.")
        return jury

    def _reply(self, jury: Jury) -> Response:
        return Response(JurySerializer(jury, context=self.get_serializer_context()).data)

    @extend_schema(request=JuryMembersSerializer, responses=JurySerializer)
    @action(detail=True, methods=["put"], permission_classes=[IsAuthenticated])
    def members(self, request: Request, uuid: str | None = None) -> Response:
        """Fixe les membres du jury, parmi les personnels du département."""
        jury = self._editable()
        payload = JuryMembersSerializer(data=request.data)
        payload.is_valid(raise_exception=True)
        juries.set_members(jury, payload.validated_data["members"])
        return self._reply(jury)

    @extend_schema(request=JuryAssignSerializer, responses=JurySerializer)
    @action(detail=True, methods=["post"], permission_classes=[IsAuthenticated])
    def assign(self, request: Request, uuid: str | None = None) -> Response:
        """Affecte au jury les PAÉ finaux d'étudiants de la demande (déplacés s'ils avaient un autre jury)."""
        jury = self._editable()
        payload = JuryAssignSerializer(data=request.data)
        payload.is_valid(raise_exception=True)
        juries.assign(jury, payload.validated_data["students"])
        return self._reply(jury)

    @extend_schema(request=JuryUnassignSerializer, responses=JurySerializer)
    @action(detail=True, methods=["post"], permission_classes=[IsAuthenticated])
    def unassign(self, request: Request, uuid: str | None = None) -> Response:
        jury = self._editable()
        payload = JuryUnassignSerializer(data=request.data)
        payload.is_valid(raise_exception=True)
        juries.unassign(jury, payload.validated_data["final"])
        return self._reply(jury)


class JuryGradeView(APIView):
    """Note du jury du département : lue par tout rôle du département, réglée par le directeur des études."""

    def _department(self, request: Request, code: str, write: bool) -> Department:
        user = cast(User, request.user)
        department = Department.objects.filter(code=code).first()
        roles = RoleAssignment.objects.active().filter(user=user, department=department)
        if department is None or not roles.exists():
            raise NotFound()  # hors du département : on ne révèle rien
        if write and not roles.filter(role=Role.DIRECTOR).exists():
            raise PermissionDenied("Seul le directeur des études règle la note du jury.")
        return department

    @extend_schema(responses=JuryGradeSettingSerializer)
    def get(self, request: Request, code: str) -> Response:
        department = self._department(request, code, write=False)
        return Response(JuryGradeSettingSerializer(grade_setting(department)).data)

    @extend_schema(request=JuryGradeSettingSerializer, responses=JuryGradeSettingSerializer)
    def put(self, request: Request, code: str) -> Response:
        department = self._department(request, code, write=True)
        payload = JuryGradeSettingSerializer(data=request.data)
        payload.is_valid(raise_exception=True)
        department.settings = {**(department.settings or {}), "jury_grade": dict(payload.validated_data)}
        department.save(update_fields=["settings"])
        return Response(JuryGradeSettingSerializer(grade_setting(department)).data)
