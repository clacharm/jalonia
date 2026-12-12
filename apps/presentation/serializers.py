from __future__ import annotations

from itertools import groupby
from typing import Any

from drf_spectacular.utils import extend_schema_field
from rest_framework import serializers

from apps.core.models import User
from apps.finals.serializers import FinalCompetenceSerializer
from apps.pae.models import Proof
from apps.traces.serializers import TraceFileSerializer, TraceOwnerSerializer

from .models import PresentationComment, PresentationItem, PresentationPortfolio
from .services import can_comment, proof_files, validated_proofs


class PresentationCommentSerializer(serializers.ModelSerializer[PresentationComment]):
    author = TraceOwnerSerializer(read_only=True, allow_null=True)

    class Meta:
        model = PresentationComment
        fields = ["id", "author", "text", "created_at", "resolved_at"]
        read_only_fields = fields


class PresentationItemSerializer(serializers.ModelSerializer[PresentationItem]):
    proof = serializers.UUIDField(source="proof_id", read_only=True)
    validated = serializers.SerializerMethodField(help_text="La preuve est toujours validée.")
    files = TraceFileSerializer(many=True, read_only=True)
    comments = PresentationCommentSerializer(many=True, read_only=True)
    available_files = TraceFileSerializer(
        many=True, read_only=True, required=False, help_text="Fichiers de la preuve, pour l'étudiant seulement."
    )

    class Meta:
        model = PresentationItem
        fields = ["id", "proof", "validated", "title", "text", "files", "comments", "available_files"]
        read_only_fields = fields

    def get_validated(self, item: PresentationItem) -> bool:
        return item.proof.state == Proof.State.VALIDATED

    def to_representation(self, item: PresentationItem) -> dict[str, Any]:
        data = super().to_representation(item)
        if self.context.get("owner"):
            data["available_files"] = TraceFileSerializer(proof_files(item), many=True).data
        else:
            data.pop("available_files", None)
        return data


class PresentationGroupSerializer(serializers.Serializer[dict[str, Any]]):
    competence = FinalCompetenceSerializer()
    items = PresentationItemSerializer(many=True)


class PresentableProofSerializer(serializers.ModelSerializer[Proof]):
    competence = serializers.CharField(source="portfolio.competence.short_name", read_only=True)

    class Meta:
        model = Proof
        fields = ["uuid", "title", "competence"]
        read_only_fields = fields


class PresentationSerializer(serializers.ModelSerializer[PresentationPortfolio]):
    student = TraceOwnerSerializer(read_only=True)
    competences = serializers.SerializerMethodField(help_text="Éléments groupés par compétence, ordre du référentiel.")
    available_proofs = serializers.SerializerMethodField(
        help_text="Preuves validées pas encore utilisées ; pour l'étudiant seulement."
    )
    can_edit = serializers.SerializerMethodField()
    can_comment = serializers.SerializerMethodField(help_text="Lecteur de l'équipe : peut commenter les éléments.")

    class Meta:
        model = PresentationPortfolio
        fields = [
            "uuid",
            "student",
            "title",
            "intro",
            "competences",
            "available_proofs",
            "can_edit",
            "can_comment",
            "created_at",
            "updated_at",
        ]
        read_only_fields = ["uuid", "student", "created_at", "updated_at"]
        extra_kwargs = {"intro": {"required": False}}

    @property
    def _user(self) -> User | None:
        request = self.context.get("request")
        return getattr(request, "user", None)

    def get_can_edit(self, presentation: PresentationPortfolio) -> bool:
        user = self._user
        return user is not None and bool(user.has_perm("presentation.change_presentationportfolio", presentation))

    def get_can_comment(self, presentation: PresentationPortfolio) -> bool:
        user = self._user
        return user is not None and can_comment(user, presentation)

    @extend_schema_field(PresentationGroupSerializer(many=True))
    def get_competences(self, presentation: PresentationPortfolio) -> list[dict[str, Any]]:
        items = sorted(
            presentation.items.select_related("proof__portfolio__competence__track").prefetch_related(
                "files__stored_file", "comments__author"
            ),
            key=lambda it: (it.proof.portfolio.competence.number, it.order, it.pk),
        )
        context = {"owner": self.get_can_edit(presentation)}
        return [
            {
                "competence": FinalCompetenceSerializer(competence).data,
                "items": PresentationItemSerializer(list(group), many=True, context=context).data,
            }
            for competence, group in groupby(items, key=lambda it: it.proof.portfolio.competence)
        ]

    @extend_schema_field(PresentableProofSerializer(many=True))
    def get_available_proofs(self, presentation: PresentationPortfolio) -> list[dict[str, Any]]:
        used = presentation.items.values("proof")
        return list(PresentableProofSerializer(validated_proofs(presentation).exclude(pk__in=used), many=True).data)

    def to_representation(self, presentation: PresentationPortfolio) -> dict[str, Any]:
        data = super().to_representation(presentation)
        if not data["can_edit"]:
            data.pop("available_proofs", None)
        return data

    def create(self, validated_data: dict[str, Any]) -> PresentationPortfolio:
        validated_data["student"] = self._user
        return super().create(validated_data)


class ProofRefSerializer(serializers.Serializer[dict[str, Any]]):
    proof = serializers.UUIDField()


class ItemRefSerializer(serializers.Serializer[dict[str, Any]]):
    item = serializers.IntegerField()


class UpdateItemSerializer(ItemRefSerializer):
    title = serializers.CharField(max_length=200)
    text = serializers.CharField(allow_blank=True, required=False, max_length=10000, trim_whitespace=False)
    files = serializers.ListField(child=serializers.IntegerField(), required=False, max_length=50)


class MoveItemSerializer(ItemRefSerializer):
    position = serializers.IntegerField(min_value=0)


class CommentSerializer(ItemRefSerializer):
    text = serializers.CharField(max_length=5000)


class CommentRefSerializer(serializers.Serializer[dict[str, Any]]):
    comment = serializers.IntegerField()
