from django.db import transaction
from django.db.models import Sum

from ..models import CostoMensual, Item, Movimiento

DESC_FIJO_ANTERIOR = "Valor fijo anterior"


@transaction.atomic
def cambiar_tipo(item: Item) -> Item:
    """fijo → variable: cada mes con costo>0 y sin movimientos genera un movimiento «Valor fijo anterior».
    variable → fijo: el costo de cada mes pasa a ser la suma de sus movimientos (que se conservan)."""
    if item.tipo == Item.Tipo.FIJO:
        for c in CostoMensual.objects.filter(item=item, monto__gt=0):
            if not Movimiento.objects.filter(
                item=item, anio=c.anio, mes=c.mes, anulado_en__isnull=True
            ).exists():
                Movimiento.objects.create(
                    usuario=item.usuario,
                    item=item,
                    anio=c.anio,
                    mes=c.mes,
                    monto=c.monto,
                    descripcion=DESC_FIJO_ANTERIOR,
                )
        item.tipo = Item.Tipo.VARIABLE
    else:
        for r in Movimiento.objects.filter(item=item, anulado_en__isnull=True).values("anio", "mes").annotate(
            t=Sum("monto")
        ):
            CostoMensual.objects.update_or_create(item=item, anio=r["anio"], mes=r["mes"], defaults={"monto": r["t"]})
        item.tipo = Item.Tipo.FIJO
    item.save(update_fields=["tipo"])
    return item
