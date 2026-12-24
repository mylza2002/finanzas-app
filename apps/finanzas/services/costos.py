from django.db import transaction

from ..models import CostoMensual, Item
from .errores import ReglaDeNegocio
from .periodos import _bloquear, periodo_en


def _validar(item: Item, anio: int, mes: int):
    bloqueado = _bloquear(item)
    periodo = periodo_en(bloqueado, anio, mes)
    if not periodo:
        raise ReglaDeNegocio("El ítem no está activo en ese mes")
    return bloqueado, periodo


@transaction.atomic
def fijar_costo(item: Item, anio: int, mes: int, monto: int) -> CostoMensual:
    bloqueado, periodo = _validar(item, anio, mes)
    if periodo.tipo != Item.Tipo.FIJO:
        raise ReglaDeNegocio("El costo de un ítem variable es la suma de sus movimientos")
    if type(monto) is not int or monto < 0:
        raise ReglaDeNegocio("El monto no puede ser negativo")
    obj, _ = CostoMensual.objects.update_or_create(item=bloqueado, anio=anio, mes=mes, defaults={"monto": monto})
    Item.objects.filter(pk=bloqueado.pk).update(version=bloqueado.version + 1)
    return obj


@transaction.atomic
def marcar_pago(item: Item, anio: int, mes: int, pagado: bool) -> CostoMensual:
    bloqueado, _ = _validar(item, anio, mes)
    obj, _ = CostoMensual.objects.update_or_create(item=bloqueado, anio=anio, mes=mes, defaults={"pagado": pagado})
    Item.objects.filter(pk=bloqueado.pk).update(version=bloqueado.version + 1)
    return obj
