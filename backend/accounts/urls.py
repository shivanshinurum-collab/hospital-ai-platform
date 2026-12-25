from django.urls import include, path
from rest_framework.routers import DefaultRouter

from .views import HospitalMembershipViewSet, MeView

router = DefaultRouter()
router.register("memberships", HospitalMembershipViewSet, basename="membership")

urlpatterns = [
    path("auth/me/", MeView.as_view(), name="auth-me"),
    path("", include(router.urls)),
]
