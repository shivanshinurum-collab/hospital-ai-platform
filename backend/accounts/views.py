from rest_framework import viewsets
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from common.permissions import IsHospitalAdminOrReadOnly
from common.tenancy import check_hospital_access, get_hospital_queryset

from .models import HospitalMembership
from .serializers import HospitalMembershipSerializer, UserMeSerializer


class MeView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        return Response(UserMeSerializer(request.user).data)


class HospitalMembershipViewSet(viewsets.ModelViewSet):
    serializer_class = HospitalMembershipSerializer
    permission_classes = [IsHospitalAdminOrReadOnly]

    def get_queryset(self):
        qs = HospitalMembership.objects.select_related("user", "hospital")
        return get_hospital_queryset(self.request.user, qs)

    def perform_create(self, serializer):
        hospital = serializer.validated_data["hospital"]
        check_hospital_access(self.request.user, hospital.id)
        serializer.save()
