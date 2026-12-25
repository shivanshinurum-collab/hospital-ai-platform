from django.urls import include, path
from rest_framework.routers import DefaultRouter

from .views import AgentSessionViewSet, CallViewSet, PhoneNumberViewSet

router = DefaultRouter()
router.register("telephony/phone-numbers", PhoneNumberViewSet, basename="phone-number")
router.register("telephony/calls", CallViewSet, basename="call")
router.register("voice-agent/sessions", AgentSessionViewSet, basename="agent-session")

urlpatterns = [
    path("", include(router.urls)),
]
