from rest_framework.routers import SimpleRouter

from .api import FinalPortfolioViewSet, FinalRequestViewSet, JuryViewSet

router = SimpleRouter()
router.register("final-requests", FinalRequestViewSet, basename="final-request")
router.register("finals", FinalPortfolioViewSet, basename="final")
router.register("juries", JuryViewSet, basename="jury")

urlpatterns = router.urls
