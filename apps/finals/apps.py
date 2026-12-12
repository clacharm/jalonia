from django.apps import AppConfig


class FinalsConfig(AppConfig):
    default_auto_field = "django.db.models.BigAutoField"
    name = "apps.finals"
    label = "finals"
    verbose_name = "PAÉ finaux"

    def ready(self) -> None:
        from apps.authz.scoping import register_scope
        from apps.traces.access import register_file_referent

        from . import rules  # noqa: F401  (règles d'écriture)
        from .models import FinalPortfolio, FinalRequest, Jury
        from .scopes import final_file_referent, scope_finals, scope_juries, scope_requests

        register_scope(FinalRequest, scope_requests)
        register_scope(FinalPortfolio, scope_finals)
        register_scope(Jury, scope_juries)
        register_file_referent(final_file_referent)
