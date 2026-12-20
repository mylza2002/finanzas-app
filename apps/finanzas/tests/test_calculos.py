from ..models import Item
from ..services.calculos import detalle_mes, por_pagar, resumen_anual, resumen_mes
from ..services.costos import fijar_costo, marcar_pago
from ..services.errores import ReglaDeNegocio
from ..services.movimientos import anular_movimiento, registrar_movimiento
from ..services.periodos import archivar
from .base import Base

V = Item.Tipo.VARIABLE


class CalculosTests(Base):
    def setUp(self):
        super().setUp()
        self.arr, self.seg, self.variable = self.item("Costo fijo"), self.item("Servicio"), self.item("Variable", V)
        fijar_costo(self.arr, 2026, 11, 900_000)
        marcar_pago(self.arr, 2026, 11, True)
        fijar_costo(self.seg, 2026, 11, 1_150_000)
        registrar_movimiento(self.u, anio=2026, mes=11, monto=250_000, item=self.variable)
        registrar_movimiento(self.u, anio=2026, mes=11, monto=300_000, item=self.variable)
        marcar_pago(self.variable, 2026, 11, True)
        registrar_movimiento(self.u, anio=2026, mes=11, monto=120_000, descripcion="Taxi")
        self.ingreso("sueldo", 5_500_000)
        self.ingreso("adicional", 900_000)
        self.ingreso("descuento", 200_000)

    def test_formulas_del_mes(self):
        r = resumen_mes(self.u, 2026, 11)
        self.assertEqual((r.total, r.pagado, r.pendiente, r.adicionales), (2_600_000, 1_450_000, 1_150_000, 120_000))
        self.assertEqual((r.ingresos, r.gastado), (6_200_000, 1_570_000))
        self.assertEqual(r.saldo_actual, 4_630_000)  # ingresos − pagado − adicionales
        self.assertEqual(r.saldo_proyectado, 3_480_000)  # ingresos − total − adicionales

    def test_saldo_actual_solo_baja_con_lo_pagado_y_los_adicionales(self):
        item_variable = self.item("Variable 1", V)
        antes = resumen_mes(self.u, 2026, 11).saldo_actual
        registrar_movimiento(self.u, anio=2026, mes=11, monto=50_000, item=item_variable)  # ítem sin pagar
        self.assertEqual(resumen_mes(self.u, 2026, 11).saldo_actual, antes)
        marcar_pago(item_variable, 2026, 11, True)  # ahora cuenta como pagado
        self.assertEqual(resumen_mes(self.u, 2026, 11).saldo_actual, antes - 50_000)
        registrar_movimiento(self.u, anio=2026, mes=11, monto=10_000)  # adicional: resta de inmediato
        self.assertEqual(resumen_mes(self.u, 2026, 11).saldo_actual, antes - 60_000)
        # Un ítem ya pagado descuenta cada nuevo movimiento.
        registrar_movimiento(self.u, anio=2026, mes=11, monto=5_000, item=item_variable)
        self.assertEqual(resumen_mes(self.u, 2026, 11).saldo_actual, antes - 65_000)

    def test_por_pagar(self):
        self.assertEqual([linea.item.nombre for linea in por_pagar(self.u, 2026, 11)], ["Servicio"])

    def test_movimiento_anulado_se_excluye_de_resumen_mes_anual_y_por_pagar(self):
        variable = self.item("Mercado", V)
        movimiento, _ = registrar_movimiento(self.u, anio=2026, mes=11, monto=450_000, item=variable)
        antes = resumen_mes(self.u, 2026, 11)
        anular_movimiento(self.u, movimiento.id)

        despues = resumen_mes(self.u, 2026, 11)
        anual = resumen_anual(self.u, 2026)[10]
        self.assertEqual(despues.total, antes.total - 450_000)
        self.assertEqual((anual.total, anual.adicionales), (despues.total, despues.adicionales))
        self.assertNotIn(variable.id, [linea.item.id for linea in por_pagar(self.u, 2026, 11)])

    def test_item_archivado_no_suma_despues_pero_si_antes(self):
        fijar_costo(self.seg, 2026, 10, 1_000_000)
        archivar(self.seg, 2026, 10)
        self.assertEqual(resumen_mes(self.u, 2026, 11).total, 1_450_000)
        self.assertEqual(resumen_mes(self.u, 2026, 10).total, 1_000_000)
        with self.assertRaises(ReglaDeNegocio):
            fijar_costo(self.seg, 2026, 11, 5)

    def test_aislamiento_por_usuario(self):
        from django.contrib.auth import get_user_model

        otro = get_user_model().objects.create_user("bo", "b@x.co", "pw")
        self.assertEqual(resumen_mes(otro, 2026, 11).total, 0)
        self.assertEqual(detalle_mes(otro, 2026, 11), [])

    def test_resumen_anual_tiene_12_meses(self):
        a = resumen_anual(self.u, 2026)
        self.assertEqual(len(a), 12)
        self.assertEqual(a[10].total, 2_600_000)
