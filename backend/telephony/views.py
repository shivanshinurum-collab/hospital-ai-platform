from rest_framework import status, viewsets
from rest_framework.decorators import action
from rest_framework.response import Response

from common.permissions import IsHospitalMember
from common.tenancy import check_hospital_access, get_hospital_queryset

from .models import AgentSession, Call, PhoneNumber
from .serializers import AgentSessionSerializer, CallSerializer, PhoneNumberSerializer


class PhoneNumberViewSet(viewsets.ModelViewSet):
    serializer_class = PhoneNumberSerializer
    permission_classes = [IsHospitalMember]

    def get_queryset(self):
        qs = PhoneNumber.objects.select_related("hospital", "branch")
        return get_hospital_queryset(self.request.user, qs)

    def perform_create(self, serializer):
        check_hospital_access(self.request.user, serializer.validated_data["hospital"].id)
        serializer.save()

    @action(detail=False, methods=["get"], url_path="lookup")
    def lookup(self, request):
        did = request.query_params.get("did", "").strip()
        pn = PhoneNumber.objects.select_related("hospital", "branch").filter(
            did_number=did, is_active=True
        ).first()
        if not pn:
            return Response({"detail": "DID not found."}, status=status.HTTP_404_NOT_FOUND)
        return Response(PhoneNumberSerializer(pn).data)


class CallViewSet(viewsets.ModelViewSet):
    serializer_class = CallSerializer
    permission_classes = [IsHospitalMember]

    def get_queryset(self):
        qs = Call.objects.select_related("hospital", "branch", "conversation")
        return get_hospital_queryset(self.request.user, qs)

    def perform_create(self, serializer):
        check_hospital_access(self.request.user, serializer.validated_data["hospital"].id)
        serializer.save()


class AgentSessionViewSet(viewsets.ModelViewSet):
    serializer_class = AgentSessionSerializer
    permission_classes = [IsHospitalMember]

    def get_queryset(self):
        qs = AgentSession.objects.select_related("hospital", "call")
        return get_hospital_queryset(self.request.user, qs)
