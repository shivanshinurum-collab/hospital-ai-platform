from django.urls import include, path
from rest_framework.routers import DefaultRouter

from .views import BranchViewSet, HospitalFAQViewSet, HospitalServiceViewSet, HospitalViewSet

router = DefaultRouter()
router.register("hospitals", HospitalViewSet, basename="hospital")
router.register("branches", BranchViewSet, basename="branch")
router.register("services", HospitalServiceViewSet, basename="service")
router.register("faqs", HospitalFAQViewSet, basename="faq")

urlpatterns = [
    path("", include(router.urls)),
]
