"""Registro de ingresos validado para mantener la lógica fuera de las vistas."""

from ..models import Ingreso
from .errores import ReglaDeNegocio
from .periodos import dia


def registrar_ingreso(usuario, *, anio: int, mes: int, categoria: str, monto: int, descripcion: str = "") -> Ingreso:
    dia(anio, mes)
    if categoria not in Ingreso.Categoria.values:
        raise ReglaDeNegocio("Categoría de ingreso inválida")
    if monto <= 0:
        raise ReglaDeNegocio("El valor debe ser mayor que cero")
    return Ingreso.objects.create(
        usuario=usuario,
        anio=anio,
        mes=mes,
        categoria=categoria,
        monto=monto,
        descripcion=descripcion.strip(),
    )
