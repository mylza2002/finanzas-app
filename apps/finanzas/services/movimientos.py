"""Registro y mantenimiento de gastos, idempotente por client_uuid."""

from datetime import timedelta

from django.db import IntegrityError, transaction
from django.utils import timezone

from ..models import Item, Movimiento
from .errores import ReglaDeNegocio
from .periodos import activo_en, dia


def registrar_movimiento(
    usuario,
    *,
    anio: int,
    mes: int,
    monto: int,
    item: Item | None = None,
    descripcion: str = "",
    client_uuid=None,
    ocurrido_en=None,
) -> tuple[Movimiento, bool]:
    """Devuelve (movimiento, creado). Si client_uuid ya existe, devuelve el existente sin duplicar."""
    if client_uuid:
        previo = Movimiento.objects.filter(usuario=usuario, client_uuid=client_uuid).first()
        if previo:
            if previo.anulado_en is not None:
                raise ReglaDeNegocio("Este gasto ya fue eliminado; el identificador no se puede reutilizar")
            return previo, False
    dia(anio, mes)
    if type(monto) is not int or monto <= 0:
        raise ReglaDeNegocio("El valor debe ser mayor que cero")
    descripcion = descripcion.strip()
    if len(descripcion) > 200:
        raise ReglaDeNegocio("La descripción no puede superar 200 caracteres")
    if item is not None:
        if item.usuario_id != usuario.id:
            raise ReglaDeNegocio("Ítem inválido")
        if item.tipo != Item.Tipo.VARIABLE:
            raise ReglaDeNegocio("Solo los ítems variables admiten movimientos")
        if not activo_en(item, anio, mes):
            raise ReglaDeNegocio("El ítem no está activo en ese mes")
    try:
        with transaction.atomic():
            mov = Movimiento.objects.create(
                usuario=usuario,
                item=item,
                anio=anio,
                mes=mes,
                monto=monto,
                descripcion=descripcion,
                client_uuid=client_uuid,
                ocurrido_en=ocurrido_en,
            )
        return mov, True
    except IntegrityError:  # carrera con otra sincronización del mismo uuid
        return Movimiento.objects.get(usuario=usuario, client_uuid=client_uuid), False


@transaction.atomic
def editar_movimiento(usuario, movimiento_id: int, *, monto: int, descripcion: str = "") -> Movimiento:
    if type(monto) is not int or monto <= 0:
        raise ReglaDeNegocio("El valor debe ser un entero mayor que cero")
    descripcion = descripcion.strip()
    if len(descripcion) > 200:
        raise ReglaDeNegocio("La descripción no puede superar 200 caracteres")
    movimiento = (
        Movimiento.objects.select_for_update()
        .filter(usuario=usuario, pk=movimiento_id, anulado_en__isnull=True)
        .first()
    )
    if movimiento is None:
        raise ReglaDeNegocio("El gasto no está disponible")
    movimiento.monto = monto
    movimiento.descripcion = descripcion
    movimiento.save(update_fields=["monto", "descripcion"])
    return movimiento


@transaction.atomic
def anular_movimiento(usuario, movimiento_id: int) -> Movimiento:
    movimiento = (
        Movimiento.objects.select_for_update()
        .filter(usuario=usuario, pk=movimiento_id, anulado_en__isnull=True)
        .first()
    )
    if movimiento is None:
        raise ReglaDeNegocio("El gasto no está disponible")
    movimiento.anulado_en = timezone.now()
    movimiento.save(update_fields=["anulado_en"])
    return movimiento


@transaction.atomic
def restaurar_movimiento(usuario, movimiento_id: int) -> Movimiento:
    movimiento = (
        Movimiento.objects.select_for_update()
        .filter(usuario=usuario, pk=movimiento_id, anulado_en__isnull=False)
        .first()
    )
    if movimiento is None:
        raise ReglaDeNegocio("El gasto ya no se puede restaurar")
    if timezone.now() - movimiento.anulado_en > timedelta(seconds=5):
        raise ReglaDeNegocio("El tiempo para deshacer el borrado ya terminó")
    movimiento.anulado_en = None
    movimiento.save(update_fields=["anulado_en"])
    return movimiento
