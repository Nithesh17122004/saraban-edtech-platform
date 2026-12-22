from django.contrib import admin
from django.http import JsonResponse
from django.urls import path
from accounts.views import RegisterInstitutionView, LoginView, LogoutView, MeView, InstitutionContextView


def health(request):
    return JsonResponse({"status": "ok", "service": "saraban-edtech-api"})


urlpatterns = [
    path("admin/", admin.site.urls),
    path("api/health/", health, name="health"),
    path("api/auth/register-institution/", RegisterInstitutionView.as_view(), name="register-institution"),
    path("api/auth/login/", LoginView.as_view(), name="login"),
    path("api/auth/logout/", LogoutView.as_view(), name="logout"),
    path("api/auth/me/", MeView.as_view(), name="me"),
    path("api/auth/institution-context/", InstitutionContextView.as_view(), name="institution-context"),
]
