from rest_framework.routers import SimpleRouter

from .api import PresentationViewSet

router = SimpleRouter()
router.register("presentations", PresentationViewSet, basename="presentation")

urlpatterns = router.urls
