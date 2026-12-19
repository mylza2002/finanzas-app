"""Ciclo de vida de un ítem: crear, archivar (cerrar período) y activar (abrir/extender período)."""

from datetime import date

from django.db import transaction

from ..models import Item, ItemPeriodo
from .errores import ReglaDeNegocio


def dia(anio: int, mes: int) -> date:
    if not 1 <= mes <= 12:
        raise ReglaDeNegocio("Mes inválido")
    return date(anio, mes, 1)


def activo_en(item: Item, anio: int, mes: int) -> bool:
    d = dia(anio, mes)
    return any(p.desde <= d and (p.hasta is None or d <= p.hasta) for p in item.periodos.all())


@transaction.atomic
def crear_item(usuario, nombre: str, tipo: str, anio: int, mes: int, redondeado: int = 0) -> Item:
    nombre = nombre.strip()
    if not nombre:
        raise ReglaDeNegocio("El nombre es obligatorio")
    if tipo not in Item.Tipo.values:
        raise ReglaDeNegocio("Tipo de ítem inválido")
    if Item.objects.filter(usuario=usuario, nombre__iexact=nombre).exists():
        raise ReglaDeNegocio("Ya existe un ítem con ese nombre (incluso archivado): actívalo o usa otro nombre")
    item = Item.objects.create(usuario=usuario, nombre=nombre, tipo=tipo, redondeado=redondeado)
    ItemPeriodo.objects.create(item=item, desde=dia(anio, mes))
    return item


@transaction.atomic
def archivar(item: Item, anio: int, mes: int) -> None:
    """Cierra el período que contiene el mes: el ítem se ve hasta ese mes (inclusive)."""
    d = dia(anio, mes)
    for p in item.periodos.all():
        if p.desde <= d and (p.hasta is None or d <= p.hasta):
            p.hasta = d
            p.save(update_fields=["hasta"])
            return
    raise ReglaDeNegocio("El ítem no está activo en ese mes")


@transaction.atomic
def activar(item: Item, anio: int, mes: int) -> None:
    """Activa el ítem desde el mes: adelanta el inicio del siguiente período o abre uno nuevo."""
    if activo_en(item, anio, mes):
        return
    d = dia(anio, mes)
    siguiente = item.periodos.filter(desde__gt=d).order_by("desde").first()
    if siguiente:
        siguiente.desde = d
        siguiente.save(update_fields=["desde"])
    else:
        ItemPeriodo.objects.create(item=item, desde=d)
