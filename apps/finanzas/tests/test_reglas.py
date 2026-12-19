import uuid

from ..models import CostoMensual, Movimiento
from ..services.anios import preparar_anio
from ..services.calculos import resumen_mes
from ..services.conversion import cambiar_tipo
from ..services.costos import fijar_costo, marcar_pago
from ..services.errores import ReglaDeNegocio
from ..services.movimientos import registrar_movimiento
from .base import Base


class ConversionTests(Base):
    def test_fijar_costo_rechaza_variables_y_montos_negativos(self):
        fijo, variable = self.item("Costo fijo"), self.item("Variable", "variable")

        for item, monto in ((variable, 100), (fijo, -1)):
            with self.subTest(item=item.nombre, monto=monto), self.assertRaises(ReglaDeNegocio):
                fijar_costo(item, 2026, 1, monto)

    def test_fijo_variable_fijo_conserva_totales_y_no_duplica(self):
        i = self.item("Arriendo")
        for m in (1, 2, 3):
            fijar_costo(i, 2026, m, 900_000)
        cambiar_tipo(i)
        self.assertEqual(i.tipo, "variable")
        self.assertEqual(Movimiento.objects.filter(item=i).count(), 3)
        self.assertEqual(resumen_mes(self.u, 2026, 2).total, 900_000)
        cambiar_tipo(i)
        self.assertEqual(i.tipo, "fijo")
        self.assertEqual(resumen_mes(self.u, 2026, 2).total, 900_000)
        cambiar_tipo(i)
        self.assertEqual(Movimiento.objects.filter(item=i).count(), 3)


class AniosTests(Base):
    def test_preparar_anio_sin_costos_previos_no_crea_registros(self):
        self.assertEqual(preparar_anio(self.u, 2027), 0)

    def test_preparar_anio_copia_fijos_sin_pagos_ni_variables(self):
        a, v = self.item("Costo fijo"), self.item("Variable", "variable")
        fijar_costo(a, 2026, 5, 900_000)
        marcar_pago(a, 2026, 5, True)
        self.assertEqual(preparar_anio(self.u, 2027), 1)
        c = CostoMensual.objects.get(item=a, anio=2027, mes=5)
        self.assertEqual((c.monto, c.pagado), (900_000, False))
        self.assertEqual(preparar_anio(self.u, 2027), 0)  # idempotente
        self.assertFalse(CostoMensual.objects.filter(item=v, anio=2027).exists())


class MovimientosTests(Base):
    def test_idempotente_por_client_uuid(self):
        u = uuid.uuid4()
        m1, c1 = registrar_movimiento(self.u, anio=2026, mes=11, monto=10_000, client_uuid=u)
        m2, c2 = registrar_movimiento(self.u, anio=2026, mes=11, monto=10_000, client_uuid=u)
        self.assertEqual((c1, c2, m1.id == m2.id), (True, False, True))
        self.assertEqual(Movimiento.objects.count(), 1)

    def test_rechaza_item_fijo_inactivo_y_montos_invalidos(self):
        fijo, var = self.item("Arriendo"), self.item("Mercado", "variable", mes=6)
        for kw in ({"item": fijo, "monto": 1}, {"item": var, "monto": 1, "mes": 2}, {"monto": 0}, {"monto": -5}):
            with self.assertRaises(ReglaDeNegocio):
                registrar_movimiento(self.u, **{"anio": 2026, "mes": 11, **kw})
        self.assertEqual(Movimiento.objects.count(), 0)
