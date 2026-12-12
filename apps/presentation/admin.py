from django.contrib import admin

from .models import PresentationItem, PresentationPortfolio, PresentationSoftSkillItem, SoftSkill


class PresentationItemInline(admin.TabularInline[PresentationItem, PresentationPortfolio]):
    model = PresentationItem
    extra = 0
    raw_id_fields = ["proof"]
    filter_horizontal = ["files"]


class PresentationSoftSkillItemInline(admin.TabularInline[PresentationSoftSkillItem, PresentationPortfolio]):
    model = PresentationSoftSkillItem
    extra = 0
    raw_id_fields = ["trace"]
    filter_horizontal = ["files"]


@admin.register(PresentationPortfolio)
class PresentationPortfolioAdmin(admin.ModelAdmin[PresentationPortfolio]):
    list_display = ["title", "student", "template", "updated_at"]
    search_fields = ["title", "student__last_name"]
    inlines = [PresentationItemInline, PresentationSoftSkillItemInline]


@admin.register(SoftSkill)
class SoftSkillAdmin(admin.ModelAdmin[SoftSkill]):
    list_display = ["name", "department", "order", "archived_at"]
    list_filter = ["department"]
    exclude = ["traces"]
