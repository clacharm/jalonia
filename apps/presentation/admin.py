from django.contrib import admin

from .models import PresentationItem, PresentationPortfolio, SoftSkill


class PresentationItemInline(admin.TabularInline[PresentationItem, PresentationPortfolio]):
    model = PresentationItem
    extra = 0
    raw_id_fields = ["proof"]
    filter_horizontal = ["files"]


@admin.register(PresentationPortfolio)
class PresentationPortfolioAdmin(admin.ModelAdmin[PresentationPortfolio]):
    list_display = ["title", "student", "updated_at"]
    search_fields = ["title", "student__last_name"]
    inlines = [PresentationItemInline]


@admin.register(SoftSkill)
class SoftSkillAdmin(admin.ModelAdmin[SoftSkill]):
    list_display = ["name", "department", "order", "archived_at"]
    list_filter = ["department"]
    exclude = ["traces"]
