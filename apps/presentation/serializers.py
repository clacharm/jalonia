from __future__ import annotations

from itertools import groupby
from typing import Any

from django.db.models import Prefetch
from django.utils import timezone
from drf_spectacular.utils import extend_schema_field
from rest_framework import serializers

from apps.core.models import Department, User
from apps.finals.serializers import FinalCompetenceSerializer
from apps.pae.models import Proof
from apps.traces.serializers import TraceFileSerializer, TraceOwnerSerializer

from . import soft_skills
from .models import (
    PresentationComment,
    PresentationItem,
    PresentationPortfolio,
    PresentationSoftSkillItem,
    ShareLink,
    SoftSkill,
    Template,
)
from .services import can_comment, proof_files, validated_proofs, visible_files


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


class SoftSkillRefSerializer(serializers.ModelSerializer[SoftSkill]):
    class Meta:
        model = SoftSkill
        fields = ["uuid", "name", "description"]
        read_only_fields = fields


class PresentationSoftSkillItemSerializer(serializers.ModelSerializer[PresentationSoftSkillItem]):
    trace = serializers.UUIDField(source="trace_id", read_only=True)
    shown = serializers.SerializerMethodField(
        help_text="La trace existe et porte encore ce savoir-être : l'élément est montré à un recruteur."
    )
    files = TraceFileSerializer(many=True, read_only=True)
    comments = PresentationCommentSerializer(many=True, read_only=True)
    available_files = TraceFileSerializer(
        many=True, read_only=True, required=False, help_text="Fichiers de la trace, pour l'étudiant seulement."
    )

    class Meta:
        model = PresentationSoftSkillItem
        fields = ["id", "trace", "shown", "title", "text", "files", "comments", "available_files"]
        read_only_fields = fields

    def get_shown(self, item: PresentationSoftSkillItem) -> bool:
        return item.pk in self.context.get("shown", set())

    def to_representation(self, item: PresentationSoftSkillItem) -> dict[str, Any]:
        data = super().to_representation(item)
        if self.context.get("owner"):
            data["available_files"] = TraceFileSerializer(visible_files().filter(trace=item.trace_id), many=True).data
        else:
            data.pop("available_files", None)
        return data


class PresentationSoftSkillGroupSerializer(serializers.Serializer[dict[str, Any]]):
    soft_skill = SoftSkillRefSerializer()
    items = PresentationSoftSkillItemSerializer(many=True)


class TaggedTraceSerializer(serializers.Serializer[Any]):
    soft_skill = serializers.UUIDField(source="softskill_id")
    soft_skill_name = serializers.CharField(source="softskill.name")
    trace = serializers.UUIDField(source="trace_id")
    title = serializers.CharField(source="trace.title")


class ShareLinkSerializer(serializers.ModelSerializer[ShareLink]):
    active = serializers.BooleanField(source="is_active", read_only=True)

    class Meta:
        model = ShareLink
        fields = [
            "uuid",
            "label",
            "template",
            "created_at",
            "expires_at",
            "revoked_at",
            "views",
            "last_viewed_at",
            "active",
        ]
        read_only_fields = fields


class CreatedShareLinkSerializer(ShareLinkSerializer):
    token = serializers.CharField(read_only=True, help_text="Montré une seule fois : il n'est pas conservé.")

    class Meta(ShareLinkSerializer.Meta):
        fields = [*ShareLinkSerializer.Meta.fields, "token"]
        read_only_fields = fields


class PresentationSerializer(serializers.ModelSerializer[PresentationPortfolio]):
    student = TraceOwnerSerializer(read_only=True)
    competences = serializers.SerializerMethodField(help_text="Éléments groupés par compétence, ordre du référentiel.")
    available_proofs = serializers.SerializerMethodField(
        help_text="Preuves validées pas encore utilisées ; pour l'étudiant seulement."
    )
    soft_skills = serializers.SerializerMethodField(help_text="Traces montrées par savoir-être, ordre de la grille.")
    available_soft_skill_traces = serializers.SerializerMethodField(
        help_text="Traces étiquetées pas encore ajoutées, par savoir-être ; pour l'étudiant seulement."
    )
    can_edit = serializers.SerializerMethodField()
    can_comment = serializers.SerializerMethodField(help_text="Lecteur de l'équipe : peut commenter les éléments.")
    links = ShareLinkSerializer(many=True, read_only=True, help_text="Liens de partage ; pour l'étudiant seulement.")

    class Meta:
        model = PresentationPortfolio
        fields = [
            "uuid",
            "student",
            "title",
            "intro",
            "template",
            "competences",
            "available_proofs",
            "soft_skills",
            "available_soft_skill_traces",
            "can_edit",
            "can_comment",
            "links",
            "created_at",
            "updated_at",
        ]
        read_only_fields = ["uuid", "student", "created_at", "updated_at"]
        extra_kwargs = {"intro": {"required": False}, "template": {"required": False}}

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
                Prefetch("files", queryset=visible_files()), "comments__author"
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

    @extend_schema_field(PresentationSoftSkillGroupSerializer(many=True))
    def get_soft_skills(self, presentation: PresentationPortfolio) -> list[dict[str, Any]]:
        items = sorted(
            presentation.soft_skill_items.select_related("soft_skill").prefetch_related(
                Prefetch("files", queryset=visible_files()), "comments__author"
            ),
            key=lambda it: (it.soft_skill.order, it.soft_skill.name, it.order, it.pk),
        )
        shown = set(soft_skills.shown(presentation.soft_skill_items.all()).values_list("pk", flat=True))
        context = {"owner": self.get_can_edit(presentation), "shown": shown}
        return [
            {
                "soft_skill": SoftSkillRefSerializer(soft_skill).data,
                "items": PresentationSoftSkillItemSerializer(list(group), many=True, context=context).data,
            }
            for soft_skill, group in groupby(items, key=lambda it: it.soft_skill)
        ]

    @extend_schema_field(TaggedTraceSerializer(many=True))
    def get_available_soft_skill_traces(self, presentation: PresentationPortfolio) -> list[dict[str, Any]]:
        used = set(presentation.soft_skill_items.values_list("soft_skill_id", "trace_id"))
        tags = [t for t in soft_skills.tagged_traces(presentation) if (t.softskill_id, t.trace_id) not in used]
        return list(TaggedTraceSerializer(tags, many=True).data)

    def to_representation(self, presentation: PresentationPortfolio) -> dict[str, Any]:
        data = super().to_representation(presentation)
        if not data["can_edit"]:
            data.pop("available_proofs", None)
            data.pop("available_soft_skill_traces", None)
            data.pop("links", None)
        return data

    def create(self, validated_data: dict[str, Any]) -> PresentationPortfolio:
        validated_data["student"] = self._user
        return super().create(validated_data)


class ProofRefSerializer(serializers.Serializer[dict[str, Any]]):
    proof = serializers.UUIDField()


class SoftSkillTraceRefSerializer(serializers.Serializer[dict[str, Any]]):
    soft_skill = serializers.UUIDField()
    trace = serializers.UUIDField()


class ItemRefSerializer(serializers.Serializer[dict[str, Any]]):
    item = serializers.IntegerField()


class UpdateItemSerializer(ItemRefSerializer):
    title = serializers.CharField(max_length=200)
    text = serializers.CharField(allow_blank=True, required=False, max_length=10000, trim_whitespace=False)
    files = serializers.ListField(child=serializers.IntegerField(), required=False, max_length=50)


class MoveItemSerializer(ItemRefSerializer):
    position = serializers.IntegerField(min_value=0)


class CommentSerializer(serializers.Serializer[dict[str, Any]]):
    item = serializers.IntegerField(required=False, help_text="Élément de preuve.")
    soft_skill_item = serializers.IntegerField(required=False, help_text="Ou élément de savoir-être.")
    text = serializers.CharField(max_length=5000)

    def validate(self, attrs: dict[str, Any]) -> dict[str, Any]:
        if ("item" in attrs) == ("soft_skill_item" in attrs):
            raise serializers.ValidationError("Commentez un élément de preuve ou un élément de savoir-être.")
        return attrs


class CommentRefSerializer(serializers.Serializer[dict[str, Any]]):
    comment = serializers.IntegerField()


class ShareSerializer(serializers.Serializer[dict[str, Any]]):
    def get_fields(self) -> dict[str, serializers.Field[Any, Any, Any, Any]]:
        # « label » est aussi un attribut de Field : le champ est déclaré ici plutôt qu'en attribut de classe.
        return {
            "label": serializers.CharField(max_length=100, allow_blank=True, required=False, default=""),
            "days": serializers.IntegerField(
                min_value=1, max_value=90, default=30, help_text="Durée de validité, en jours."
            ),
            "template": serializers.ChoiceField(
                choices=Template.choices, required=False, help_text="Modèle montré ; par défaut celui du portfolio."
            ),
        }


class LinkRefSerializer(serializers.Serializer[dict[str, Any]]):
    link = serializers.UUIDField()


class SoftSkillSerializer(serializers.ModelSerializer[SoftSkill]):
    department = serializers.SlugRelatedField[Department](slug_field="code", queryset=Department.objects.all())
    archived = serializers.BooleanField(write_only=True, required=False, help_text="Archiver ou désarchiver.")

    class Meta:
        model = SoftSkill
        fields = ["uuid", "department", "name", "description", "order", "archived", "archived_at"]
        read_only_fields = ["uuid", "archived_at"]

    def validate(self, attrs: dict[str, Any]) -> dict[str, Any]:
        if self.instance is not None and "department" in attrs and attrs["department"] != self.instance.department:
            raise serializers.ValidationError({"department": "Un savoir-être ne change pas de département."})
        if "archived" in attrs:
            archived = attrs.pop("archived")
            current = self.instance.archived_at if self.instance else None
            attrs["archived_at"] = (current or timezone.now()) if archived else None
        return attrs


class TraceSoftSkillsSerializer(serializers.Serializer[dict[str, Any]]):
    soft_skills = SoftSkillRefSerializer(many=True, read_only=True)
    available = SoftSkillRefSerializer(many=True, read_only=True, help_text="Savoir-être proposés pour cette trace.")


class TagSoftSkillsSerializer(serializers.Serializer[dict[str, Any]]):
    soft_skills = serializers.ListField(child=serializers.UUIDField(), max_length=50)
