from django.contrib import admin
from django.contrib.auth import views as auth_views
from django.http import JsonResponse
from django.urls import path

from apps.finanzas import views as finanzas_views


def salud(_request):  # healthcheck para el balanceador / monitoreo
    return JsonResponse({"estado": "ok"})


urlpatterns = [
    path("admin/", admin.site.urls),
    path("salud/", salud, name="salud"),
    path("accounts/login/", auth_views.LoginView.as_view(template_name="registration/login.html"), name="login"),
    path("accounts/logout/", auth_views.LogoutView.as_view(), name="logout"),
    path("", finanzas_views.inicio, name="inicio"),
    path("costos/", finanzas_views.costos, name="costos"),
    path("ingresos/", finanzas_views.ingresos, name="ingresos"),
    path("gastos/", finanzas_views.gastos, name="gastos"),
]
