from django.urls import path

from .views import (
    appointment_create,
    medical_record_create,
    patient_collect_debt,
    patient_create,
    patient_delete,
    patient_dashboard,
    patient_detail,
    patient_edit,
    patient_list,
    visit_create,
)

urlpatterns = [
    path("", patient_dashboard, name="patient_dashboard"),
    path("patients/", patient_list, name="patient_list"),
    path("patients/new/", patient_create, name="patient_create"),
    path("patients/<int:patient_id>/", patient_detail, name="patient_detail"),
    path("patients/<int:patient_id>/edit/", patient_edit, name="patient_edit"),
    path("patients/<int:patient_id>/delete/", patient_delete, name="patient_delete"),
    path("patients/<int:patient_id>/collect-debt/", patient_collect_debt, name="patient_collect_debt"),
    path("visits/new/", visit_create, name="visit_create"),
    path("appointments/new/", appointment_create, name="appointment_create"),
    path("records/new/", medical_record_create, name="medical_record_create"),
]
