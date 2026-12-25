from django_filters.rest_framework import DjangoFilterBackend
from rest_framework import filters, viewsets
from rest_framework.decorators import action
from rest_framework.response import Response

from common.permissions import IsHospitalMember
from common.tenancy import check_hospital_access, get_hospital_queryset

from .models import Patient, normalize_phone_number
from .serializers import PatientSerializer


class PatientViewSet(viewsets.ModelViewSet):
    serializer_class = PatientSerializer
    permission_classes = [IsHospitalMember]
    filter_backends = [DjangoFilterBackend, filters.SearchFilter, filters.OrderingFilter]
    filterset_fields = ["hospital", "gender"]
    search_fields = ["full_name", "phone_number", "normalized_phone_number", "email"]
    ordering_fields = ["full_name", "created_at"]

    def get_queryset(self):
        qs = Patient.objects.select_related("hospital", "medical_profile")
        return get_hospital_queryset(self.request.user, qs)

    def perform_create(self, serializer):
        hospital = serializer.validated_data["hospital"]
        check_hospital_access(self.request.user, hospital.id)
        serializer.save()

    def perform_update(self, serializer):
        hospital = serializer.validated_data.get("hospital", serializer.instance.hospital)
        check_hospital_access(self.request.user, hospital.id)
        serializer.save()

    @action(detail=False, methods=["get"], url_path="by-phone")
    def by_phone(self, request):
        phone = request.query_params.get("phone", "")
        normalized = normalize_phone_number(phone)
        if not normalized:
            return Response({"results": []})
        qs = self.get_queryset().filter(normalized_phone_number=normalized)
        return Response(PatientSerializer(qs, many=True).data)
