from django.apps import AppConfig


class PresentationConfig(AppConfig):
    default_auto_field = "django.db.models.BigAutoField"
    name = "apps.presentation"
    label = "presentation"
    verbose_name = "portfolios entreprise"

    def ready(self) -> None:
        from apps.authz.scoping import register_scope
        from apps.traces.access import register_file_referent

        from . import rules  # noqa: F401  (règles d'écriture)
        from .models import PresentationPortfolio, SoftSkill
        from .scopes import presentation_file_referent, scope_presentations
        from .soft_skills import scope_soft_skills

        register_scope(PresentationPortfolio, scope_presentations)
        register_scope(SoftSkill, scope_soft_skills)
        register_file_referent(presentation_file_referent)
