"""Resolución y ciclo de vida de los períodos de actividad de un ítem."""

from datetime import date

from django.db import IntegrityError, transaction
from django.db.models import Q

from ..models import CostoMensual, EpisodioVariable, Item, ItemPeriodo, Movimiento, OperacionItem
from .errores import ReglaDeNegocio
from .operaciones_items import capturar_estado, registrar_operacion


def dia(anio: int, mes: int) -> date:
    if not 1 <= mes <= 12:
        raise ReglaDeNegocio("Mes inválido")
    return date(anio, mes, 1)


def periodo_en(item: Item, anio: int, mes: int) -> ItemPeriodo | None:
    """Devuelve el único período activo del mes, usando el prefetch cuando existe."""
    d = dia(anio, mes)
    return next((p for p in item.periodos.all() if p.desde <= d and (p.hasta is None or d <= p.hasta)), None)


def tipo_en(item: Item, anio: int, mes: int) -> str | None:
    periodo = periodo_en(item, anio, mes)
    return periodo.tipo if periodo else None


def episodio_en(item: Item, anio: int, mes: int) -> EpisodioVariable | None:
    periodo = periodo_en(item, anio, mes)
    if not periodo or periodo.tipo != Item.Tipo.VARIABLE:
        return None
    return periodo.episodio_variable


def activo_en(item: Item, anio: int, mes: int) -> bool:
    return periodo_en(item, anio, mes) is not None


def ultimo_tipo_conocido(item: Item, anio: int, mes: int) -> str:
    d = dia(anio, mes)
    periodos = list(item.periodos.all())
    anteriores = [periodo for periodo in periodos if periodo.desde < d]
    if anteriores:
        return max(anteriores, key=lambda periodo: periodo.desde).tipo
    futuros = [periodo for periodo in periodos if periodo.desde > d]
    return min(futuros, key=lambda periodo: periodo.desde).tipo if futuros else Item.Tipo.FIJO


def items_variables_activos(usuario, anio: int, mes: int):
    d = dia(anio, mes)
    return (
        Item.objects.filter(
            usuario=usuario,
            periodos__tipo=Item.Tipo.VARIABLE,
            periodos__desde__lte=d,
            periodos__episodio_variable__isnull=False,
        )
        .filter(Q(periodos__hasta__isnull=True) | Q(periodos__hasta__gte=d))
        .distinct()
        .order_by("orden", "id")
    )


def impactos_archivo(items, anio: int, mes: int) -> dict[int, dict[str, int]]:
    """Cuenta datos existentes que dejarán de ser efectivos al archivar después del mes elegido."""
    inicio = dia(anio, mes)
    activos = {item.id: periodo_en(item, anio, mes) for item in items}
    ids = set(activos)
    impactos = {item_id: {"costos": 0, "pagos": 0, "movimientos": 0} for item_id in ids}
    if not ids:
        return impactos
    costos = CostoMensual.objects.filter(item_id__in=ids, anio__gte=anio).values("item_id", "anio", "mes", "pagado")
    movimientos = Movimiento.objects.filter(item_id__in=ids, anulado_en__isnull=True, anio__gte=anio).values(
        "item_id", "anio", "mes"
    )
    for row in costos:
        periodo = activos[row["item_id"]]
        fecha = dia(row["anio"], row["mes"])
        if fecha > inicio and (periodo.hasta is None or fecha <= periodo.hasta):
            impactos[row["item_id"]]["costos"] += 1
            impactos[row["item_id"]]["pagos"] += int(row["pagado"])
    for row in movimientos:
        periodo = activos[row["item_id"]]
        fecha = dia(row["anio"], row["mes"])
        if fecha > inicio and (periodo.hasta is None or fecha <= periodo.hasta):
            impactos[row["item_id"]]["movimientos"] += 1
    return impactos


def _bloquear(item: Item) -> Item:
    return Item.objects.select_for_update().get(pk=item.pk, usuario_id=item.usuario_id)


def _crear_periodo(item: Item, desde: date, hasta: date | None, tipo: str) -> ItemPeriodo:
    episodio = EpisodioVariable.objects.create(item=item) if tipo == Item.Tipo.VARIABLE else None
    return ItemPeriodo.objects.create(
        item=item, desde=desde, hasta=hasta, tipo=tipo, episodio_variable=episodio
    )


@transaction.atomic
def crear_item(usuario, nombre: str, tipo: str, anio: int, mes: int, redondeado: int = 0) -> Item:
    nombre = nombre.strip()
    if not nombre:
        raise ReglaDeNegocio("El nombre es obligatorio")
    if tipo not in Item.Tipo.values:
        raise ReglaDeNegocio("Tipo de ítem inválido")
    d = dia(anio, mes)
    if Item.objects.filter(usuario=usuario, nombre__iexact=nombre).exists():
        raise ReglaDeNegocio("Ya existe un ítem con ese nombre (incluso archivado): actívalo o usa otro nombre")
    item = Item.objects.create(usuario=usuario, nombre=nombre, redondeado=redondeado)
    _crear_periodo(item, d, None, tipo)
    return item


@transaction.atomic
def archivar(item: Item, anio: int, mes: int):
    """Cierra el período que contiene el mes: el ítem se ve hasta ese mes (inclusive)."""
    bloqueado = _bloquear(item)
    d = dia(anio, mes)
    periodo = periodo_en(bloqueado, anio, mes)
    if periodo is None:
        raise ReglaDeNegocio("El ítem no está activo en ese mes")
    estado_previo = capturar_estado(bloqueado)
    periodo.hasta = d
    periodo.save(update_fields=["hasta"])
    Item.objects.filter(pk=bloqueado.pk).update(version=bloqueado.version + 1)
    return registrar_operacion(bloqueado, bloqueado.usuario, OperacionItem.Tipo.ARCHIVAR, estado_previo)


@transaction.atomic
def activar(item: Item, anio: int, mes: int, tipo: str | None = None) -> ItemPeriodo | None:
    """Reactiva sin rellenar huecos ni cambiar el tipo del período futuro ya configurado."""
    bloqueado = _bloquear(item)
    d = dia(anio, mes)
    if tipo is None:
        tipo = ultimo_tipo_conocido(bloqueado, anio, mes)
    if tipo not in Item.Tipo.values:
        raise ReglaDeNegocio("Tipo de ítem inválido")
    actual = periodo_en(bloqueado, anio, mes)
    if actual:
        if actual.tipo != tipo:
            raise ReglaDeNegocio("El ítem ya está activo con otro tipo en ese mes")
        return actual

    estado_previo = capturar_estado(bloqueado)

    siguiente = bloqueado.periodos.filter(desde__gt=d).order_by("desde").first()
    try:
        if siguiente and siguiente.tipo == tipo:
            siguiente.desde = d
            siguiente.save(update_fields=["desde"])
            periodo = siguiente
        else:
            fin = None
            if siguiente:
                if siguiente.desde.month == 1:
                    fin = date(siguiente.desde.year - 1, 12, 1)
                else:
                    fin = date(siguiente.desde.year, siguiente.desde.month - 1, 1)
            periodo = _crear_periodo(bloqueado, d, fin, tipo)
    except IntegrityError as exc:
        raise ReglaDeNegocio("El período cambió en otra operación; vuelve a cargar y reintenta") from exc
    Item.objects.filter(pk=bloqueado.pk).update(version=bloqueado.version + 1)
    periodo.operacion = registrar_operacion(bloqueado, bloqueado.usuario, OperacionItem.Tipo.ACTIVAR, estado_previo)
    return periodo
