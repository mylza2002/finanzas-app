from ..models import CostoMensual, Item


def preparar_anio(usuario, anio: int) -> int:
    """Copia los costos fijos del año calendario anterior (sin pagos, movimientos ni ingresos).
    Devuelve cuántos registros creó. Es idempotente."""
    creados = 0
    for c in CostoMensual.objects.filter(item__usuario=usuario, item__tipo=Item.Tipo.FIJO, anio=anio - 1):
        _, nuevo = CostoMensual.objects.get_or_create(item=c.item, anio=anio, mes=c.mes, defaults={"monto": c.monto})
        creados += nuevo
    return creados
