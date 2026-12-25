from django.urls import include, path
from rest_framework.routers import DefaultRouter

from .views import DoctorViewSet, SpecializationViewSet

router = DefaultRouter()
router.register("specializations", SpecializationViewSet, basename="specialization")
router.register("doctors", DoctorViewSet, basename="doctor")

urlpatterns = [
    path("", include(router.urls)),
]
