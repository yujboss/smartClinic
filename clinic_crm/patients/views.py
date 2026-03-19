from django.db.models import Count
from django.shortcuts import render

from clinic_crm.appointments.models import Appointment
from clinic_crm.patients.models import Patient
from clinic_crm.visits.models import Visit


def patient_dashboard(request):
    context = {
        "total_patients": Patient.objects.count(),
        "today_arrivals": Visit.objects.filter(queue_status__in=["ARRIVED", "WAITING"]).count(),
        "active_queue": Visit.objects.exclude(queue_status__in=["COMPLETED", "CANCELLED"]).select_related(
            "patient", "assigned_doctor"
        )[:20],
        "upcoming_appointments": Appointment.objects.filter(status__in=["SCHEDULED", "CONFIRMED"])
        .select_related("patient", "doctor")
        .order_by("scheduled_at")[:10],
        "queue_breakdown": Visit.objects.values("queue_status").annotate(total=Count("id")),
    }
    return render(request, "patients/dashboard.html", context)
