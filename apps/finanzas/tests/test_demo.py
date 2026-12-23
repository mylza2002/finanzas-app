from io import StringIO

from django.contrib.auth import get_user_model
from django.core.management import CommandError, call_command
from django.test import TestCase, override_settings

from apps.finanzas.models import CostoMensual, Ingreso, Item, Movimiento
from apps.finanzas.services.calculos import resumen_mes


class DemoCommandTests(TestCase):
    def test_cargar_demo_no_funciona_si_debug_esta_desactivado(self):
        with override_settings(DEBUG=False), self.assertRaises(CommandError):
            call_command("cargar_demo", anio=2026, stdout=StringIO())

        self.assertFalse(get_user_model().objects.filter(username="demo").exists())

    def test_cargar_demo_es_sintetico_y_repetible_sobre_usuario_demo(self):
        with override_settings(DEBUG=True):
            call_command("cargar_demo", anio=2026, stdout=StringIO())
            call_command("cargar_demo", anio=2026, stdout=StringIO())

        usuario = get_user_model().objects.get(username="demo")
        self.assertEqual(Item.objects.filter(usuario=usuario).count(), 9)
        self.assertEqual(CostoMensual.objects.filter(item__usuario=usuario).count(), 108)
        self.assertEqual(Ingreso.objects.filter(usuario=usuario).count(), 15)
        self.assertEqual(Movimiento.objects.filter(usuario=usuario).count(), 93)
        self.assertFalse(get_user_model().objects.exclude(pk=usuario.pk).exists())

    def test_cargar_demo_reproduce_los_totales_del_prototipo_en_noviembre(self):
        with override_settings(DEBUG=True):
            call_command("cargar_demo", anio=2026, stdout=StringIO())

        usuario = get_user_model().objects.get(username="demo")
        resumen = resumen_mes(usuario, 2026, 11)
        self.assertEqual(
            (
                resumen.total,
                resumen.pagado,
                resumen.pendiente,
                resumen.adicionales,
                resumen.ingresos,
                resumen.saldo_actual,
                resumen.saldo_proyectado,
            ),
            (3_035_000, 1_560_000, 1_475_000, 120_000, 6_200_000, 4_520_000, 3_045_000),
        )
        self.assertFalse(Movimiento.objects.filter(usuario=usuario, descripcion="Compra sin fecha").exists())
