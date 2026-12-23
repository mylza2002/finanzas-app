from urllib.parse import urlencode

from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.http import Http404, HttpResponseNotAllowed
from django.shortcuts import redirect, render
from django.urls import reverse
from django.utils import timezone
from django.views.decorators.vary import vary_on_headers

from .forms import CostoForm, GastoForm, IngresoForm, ItemForm, MovimientoEdicionForm, PagoForm
from .models import CostoMensual, Ingreso, Item, Movimiento
from .services.anios import preparar_anio
from .services.calculos import datos_anuales, detalle_mes, resumen_mes
from .services.costos import fijar_costo, marcar_pago
from .services.errores import ReglaDeNegocio
from .services.ingresos import registrar_ingreso
from .services.movimientos import anular_movimiento, editar_movimiento, registrar_movimiento, restaurar_movimiento
from .services.periodos import activar, activo_en, crear_item

MESES = (
    "Enero",
    "Febrero",
    "Marzo",
    "Abril",
    "Mayo",
    "Junio",
    "Julio",
    "Agosto",
    "Septiembre",
    "Octubre",
    "Noviembre",
    "Diciembre",
)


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


def _costos_context(request, anio, mes):
    lineas = detalle_mes(request.user, anio, mes)
    items_usuario = list(Item.objects.filter(usuario=request.user).prefetch_related("periodos"))
    movimientos = list(
        Movimiento.objects.filter(usuario=request.user, anio=anio, mes=mes, anulado_en__isnull=True)
        .select_related("item")
        .order_by("id")
    )
    por_item = {linea.item.id: [] for linea in lineas}
    adicionales = []
    for movimiento in movimientos:
        if movimiento.item_id is None:
            adicionales.append(movimiento)
        elif movimiento.item_id in por_item:
            por_item[movimiento.item_id].append(movimiento)
    contexto = {
        "anio": anio,
        "mes": mes,
        "mes_nombre": MESES[mes - 1],
        "lineas": lineas,
        "items_inactivos": [item for item in items_usuario if not activo_en(item, anio, mes)],
        "resumen": resumen_mes(request.user, anio, mes),
        "movimientos_por_item": por_item,
        "movimientos_adicionales": adicionales,
        "item_form": ItemForm(initial={"anio": anio, "mes": mes}),
    }
    movimiento_id = request.session.get("movimiento_para_deshacer")
    if movimiento_id:
        movimiento = Movimiento.objects.filter(
            usuario=request.user, pk=movimiento_id, anulado_en__isnull=False, anio=anio, mes=mes
        ).first()
        if movimiento:
            restante = 5 - (timezone.now() - movimiento.anulado_en).total_seconds()
            if restante > 0:
                contexto["movimiento_para_deshacer"] = movimiento
                contexto["deshacer_segundos"] = max(1, int(restante + 0.99))
            else:
                del request.session["movimiento_para_deshacer"]
        else:
            del request.session["movimiento_para_deshacer"]
    return contexto


@login_required
@vary_on_headers("HX-Request")
def inicio(request):
    anio, mes = _periodo(request)
    datos = datos_anuales(request.user, anio)
    resumen = datos.resumenes[mes - 1]
    lineas = datos.lineas_por_mes[mes]
    mayores_costos = sorted(lineas, key=lambda linea: linea.costo, reverse=True)[:6]
    maximo_costo = max((linea.costo for linea in mayores_costos), default=0)
    mayores_costos = [
        {"nombre": linea.item.nombre, "costo": linea.costo, "ancho": linea.costo * 100 // maximo_costo}
        for linea in mayores_costos
        if linea.costo > 0
    ]
    contexto = {
        "anio": anio,
        "mes": mes,
        "mes_nombre": MESES[mes - 1],
        "resumen": resumen,
        "por_pagar": [linea for linea in lineas if linea.costo > 0 and not linea.pagado],
        "mayores_costos": mayores_costos,
        "resumenes_anuales": [
            {"nombre": MESES[item.mes - 1], "resumen": item} for item in datos.resumenes
        ],
        "totales_anuales": {
            "ingresos": sum(item.ingresos for item in datos.resumenes),
            "total": sum(item.total for item in datos.resumenes),
            "adicionales": sum(item.adicionales for item in datos.resumenes),
            "saldo_actual": sum(item.saldo_actual for item in datos.resumenes),
            "pendiente": sum(item.pendiente for item in datos.resumenes),
        },
        "gasto_form": GastoForm(usuario=request.user, initial={"anio": anio, "mes": mes}),
        "sin_datos": not Item.objects.filter(usuario=request.user).exists()
        and not Ingreso.objects.filter(usuario=request.user).exists()
        and not request.user.movimientos.filter(anulado_en__isnull=True).exists(),
    }
    return render(request, "inicio.html", contexto)


@login_required
@vary_on_headers("HX-Request")
def costos(request):
    anio, mes = _periodo(request)
    contexto = _costos_context(request, anio, mes)
    if request.method == "POST":
        if request.POST.get("modo") == "activar":
            try:
                item_id = int(request.POST["item_id"])
            except (KeyError, TypeError, ValueError):
                messages.error(request, "Selecciona un ítem existente para activarlo.")
                return _periodo_redirect("inicio", anio, mes)
            item = Item.objects.filter(usuario=request.user, pk=item_id).first()
            if item is None:
                messages.error(request, "El ítem no está disponible para esta cuenta.")
                return _periodo_redirect("inicio", anio, mes)
            try:
                activar(item, anio, mes)
            except ReglaDeNegocio as exc:
                messages.error(request, str(exc))
            else:
                messages.success(request, f"{item.nombre} se activó desde {MESES[mes - 1]} {anio}.")
            destino = "inicio" if request.POST.get("origen") == "pagina_unica" else "costos"
            return _periodo_redirect(destino, anio, mes)

        datos = request.POST.copy()
        if datos.get("tipo_selector") == "checkbox":
            datos["tipo"] = Item.Tipo.VARIABLE if datos.get("variable") else Item.Tipo.FIJO
        form = ItemForm(datos)
        if form.is_valid():
            try:
                crear_item(request.user, form.cleaned_data["nombre"], form.cleaned_data["tipo"], anio, mes)
            except ReglaDeNegocio as exc:
                form.add_error(None, str(exc))
            else:
                messages.success(request, f"{form.cleaned_data['nombre']} se agregó a {MESES[mes - 1]} {anio}.")
                destino = "inicio" if request.POST.get("origen") == "pagina_unica" else "costos"
                return _periodo_redirect(destino, anio, mes)
        return _render_form(request, "costos.html", contexto, form, 422)
    contexto["item_form"] = ItemForm(initial={"anio": anio, "mes": mes})
    template = "partials/costos_mes_panel.html" if request.headers.get("HX-Request") == "true" else "costos.html"
    return render(request, template, contexto)


@login_required
@vary_on_headers("HX-Request")
def costos_anio(request):
    hoy = timezone.localdate()
    try:
        anio = int(request.GET.get("anio", hoy.year))
        if not 1900 <= anio <= 9999:
            raise ValueError
    except (TypeError, ValueError):
        anio = hoy.year
    try:
        mes_seleccionado = int(request.GET.get("mes", hoy.month))
        if not 1 <= mes_seleccionado <= 12:
            raise ValueError
    except (TypeError, ValueError):
        mes_seleccionado = hoy.month

    datos = datos_anuales(request.user, anio)
    resumenes = datos.resumenes
    lineas_por_mes = {mes: {linea.item.id: linea for linea in lineas} for mes, lineas in datos.lineas_por_mes.items()}
    items = list({linea.item.id: linea.item for lines in datos.lineas_por_mes.values() for linea in lines}.values())
    filas = []
    for item in items:
        celdas = [lineas_por_mes[mes].get(item.id) for mes in range(1, 13)]
        if any(celdas):
            filas.append({"item": item, "celdas": celdas, "total": sum(c.costo for c in celdas if c)})

    etiquetas = (
        ("Total de costos", "total"),
        ("Pagado", "pagado"),
        ("Pendiente por pagar", "pendiente"),
        ("Adicionales", "adicionales"),
        ("Total + adicionales", "total_adicionales"),
        ("Ingresos disponibles", "ingresos"),
        ("Saldo actual", "saldo_actual"),
        ("Saldo si pagas lo pendiente", "saldo_proyectado"),
    )
    resumen_filas = []
    for etiqueta, atributo in etiquetas:
        celdas = []
        for resumen in resumenes:
            if atributo == "total_adicionales":
                valor = resumen.total + resumen.adicionales
            else:
                valor = getattr(resumen, atributo)
            celdas.append(valor)
        resumen_filas.append({"etiqueta": etiqueta, "celdas": celdas, "total": sum(celdas)})

    item_popup = request.GET.get("item", "")
    linea_popup = None
    movimientos_popup = []
    if request.GET.get("popup"):
        if item_popup == "adicional":
            movimientos_popup = list(
                Movimiento.objects.filter(
                    usuario=request.user,
                    anio=anio,
                    mes=mes_seleccionado,
                    item__isnull=True,
                    anulado_en__isnull=True,
                ).order_by("id")
            )
        else:
            try:
                item_popup_id = int(item_popup)
            except (TypeError, ValueError):
                item_popup_id = None
            linea_popup = next(
                (linea for linea in datos.lineas_por_mes[mes_seleccionado] if linea.item.id == item_popup_id),
                None,
            )
            if linea_popup and linea_popup.item.tipo == Item.Tipo.VARIABLE:
                movimientos_popup = list(
                    Movimiento.objects.filter(
                        usuario=request.user,
                        anio=anio,
                        mes=mes_seleccionado,
                        item=linea_popup.item,
                        anulado_en__isnull=True,
                    ).order_by("id")
                )

    contexto = {
            "anio": anio,
            "meses": range(1, 13),
            "mes_seleccionado": mes_seleccionado,
            "mes_nombre": MESES[mes_seleccionado - 1],
            "filas": filas,
            "resumen_filas": resumen_filas,
            "detalle": datos.lineas_por_mes[mes_seleccionado],
            "resumen_detalle": resumenes[mes_seleccionado - 1],
            "item_popup": item_popup,
            "linea_popup": linea_popup,
            "movimientos_popup": movimientos_popup,
            "preparados": request.GET.get("preparados"),
            "tiene_costos_fijos_previos": CostoMensual.objects.filter(
                item__usuario=request.user,
                item__tipo=Item.Tipo.FIJO,
                anio=anio - 1,
            ).exists(),
        }
    template = "partials/costos_anio_panel.html" if request.headers.get("HX-Request") == "true" else "costos_anio.html"
    return render(request, template, contexto)


@login_required
def preparar_costos_anio_view(request):
    if request.method != "POST":
        return HttpResponseNotAllowed(["POST"])
    try:
        anio = int(request.POST["anio"])
        mes = int(request.POST.get("mes", timezone.localdate().month))
        if not 1900 <= anio <= 9999 or not 1 <= mes <= 12:
            raise ValueError
    except (KeyError, TypeError, ValueError):
        anio, mes = timezone.localdate().year, timezone.localdate().month
    creados = preparar_anio(request.user, anio)
    return redirect(f"{reverse('costos_anio')}?{urlencode({'anio': anio, 'mes': mes, 'preparados': creados})}")


@login_required
def fijar_costo_view(request, item_id, anio, mes):
    if request.method != "POST":
        return HttpResponseNotAllowed(["POST"])
    item = Item.objects.filter(usuario=request.user, pk=item_id).first()
    if item is None:
        raise Http404
    form = CostoForm(request.POST)
    contexto = _costos_context(request, anio, mes)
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
def marcar_pago_view(request, item_id, anio, mes):
    if request.method != "POST":
        return HttpResponseNotAllowed(["POST"])
    item = Item.objects.filter(usuario=request.user, pk=item_id).first()
    if item is None:
        raise Http404
    form = PagoForm(request.POST)
    if form.is_valid():
        try:
            marcar_pago(item, anio, mes, form.cleaned_data["pagado"])
        except ReglaDeNegocio as exc:
            contexto = _costos_context(request, anio, mes)
            contexto["error"] = str(exc)
            return render(request, "costos.html", contexto, status=422)
        return _periodo_redirect("costos", anio, mes)
    contexto = _costos_context(request, anio, mes)
    contexto["error"] = "No se pudo actualizar la marca de pago"
    return render(request, "costos.html", contexto, status=422)


@login_required
@vary_on_headers("HX-Request")
def ingresos(request):
    anio, mes = _periodo(request)
    queryset = list(Ingreso.objects.filter(usuario=request.user, anio=anio).order_by("mes", "id"))
    resumenes = datos_anuales(request.user, anio).resumenes
    resumen = resumenes[mes - 1]
    contexto = {
        "anio": anio,
        "mes": mes,
        "mes_nombre": MESES[mes - 1],
        "ingresos": [registro for registro in queryset if registro.mes == mes],
        "total_ingresos_anio": sum(item.ingresos for item in resumenes),
        "totales_categoria_anio": {
            Ingreso.Categoria.SUELDO: sum(item.sueldo for item in resumenes),
            Ingreso.Categoria.ADICIONAL: sum(item.adicional for item in resumenes),
            Ingreso.Categoria.DESCUENTO: sum(item.descuento for item in resumenes),
        },
        "meses_ingresos": [
            {
                "mes": numero,
                "nombre": MESES[numero - 1],
                "resumen": resumen_mes,
                "registros": [registro for registro in queryset if registro.mes == numero],
                "categorias": tuple(
                    (
                        categoria.label,
                        total,
                        [
                            registro
                            for registro in queryset
                            if registro.mes == numero and registro.categoria == categoria
                        ],
                        categoria,
                    )
                    for categoria, total in (
                        (Ingreso.Categoria.SUELDO, resumen_mes.sueldo),
                        (Ingreso.Categoria.ADICIONAL, resumen_mes.adicional),
                        (Ingreso.Categoria.DESCUENTO, resumen_mes.descuento),
                    )
                ),
            }
            for numero, resumen_mes in enumerate(resumenes, start=1)
        ],
        "categorias": (
            (
                Ingreso.Categoria.SUELDO.label,
                resumen.sueldo,
                [i for i in queryset if i.mes == mes and i.categoria == Ingreso.Categoria.SUELDO],
            ),
            (
                Ingreso.Categoria.ADICIONAL.label,
                resumen.adicional,
                [i for i in queryset if i.mes == mes and i.categoria == Ingreso.Categoria.ADICIONAL],
            ),
            (
                Ingreso.Categoria.DESCUENTO.label,
                resumen.descuento,
                [i for i in queryset if i.mes == mes and i.categoria == Ingreso.Categoria.DESCUENTO],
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
    contexto["form"] = IngresoForm(initial={"anio": anio, "mes": mes, "categoria": Ingreso.Categoria.SUELDO})
    template = "partials/ingresos_panel.html" if request.headers.get("HX-Request") == "true" else "ingresos.html"
    return render(request, template, contexto)


@login_required
def gastos(request):
    anio, mes = _periodo(request)
    movimientos = request.user.movimientos.filter(
        anio=anio, mes=mes, anulado_en__isnull=True
    ).select_related("item").order_by("-id")
    contexto = {"anio": anio, "mes": mes, "mes_nombre": MESES[mes - 1], "movimientos": movimientos}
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
            if request.POST.get("origen") == "pagina_unica":
                messages.success(request, "Gasto guardado.")
                return _periodo_redirect("inicio", anio, mes)
            return _periodo_redirect("gastos", anio, mes)
    movimientos = request.user.movimientos.filter(
        anio=anio, mes=mes, anulado_en__isnull=True
    ).select_related("item").order_by("-id")
    contexto = {"anio": anio, "mes": mes, "movimientos": movimientos}
    return _render_form(request, "gastos.html", contexto, form, 422)


@login_required
def gestionar_movimiento_view(request, movimiento_id):
    if request.method != "POST":
        return HttpResponseNotAllowed(["POST"])
    try:
        anio, mes = int(request.POST["anio"]), int(request.POST["mes"])
    except (KeyError, TypeError, ValueError):
        anio, mes = _periodo(request)
    accion = request.POST.get("accion")
    if accion == "editar":
        form = MovimientoEdicionForm(request.POST)
        if form.is_valid():
            try:
                editar_movimiento(
                    request.user,
                    movimiento_id,
                    monto=form.cleaned_data["monto"],
                    descripcion=form.cleaned_data["descripcion"],
                )
            except ReglaDeNegocio as exc:
                form.add_error(None, str(exc))
            else:
                return _periodo_redirect("costos", anio, mes)
        contexto = _costos_context(request, anio, mes)
        contexto.update(movimiento_error_id=movimiento_id, movimiento_form=form)
        return render(request, "costos.html", contexto, status=422)
    if accion == "eliminar":
        try:
            movimiento = anular_movimiento(request.user, movimiento_id)
        except ReglaDeNegocio as exc:
            contexto = _costos_context(request, anio, mes)
            contexto["error"] = str(exc)
            return render(request, "costos.html", contexto, status=422)
        request.session["movimiento_para_deshacer"] = movimiento.id
        return _periodo_redirect("costos", anio, mes)
    contexto = _costos_context(request, anio, mes)
    contexto["error"] = "Acción de gasto inválida"
    return render(request, "costos.html", contexto, status=422)


@login_required
def deshacer_movimiento_view(request, movimiento_id):
    if request.method != "POST":
        return HttpResponseNotAllowed(["POST"])
    anio, mes = _periodo(request)
    if request.session.get("movimiento_para_deshacer") != movimiento_id:
        contexto = _costos_context(request, anio, mes)
        contexto["error"] = "No hay un gasto reciente para deshacer"
        return render(request, "costos.html", contexto, status=422)
    try:
        restaurar_movimiento(request.user, movimiento_id)
    except ReglaDeNegocio as exc:
        del request.session["movimiento_para_deshacer"]
        contexto = _costos_context(request, anio, mes)
        contexto["error"] = str(exc)
        return render(request, "costos.html", contexto, status=422)
    del request.session["movimiento_para_deshacer"]
    return _periodo_redirect("costos", anio, mes)
