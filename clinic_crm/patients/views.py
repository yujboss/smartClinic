from django.db.models import Count, Exists, OuterRef, Sum
from django.db.models import Q
from django.contrib.auth.decorators import login_required
from django.shortcuts import get_object_or_404, redirect, render
from django.contrib import messages
from django.views.decorators.http import require_POST
from decimal import Decimal, ROUND_HALF_UP
import os
import urllib.parse
import urllib.request
from django.utils import timezone

from clinic_crm.accounts.models import StaffUser
from clinic_crm.appointments.models import Appointment
from clinic_crm.patients.forms import (
    AppointmentForm,
    DebtPaymentForm,
    MedicalRecordForm,
    PatientForm,
    PrescriptionTextForm,
    VisitForm,
)
from clinic_crm.patients.models import Patient
from clinic_crm.records.models import MedicalRecord
from clinic_crm.visits.models import Medicine, PrescriptionItem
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


@login_required
def patient_list(request):
    q = (request.GET.get("q") or "").strip()
    debt_visits = Visit.objects.filter(patient=OuterRef("pk"), has_debt=True)
    patients = Patient.objects.annotate(
        visit_count=Count("visits"),
        has_any_debt=Exists(debt_visits),
    )
    if q:
        patients = patients.filter(
            Q(first_name__icontains=q)
            | Q(last_name__icontains=q)
            | Q(patronymic__icontains=q)
            | Q(phone__icontains=q)
            | Q(passport_id__icontains=q)
        )
    return render(request, "patients/patient_list.html", {"patients": patients, "q": q})


@login_required
def patient_create(request):
    if request.method == "POST":
        form = PatientForm(request.POST)
        if form.is_valid():
            patient = form.save()
            _send_telegram_message(
                "\n".join(
                    [
                        "🆕 YANGI BEMOR QO'SHILDI",
                        f"👤 Ism: {patient.first_name} {patient.last_name}",
                        f"🪪 Passport ID: {patient.passport_id or '-'}",
                        f"📞 Telefon: {patient.phone}",
                        f"🕒 Vaqt: {_now_text()}",
                    ]
                )
            )
            messages.success(request, "Bemor muvaffaqiyatli qo'shildi.")
            return redirect("patient_detail", patient_id=patient.id)
        messages.error(request, "Bemor saqlanmadi. Formani tekshiring.")
    else:
        form = PatientForm()
    return render(request, "patients/patient_form.html", {"form": form})


@login_required
def patient_detail(request, patient_id):
    patient = get_object_or_404(Patient, id=patient_id)
    visits = patient.visits.select_related("assigned_doctor").prefetch_related("prescriptions__medicine")
    appointments = patient.appointments.select_related("doctor").order_by("-scheduled_at")
    records = patient.medical_records.select_related("created_by", "visit")
    total_debt = _calculate_total_debt(patient)
    debt_form = DebtPaymentForm(max_debt=total_debt)
    return render(
        request,
        "patients/patient_detail.html",
        {
            "patient": patient,
            "visits": visits,
            "appointments": appointments,
            "records": records,
            "total_debt": total_debt,
            "debt_form": debt_form,
        },
    )


@login_required
def patient_edit(request, patient_id):
    patient = get_object_or_404(Patient, id=patient_id)
    if request.method == "POST":
        form = PatientForm(request.POST, instance=patient)
        if form.is_valid():
            form.save()
            messages.success(request, "Bemor ma'lumotlari yangilandi.")
            return redirect("patient_detail", patient_id=patient.id)
        messages.error(request, "Yangilashda xatolik. Formani tekshiring.")
    else:
        form = PatientForm(instance=patient)
    return render(request, "patients/patient_form.html", {"form": form, "is_edit": True, "patient": patient})


@login_required
@require_POST
def patient_delete(request, patient_id):
    patient = get_object_or_404(Patient, id=patient_id)
    full_name = f"{patient.first_name} {patient.last_name}".strip()
    patient.delete()
    messages.success(request, f"Bemor o'chirildi: {full_name}.")
    return redirect("patient_list")


@login_required
@require_POST
def patient_collect_debt(request, patient_id):
    patient = get_object_or_404(Patient, id=patient_id)
    total_debt = _calculate_total_debt(patient)
    if total_debt <= Decimal("0.00"):
        messages.info(request, "Ushbu bemorda qarz mavjud emas.")
        return redirect("patient_detail", patient_id=patient.id)

    form = DebtPaymentForm(request.POST, max_debt=total_debt)
    if not form.is_valid():
        messages.error(request, "Qarz to'lovida xatolik. Formani tekshiring.")
        return redirect("patient_detail", patient_id=patient.id)

    amount = form.cleaned_data["amount"]
    method = form.cleaned_data["payment_method"]
    remaining = amount

    # Latest debt entries are paid first.
    debt_visits = patient.visits.filter(has_debt=True).order_by("-arrival_time")
    for debt_visit in debt_visits:
        if remaining <= Decimal("0.00"):
            break
        paid_chunk = min(debt_visit.debt_amount, remaining)
        debt_visit.amount_paid = debt_visit.amount_paid + paid_chunk
        debt_visit.save()
        remaining -= paid_chunk

    doctor = StaffUser.objects.filter(role=StaffUser.Role.DOCTOR, is_active=True).first()
    if doctor is None:
        messages.error(request, "Shifokor topilmadi. Avval admin orqali kamida bitta shifokor qo'shing.")
        return redirect("patient_detail", patient_id=patient.id)

    Visit.objects.create(
        patient=patient,
        assigned_doctor=doctor,
        checked_in_by=(request.user if request.user.is_authenticated and isinstance(request.user, StaffUser) else None),
        queue_status=Visit.QueueStatus.COMPLETED,
        chief_complaint="Qarz to'lovi",
        clinical_notes=f"Qarz to'lovi qabul qilindi: {_format_money_uz(amount)}",
        payment_method=method,
        total_amount=amount,
        amount_paid=amount,
    )
    remaining_debt = _calculate_total_debt(patient)
    messages.success(
        request,
        f"Qarz to'lovi qabul qilindi: {_format_money_uz(amount)}. "
        f"Tashrif avtomatik yaratildi. Joriy qarz: {_format_money_uz(remaining_debt)}.",
    )
    return redirect("patient_detail", patient_id=patient.id)


@login_required
def visit_create(request):
    if request.method == "POST":
        form = VisitForm(request.POST)
        pills_form = PrescriptionTextForm(request.POST)
        if form.is_valid() and pills_form.is_valid():
            visit = form.save(commit=False)
            visit.checked_in_by = (
                request.user if request.user.is_authenticated and isinstance(request.user, StaffUser) else None
            )
            visit.save()
            _create_prescriptions_from_text(visit, pills_form.cleaned_data["prescriptions"])
            _send_telegram_message(
                "\n".join(
                    [
                        "🏥 YANGI TASHRIF QO'SHILDI",
                        f"👤 Bemor: {visit.patient}",
                        f"🩺 Shifokor: {_doctor_name(visit.assigned_doctor)}",
                        f"📌 Holat: {_queue_status_uz(visit.queue_status)}",
                        f"💳 To'lov: {_payment_method_uz(visit.payment_method)}",
                        f"💰 To'langan / Umumiy: {_format_money_uz(visit.amount_paid)} / {_format_money_uz(visit.total_amount)}",
                        f"🧾 Qarz: {'Ha' if visit.has_debt else 'Yo‘q'}"
                        + (f" ({_format_money_uz(visit.debt_amount)})" if visit.has_debt else ""),
                        f"🕒 Vaqt: {_now_text()}",
                    ]
                )
            )
            messages.success(request, "Tashrif va retsept ma'lumotlari saqlandi.")
            return redirect("patient_detail", patient_id=visit.patient_id)
        messages.error(request, "Tashrif saqlanmadi. Formadagi xatolarni tekshiring.")
    else:
        form = VisitForm()
        pills_form = PrescriptionTextForm()
    return render(request, "patients/visit_form.html", {"form": form, "pills_form": pills_form})


@login_required
def appointment_create(request):
    if request.method == "POST":
        form = AppointmentForm(request.POST)
        if form.is_valid():
            appointment = form.save(commit=False)
            appointment.created_by = (
                request.user if request.user.is_authenticated and isinstance(request.user, StaffUser) else None
            )
            if appointment.created_by is None:
                messages.error(request, "Qabul yaratish uchun tizimga staff user bilan kiring.")
            else:
                appointment.save()
                messages.success(request, "Qabul muvaffaqiyatli yaratildi.")
                return redirect("patient_detail", patient_id=appointment.patient_id)
    else:
        form = AppointmentForm()
    return render(request, "patients/appointment_form.html", {"form": form})


@login_required
def medical_record_create(request):
    if request.method == "POST":
        form = MedicalRecordForm(request.POST)
        if form.is_valid():
            record = form.save(commit=False)
            record.created_by = (
                request.user if request.user.is_authenticated and isinstance(request.user, StaffUser) else None
            )
            if record.created_by is None:
                messages.error(request, "Tibbiy yozuv yaratish uchun tizimga staff user bilan kiring.")
            elif record.created_by.role != StaffUser.Role.DOCTOR:
                messages.error(request, "Tibbiy yozuvni faqat shifokor yaratishi mumkin.")
            else:
                record.save()
                messages.success(request, "Tibbiy yozuv saqlandi.")
                return redirect("patient_detail", patient_id=record.patient_id)
    else:
        form = MedicalRecordForm()
    return render(request, "patients/medical_record_form.html", {"form": form})


def _create_prescriptions_from_text(visit, raw_text):
    if not raw_text:
        return
    for line in raw_text.splitlines():
        item = line.strip()
        if not item:
            continue
        parts = [p.strip() for p in item.split("|")]
        if len(parts) < 4:
            continue
        medicine_name, dosage, frequency, duration_days = parts[:4]
        instructions = parts[4] if len(parts) > 4 else ""
        try:
            days = max(int(duration_days), 1)
        except ValueError:
            days = 1
        medicine, _ = Medicine.objects.get_or_create(name=medicine_name)
        PrescriptionItem.objects.create(
            visit=visit,
            medicine=medicine,
            dosage=dosage,
            frequency=frequency,
            duration_days=days,
            instructions=instructions,
        )


def _send_telegram_message(message):
    token = os.getenv("TELEGRAM_BOT_TOKEN", "").strip()
    chat_id = os.getenv("TELEGRAM_CHAT_ID", "").strip()
    if not token or not chat_id:
        return
    try:
        payload = urllib.parse.urlencode({"chat_id": chat_id, "text": message}).encode("utf-8")
        req = urllib.request.Request(
            f"https://api.telegram.org/bot{token}/sendMessage",
            data=payload,
            headers={"Content-Type": "application/x-www-form-urlencoded"},
        )
        with urllib.request.urlopen(req, timeout=5):
            pass
    except Exception:
        # Notifications should never break core flow.
        return


def _now_text():
    return timezone.localtime(timezone.now()).strftime("%Y-%m-%d %H:%M")


def _doctor_name(user):
    return user.get_full_name().strip() or user.username


def _queue_status_uz(status):
    mapping = {
        "ARRIVED": "Kelgan",
        "WAITING": "Kutmoqda",
        "IN_CONSULTATION": "Ko'rikda",
        "COMPLETED": "Yakunlangan",
        "CANCELLED": "Bekor qilingan",
    }
    return mapping.get(status, status)


def _payment_method_uz(method):
    mapping = {
        "CASH": "Naqd",
        "CARD": "Karta",
        "UNPAID": "To'lanmagan",
    }
    return mapping.get(method, method)


def _calculate_total_debt(patient):
    # Compute running debt from latest DB values to avoid stale flags.
    totals = patient.visits.aggregate(
        total_amount_sum=Sum("total_amount"),
        amount_paid_sum=Sum("amount_paid"),
    )
    total_amount = totals.get("total_amount_sum") or Decimal("0.00")
    amount_paid = totals.get("amount_paid_sum") or Decimal("0.00")
    debt = total_amount - amount_paid
    return debt if debt > Decimal("0.00") else Decimal("0.00")


def _format_money_uz(value):
    # Uzbek money format: spaces for thousands, comma for decimals.
    if value is None:
        return "-"
    try:
        dec = Decimal(str(value)).quantize(Decimal("0.00"), rounding=ROUND_HALF_UP)
    except Exception:
        return str(value)

    s = f"{dec:.2f}"  # dot decimal
    int_part, frac_part = s.split(".")
    # Insert spaces every 3 digits in int_part
    import re

    int_part = re.sub(r"\B(?=(\d{3})+(?!\d))", " ", int_part)
    return f"{int_part},{frac_part}"
