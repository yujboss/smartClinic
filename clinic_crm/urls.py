from django.contrib import admin
from django.urls import include, path
from django.contrib.auth import views as auth_views
from django.contrib.auth import logout
from django.http import HttpResponse
from django.shortcuts import redirect

admin.site.site_header = "Ibrohim Hoji Poliklinikasi - Admin"
admin.site.site_title = "Ibrohim Hoji Poliklinikasi"
admin.site.index_title = "Boshqaruv paneli"

urlpatterns = [
    path(
        ".well-known/appspecific/com.chrome.devtools.json",
        lambda request: HttpResponse(status=204),
    ),
    path("admin/", admin.site.urls),
    path("login/", auth_views.LoginView.as_view(template_name="registration/login.html"), name="login"),
    path(
        "logout/",
        lambda request: (logout(request), redirect("patient_dashboard"))[1],
        name="logout",
    ),
    path("", include("clinic_crm.patients.urls")),
]
