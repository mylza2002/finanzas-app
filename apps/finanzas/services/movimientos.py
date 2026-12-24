"""Registro y mantenimiento de gastos, coordinado con el tipo y episodio efectivos."""

from datetime import timedelta

from django.db import IntegrityError, transaction
from django.utils import timezone

from ..models import Item, Movimiento
from .errores import ReglaDeNegocio
from .periodos import _bloquear, dia, periodo_en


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
    """Devuelve (movimiento, creado); UUID repetidos nunca producen otro gasto."""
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
    try:
        with transaction.atomic():
            episodio = None
            bloqueado = None
            if item is not None:
                if item.usuario_id != usuario.id:
                    raise ReglaDeNegocio("Ítem inválido")
                bloqueado = _bloquear(item)
                periodo = periodo_en(bloqueado, anio, mes)
                if not periodo:
                    raise ReglaDeNegocio("El ítem no está activo en ese mes")
                if periodo.tipo != Item.Tipo.VARIABLE:
                    raise ReglaDeNegocio("Solo los ítems variables admiten movimientos en ese mes")
                episodio = periodo.episodio_variable
                if episodio is None:
                    raise ReglaDeNegocio("El período variable no tiene un episodio asociado")
            mov = Movimiento.objects.create(
                usuario=usuario,
                item=item,
                episodio_variable=episodio,
                anio=anio,
                mes=mes,
                monto=monto,
                descripcion=descripcion,
                client_uuid=client_uuid,
                ocurrido_en=ocurrido_en,
            )
            if bloqueado:
                Item.objects.filter(pk=bloqueado.pk).update(version=bloqueado.version + 1)
        return mov, True
    except IntegrityError as exc:
        if client_uuid:
            existente = Movimiento.objects.filter(usuario=usuario, client_uuid=client_uuid).first()
            if existente:
                if existente.anulado_en is not None:
                    raise ReglaDeNegocio(
                        "Este gasto ya fue eliminado; el identificador no se puede reutilizar"
                    ) from exc
                return existente, False
        raise


@transaction.atomic
def editar_movimiento(usuario, movimiento_id: int, *, monto: int, descripcion: str = "") -> Movimiento:
    if type(monto) is not int or monto <= 0:
        raise ReglaDeNegocio("El valor debe ser un entero mayor que cero")
    descripcion = descripcion.strip()
    if len(descripcion) > 200:
        raise ReglaDeNegocio("La descripción no puede superar 200 caracteres")
    movimiento = Movimiento.objects.filter(usuario=usuario, pk=movimiento_id, anulado_en__isnull=True).first()
    if movimiento is None:
        raise ReglaDeNegocio("El gasto no está disponible")
    item = _bloquear(movimiento.item) if movimiento.item_id else None
    movimiento = Movimiento.objects.select_for_update().get(pk=movimiento.pk)
    if movimiento.anulado_en is not None:
        raise ReglaDeNegocio("El gasto ya no está disponible para editar")
    if item and item.usuario_id != usuario.id:
        raise ReglaDeNegocio("Ítem inválido")
    movimiento.monto = monto
    movimiento.descripcion = descripcion
    movimiento.save(update_fields=["monto", "descripcion"])
    if item:
        Item.objects.filter(pk=item.pk).update(version=item.version + 1)
    return movimiento


@transaction.atomic
def anular_movimiento(usuario, movimiento_id: int) -> Movimiento:
    movimiento = Movimiento.objects.filter(usuario=usuario, pk=movimiento_id, anulado_en__isnull=True).first()
    if movimiento is None:
        raise ReglaDeNegocio("El gasto no está disponible")
    item = _bloquear(movimiento.item) if movimiento.item_id else None
    movimiento = Movimiento.objects.select_for_update().get(pk=movimiento.pk)
    if movimiento.anulado_en is not None:
        raise ReglaDeNegocio("El gasto ya no está disponible")
    if item and item.usuario_id != usuario.id:
        raise ReglaDeNegocio("Ítem inválido")
    movimiento.anulado_en = timezone.now()
    movimiento.save(update_fields=["anulado_en"])
    if item:
        Item.objects.filter(pk=item.pk).update(version=item.version + 1)
    return movimiento


@transaction.atomic
def restaurar_movimiento(usuario, movimiento_id: int) -> Movimiento:
    movimiento = Movimiento.objects.filter(usuario=usuario, pk=movimiento_id, anulado_en__isnull=False).first()
    if movimiento is None:
        raise ReglaDeNegocio("El gasto ya no se puede restaurar")
    item = _bloquear(movimiento.item) if movimiento.item_id else None
    movimiento = Movimiento.objects.select_for_update().get(pk=movimiento.pk)
    if movimiento.anulado_en is None:
        raise ReglaDeNegocio("El gasto ya no está anulado")
    if item and item.usuario_id != usuario.id:
        raise ReglaDeNegocio("Ítem inválido")
    if timezone.now() - movimiento.anulado_en > timedelta(seconds=5):
        raise ReglaDeNegocio("El tiempo para deshacer el borrado ya terminó")
    if item:
        periodo = periodo_en(item, movimiento.anio, movimiento.mes)
        if (
            not periodo
            or periodo.tipo != Item.Tipo.VARIABLE
            or periodo.episodio_variable_id != movimiento.episodio_variable_id
        ):
            raise ReglaDeNegocio("El tipo o episodio del ítem cambió; este gasto no se puede restaurar aquí")
    movimiento.anulado_en = None
    movimiento.save(update_fields=["anulado_en"])
    if item:
        Item.objects.filter(pk=item.pk).update(version=item.version + 1)
    return movimiento
