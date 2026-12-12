from django.urls import path
from rest_framework.routers import SimpleRouter

from .api import FinalPortfolioViewSet, FinalRequestViewSet, JuryGradeView, JuryViewSet

router = SimpleRouter()
router.register("final-requests", FinalRequestViewSet, basename="final-request")
router.register("finals", FinalPortfolioViewSet, basename="final")
router.register("juries", JuryViewSet, basename="jury")

urlpatterns = [
    path("departments/<str:code>/jury-grade", JuryGradeView.as_view(), name="jury-grade"),
    *router.urls,
]
