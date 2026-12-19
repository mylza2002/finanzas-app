from django.db.models import Max

from ..models import CostoMensual, Item


def preparar_anio(usuario, anio: int) -> int:
    """Copia los costos de ítems FIJOS del año anterior más reciente (sin pagos, movimientos ni ingresos).
    Devuelve cuántos registros creó. Es idempotente."""
    previo = CostoMensual.objects.filter(item__usuario=usuario, item__tipo=Item.Tipo.FIJO, anio__lt=anio).aggregate(
        a=Max("anio")
    )["a"]
    if previo is None:
        return 0
    creados = 0
    for c in CostoMensual.objects.filter(item__usuario=usuario, item__tipo=Item.Tipo.FIJO, anio=previo):
        _, nuevo = CostoMensual.objects.get_or_create(item=c.item, anio=anio, mes=c.mes, defaults={"monto": c.monto})
        creados += nuevo
    return creados
