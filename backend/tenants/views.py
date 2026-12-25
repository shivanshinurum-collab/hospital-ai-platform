from rest_framework import viewsets
from rest_framework.exceptions import PermissionDenied

from common.permissions import IsHospitalAdminOrReadOnly, IsHospitalMember
from common.tenancy import check_hospital_access, get_hospital_queryset, get_user_hospital_ids

from .models import Branch, Hospital, HospitalFAQ, HospitalService
from .serializers import (
    BranchSerializer,
    HospitalFAQSerializer,
    HospitalSerializer,
    HospitalServiceSerializer,
)


class HospitalViewSet(viewsets.ModelViewSet):
    serializer_class = HospitalSerializer
    permission_classes = [IsHospitalMember]

    def get_queryset(self):
        hospital_ids = get_user_hospital_ids(self.request.user)
        qs = Hospital.objects.prefetch_related("branches")
        if hospital_ids is None:
            return qs
        return qs.filter(id__in=hospital_ids)

    def perform_create(self, serializer):
        if not self.request.user.is_superuser:
            raise PermissionDenied("Only Platform Admin can create hospitals.")
        serializer.save()


class BranchViewSet(viewsets.ModelViewSet):
    serializer_class = BranchSerializer
    permission_classes = [IsHospitalAdminOrReadOnly]
    filterset_fields = ["hospital", "is_active"]

    def get_queryset(self):
        qs = Branch.objects.select_related("hospital")
        return get_hospital_queryset(self.request.user, qs)

    def perform_create(self, serializer):
        hospital = serializer.validated_data["hospital"]
        check_hospital_access(self.request.user, hospital.id)
        serializer.save()


class HospitalServiceViewSet(viewsets.ModelViewSet):
    serializer_class = HospitalServiceSerializer
    permission_classes = [IsHospitalAdminOrReadOnly]
    filterset_fields = ["hospital", "branch", "department", "is_available"]

    def get_queryset(self):
        qs = HospitalService.objects.select_related("hospital", "branch")
        return get_hospital_queryset(self.request.user, qs)

    def perform_create(self, serializer):
        check_hospital_access(self.request.user, serializer.validated_data["hospital"].id)
        serializer.save()


class HospitalFAQViewSet(viewsets.ModelViewSet):
    serializer_class = HospitalFAQSerializer
    permission_classes = [IsHospitalAdminOrReadOnly]
    filterset_fields = ["hospital", "category", "is_active"]

    def get_queryset(self):
        qs = HospitalFAQ.objects.select_related("hospital")
        return get_hospital_queryset(self.request.user, qs)

    def perform_create(self, serializer):
        check_hospital_access(self.request.user, serializer.validated_data["hospital"].id)
        serializer.save()
