from django.utils import timezone

from .models import CostoMensual, Ingreso, Movimiento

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


def periodo_global(request):
    hoy = timezone.localdate()
    parametros = request.POST if request.method == "POST" else request.GET
    try:
        anio = int(parametros.get("anio", hoy.year))
        mes = int(parametros.get("mes", hoy.month))
        if not 1900 <= anio <= 9999 or not 1 <= mes <= 12:
            raise ValueError
    except (TypeError, ValueError):
        anio, mes = hoy.year, hoy.month

    anios = {hoy.year, hoy.year + 1, anio}
    usuario = getattr(request, "user", None)
    if usuario is not None and usuario.is_authenticated:
        costos = CostoMensual.objects.filter(item__usuario=usuario).order_by().values_list("anio", flat=True)
        ingresos = Ingreso.objects.filter(usuario=usuario).order_by().values_list("anio", flat=True)
        movimientos = Movimiento.objects.filter(usuario=usuario).order_by().values_list("anio", flat=True)
        anios.update(costos.union(ingresos, movimientos))

    return {
        "anios_disponibles": sorted(anios),
        "anio_global": anio,
        "mes_global": mes,
        "meses_globales": tuple(enumerate(MESES, 1)),
    }
