from datetime import date, timedelta

from django.db import transaction
from django_filters.rest_framework import DjangoFilterBackend
from rest_framework import filters, status, viewsets
from rest_framework.decorators import action
from rest_framework.exceptions import ValidationError
from rest_framework.response import Response

from common.permissions import IsHospitalMember
from common.tenancy import check_hospital_access, get_hospital_queryset
from doctors.models import Doctor
from tenants.models import Branch

from .models import Appointment, AppointmentStatus
from .serializers import (
    AppointmentSerializer,
    CancelAppointmentSerializer,
    RescheduleAppointmentSerializer,
)
from .services import book_appointment_safely, get_available_slots


class AppointmentViewSet(viewsets.ModelViewSet):
    serializer_class = AppointmentSerializer
    permission_classes = [IsHospitalMember]
    filter_backends = [DjangoFilterBackend, filters.SearchFilter, filters.OrderingFilter]
    filterset_fields = {
        "hospital": ["exact"],
        "branch": ["exact"],
        "doctor": ["exact"],
        "patient": ["exact"],
        "status": ["exact"],
        "booking_source": ["exact"],
        "start_time": ["gte", "lte", "date"],
    }
    search_fields = ["patient__full_name", "patient__phone_number", "doctor__full_name"]
    ordering_fields = ["start_time", "created_at"]

    def get_queryset(self):
        qs = Appointment.objects.select_related(
            "hospital", "branch", "doctor", "patient"
        )
        return get_hospital_queryset(self.request.user, qs)

    def create(self, request, *args, **kwargs):
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        data = serializer.validated_data
        check_hospital_access(request.user, data["hospital"].id)

        appointment = book_appointment_safely(
            hospital=data["hospital"],
            branch=data["branch"],
            doctor=data["doctor"],
            patient=data["patient"],
            start_time=data["start_time"],
            booking_source=data.get("booking_source", "dashboard"),
            reason=data.get("reason", ""),
        )
        return Response(
            AppointmentSerializer(appointment).data,
            status=status.HTTP_201_CREATED,
        )

    @action(detail=False, methods=["get"], url_path="available-slots")
    def available_slots(self, request):
        doctor_id = request.query_params.get("doctor")
        branch_id = request.query_params.get("branch")
        date_str = request.query_params.get("date")

        if not all([doctor_id, branch_id, date_str]):
            return Response(
                {"detail": "doctor, branch, and date (YYYY-MM-DD) query params are required."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        try:
            target_date = date.fromisoformat(date_str)
        except ValueError:
            return Response(
                {"detail": "Invalid date format. Use YYYY-MM-DD."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        doctor = get_hospital_queryset(
            request.user, Doctor.objects.select_related("hospital")
        ).filter(pk=doctor_id).first()
        if not doctor:
            return Response({"detail": "Doctor not found."}, status=status.HTTP_404_NOT_FOUND)

        branch = Branch.objects.filter(pk=branch_id, hospital=doctor.hospital).first()
        if not branch:
            return Response({"detail": "Branch not found."}, status=status.HTTP_404_NOT_FOUND)

        slots = get_available_slots(doctor, branch, target_date)
        return Response({"doctor": str(doctor.id), "branch": str(branch.id), "date": date_str, "slots": slots})

    @action(detail=True, methods=["post"], url_path="cancel")
    def cancel(self, request, pk=None):
        appointment = self.get_object()
        if appointment.status == AppointmentStatus.CANCELLED:
            return Response(
                {"detail": "Appointment is already cancelled."},
                status=status.HTTP_400_BAD_REQUEST,
            )
        serializer = CancelAppointmentSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        appointment.status = AppointmentStatus.CANCELLED
        appointment.cancellation_reason = serializer.validated_data.get("cancellation_reason", "")
        appointment.save(update_fields=["status", "cancellation_reason", "updated_at"])
        return Response(AppointmentSerializer(appointment).data)

    @action(detail=True, methods=["post"], url_path="reschedule")
    def reschedule(self, request, pk=None):
        appointment = self.get_object()
        if appointment.status == AppointmentStatus.CANCELLED:
            return Response(
                {"detail": "Cannot reschedule a cancelled appointment."},
                status=status.HTTP_400_BAD_REQUEST,
            )
        serializer = RescheduleAppointmentSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        new_start = serializer.validated_data["start_time"]
        duration = timedelta(minutes=appointment.doctor.appointment_duration or 15)
        new_end = new_start + duration

        with transaction.atomic():
            Doctor.objects.select_for_update().get(pk=appointment.doctor_id)
            conflict = (
                Appointment.objects.filter(
                    doctor=appointment.doctor,
                    status__in=[AppointmentStatus.PENDING, AppointmentStatus.CONFIRMED],
                    start_time__lt=new_end,
                    end_time__gt=new_start,
                )
                .exclude(pk=appointment.pk)
                .exists()
            )
            if conflict:
                raise ValidationError("The requested new time slot is already booked.")

            appointment.start_time = new_start
            appointment.end_time = new_end
            appointment.save(update_fields=["start_time", "end_time", "updated_at"])

        return Response(AppointmentSerializer(appointment).data)
