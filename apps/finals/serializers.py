from __future__ import annotations

from typing import Any, cast

from django.db import transaction
from django.utils import timezone
from drf_spectacular.utils import extend_schema_field
from rest_framework import serializers

from apps.core.models import User
from apps.core.serializers import UploadField
from apps.organization.models import Semester
from apps.pae.models import Level, Proof
from apps.pae.serializers import ProofAnalysisSerializer
from apps.pae.services import open_level, outcome_progress
from apps.referentials.models import Competence, LearningOutcome
from apps.traces.models import StoredFile, Trace
from apps.traces.serializers import TraceFileSerializer, TraceOwnerSerializer

from .access import can_unlock
from .grading import incoherence
from .jury import CRITERIA, is_block_snapshot, jury_view
from .models import (
    FinalAssessment,
    FinalBlock,
    FinalCriterionRating,
    FinalEvent,
    FinalPart,
    FinalPortfolio,
    FinalRequest,
    Jury,
    Template,
)
from .services import enrollment_for


def semester_label(semester: Semester) -> str:
    return f"{semester.department.code} S{semester.number} {semester.academic_year.label}"


class FinalCompetenceSerializer(serializers.ModelSerializer[Competence]):
    track = serializers.CharField(source="track.name", default=None, read_only=True, allow_null=True)

    class Meta:
        model = Competence
        fields = ["uuid", "number", "short_name", "name", "track"]
        read_only_fields = fields


class FinalRequestSerializer(serializers.ModelSerializer[FinalRequest]):
    semester = serializers.SlugRelatedField[Semester](
        slug_field="uuid", queryset=Semester.objects.select_related("department", "academic_year")
    )
    semester_label = serializers.SerializerMethodField()
    competences = serializers.SlugRelatedField[Competence](
        slug_field="uuid", many=True, queryset=Competence.objects.all(), write_only=True
    )
    competence_details = serializers.SerializerMethodField()
    can_edit = serializers.SerializerMethodField()
    started = serializers.SerializerMethodField(
        help_text="Un étudiant a ouvert son PAÉ final : les compétences demandées ne changent plus."
    )

    class Meta:
        model = FinalRequest
        fields = [
            "uuid",
            "semester",
            "semester_label",
            "title",
            "instructions",
            "competences",
            "competence_details",
            "due_at",
            "templates",
            "can_edit",
            "started",
            "created_at",
        ]
        read_only_fields = ["uuid", "semester_label", "competence_details", "can_edit", "started", "created_at"]

    @extend_schema_field(FinalCompetenceSerializer(many=True))
    def get_competence_details(self, request: FinalRequest) -> list[dict[str, Any]]:
        ordered = sorted(request.competences.all(), key=lambda c: (c.number, c.short_name))
        return list(FinalCompetenceSerializer(ordered, many=True).data)

    def get_semester_label(self, request: FinalRequest) -> str:
        return semester_label(request.semester)

    def get_can_edit(self, request: FinalRequest) -> bool:
        return bool(self.context["request"].user.has_perm("finals.change_finalrequest", request))

    def get_started(self, request: FinalRequest) -> bool:
        started = getattr(request, "started", None)  # annoté par la vue ; sinon calculé
        return bool(request.finals.exists() if started is None else started)

    def validate(self, attrs: dict[str, Any]) -> dict[str, Any]:
        semester = attrs.get("semester") or (self.instance.semester if self.instance else None)
        if self.instance is not None and semester != self.instance.semester:
            raise serializers.ValidationError({"semester": "Une demande ne change pas de semestre."})
        if "competences" in attrs:
            competences = attrs["competences"]
            if not competences:
                raise serializers.ValidationError({"competences": "Demandez au moins une compétence."})
            if any(c.programme_id != semester.programme_id for c in competences):  # type: ignore[union-attr]
                raise serializers.ValidationError(
                    {"competences": "Ces compétences ne sont pas celles du référentiel du semestre."}
                )
            if self.instance is not None and self.instance.finals.exists():
                current = set(self.instance.competences.values_list("pk", flat=True))
                if {c.pk for c in competences} != current:
                    raise serializers.ValidationError(
                        {"competences": "Des PAÉ finaux sont commencés : les compétences demandées ne changent plus."}
                    )
        attrs["department"] = semester.department  # type: ignore[union-attr]
        return attrs

    def create(self, validated_data: dict[str, Any]) -> FinalRequest:
        validated_data["created_by"] = self.context["request"].user
        return super().create(validated_data)

    def update(self, instance: FinalRequest, validated_data: dict[str, Any]) -> FinalRequest:
        """Une trame imposée après coup s'applique aux PAÉ finaux en cours ; un PAÉ final remis garde la sienne."""
        with transaction.atomic():
            request = super().update(instance, validated_data)
            if request.templates != FinalRequest.Templates.CHOICE:
                request.finals.filter(state=FinalPortfolio.State.DRAFT).exclude(template=request.templates).update(
                    template=request.templates, updated_at=timezone.now()
                )
        return request


class FinalRequestRefSerializer(serializers.ModelSerializer[FinalRequest]):
    class Meta:
        model = FinalRequest
        fields = ["uuid", "title", "instructions", "due_at"]
        read_only_fields = fields


class BlockTraceSerializer(serializers.ModelSerializer[Trace]):
    situation = serializers.CharField(source="situation.title", read_only=True)
    files = TraceFileSerializer(many=True, read_only=True)

    class Meta:
        model = Trace
        fields = ["uuid", "title", "kind", "body", "url", "captured_at", "situation", "files"]
        read_only_fields = fields


class BlockProofSerializer(serializers.ModelSerializer[Proof]):
    analysis = ProofAnalysisSerializer(read_only=True)
    outcomes = serializers.SlugRelatedField[LearningOutcome](slug_field="code", many=True, read_only=True)
    traces = serializers.SerializerMethodField()

    class Meta:
        model = Proof
        fields = ["uuid", "title", "state", "analysis", "outcomes", "traces"]
        read_only_fields = fields

    @extend_schema_field(BlockTraceSerializer(many=True))
    def get_traces(self, proof: Proof) -> list[dict[str, Any]]:
        return list(BlockTraceSerializer(proof.alive_traces(), many=True).data)


class BlockImageSerializer(serializers.ModelSerializer[StoredFile]):
    class Meta:
        model = StoredFile
        fields = ["sha256", "width", "height"]
        read_only_fields = fields


class FinalBlockSerializer(serializers.ModelSerializer[FinalBlock]):
    criterion = serializers.ChoiceField(choices=FinalBlock.Criterion.choices, allow_blank=True, read_only=True)
    proof = BlockProofSerializer(read_only=True, allow_null=True)
    trace = serializers.SerializerMethodField()
    image = BlockImageSerializer(source="stored_file", read_only=True, allow_null=True)

    class Meta:
        model = FinalBlock
        fields = ["id", "kind", "order", "text", "criterion", "caption", "proof", "trace", "image"]
        read_only_fields = fields

    @extend_schema_field(BlockTraceSerializer(allow_null=True))
    def get_trace(self, block: FinalBlock) -> dict[str, Any] | None:
        if block.trace is None or block.trace.deleted_at is not None:
            return None  # une trace supprimée depuis disparaît du document en cours
        return dict(BlockTraceSerializer(block.trace).data)


class PartOutcomeSerializer(serializers.Serializer[dict[str, Any]]):
    uuid = serializers.UUIDField()
    code = serializers.CharField()
    text = serializers.CharField()
    level = serializers.IntegerField(help_text="Niveau de compétence de l'AC.")
    current = serializers.CharField(allow_blank=True, help_text="Dernier état publié (niveau d'acquisition).")


class JuryOutcomeSerializer(serializers.Serializer[dict[str, Any]]):
    code = serializers.CharField()
    proofs = serializers.ListField(child=serializers.IntegerField(), help_text="Blocs de preuve qui couvrent l'AC.")


class JuryCriterionSerializer(serializers.Serializer[dict[str, Any]]):
    criterion = serializers.ChoiceField(choices=[(c, c) for c in CRITERIA])
    block = serializers.IntegerField(allow_null=True, help_text="Bloc de la réponse, ou null si elle manque.")


class JuryPartSerializer(serializers.Serializer[dict[str, Any]]):
    """Vue jury d'une partie : elle désigne les blocs de la partie, sans les copier."""

    proofs = serializers.ListField(child=serializers.IntegerField(), help_text="Blocs de preuve, dans l'ordre.")
    outcomes = JuryOutcomeSerializer(many=True)
    covered = serializers.IntegerField(help_text="Nombre d'AC couverts par au moins une preuve.")
    criteria = JuryCriterionSerializer(many=True, help_text="Les 5 critères, dans l'ordre du PN.")
    complements = serializers.ListField(child=serializers.IntegerField(), help_text="Autres blocs, dans l'ordre.")


class AvailableProofSerializer(serializers.ModelSerializer[Proof]):
    class Meta:
        model = Proof
        fields = ["uuid", "title", "state"]
        read_only_fields = fields


class JuryGradeSettingSerializer(serializers.Serializer[dict[str, Any]]):
    """Note du jury dans le département : activée, barème (note maximale), coefficient, note minimale."""

    enabled = serializers.BooleanField()
    scale = serializers.IntegerField(min_value=1, max_value=1000, default=20)
    coefficient = serializers.FloatField(min_value=0, max_value=100, default=1)
    minimum = serializers.FloatField(min_value=0, allow_null=True, required=False, default=None)

    def validate(self, attrs: dict[str, Any]) -> dict[str, Any]:
        if attrs.get("minimum") is not None and attrs["minimum"] > attrs["scale"]:
            raise serializers.ValidationError({"minimum": "La note minimale dépasse le barème."})
        return attrs


class FinalCriterionRatingSerializer(serializers.ModelSerializer[FinalCriterionRating]):
    class Meta:
        model = FinalCriterionRating
        fields = ["criterion", "level", "axes"]
        read_only_fields = fields


class FinalAssessmentSerializer(serializers.ModelSerializer[FinalAssessment]):
    criteria = serializers.SerializerMethodField()
    published_by = TraceOwnerSerializer(read_only=True, allow_null=True)
    grade = serializers.FloatField(read_only=True, allow_null=True)
    warning = serializers.SerializerMethodField(
        help_text="Note et décision incohérentes au regard de la note minimale."
    )

    class Meta:
        model = FinalAssessment
        fields = ["decision", "grade", "warning", "text", "criteria", "published_at", "published_by", "updated_at"]
        read_only_fields = fields

    def get_warning(self, assessment: FinalAssessment) -> str:
        return incoherence(self.context.get("grade_rule"), assessment.decision, assessment.grade)

    @extend_schema_field(FinalCriterionRatingSerializer(many=True))
    def get_criteria(self, assessment: FinalAssessment) -> list[dict[str, Any]]:
        """Dans l'ordre du PN."""
        order = {c: i for i, c in enumerate(CRITERIA)}
        ratings = sorted(assessment.criteria.all(), key=lambda r: order[r.criterion])
        return list(FinalCriterionRatingSerializer(ratings, many=True).data)


class FinalPartSerializer(serializers.ModelSerializer[FinalPart]):
    """Une partie : sa compétence, ses AC (niveau ouvert), ses blocs ; pour l'étudiant, ses preuves à insérer."""

    competence = FinalCompetenceSerializer(read_only=True)
    blocks = FinalBlockSerializer(many=True, read_only=True)
    outcomes = serializers.SerializerMethodField()
    available_proofs = serializers.SerializerMethodField()
    jury = serializers.SerializerMethodField()
    assessment = serializers.SerializerMethodField(
        help_text="Évaluation du jury : publiée, ou en brouillon pour les membres du jury ; null sinon."
    )

    class Meta:
        model = FinalPart
        fields = ["id", "competence", "order", "outcomes", "blocks", "available_proofs", "jury", "assessment"]
        read_only_fields = fields

    def to_representation(self, instance: FinalPart) -> dict[str, Any]:
        data = dict(super().to_representation(instance))
        data["jury"] = jury_view(data)  # calculée sur ce que la partie montre, comme pour un instantané
        return data

    @extend_schema_field(JuryPartSerializer)
    def get_jury(self, part: FinalPart) -> None:
        return None  # remplacée dans to_representation

    @extend_schema_field(FinalAssessmentSerializer(allow_null=True))
    def get_assessment(self, part: FinalPart) -> None:
        return None  # posée par FinalPortfolioSerializer, qui sait qui lit

    @extend_schema_field(PartOutcomeSerializer(many=True))
    def get_outcomes(self, part: FinalPart) -> list[dict[str, Any]]:
        final = self.context["final"]
        level = open_level(enrollment_for(final.request, final.student))
        outcomes = list(
            LearningOutcome.objects.filter(level__competence=part.competence_id, level__number__lte=level)
            .select_related("level")
            .order_by("level__number", "order", "code")
        )
        progress = outcome_progress(final.student_id, [o.pk for o in outcomes])
        rows = []
        for o in outcomes:
            current = progress[o.pk]["current"]
            rows.append(
                {
                    "uuid": o.uuid,
                    "code": o.code,
                    "text": o.text,
                    "level": o.level.number,
                    "current": current["level"] if current else "",
                }
            )
        return list(PartOutcomeSerializer(rows, many=True).data)  # type: ignore[arg-type]

    @extend_schema_field(AvailableProofSerializer(many=True))
    def get_available_proofs(self, part: FinalPart) -> list[dict[str, Any]]:
        """Preuves de l'étudiant pour la compétence ; seules les validées peuvent être insérées."""
        final = self.context["final"]
        request = self.context.get("request")
        if request is None or request.user.pk != final.student_id or not final.is_open:
            return []
        proofs = Proof.objects.filter(portfolio__student=final.student_id, portfolio__competence=part.competence_id)
        return list(AvailableProofSerializer(proofs, many=True).data)


class FinalEventSerializer(serializers.ModelSerializer[FinalEvent]):
    author = TraceOwnerSerializer(read_only=True, allow_null=True)

    class Meta:
        model = FinalEvent
        fields = ["kind", "author", "at", "until", "comment"]
        read_only_fields = fields


class FinalPortfolioSerializer(serializers.ModelSerializer[FinalPortfolio]):
    request = FinalRequestRefSerializer(read_only=True)
    student = TraceOwnerSerializer(read_only=True)
    deadline = serializers.DateTimeField(read_only=True)
    is_open = serializers.BooleanField(read_only=True)
    parts = serializers.SerializerMethodField()
    templates = serializers.CharField(source="request.templates", read_only=True)
    events = FinalEventSerializer(many=True, read_only=True)
    can_edit = serializers.SerializerMethodField()
    can_unlock = serializers.SerializerMethodField()
    read_from = serializers.SerializerMethodField(
        help_text="snapshot : document remis, lu tel qu'à sa dernière remise ; live : état actuel."
    )
    snapshot_at = serializers.SerializerMethodField(help_text="Date de la remise lue, pour un document remis.")
    can_assess = serializers.SerializerMethodField(help_text="Membre du jury de ce PAÉ final remis.")
    decides = serializers.SerializerMethodField(help_text="Semestre pair : le jury rend une décision A / NA.")
    grade_rule = serializers.SerializerMethodField(help_text="Réglage de la note, si elle s'applique ; sinon null.")

    class Meta:
        model = FinalPortfolio
        fields = [
            "uuid",
            "request",
            "student",
            "state",
            "submitted_at",
            "extended_until",
            "deadline",
            "is_open",
            "template",
            "templates",
            "parts",
            "events",
            "can_edit",
            "can_unlock",
            "read_from",
            "snapshot_at",
            "can_assess",
            "decides",
            "grade_rule",
        ]
        read_only_fields = fields

    @property
    def _user(self) -> User:
        return cast(User, self.context["request"].user)

    def _submission(self, final: FinalPortfolio) -> FinalEvent | None:
        """La dernière remise d'un document remis, si son instantané est en blocs."""
        if final.state != FinalPortfolio.State.SUBMITTED:
            return None
        submitted = [e for e in final.events.all() if e.kind == FinalEvent.Kind.SUBMITTED]
        last = max(submitted, key=lambda e: (e.at, e.pk), default=None)
        return last if last is not None and is_block_snapshot(last.snapshot) else None

    @extend_schema_field(FinalPartSerializer(many=True))
    def get_parts(self, final: FinalPortfolio) -> list[dict[str, Any]]:
        if (submission := self._submission(final)) is not None:
            parts = [{**part, "jury": jury_view(part)} for part in submission.snapshot["parts"]]
        else:
            context = {**self.context, "final": final}
            parts = list(FinalPartSerializer(final.parts.all(), many=True, context=context).data)
        assessments = self._assessments(final)
        return [{**part, "assessment": assessments.get(part["id"])} for part in parts]

    def _assessments(self, final: FinalPortfolio) -> dict[int, dict[str, Any]]:
        """Évaluations par partie : publiées pour tous les lecteurs, en brouillon pour les membres du jury."""
        from .assessment import is_jury_member

        found = FinalAssessment.objects.filter(part__final=final).select_related("published_by")
        if not is_jury_member(self._user, final):
            found = found.filter(published_at__isnull=False)
        context = {"grade_rule": self._grade_rule(final)}
        return {
            a.part_id: dict(FinalAssessmentSerializer(a, context=context).data)
            for a in found.prefetch_related("criteria")
        }

    def _grade_rule(self, final: FinalPortfolio) -> dict[str, Any] | None:
        from .assessment import grade_rule

        return grade_rule(final)

    @extend_schema_field(JuryGradeSettingSerializer(allow_null=True))
    def get_grade_rule(self, final: FinalPortfolio) -> dict[str, Any] | None:
        rule = self._grade_rule(final)
        return None if rule is None else dict(JuryGradeSettingSerializer(rule).data)

    def get_can_assess(self, final: FinalPortfolio) -> bool:
        from .assessment import can_assess

        return can_assess(self._user, final)

    def get_decides(self, final: FinalPortfolio) -> bool:
        from .assessment import decides

        return decides(final)

    @extend_schema_field(serializers.ChoiceField(choices=[("snapshot", "snapshot"), ("live", "live")]))
    def get_read_from(self, final: FinalPortfolio) -> str:
        return "live" if self._submission(final) is None else "snapshot"

    @extend_schema_field(serializers.DateTimeField(allow_null=True))
    def get_snapshot_at(self, final: FinalPortfolio) -> Any:
        submission = self._submission(final)
        return None if submission is None else serializers.DateTimeField().to_representation(submission.at)

    def get_can_edit(self, final: FinalPortfolio) -> bool:
        return final.is_open and bool(self._user.has_perm("finals.change_finalportfolio", final))

    def get_can_unlock(self, final: FinalPortfolio) -> bool:
        return can_unlock(self._user, final)


class AddBlockSerializer(serializers.Serializer[dict[str, Any]]):
    part = serializers.IntegerField()
    kind = serializers.ChoiceField(
        choices=[
            FinalBlock.Kind.HEADING,
            FinalBlock.Kind.TEXT,
            FinalBlock.Kind.QUOTE,
            FinalBlock.Kind.PROOF,
            FinalBlock.Kind.TRACE,
        ]
    )
    text = serializers.CharField(required=False, allow_blank=True, max_length=20000)
    proof = serializers.UUIDField(required=False)
    trace = serializers.UUIDField(required=False)


class SetCriterionSerializer(serializers.Serializer[dict[str, Any]]):
    part = serializers.IntegerField()
    criterion = serializers.ChoiceField(choices=FinalBlock.Criterion.choices)
    text = serializers.CharField(allow_blank=True, max_length=20000, trim_whitespace=False)


class AddImageSerializer(serializers.Serializer[dict[str, Any]]):
    part = serializers.IntegerField()
    file = UploadField()
    caption = serializers.CharField(required=False, allow_blank=True, max_length=255, default="")


class UpdateBlockSerializer(serializers.Serializer[dict[str, Any]]):
    block = serializers.IntegerField()
    text = serializers.CharField(required=False, max_length=20000, trim_whitespace=False)
    caption = serializers.CharField(required=False, allow_blank=True, max_length=255)


class BlockRefSerializer(serializers.Serializer[dict[str, Any]]):
    block = serializers.IntegerField()


class MoveBlockSerializer(BlockRefSerializer):
    position = serializers.IntegerField(min_value=0)


class SetTemplateSerializer(serializers.Serializer[dict[str, Any]]):
    template = serializers.ChoiceField(choices=Template.choices)


class UnlockSerializer(serializers.Serializer[dict[str, Any]]):
    until = serializers.DateTimeField(help_text="Nouvelle échéance, propre à l'étudiant.")
    comment = serializers.CharField(allow_blank=True, required=False, max_length=2000, default="")


class UnlockStudentSerializer(UnlockSerializer):
    student = serializers.SlugRelatedField[User](slug_field="uuid", queryset=User.objects.all())


class JuryFinalSerializer(serializers.ModelSerializer[FinalPortfolio]):
    """Un PAÉ final de la file d'un jury ; il n'est lisible par le jury qu'une fois remis."""

    student = TraceOwnerSerializer(read_only=True)
    readable = serializers.SerializerMethodField(help_text="Remis : le jury peut le lire.")
    parts = serializers.SerializerMethodField(help_text="Nombre de compétences du document.")
    assessed = serializers.SerializerMethodField(help_text="Nombre de compétences dont l'évaluation est publiée.")

    class Meta:
        model = FinalPortfolio
        fields = ["uuid", "student", "state", "submitted_at", "readable", "parts", "assessed"]
        read_only_fields = fields

    def get_parts(self, final: FinalPortfolio) -> int:
        return final.parts.count()

    def get_assessed(self, final: FinalPortfolio) -> int:
        return FinalAssessment.objects.filter(part__final=final, published_at__isnull=False).count()

    def get_readable(self, final: FinalPortfolio) -> bool:
        return final.state == FinalPortfolio.State.SUBMITTED


class JurySerializer(serializers.ModelSerializer[Jury]):
    request = serializers.SlugRelatedField[FinalRequest](
        slug_field="uuid", queryset=FinalRequest.objects.select_related("semester")
    )
    request_title = serializers.CharField(source="request.title", read_only=True)
    members = serializers.SerializerMethodField()
    finals = serializers.SerializerMethodField()
    candidates = serializers.SerializerMethodField(help_text="Personnels proposables, pour qui peut modifier.")
    can_edit = serializers.SerializerMethodField()

    class Meta:
        model = Jury
        fields = [
            "uuid",
            "request",
            "request_title",
            "name",
            "deadline",
            "members",
            "finals",
            "candidates",
            "can_edit",
            "created_at",
        ]
        read_only_fields = ["uuid", "request_title", "members", "finals", "candidates", "can_edit", "created_at"]

    def _can_edit(self, jury: Jury) -> bool:
        return bool(self.context["request"].user.has_perm("finals.change_jury", jury))

    @extend_schema_field(TraceOwnerSerializer(many=True))
    def get_members(self, jury: Jury) -> list[dict[str, Any]]:
        from .juries import members

        return list(TraceOwnerSerializer(members(jury), many=True).data)

    @extend_schema_field(JuryFinalSerializer(many=True))
    def get_finals(self, jury: Jury) -> list[dict[str, Any]]:
        finals = jury.finals.select_related("student").order_by("student__last_name", "student__first_name")
        return list(JuryFinalSerializer(finals, many=True).data)

    @extend_schema_field(TraceOwnerSerializer(many=True))
    def get_candidates(self, jury: Jury) -> list[dict[str, Any]]:
        from .juries import members, staff_of

        if not self._can_edit(jury):
            return []
        return list(TraceOwnerSerializer(staff_of(jury).exclude(pk__in=members(jury)), many=True).data)

    def get_can_edit(self, jury: Jury) -> bool:
        return self._can_edit(jury)

    def validate(self, attrs: dict[str, Any]) -> dict[str, Any]:
        request = attrs.get("request")
        if self.instance is not None and request is not None and request != self.instance.request:
            raise serializers.ValidationError({"request": "Un jury ne change pas de demande."})
        if request is not None:
            attrs["department"] = request.department
        return attrs

    def create(self, validated_data: dict[str, Any]) -> Jury:
        validated_data["created_by"] = self.context["request"].user
        return super().create(validated_data)


class JuryMembersSerializer(serializers.Serializer[dict[str, Any]]):
    members = serializers.ListField(child=serializers.UUIDField(), allow_empty=True, max_length=30)


class JuryAssignSerializer(serializers.Serializer[dict[str, Any]]):
    students = serializers.ListField(child=serializers.UUIDField(), allow_empty=False, max_length=500)


class JuryUnassignSerializer(serializers.Serializer[dict[str, Any]]):
    final = serializers.UUIDField()


class FinalRosterEntrySerializer(serializers.Serializer[dict[str, Any]]):
    student = TraceOwnerSerializer()
    final = serializers.UUIDField(allow_null=True)
    status = serializers.ChoiceField(
        choices=[("not_started", "Pas commencé"), ("draft", "En cours"), ("submitted", "Remis")]
    )
    submitted_at = serializers.DateTimeField(allow_null=True)
    deadline = serializers.DateTimeField()
    late = serializers.BooleanField(help_text="Échéance passée sans remise.")
    can_unlock = serializers.BooleanField()
    jury = serializers.UUIDField(allow_null=True, help_text="Jury auquel le PAÉ final est affecté.")
    jury_name = serializers.CharField(allow_blank=True)


class FinalTargetSerializer(serializers.Serializer[dict[str, Any]]):
    semester = serializers.UUIDField()
    name = serializers.CharField()
    competences = FinalCompetenceSerializer(many=True)


class CriterionRatingInputSerializer(serializers.Serializer[dict[str, Any]]):
    criterion = serializers.ChoiceField(choices=FinalBlock.Criterion.choices)
    level = serializers.ChoiceField(choices=Level.choices)
    axes = serializers.ListField(
        child=serializers.CharField(max_length=500, allow_blank=True), max_length=5, required=False, default=list
    )


class AssessSerializer(serializers.Serializer[dict[str, Any]]):
    part = serializers.IntegerField()
    criteria = CriterionRatingInputSerializer(many=True, required=False)
    decision = serializers.ChoiceField(choices=FinalAssessment.Decision.choices, allow_blank=True, required=False)
    text = serializers.CharField(allow_blank=True, required=False, max_length=10000, trim_whitespace=False)
    grade = serializers.FloatField(allow_null=True, required=False)


class PartRefSerializer(serializers.Serializer[dict[str, Any]]):
    part = serializers.IntegerField()
