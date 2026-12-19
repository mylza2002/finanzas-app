from urllib.parse import urlencode

from django.contrib.auth.decorators import login_required
from django.http import Http404, HttpResponseNotAllowed
from django.shortcuts import redirect, render
from django.urls import reverse
from django.utils import timezone

from .forms import CostoForm, GastoForm, IngresoForm, ItemForm
from .models import Ingreso, Item
from .services.calculos import detalle_mes, resumen_mes
from .services.costos import fijar_costo
from .services.errores import ReglaDeNegocio
from .services.ingresos import registrar_ingreso
from .services.movimientos import registrar_movimiento
from .services.periodos import crear_item


def _periodo(request):
    hoy = timezone.localdate()
    params = request.POST if request.method == "POST" else request.GET
    try:
        anio, mes = int(params.get("anio", hoy.year)), int(params.get("mes", hoy.month))
        if not 1900 <= anio <= 9999 or not 1 <= mes <= 12:
            raise ValueError
    except (TypeError, ValueError):
        anio, mes = hoy.year, hoy.month
    return anio, mes


def _periodo_redirect(nombre, anio, mes):
    return redirect(f"{reverse(nombre)}?{urlencode({'anio': anio, 'mes': mes})}")


def _render_form(request, template, context, form, status=200):
    context["form"] = form
    if isinstance(form, ItemForm):
        context["item_form"] = form
    if isinstance(form, CostoForm):
        context["costo_form"] = form
    return render(request, template, context, status=status)


@login_required
def inicio(request):
    anio, mes = _periodo(request)
    resumen = resumen_mes(request.user, anio, mes)
    contexto = {
        "anio": anio,
        "mes": mes,
        "resumen": resumen,
        "sin_datos": not Item.objects.filter(usuario=request.user).exists()
        and not Ingreso.objects.filter(usuario=request.user).exists()
        and not request.user.movimientos.exists(),
    }
    return render(request, "inicio.html", contexto)


@login_required
def costos(request):
    anio, mes = _periodo(request)
    contexto = {"anio": anio, "mes": mes, "lineas": detalle_mes(request.user, anio, mes)}
    if request.method == "POST":
        form = ItemForm(request.POST)
        if form.is_valid():
            try:
                crear_item(request.user, form.cleaned_data["nombre"], form.cleaned_data["tipo"], anio, mes)
            except ReglaDeNegocio as exc:
                form.add_error(None, str(exc))
            else:
                return _periodo_redirect("costos", anio, mes)
        return _render_form(request, "costos.html", contexto, form, 422)
    contexto["item_form"] = ItemForm(initial={"anio": anio, "mes": mes})
    return render(request, "costos.html", contexto)


@login_required
def fijar_costo_view(request, item_id, anio, mes):
    if request.method != "POST":
        return HttpResponseNotAllowed(["POST"])
    item = Item.objects.filter(usuario=request.user, pk=item_id).first()
    if item is None:
        raise Http404
    form = CostoForm(request.POST)
    contexto = {"anio": anio, "mes": mes, "lineas": detalle_mes(request.user, anio, mes)}
    if form.is_valid():
        try:
            fijar_costo(item, anio, mes, form.cleaned_data["monto"])
        except ReglaDeNegocio as exc:
            form.add_error(None, str(exc))
        else:
            return _periodo_redirect("costos", anio, mes)
    contexto["costo_form"] = form
    contexto["costo_error_item"] = item_id
    contexto["item_form"] = ItemForm(initial={"anio": anio, "mes": mes})
    return render(request, "costos.html", contexto, status=422)


@login_required
def ingresos(request):
    anio, mes = _periodo(request)
    queryset = list(Ingreso.objects.filter(usuario=request.user, anio=anio, mes=mes).order_by("id"))
    resumen = resumen_mes(request.user, anio, mes)
    contexto = {
        "anio": anio,
        "mes": mes,
        "ingresos": queryset,
        "categorias": (
            (
                Ingreso.Categoria.SUELDO.label,
                resumen.sueldo,
                [i for i in queryset if i.categoria == Ingreso.Categoria.SUELDO],
            ),
            (
                Ingreso.Categoria.ADICIONAL.label,
                resumen.adicional,
                [i for i in queryset if i.categoria == Ingreso.Categoria.ADICIONAL],
            ),
            (
                Ingreso.Categoria.DESCUENTO.label,
                resumen.descuento,
                [i for i in queryset if i.categoria == Ingreso.Categoria.DESCUENTO],
            ),
        ),
    }
    if request.method == "POST":
        form = IngresoForm(request.POST)
        if form.is_valid():
            try:
                datos = {key: value for key, value in form.cleaned_data.items() if key not in {"anio", "mes"}}
                registrar_ingreso(request.user, anio=anio, mes=mes, **datos)
            except ReglaDeNegocio as exc:
                form.add_error(None, str(exc))
            else:
                return _periodo_redirect("ingresos", anio, mes)
        return _render_form(request, "ingresos.html", contexto, form, 422)
    return _render_form(
        request,
        "ingresos.html",
        contexto,
        IngresoForm(initial={"anio": anio, "mes": mes, "categoria": Ingreso.Categoria.SUELDO}),
    )


@login_required
def gastos(request):
    anio, mes = _periodo(request)
    movimientos = request.user.movimientos.filter(anio=anio, mes=mes).select_related("item").order_by("-id")
    contexto = {"anio": anio, "mes": mes, "movimientos": movimientos}
    return _render_form(
        request, "gastos.html", contexto, GastoForm(usuario=request.user, initial={"anio": anio, "mes": mes})
    )


@login_required
def registrar_gasto_view(request):
    if request.method != "POST":
        return HttpResponseNotAllowed(["POST"])
    anio, mes = _periodo(request)
    form = GastoForm(request.POST, usuario=request.user)
    if form.is_valid():
        try:
            datos = {key: value for key, value in form.cleaned_data.items() if key not in {"anio", "mes"}}
            registrar_movimiento(request.user, anio=anio, mes=mes, **datos)
        except ReglaDeNegocio as exc:
            form.add_error(None, str(exc))
        else:
            return _periodo_redirect("gastos", anio, mes)
    movimientos = request.user.movimientos.filter(anio=anio, mes=mes).select_related("item").order_by("-id")
    contexto = {"anio": anio, "mes": mes, "movimientos": movimientos}
    return _render_form(request, "gastos.html", contexto, form, 422)
