from django.contrib import admin
from django.contrib.auth import views as auth_views
from django.contrib.auth.decorators import login_required
from django.http import JsonResponse
from django.shortcuts import render
from django.urls import path


def salud(_request):  # healthcheck para el balanceador / monitoreo
    return JsonResponse({"estado": "ok"})


@login_required
def inicio(request):
    return render(request, "inicio.html")


urlpatterns = [
    path("admin/", admin.site.urls),
    path("salud/", salud, name="salud"),
    path("accounts/login/", auth_views.LoginView.as_view(template_name="registration/login.html"), name="login"),
    path("accounts/logout/", auth_views.LogoutView.as_view(), name="logout"),
    path("", inicio, name="inicio"),
]
