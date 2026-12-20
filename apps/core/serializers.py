from __future__ import annotations

from django.conf import settings
from drf_spectacular.types import OpenApiTypes
from drf_spectacular.utils import extend_schema_field
from rest_framework import serializers

from apps.authz.dev_login import SESSION_KEY as DEV_LOGIN_SESSION_KEY
from apps.authz.models import RoleAssignment

from .models import Department, User


class DepartmentSummarySerializer(serializers.ModelSerializer[Department]):
    class Meta:
        model = Department
        fields = ["uuid", "code", "name"]


class RoleSerializer(serializers.ModelSerializer[RoleAssignment]):
    department: serializers.SlugRelatedField[Department] = serializers.SlugRelatedField(
        slug_field="code", read_only=True
    )

    class Meta:
        model = RoleAssignment
        fields = ["role", "department", "scope_type", "scope_id"]


class MeSerializer(serializers.ModelSerializer[User]):
    """Utilisateur connecté. Le numéro étudiant (NIP) n'est jamais exposé."""

    is_student = serializers.BooleanField(read_only=True)
    roles = serializers.SerializerMethodField()
    departments = serializers.SerializerMethodField()
    dev_login = serializers.SerializerMethodField()
    tracks = serializers.SerializerMethodField()

    class Meta:
        model = User
        fields = [
            "uuid",
            "username",
            "first_name",
            "last_name",
            "email",
            "is_student",
            "roles",
            "departments",
            "dev_login",
            "tracks",
        ]
        read_only_fields = fields

    def _active_roles(self, user: User) -> list[RoleAssignment]:
        if not hasattr(self, "_roles_cache"):
            self._roles_cache = list(
                RoleAssignment.objects.active().filter(user=user).select_related("department").order_by("role")
            )
        return self._roles_cache

    @extend_schema_field(RoleSerializer(many=True))
    def get_roles(self, user: User) -> list[dict[str, object]]:
        return list(RoleSerializer(self._active_roles(user), many=True).data)

    def get_dev_login(self, user: User) -> bool:
        """Lien « changer de compte » (développement seulement : super-utilisateur ou session ouverte par lui)."""
        if not settings.JALONIA_DEV_LOGIN:
            return False
        request = self.context.get("request")
        session = getattr(request, "session", {})
        return bool(user.is_superuser or session.get(DEV_LOGIN_SESSION_KEY))

    @extend_schema_field(DepartmentSummarySerializer(many=True))
    def get_departments(self, user: User) -> list[dict[str, object]]:
        # Départements tirés des rôles ; les inscriptions des étudiants s'y ajouteront (J1).
        departments = {r.department.pk: r.department for r in self._active_roles(user)}
        ordered = sorted(departments.values(), key=lambda d: d.code)
        return list(DepartmentSummarySerializer(ordered, many=True).data)

    def get_tracks(self, user: User) -> list[str]:
        """Codes des parcours de l'étudiant (inscriptions actives) : le référentiel s'ouvre sur le sien."""
        from apps.organization.models import Enrollment

        codes = Enrollment.objects.filter(student=user, status=Enrollment.Status.ACTIVE, track__isnull=False)
        return sorted(set(codes.values_list("track__code", flat=True)))


@extend_schema_field(OpenApiTypes.BINARY)
class UploadField(serializers.FileField):
    """Fichier envoyé en multipart : décrit comme binaire (et non comme une URL) dans le schéma."""
