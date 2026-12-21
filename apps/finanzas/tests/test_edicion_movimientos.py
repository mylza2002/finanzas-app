from datetime import timedelta
from unittest.mock import patch

from django.utils import timezone

from ..models import Item
from ..services.calculos import resumen_mes
from ..services.errores import ReglaDeNegocio
from ..services.movimientos import anular_movimiento, editar_movimiento, registrar_movimiento, restaurar_movimiento
from .base import Base


class EdicionMovimientosTests(Base):
    def test_edita_descripcion_y_monto_y_actualiza_el_resumen(self):
        movimiento, _ = registrar_movimiento(
            self.u, anio=2026, mes=3, monto=15_000, descripcion="Taxi"
        )

        actualizado = editar_movimiento(self.u, movimiento.id, monto=18_000, descripcion="  Bus  ")

        self.assertEqual((actualizado.monto, actualizado.descripcion), (18_000, "Bus"))
        self.assertEqual(resumen_mes(self.u, 2026, 3).adicionales, 18_000)

    def test_editar_rechaza_otro_usuario_montos_no_enteros_y_no_positivos(self):
        movimiento, _ = registrar_movimiento(self.u, anio=2026, mes=3, monto=15_000)
        otro = type(self.u).objects.create_user("otra", password="pw")

        for usuario, monto in ((otro, 10_000), (self.u, 0), (self.u, 1.5)):
            with self.subTest(usuario=usuario.username, monto=monto), self.assertRaises(ReglaDeNegocio):
                editar_movimiento(usuario, movimiento.id, monto=monto)

    def test_registro_rechaza_descripcion_larga_e_item_de_otro_usuario(self):
        otro = type(self.u).objects.create_user("otra", password="pw")
        item_ajeno = Item.objects.create(usuario=otro, nombre="Privado", tipo=Item.Tipo.VARIABLE)

        with self.assertRaises(ReglaDeNegocio):
            registrar_movimiento(self.u, anio=2026, mes=3, monto=100, descripcion="x" * 201)
        with self.assertRaises(ReglaDeNegocio):
            registrar_movimiento(self.u, anio=2026, mes=3, monto=100, item=item_ajeno)

    def test_editar_rechaza_descripcion_larga(self):
        movimiento, _ = registrar_movimiento(self.u, anio=2026, mes=3, monto=100)

        with self.assertRaises(ReglaDeNegocio):
            editar_movimiento(self.u, movimiento.id, monto=100, descripcion="x" * 201)

    def test_borrado_logico_sale_de_calculos_y_se_puede_deshacer_en_cinco_segundos(self):
        movimiento, _ = registrar_movimiento(self.u, anio=2026, mes=3, monto=15_000, descripcion="Taxi")
        instante = timezone.now()

        with patch("apps.finanzas.services.movimientos.timezone.now", return_value=instante):
            anular_movimiento(self.u, movimiento.id)
        self.assertEqual(resumen_mes(self.u, 2026, 3).adicionales, 0)

        with patch(
            "apps.finanzas.services.movimientos.timezone.now", return_value=instante + timedelta(seconds=4)
        ):
            restaurado = restaurar_movimiento(self.u, movimiento.id)
        self.assertIsNone(restaurado.anulado_en)
        self.assertEqual(resumen_mes(self.u, 2026, 3).adicionales, 15_000)

    def test_borrado_no_se_puede_deshacer_tras_cinco_segundos_ni_por_otro_usuario(self):
        movimiento, _ = registrar_movimiento(self.u, anio=2026, mes=3, monto=15_000)
        instante = timezone.now()
        with patch("apps.finanzas.services.movimientos.timezone.now", return_value=instante):
            anular_movimiento(self.u, movimiento.id)
        otro = type(self.u).objects.create_user("otra", password="pw")

        with patch(
            "apps.finanzas.services.movimientos.timezone.now", return_value=instante + timedelta(seconds=6)
        ):
            with self.assertRaises(ReglaDeNegocio):
                restaurar_movimiento(self.u, movimiento.id)
        with self.assertRaises(ReglaDeNegocio):
            restaurar_movimiento(otro, movimiento.id)

    def test_editar_o_restaurar_ajenos_o_anulados_no_esta_autorizado(self):
        otro = type(self.u).objects.create_user("otra", password="pw")
        ajeno, _ = registrar_movimiento(otro, anio=2026, mes=3, monto=100)
        propio, _ = registrar_movimiento(self.u, anio=2026, mes=3, monto=200)
        anular_movimiento(self.u, propio.id)

        with self.assertRaises(ReglaDeNegocio):
            editar_movimiento(self.u, ajeno.id, monto=150)
        with self.assertRaises(ReglaDeNegocio):
            restaurar_movimiento(self.u, ajeno.id)
        with self.assertRaises(ReglaDeNegocio):
            editar_movimiento(self.u, propio.id, monto=250)
        with self.assertRaises(ReglaDeNegocio):
            restaurar_movimiento(otro, propio.id)

    def test_no_permite_anular_dos_veces_ni_restaurar_un_gasto_activo(self):
        movimiento, _ = registrar_movimiento(self.u, anio=2026, mes=3, monto=100)
        anular_movimiento(self.u, movimiento.id)

        with self.assertRaises(ReglaDeNegocio):
            anular_movimiento(self.u, movimiento.id)
        restaurar_movimiento(self.u, movimiento.id)
        with self.assertRaises(ReglaDeNegocio):
            restaurar_movimiento(self.u, movimiento.id)
