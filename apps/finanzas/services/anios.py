from django.db import transaction
from django.db.models import F, Q

from ..models import CostoMensual, Item
from .periodos import _bloquear, tipo_en


def costos_fijos_del_anio(usuario, anio: int):
    costos = (
        CostoMensual.objects.filter(item__usuario=usuario, anio=anio)
        .select_related("item")
        .prefetch_related("item__periodos")
    )
    return [c for c in costos if tipo_en(c.item, anio, c.mes) == Item.Tipo.FIJO]


def hay_costos_fijos_en_anio(usuario, anio: int) -> bool:
    antes_del_mes = Q(item__periodos__desde__year__lt=F("anio")) | Q(
        item__periodos__desde__year=F("anio"), item__periodos__desde__month__lte=F("mes")
    )
    despues_del_mes = (
        Q(item__periodos__hasta__isnull=True)
        | Q(item__periodos__hasta__year__gt=F("anio"))
        | Q(item__periodos__hasta__year=F("anio"), item__periodos__hasta__month__gte=F("mes"))
    )
    return CostoMensual.objects.filter(
        item__usuario=usuario,
        anio=anio,
        item__periodos__tipo=Item.Tipo.FIJO,
    ).filter(antes_del_mes, despues_del_mes).exists()


@transaction.atomic
def preparar_anio(usuario, anio: int) -> int:
    """Copia los costos fijos del año calendario anterior (sin pagos, movimientos ni ingresos).
    Devuelve cuántos registros creó. Es idempotente."""
    creados = 0
    costos_anteriores = costos_fijos_del_anio(usuario, anio - 1)
    for c in costos_anteriores:
        item = _bloquear(c.item)
        if tipo_en(item, anio, c.mes) != Item.Tipo.FIJO:
            continue
        _, nuevo = CostoMensual.objects.get_or_create(item=item, anio=anio, mes=c.mes, defaults={"monto": c.monto})
        if nuevo:
            Item.objects.filter(pk=item.pk).update(version=item.version + 1)
        creados += nuevo
    return creados
