"""Cálculos de un mes y de un año. Fórmulas documentadas en docs/04-reglas-negocio.md."""

from dataclasses import dataclass

from django.db.models import Prefetch, Sum

from ..models import BaseVariableMensual, CostoMensual, Ingreso, Item, ItemPeriodo, Movimiento
from .periodos import periodo_en


@dataclass(frozen=True)
class LineaCosto:
    item: Item
    tipo: str
    costo: int
    pagado: bool


@dataclass(frozen=True)
class ResumenMes:
    anio: int
    mes: int
    total: int  # Σ costo de ítems activos
    pagado: int
    pendiente: int  # total − pagado
    adicionales: int  # Σ movimientos sin ítem
    sueldo: int
    adicional: int
    descuento: int
    ingresos: int  # sueldo + adicional − descuento
    gastado: int  # pagado + adicionales
    saldo_actual: int  # ingresos − pagado − adicionales (lo que tienes hoy)
    saldo_proyectado: int  # ingresos − total − adicionales (si pagas lo pendiente)


@dataclass(frozen=True)
class DatosAnuales:
    items: list[Item]
    lineas_por_mes: dict[int, list[LineaCosto]]
    resumenes: list[ResumenMes]


def datos_anuales(usuario, anio: int) -> DatosAnuales:
    """Carga todos los costos, movimientos e ingresos del año en un número fijo de consultas."""
    items = list(
        Item.objects.filter(usuario=usuario)
        .order_by("orden", "id")
        .prefetch_related(Prefetch("periodos", queryset=ItemPeriodo.objects.select_related("episodio_variable")))
    )
    costos = {
        (c.mes, c.item_id): c
        for c in CostoMensual.objects.filter(item__in=items, anio=anio)
    }
    movimientos_registrados = {
        (r["mes"], r["item_id"], r["episodio_variable_id"]): r["t"]
        for r in Movimiento.objects.filter(
            usuario=usuario, anio=anio, anulado_en__isnull=True
        )
        .values("mes", "item_id", "episodio_variable_id")
        .annotate(t=Sum("monto"))
    }
    movimientos = {
        (mes, episodio_id): total
        for (mes, item_id, episodio_id), total in movimientos_registrados.items()
        if item_id is not None and episodio_id is not None
    }
    adicionales_por_mes = {
        mes: total for (mes, item_id, _episodio_id), total in movimientos_registrados.items() if item_id is None
    }
    episodios = {
        periodo.episodio_variable_id
        for item in items
        for periodo in item.periodos.all()
        if periodo.episodio_variable_id
    }
    bases = {
        (base.mes, base.episodio_id): base.monto
        for base in BaseVariableMensual.objects.filter(episodio_id__in=episodios, anio=anio)
    }
    ingresos_por_mes_categoria = {
        (r["mes"], r["categoria"]): r["t"]
        for r in Ingreso.objects.filter(usuario=usuario, anio=anio)
        .values("mes", "categoria")
        .annotate(t=Sum("monto"))
    }

    lineas_por_mes = {}
    resumenes = []
    for mes in range(1, 13):
        lineas = []
        for item in items:
            periodo = periodo_en(item, anio, mes)
            if not periodo:
                continue
            costo_mensual = costos.get((mes, item.id))
            if periodo.tipo == Item.Tipo.VARIABLE:
                episodio_id = periodo.episodio_variable_id
                costo = bases.get((mes, episodio_id), 0) + movimientos.get((mes, episodio_id), 0)
            else:
                costo = costo_mensual.monto if costo_mensual else 0
            lineas.append(LineaCosto(item, periodo.tipo, costo, bool(costo_mensual and costo_mensual.pagado)))
        lineas_por_mes[mes] = lineas

        total = sum(linea.costo for linea in lineas)
        pagado = sum(linea.costo for linea in lineas if linea.pagado)
        adicionales = adicionales_por_mes.get(mes, 0)
        sueldo = ingresos_por_mes_categoria.get((mes, Ingreso.Categoria.SUELDO), 0)
        adicional = ingresos_por_mes_categoria.get((mes, Ingreso.Categoria.ADICIONAL), 0)
        descuento = ingresos_por_mes_categoria.get((mes, Ingreso.Categoria.DESCUENTO), 0)
        ingresos = sueldo + adicional - descuento
        resumenes.append(
            ResumenMes(
                anio,
                mes,
                total,
                pagado,
                total - pagado,
                adicionales,
                sueldo,
                adicional,
                descuento,
                ingresos,
                pagado + adicionales,
                ingresos - pagado - adicionales,
                ingresos - total - adicionales,
            )
        )
    return DatosAnuales(items, lineas_por_mes, resumenes)


def detalle_mes(usuario, anio: int, mes: int) -> list[LineaCosto]:
    items = list(
        Item.objects.filter(usuario=usuario)
        .prefetch_related(Prefetch("periodos", queryset=ItemPeriodo.objects.select_related("episodio_variable")))
    )
    activos = [(item, periodo_en(item, anio, mes)) for item in items]
    activos = [(item, periodo) for item, periodo in activos if periodo]
    items = [item for item, _ in activos]
    costos = {c.item_id: c for c in CostoMensual.objects.filter(item__in=items, anio=anio, mes=mes)}
    sumas = {
        r["episodio_variable_id"]: r["t"]
        for r in Movimiento.objects.filter(
            usuario=usuario, anio=anio, mes=mes, item__in=items, anulado_en__isnull=True
        )
        .values("episodio_variable_id")
        .annotate(t=Sum("monto"))
    }
    episodio_ids = [periodo.episodio_variable_id for _, periodo in activos if periodo.episodio_variable_id]
    bases = {
        base.episodio_id: base.monto
        for base in BaseVariableMensual.objects.filter(episodio_id__in=episodio_ids, anio=anio, mes=mes)
    }
    out = []
    for i, periodo in activos:
        c = costos.get(i.id)
        if periodo.tipo == Item.Tipo.VARIABLE:
            costo = bases.get(periodo.episodio_variable_id, 0) + sumas.get(periodo.episodio_variable_id, 0)
        else:
            costo = c.monto if c else 0
        out.append(LineaCosto(i, periodo.tipo, costo, bool(c and c.pagado)))
    return out


def por_pagar(usuario, anio: int, mes: int) -> list[LineaCosto]:
    return [linea for linea in detalle_mes(usuario, anio, mes) if linea.costo > 0 and not linea.pagado]


def resumen_mes(usuario, anio: int, mes: int) -> ResumenMes:
    lineas = detalle_mes(usuario, anio, mes)
    total = sum(linea.costo for linea in lineas)
    pagado = sum(linea.costo for linea in lineas if linea.pagado)
    adicionales = (
        Movimiento.objects.filter(
            usuario=usuario, anio=anio, mes=mes, item__isnull=True, anulado_en__isnull=True
        ).aggregate(t=Sum("monto"))["t"]
        or 0
    )
    por_cat = {
        r["categoria"]: r["t"]
        for r in Ingreso.objects.filter(usuario=usuario, anio=anio, mes=mes)
        .values("categoria")
        .annotate(t=Sum("monto"))
    }
    sueldo, adicional, descuento = (por_cat.get(k, 0) for k in ("sueldo", "adicional", "descuento"))
    ingresos = sueldo + adicional - descuento
    return ResumenMes(
        anio,
        mes,
        total,
        pagado,
        total - pagado,
        adicionales,
        sueldo,
        adicional,
        descuento,
        ingresos,
        pagado + adicionales,
        ingresos - pagado - adicionales,
        ingresos - total - adicionales,
    )


def resumen_anual(usuario, anio: int) -> list[ResumenMes]:
    return datos_anuales(usuario, anio).resumenes
