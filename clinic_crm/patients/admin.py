from django.contrib import admin

from .models import Patient


@admin.register(Patient)
class PatientAdmin(admin.ModelAdmin):
    list_display = ("id", "first_name", "last_name", "passport_id", "phone", "is_active", "created_at")
    list_filter = ("is_active", "gender", "created_at")
    search_fields = ("first_name", "last_name", "phone", "passport_id")
