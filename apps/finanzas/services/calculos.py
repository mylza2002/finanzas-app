"""Cálculos de un mes y de un año. Fórmulas documentadas en docs/04-reglas-negocio.md."""

from dataclasses import dataclass

from django.db.models import Sum

from ..models import CostoMensual, Ingreso, Item, Movimiento
from .periodos import activo_en


@dataclass(frozen=True)
class LineaCosto:
    item: Item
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
    lineas_por_mes: dict[int, list[LineaCosto]]
    resumenes: list[ResumenMes]


def datos_anuales(usuario, anio: int) -> DatosAnuales:
    """Carga todos los costos, movimientos e ingresos del año en un número fijo de consultas."""
    items = list(Item.objects.filter(usuario=usuario).order_by("orden", "id").prefetch_related("periodos"))
    costos = {
        (c.mes, c.item_id): c
        for c in CostoMensual.objects.filter(item__in=items, anio=anio)
    }
    movimientos = {
        (r["mes"], r["item_id"]): r["t"]
        for r in Movimiento.objects.filter(usuario=usuario, anio=anio, anulado_en__isnull=True)
        .values("mes", "item_id")
        .annotate(t=Sum("monto"))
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
            if not activo_en(item, anio, mes):
                continue
            costo_mensual = costos.get((mes, item.id))
            costo = (
                movimientos.get((mes, item.id), 0)
                if item.tipo == Item.Tipo.VARIABLE
                else (costo_mensual.monto if costo_mensual else 0)
            )
            lineas.append(LineaCosto(item, costo, bool(costo_mensual and costo_mensual.pagado)))
        lineas_por_mes[mes] = lineas

        total = sum(linea.costo for linea in lineas)
        pagado = sum(linea.costo for linea in lineas if linea.pagado)
        adicionales = movimientos.get((mes, None), 0)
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
    return DatosAnuales(lineas_por_mes, resumenes)


def detalle_mes(usuario, anio: int, mes: int) -> list[LineaCosto]:
    items = [i for i in Item.objects.filter(usuario=usuario).prefetch_related("periodos") if activo_en(i, anio, mes)]
    costos = {c.item_id: c for c in CostoMensual.objects.filter(item__in=items, anio=anio, mes=mes)}
    sumas = {
        r["item_id"]: r["t"]
        for r in Movimiento.objects.filter(
            usuario=usuario, anio=anio, mes=mes, item__in=items, anulado_en__isnull=True
        )
        .values("item_id")
        .annotate(t=Sum("monto"))
    }
    out = []
    for i in items:
        c = costos.get(i.id)
        costo = sumas.get(i.id, 0) if i.tipo == Item.Tipo.VARIABLE else (c.monto if c else 0)
        out.append(LineaCosto(i, costo, bool(c and c.pagado)))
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
