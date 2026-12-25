from django_filters.rest_framework import DjangoFilterBackend
from rest_framework import filters, status, viewsets
from rest_framework.decorators import action
from rest_framework.response import Response

from common.permissions import IsHospitalMember
from common.tenancy import check_hospital_access, get_hospital_queryset
from tenants.models import Branch

from .models import Doctor, DoctorBranch, DoctorLeave, DoctorSchedule, Specialization
from .serializers import (
    AssignBranchesSerializer,
    DoctorLeaveSerializer,
    DoctorScheduleSerializer,
    DoctorSerializer,
    SpecializationSerializer,
)


class SpecializationViewSet(viewsets.ModelViewSet):
    queryset = Specialization.objects.all()
    serializer_class = SpecializationSerializer
    permission_classes = [IsHospitalMember]
    filter_backends = [filters.SearchFilter]
    search_fields = ["name"]


class DoctorViewSet(viewsets.ModelViewSet):
    serializer_class = DoctorSerializer
    permission_classes = [IsHospitalMember]
    filter_backends = [DjangoFilterBackend, filters.SearchFilter, filters.OrderingFilter]
    filterset_fields = {
        "hospital": ["exact"],
        "specialization": ["exact"],
        "is_active": ["exact"],
        "doctor_branches__branch": ["exact"],
    }
    search_fields = ["full_name", "qualification", "specialization__name"]
    ordering_fields = ["full_name", "experience_years", "consultation_fee", "created_at"]

    def get_queryset(self):
        qs = Doctor.objects.select_related("hospital", "specialization").prefetch_related(
            "doctor_branches__branch"
        ).distinct()
        return get_hospital_queryset(self.request.user, qs)

    def perform_create(self, serializer):
        hospital = serializer.validated_data["hospital"]
        check_hospital_access(self.request.user, hospital.id)
        serializer.save()

    def perform_update(self, serializer):
        hospital = serializer.validated_data.get("hospital", serializer.instance.hospital)
        check_hospital_access(self.request.user, hospital.id)
        serializer.save()

    def perform_destroy(self, instance):
        instance.is_active = False
        instance.save(update_fields=["is_active", "updated_at"])

    @action(detail=True, methods=["post"], url_path="assign-branches")
    def assign_branches(self, request, pk=None):
        doctor = self.get_object()
        serializer = AssignBranchesSerializer(
            data=request.data,
            context={"doctor": doctor},
        )
        serializer.is_valid(raise_exception=True)
        branch_ids = serializer.validated_data["branch_ids"]

        DoctorBranch.objects.filter(doctor=doctor).exclude(branch_id__in=branch_ids).update(
            is_active=False
        )
        for branch in Branch.objects.filter(id__in=branch_ids, hospital=doctor.hospital):
            DoctorBranch.objects.update_or_create(
                doctor=doctor,
                branch=branch,
                defaults={"is_active": True},
            )

        doctor.refresh_from_db()
        return Response(DoctorSerializer(doctor).data, status=status.HTTP_200_OK)

    @action(detail=True, methods=["get", "post"], url_path="schedules")
    def schedules(self, request, pk=None):
        doctor = self.get_object()
        if request.method == "GET":
            qs = DoctorSchedule.objects.filter(doctor=doctor).select_related("branch")
            return Response(DoctorScheduleSerializer(qs, many=True).data)

        serializer = DoctorScheduleSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        branch = serializer.validated_data["branch"]
        if branch.hospital_id != doctor.hospital_id:
            return Response(
                {"detail": "Branch does not belong to this doctor's hospital."},
                status=status.HTTP_400_BAD_REQUEST,
            )
        serializer.save(doctor=doctor)
        return Response(serializer.data, status=status.HTTP_201_CREATED)

    @action(detail=True, methods=["get", "post"], url_path="leaves")
    def leaves(self, request, pk=None):
        doctor = self.get_object()
        if request.method == "GET":
            qs = DoctorLeave.objects.filter(doctor=doctor).select_related("branch")
            return Response(DoctorLeaveSerializer(qs, many=True).data)

        serializer = DoctorLeaveSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        branch = serializer.validated_data.get("branch")
        if branch and branch.hospital_id != doctor.hospital_id:
            return Response(
                {"detail": "Branch does not belong to this doctor's hospital."},
                status=status.HTTP_400_BAD_REQUEST,
            )
        serializer.save(doctor=doctor)
        return Response(serializer.data, status=status.HTTP_201_CREATED)
