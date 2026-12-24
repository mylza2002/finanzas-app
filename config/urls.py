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
    path("resumen/", finanzas_views.inicio, name="resumen"),
    path("costos/", finanzas_views.costos, name="costos"),
    path("costos/anio/", finanzas_views.costos_anio, name="costos_anio"),
    path("costos/anio/preparar/", finanzas_views.preparar_costos_anio_view, name="preparar_costos_anio"),
    path("items/", finanzas_views.costos, name="crear_item"),
    path("items/<int:item_id>/<int:anio>/<int:mes>/<str:accion>/", finanzas_views.operar_item_view, name="operar_item"),
    path(
        "items/operaciones/<int:operacion_id>/deshacer/",
        finanzas_views.deshacer_operacion_item_view,
        name="deshacer_operacion_item",
    ),
    path("costos/<int:item_id>/<int:anio>/<int:mes>/costo/", finanzas_views.fijar_costo_view, name="fijar_costo"),
    path("costos/<int:item_id>/<int:anio>/<int:mes>/pago/", finanzas_views.marcar_pago_view, name="marcar_pago"),
    path("ingresos/", finanzas_views.ingresos, name="ingresos"),
    path("gastos/", finanzas_views.gastos, name="gastos"),
    path("movimientos/", finanzas_views.registrar_gasto_view, name="registrar_gasto"),
    path("movimientos/<int:movimiento_id>/", finanzas_views.gestionar_movimiento_view, name="gestionar_movimiento"),
    path(
        "movimientos/<int:movimiento_id>/deshacer/",
        finanzas_views.deshacer_movimiento_view,
        name="deshacer_movimiento",
    ),
]
