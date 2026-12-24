"""Conversiones temporales de tipo, con bases y movimientos separados por episodio."""

from datetime import date

from django.db import IntegrityError, transaction
from django.db.models import Sum

from ..models import BaseVariableMensual, CostoMensual, EpisodioVariable, Item, ItemPeriodo, Movimiento, OperacionItem
from .errores import ReglaDeNegocio
from .operaciones_items import capturar_estado, registrar_operacion
from .periodos import dia, periodo_en


def _meses_con_datos(item: Item, episodio: EpisodioVariable | None, desde: date, hasta: date | None):
    costos = CostoMensual.objects.filter(item=item, anio__gte=desde.year)
    movimientos = Movimiento.objects.filter(item=item, anulado_en__isnull=True, anio__gte=desde.year)
    bases = BaseVariableMensual.objects.none()
    if hasta:
        costos = costos.filter(anio__lte=hasta.year)
        movimientos = movimientos.filter(anio__lte=hasta.year)
    if episodio:
        movimientos = movimientos.filter(episodio_variable=episodio)
        bases = BaseVariableMensual.objects.filter(episodio=episodio, anio__gte=desde.year)
        if hasta:
            bases = bases.filter(anio__lte=hasta.year)

    meses = {(c.anio, c.mes) for c in costos}
    meses.update((m.anio, m.mes) for m in movimientos)
    meses.update((b.anio, b.mes) for b in bases)
    return {
        (anio, mes)
        for anio, mes in meses
        if (fecha := date(anio, mes, 1)) >= desde and (hasta is None or fecha <= hasta)
    }


def _valores_variables(episodio: EpisodioVariable) -> dict[tuple[int, int], int]:
    bases = {
        (base.anio, base.mes): base.monto
        for base in BaseVariableMensual.objects.filter(episodio=episodio)
    }
    movimientos = {
        (fila["anio"], fila["mes"]): fila["total"]
        for fila in Movimiento.objects.filter(episodio_variable=episodio, anulado_en__isnull=True)
        .values("anio", "mes")
        .annotate(total=Sum("monto"))
    }
    periodos = bases.keys() | movimientos.keys()
    return {periodo: bases.get(periodo, 0) + movimientos.get(periodo, 0) for periodo in periodos}


def _primer_dia_mes_anterior(anio: int, mes: int) -> date:
    return date(anio - 1, 12, 1) if mes == 1 else date(anio, mes - 1, 1)


def _crear_tramo(item: Item, desde: date, hasta: date | None, tipo: str) -> ItemPeriodo:
    episodio = EpisodioVariable.objects.create(item=item) if tipo == Item.Tipo.VARIABLE else None
    return ItemPeriodo.objects.create(
        item=item, desde=desde, hasta=hasta, tipo=tipo, episodio_variable=episodio
    )


@transaction.atomic
def cambiar_tipo(item: Item, anio: int, mes: int) -> ItemPeriodo:
    """Convierte desde el mes elegido, sin cambiar el costo efectivo ni meses anteriores."""
    bloqueado = Item.objects.select_for_update().get(pk=item.pk, usuario_id=item.usuario_id)
    desde = dia(anio, mes)
    periodo = periodo_en(bloqueado, anio, mes)
    if periodo is None:
        raise ReglaDeNegocio("No se puede convertir un ítem inactivo en el mes seleccionado")

    tipo_anterior = periodo.tipo
    hasta_original = periodo.hasta
    tipo_nuevo = Item.Tipo.VARIABLE if tipo_anterior == Item.Tipo.FIJO else Item.Tipo.FIJO
    episodio_anterior = periodo.episodio_variable if tipo_anterior == Item.Tipo.VARIABLE else None
    meses = _meses_con_datos(bloqueado, episodio_anterior, desde, periodo.hasta)
    valores_variables = _valores_variables(episodio_anterior) if episodio_anterior else {}
    estado_previo = capturar_estado(
        bloqueado, meses if tipo_anterior == Item.Tipo.VARIABLE else ()
    )

    try:
        if tipo_anterior == Item.Tipo.VARIABLE:
            if episodio_anterior is None:
                raise ReglaDeNegocio("El período variable no tiene un episodio asociado")
            for anio_dato, mes_dato in sorted(meses):
                costo, _ = CostoMensual.objects.get_or_create(
                    item=bloqueado, anio=anio_dato, mes=mes_dato, defaults={"monto": 0}
                )
                costo.monto = valores_variables.get((anio_dato, mes_dato), 0)
                costo.save(update_fields=["monto"])

        if desde == periodo.desde:
            periodo.tipo = tipo_nuevo
            periodo.episodio_variable = (
                EpisodioVariable.objects.create(item=bloqueado) if tipo_nuevo == Item.Tipo.VARIABLE else None
            )
            periodo.save(update_fields=["tipo", "episodio_variable"])
            nuevo_periodo = periodo
        else:
            hasta_anterior = _primer_dia_mes_anterior(anio, mes)
            periodo.hasta = hasta_anterior
            periodo.save(update_fields=["hasta"])
            nuevo_periodo = _crear_tramo(bloqueado, desde, hasta_original, tipo_nuevo)
    except IntegrityError as exc:
        raise ReglaDeNegocio("El período cambió en otra operación; vuelve a cargar y reintenta") from exc

    if tipo_nuevo == Item.Tipo.VARIABLE:
        episodio_nuevo = nuevo_periodo.episodio_variable
        costos = CostoMensual.objects.filter(item=bloqueado, anio__gte=anio)
        if nuevo_periodo.hasta:
            costos = costos.filter(anio__lte=nuevo_periodo.hasta.year)
        for costo in costos:
            fecha = date(costo.anio, costo.mes, 1)
            if desde <= fecha and (nuevo_periodo.hasta is None or fecha <= nuevo_periodo.hasta):
                BaseVariableMensual.objects.create(
                    episodio=episodio_nuevo, anio=costo.anio, mes=costo.mes, monto=costo.monto
                )

    Item.objects.filter(pk=bloqueado.pk).update(version=bloqueado.version + 1)
    nuevo_periodo.operacion = registrar_operacion(
        bloqueado, bloqueado.usuario, OperacionItem.Tipo.CONVERTIR, estado_previo
    )
    return nuevo_periodo
