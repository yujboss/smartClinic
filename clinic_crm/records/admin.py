from django.contrib import admin

from .models import MedicalRecord


@admin.register(MedicalRecord)
class MedicalRecordAdmin(admin.ModelAdmin):
    list_display = ("id", "patient", "visit", "created_by", "created_at")
    search_fields = ("patient__first_name", "patient__last_name", "diagnosis")
    list_filter = ("created_at",)
