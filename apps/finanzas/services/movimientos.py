"""Registro de gastos. Idempotente por client_uuid para la sincronización offline."""

from django.db import IntegrityError, transaction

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
            return previo, False
    dia(anio, mes)
    if monto <= 0:
        raise ReglaDeNegocio("El valor debe ser mayor que cero")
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
                descripcion=descripcion.strip(),
                client_uuid=client_uuid,
                ocurrido_en=ocurrido_en,
            )
        return mov, True
    except IntegrityError:  # carrera con otra sincronización del mismo uuid
        return Movimiento.objects.get(usuario=usuario, client_uuid=client_uuid), False
