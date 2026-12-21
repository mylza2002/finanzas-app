from ..models import CostoMensual, Item
from .periodos import activo_en


def preparar_anio(usuario, anio: int) -> int:
    """Copia los costos fijos del año calendario anterior (sin pagos, movimientos ni ingresos).
    Devuelve cuántos registros creó. Es idempotente."""
    creados = 0
    costos_anteriores = (
        CostoMensual.objects.filter(item__usuario=usuario, item__tipo=Item.Tipo.FIJO, anio=anio - 1)
        .select_related("item")
        .prefetch_related("item__periodos")
    )
    for c in costos_anteriores:
        if not activo_en(c.item, anio, c.mes):
            continue
        _, nuevo = CostoMensual.objects.get_or_create(item=c.item, anio=anio, mes=c.mes, defaults={"monto": c.monto})
        creados += nuevo
    return creados
