from decimal import Decimal

from django.conf import settings
from django.db import models
from django.utils.translation import gettext_lazy as _


class Medicine(models.Model):
    name = models.CharField(max_length=120, unique=True)
    default_instructions = models.CharField(max_length=255, blank=True)

    def __str__(self):
        return self.name


class Visit(models.Model):
    class QueueStatus(models.TextChoices):
        ARRIVED = "ARRIVED", _("Arrived")
        WAITING = "WAITING", _("Waiting")
        IN_CONSULTATION = "IN_CONSULTATION", _("In Consultation")
        COMPLETED = "COMPLETED", _("Completed")
        CANCELLED = "CANCELLED", _("Cancelled")

    class PaymentMethod(models.TextChoices):
        CASH = "CASH", _("Cash")
        CARD = "CARD", _("Card")
        UNPAID = "UNPAID", _("Unpaid")

    patient = models.ForeignKey(
        "patients.Patient", on_delete=models.PROTECT, related_name="visits"
    )
    assigned_doctor = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.PROTECT,
        related_name="assigned_visits",
        limit_choices_to={"role": "DOCTOR"},
    )
    checked_in_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.PROTECT,
        related_name="checked_in_visits",
        blank=True,
        null=True,
    )
    queue_status = models.CharField(
        max_length=20, choices=QueueStatus.choices, default=QueueStatus.ARRIVED
    )
    chief_complaint = models.TextField(blank=True)
    diagnosis = models.TextField(blank=True)
    clinical_notes = models.TextField(blank=True)
    payment_method = models.CharField(
        max_length=10, choices=PaymentMethod.choices, default=PaymentMethod.UNPAID
    )
    total_amount = models.DecimalField(max_digits=10, decimal_places=2, default=Decimal("0.00"))
    amount_paid = models.DecimalField(max_digits=10, decimal_places=2, default=Decimal("0.00"))
    has_debt = models.BooleanField(default=False)
    debt_amount = models.DecimalField(max_digits=10, decimal_places=2, default=Decimal("0.00"))
    arrival_time = models.DateTimeField(auto_now_add=True)
    consultation_start_time = models.DateTimeField(blank=True, null=True)
    consultation_end_time = models.DateTimeField(blank=True, null=True)

    class Meta:
        ordering = ["-arrival_time"]

    def save(self, *args, **kwargs):
        outstanding = max(Decimal("0.00"), self.total_amount - self.amount_paid)
        self.debt_amount = outstanding
        self.has_debt = outstanding > Decimal("0.00")
        super().save(*args, **kwargs)

    def __str__(self):
        return _("Visit #%(id)s - %(patient)s (%(status)s)") % {
            "id": self.pk,
            "patient": self.patient,
            "status": self.queue_status,
        }


class PrescriptionItem(models.Model):
    visit = models.ForeignKey(Visit, on_delete=models.CASCADE, related_name="prescriptions")
    medicine = models.ForeignKey(Medicine, on_delete=models.PROTECT, related_name="prescriptions")
    dosage = models.CharField(max_length=120)
    frequency = models.CharField(max_length=120)
    duration_days = models.PositiveIntegerField()
    instructions = models.TextField(blank=True)

    def __str__(self):
        return _("%(medicine)s for Visit #%(visit_id)s") % {
            "medicine": self.medicine.name,
            "visit_id": self.visit_id,
        }
