"""Routes racine de Jalonia."""

from __future__ import annotations

from django.contrib import admin
from django.urls import include, path
from drf_spectacular.views import SpectacularRedocView, SpectacularSwaggerView

from apps.core.views import SpectacularInlineView

urlpatterns = [
    path("admin/", admin.site.urls),
    path("auth/", include("apps.authz.urls")),
    path("api/v1/", include("apps.core.urls")),
    path("api/v1/", include("apps.traces.urls")),
    path("api/v1/", include("apps.logbook.urls")),
    path("api/v1/", include("apps.grids.urls")),
    path("api/v1/", include("apps.teams.urls")),
    path("api/v1/", include("apps.finals.urls")),
    path("api/v1/", include("apps.presentation.urls")),
    path("api/v1/", include("apps.referentials.urls")),
    path("api/v1/", include("apps.organization.urls")),
    path("api/v1/", include("apps.situations.urls")),
    path("api/v1/", include("apps.pae.urls")),
    path("api/v1/", include("apps.integrations.urls")),
    path("api/schema/", SpectacularInlineView.as_view(), name="schema"),
    path("api/docs/", SpectacularSwaggerView.as_view(url_name="schema"), name="swagger-ui"),
    path("api/redoc/", SpectacularRedocView.as_view(url_name="schema"), name="redoc"),
]
