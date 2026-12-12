from django.contrib import admin

from .models import FinalAssessment, FinalCriterionRating, FinalEvent, FinalPart, FinalPortfolio, FinalRequest, Jury


@admin.register(FinalRequest)
class FinalRequestAdmin(admin.ModelAdmin[FinalRequest]):
    list_display = ["title", "semester", "due_at"]
    filter_horizontal = ["competences"]


class FinalPartInline(admin.StackedInline[FinalPart, FinalPortfolio]):
    model = FinalPart
    extra = 0


class FinalEventInline(admin.TabularInline[FinalEvent, FinalPortfolio]):
    model = FinalEvent
    extra = 0
    readonly_fields = ["kind", "author", "at", "until", "comment"]
    exclude = ["snapshot"]


@admin.register(FinalPortfolio)
class FinalPortfolioAdmin(admin.ModelAdmin[FinalPortfolio]):
    list_display = ["student", "request", "state", "submitted_at", "extended_until", "jury"]
    list_filter = ["state"]
    inlines = [FinalPartInline, FinalEventInline]


@admin.register(Jury)
class JuryAdmin(admin.ModelAdmin[Jury]):
    """Les membres sont des affectations de rôle « membre de jury » (périmètre jury)."""

    list_display = ["name", "request", "deadline"]
    list_filter = ["department"]


class FinalCriterionRatingInline(admin.TabularInline[FinalCriterionRating, FinalAssessment]):
    model = FinalCriterionRating
    extra = 0


@admin.register(FinalAssessment)
class FinalAssessmentAdmin(admin.ModelAdmin[FinalAssessment]):
    list_display = ["part", "jury", "decision", "published_at"]
    list_filter = ["decision"]
    inlines = [FinalCriterionRatingInline]
