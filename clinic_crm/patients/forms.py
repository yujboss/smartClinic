from django import forms
from django.utils import timezone

from clinic_crm.accounts.models import StaffUser
from clinic_crm.appointments.models import Appointment
from clinic_crm.patients.models import Patient
from clinic_crm.records.models import MedicalRecord
from clinic_crm.visits.models import Visit


class PatientForm(forms.ModelForm):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["date_of_birth"].widget = forms.DateInput(attrs={"type": "date"})
        self.fields["passport_id"].required = True
        self.fields["phone"].widget.attrs.update({"placeholder": "+998901234567"})
        if not self.is_bound and not self.instance.pk and not self.initial.get("phone"):
            self.initial["phone"] = "+998"

    class Meta:
        model = Patient
        fields = [
            "first_name",
            "last_name",
            "patronymic",
            "date_of_birth",
            "gender",
            "phone",
            "passport_id",
            "address",
            "emergency_contact_name",
            "emergency_contact_phone",
            "allergies",
            "chronic_conditions",
            "is_active",
        ]
        labels = {
            "first_name": "Ism",
            "last_name": "Familiya",
            "patronymic": "Otasining ismi (ixtiyoriy)",
            "date_of_birth": "Tug'ilgan sana",
            "gender": "Jins",
            "phone": "Telefon",
            "passport_id": "Passport ID",
            "address": "Manzil",
            "emergency_contact_name": "Shoshilinch aloqa ismi",
            "emergency_contact_phone": "Shoshilinch aloqa telefoni",
            "allergies": "Allergiyalar",
            "chronic_conditions": "Surunkali kasalliklar",
            "is_active": "Faol",
        }

    def clean_passport_id(self):
        value = (self.cleaned_data.get("passport_id") or "").strip()
        if not value:
            raise forms.ValidationError("Passport ID majburiy.")
        return value

    def clean_phone(self):
        value = (self.cleaned_data.get("phone") or "").strip()
        if not value:
            raise forms.ValidationError("Telefon raqam majburiy.")
        if not value.startswith("+998"):
            raise forms.ValidationError("Telefon raqam +998 bilan boshlanishi kerak.")
        return value

    def clean_date_of_birth(self):
        dob = self.cleaned_data.get("date_of_birth")
        if dob and dob > timezone.localdate():
            raise forms.ValidationError("Tug'ilgan sana bugungi kundan katta bo'lishi mumkin emas.")
        return dob


class VisitForm(forms.ModelForm):
    class Meta:
        model = Visit
        fields = [
            "patient",
            "assigned_doctor",
            "queue_status",
            "chief_complaint",
            "diagnosis",
            "clinical_notes",
            "payment_method",
            "total_amount",
            "amount_paid",
        ]
        labels = {
            "patient": "Bemor",
            "assigned_doctor": "Shifokor",
            "queue_status": "Navbat holati",
            "chief_complaint": "Asosiy shikoyat",
            "diagnosis": "Tashxis",
            "clinical_notes": "Klinik izohlar",
            "payment_method": "To'lov turi",
            "total_amount": "Umumiy summa",
            "amount_paid": "To'langan summa",
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["assigned_doctor"].queryset = StaffUser.objects.filter(role=StaffUser.Role.DOCTOR)

    def clean(self):
        cleaned = super().clean()
        total = cleaned.get("total_amount")
        paid = cleaned.get("amount_paid")
        if total is not None and paid is not None and paid > total:
            raise forms.ValidationError("To'langan summa umumiy summadan katta bo'lishi mumkin emas.")
        return cleaned


class AppointmentForm(forms.ModelForm):
    class Meta:
        model = Appointment
        fields = ["patient", "doctor", "scheduled_at", "status", "reason"]
        widgets = {"scheduled_at": forms.DateTimeInput(attrs={"type": "datetime-local"})}
        labels = {
            "patient": "Bemor",
            "doctor": "Shifokor",
            "scheduled_at": "Qabul vaqti",
            "status": "Holat",
            "reason": "Sabab",
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["doctor"].queryset = StaffUser.objects.filter(role=StaffUser.Role.DOCTOR)


class MedicalRecordForm(forms.ModelForm):
    class Meta:
        model = MedicalRecord
        fields = ["patient", "visit", "diagnosis", "treatment_plan", "doctor_notes", "attachments_url"]
        labels = {
            "patient": "Bemor",
            "visit": "Tashrif",
            "diagnosis": "Tashxis",
            "treatment_plan": "Davolash rejasi",
            "doctor_notes": "Shifokor qaydlari",
            "attachments_url": "Fayl havolasi",
        }


class PrescriptionTextForm(forms.Form):
    prescriptions = forms.CharField(
        required=False,
        widget=forms.Textarea(attrs={"rows": 5}),
        label="Dori ro'yxati",
        help_text=(
            "Har qator: dori_nomi|doza|qabul_tebrigi|kun_soni|izoh. "
            "Masalan: Paracetamol|500mg|Kuniga 2 mahal|5|Ovqatdan keyin."
        ),
    )


class DebtPaymentForm(forms.Form):
    amount = forms.DecimalField(max_digits=10, decimal_places=2, min_value=0.01, label="To'lov summasi")
    payment_method = forms.ChoiceField(
        choices=[
            (Visit.PaymentMethod.CASH, "Naqd"),
            (Visit.PaymentMethod.CARD, "Karta"),
        ],
        label="To'lov turi",
    )

    def __init__(self, *args, max_debt=None, **kwargs):
        super().__init__(*args, **kwargs)
        self.max_debt = max_debt

    def clean_amount(self):
        amount = self.cleaned_data["amount"]
        if self.max_debt is not None and amount > self.max_debt:
            raise forms.ValidationError("To'lov summasi bemorning joriy qarzidan katta bo'lishi mumkin emas.")
        return amount
