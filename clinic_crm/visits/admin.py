from django.contrib import admin

from .models import Medicine, PrescriptionItem, Visit


class PrescriptionInline(admin.TabularInline):
    model = PrescriptionItem
    extra = 1


@admin.register(Visit)
class VisitAdmin(admin.ModelAdmin):
    list_display = (
        "id",
        "patient",
        "assigned_doctor",
        "queue_status",
        "payment_method",
        "total_amount",
        "amount_paid",
        "has_debt",
        "arrival_time",
    )
    list_filter = ("queue_status", "payment_method", "has_debt", "arrival_time")
    search_fields = ("patient__first_name", "patient__last_name", "assigned_doctor__username")
    inlines = [PrescriptionInline]


@admin.register(Medicine)
class MedicineAdmin(admin.ModelAdmin):
    search_fields = ("name",)
