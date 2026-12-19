from ..models import CostoMensual, Item
from .errores import ReglaDeNegocio
from .periodos import activo_en


def _validar(item: Item, anio: int, mes: int) -> None:
    if not activo_en(item, anio, mes):
        raise ReglaDeNegocio("El ítem no está activo en ese mes")


def fijar_costo(item: Item, anio: int, mes: int, monto: int) -> CostoMensual:
    _validar(item, anio, mes)
    if item.tipo != Item.Tipo.FIJO:
        raise ReglaDeNegocio("El costo de un ítem variable es la suma de sus movimientos")
    if monto < 0:
        raise ReglaDeNegocio("El monto no puede ser negativo")
    obj, _ = CostoMensual.objects.update_or_create(item=item, anio=anio, mes=mes, defaults={"monto": monto})
    return obj


def marcar_pago(item: Item, anio: int, mes: int, pagado: bool) -> CostoMensual:
    _validar(item, anio, mes)
    obj, _ = CostoMensual.objects.update_or_create(item=item, anio=anio, mes=mes, defaults={"pagado": pagado})
    return obj
