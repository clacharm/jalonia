from django.urls import path
from rest_framework.routers import SimpleRouter

from .api import PresentationViewSet, SoftSkillViewSet, TraceSoftSkillViewSet
from .public import SharedExportView, SharedFileView, SharedPresentationView, SharedThumbnailView

router = SimpleRouter()
router.register("presentations", PresentationViewSet, basename="presentation")
router.register("soft-skills", SoftSkillViewSet, basename="soft-skill")
router.register("trace-soft-skills", TraceSoftSkillViewSet, basename="trace-soft-skill")

urlpatterns = [
    path("shared/<str:token>/", SharedPresentationView.as_view(), name="shared-presentation"),
    path("shared/<str:token>/files/<str:sha>", SharedFileView.as_view(), name="shared-file"),
    path("shared/<str:token>/files/<str:sha>/thumb/<int:size>", SharedThumbnailView.as_view(), name="shared-thumb"),
    path("shared/<str:token>/export/", SharedExportView.as_view(), name="shared-export"),
    *router.urls,
]
