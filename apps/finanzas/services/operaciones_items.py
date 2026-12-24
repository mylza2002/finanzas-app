"""Registro mínimo y reversión segura de cambios de ciclo de vida de ítems."""

from datetime import date, timedelta

from django.db import transaction
from django.utils import timezone

from ..models import BaseVariableMensual, CostoMensual, EpisodioVariable, Item, ItemPeriodo, OperacionItem
from .errores import ReglaDeNegocio

VENTANA_DESHACER = timedelta(seconds=5)


def capturar_estado(item: Item, meses_costos=()) -> dict:
    periodos = list(
        ItemPeriodo.objects.filter(item=item)
        .order_by("id")
        .values("id", "desde", "hasta", "tipo", "episodio_variable_id")
    )
    anios_meses = {(int(anio), int(mes)) for anio, mes in meses_costos}
    costos = list(
        CostoMensual.objects.filter(item=item, anio__in={anio for anio, _ in anios_meses}).order_by("id")
    ) if anios_meses else []
    costos = [costo for costo in costos if (costo.anio, costo.mes) in anios_meses]
    return {
        "periodos": [
            {
                "id": p["id"],
                "desde": p["desde"].isoformat(),
                "hasta": p["hasta"].isoformat() if p["hasta"] else None,
                "tipo": p["tipo"],
                "episodio_variable_id": p["episodio_variable_id"],
            }
            for p in periodos
        ],
        "episodios_ids": list(EpisodioVariable.objects.filter(item=item).values_list("id", flat=True)),
        "claves_costos": [[anio, mes] for anio, mes in sorted(anios_meses)],
        "costos": [
            {"id": c.id, "anio": c.anio, "mes": c.mes, "monto": c.monto, "pagado": c.pagado} for c in costos
        ],
    }


def registrar_operacion(item: Item, usuario, tipo: str, estado_previo: dict) -> OperacionItem:
    ahora = timezone.now()
    return OperacionItem.objects.create(
        item=item,
        usuario=usuario,
        tipo=tipo,
        creada_en=ahora,
        vence_en=ahora + VENTANA_DESHACER,
        version_resultante=item.version + 1,
        estado_previo=estado_previo,
    )


def deshacer_operacion(usuario, operacion_id: int) -> OperacionItem:
    resultado, error = _deshacer_operacion_atomico(usuario, operacion_id)
    if error:
        raise ReglaDeNegocio(error)
    return resultado


@transaction.atomic
def _deshacer_operacion_atomico(usuario, operacion_id: int) -> tuple[OperacionItem | None, str | None]:
    operacion = OperacionItem.objects.filter(usuario=usuario, pk=operacion_id).first()
    if operacion is None:
        raise ReglaDeNegocio("La operación no está disponible para esta cuenta")
    item = Item.objects.select_for_update().filter(pk=operacion.item_id, usuario=usuario).first()
    operacion = OperacionItem.objects.select_for_update().get(pk=operacion.pk)
    if operacion.estado != OperacionItem.Estado.EJECUTADA:
        return None, "La operación ya fue revertida o expiró"
    if timezone.now() > operacion.vence_en:
        operacion.estado = OperacionItem.Estado.EXPIRADA
        operacion.save(update_fields=["estado"])
        return None, "El tiempo para deshacer la operación ya terminó"
    if item is None or item.version != operacion.version_resultante:
        operacion.estado = OperacionItem.Estado.EXPIRADA
        operacion.save(update_fields=["estado"])
        return None, "El ítem cambió después; no se puede deshacer sin sobrescribir esos cambios"

    estado = operacion.estado_previo
    periodos_antes = {fila["id"]: fila for fila in estado["periodos"]}
    periodos_actuales = list(ItemPeriodo.objects.select_for_update().filter(item=item).order_by("id"))
    for periodo in periodos_actuales:
        if periodo.id not in periodos_antes:
            periodo.delete()
    for periodo in periodos_actuales:
        previo = periodos_antes.get(periodo.id)
        if previo is None:
            continue
        periodo.desde = date.fromisoformat(previo["desde"])
        periodo.hasta = date.fromisoformat(previo["hasta"]) if previo["hasta"] else None
        periodo.tipo = previo["tipo"]
        periodo.episodio_variable_id = previo["episodio_variable_id"]
        periodo.save(update_fields=["desde", "hasta", "tipo", "episodio_variable"])

    claves = {(anio, mes) for anio, mes in estado["claves_costos"]}
    filas_costos = {(fila["anio"], fila["mes"]): fila for fila in estado["costos"]}
    for costo in CostoMensual.objects.select_for_update().filter(item=item, anio__in={anio for anio, _ in claves}):
        if (costo.anio, costo.mes) in claves and (costo.anio, costo.mes) not in filas_costos:
            costo.delete()
    for fila in filas_costos.values():
        CostoMensual.objects.filter(pk=fila["id"], item=item).update(monto=fila["monto"], pagado=fila["pagado"])

    episodio_ids_antes = set(estado["episodios_ids"])
    nuevos_episodios = EpisodioVariable.objects.filter(item=item).exclude(pk__in=episodio_ids_antes)
    BaseVariableMensual.objects.filter(episodio__in=nuevos_episodios).delete()
    nuevos_episodios.delete()

    Item.objects.filter(pk=item.pk).update(version=item.version + 1)
    operacion.estado = OperacionItem.Estado.REVERTIDA
    operacion.save(update_fields=["estado"])
    return operacion, None
