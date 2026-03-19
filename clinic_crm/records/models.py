from django.conf import settings
from django.db import models
from django.utils.translation import gettext_lazy as _


class MedicalRecord(models.Model):
    patient = models.ForeignKey(
        "patients.Patient", on_delete=models.CASCADE, related_name="medical_records"
    )
    visit = models.OneToOneField(
        "visits.Visit",
        on_delete=models.CASCADE,
        related_name="medical_record",
        blank=True,
        null=True,
    )
    diagnosis = models.TextField()
    treatment_plan = models.TextField(blank=True)
    doctor_notes = models.TextField(blank=True)
    attachments_url = models.URLField(blank=True)
    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.PROTECT,
        related_name="created_records",
        limit_choices_to={"role": "DOCTOR"},
    )
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at"]

    def __str__(self):
        return _("Record #%(id)s - %(patient)s") % {"id": self.pk, "patient": self.patient}
