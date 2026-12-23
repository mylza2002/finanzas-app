from io import StringIO

from django.contrib.auth import get_user_model
from django.core.management import CommandError, call_command
from django.test import TestCase, override_settings

from apps.finanzas.models import CostoMensual, Ingreso, Item, Movimiento


class DemoCommandTests(TestCase):
    def test_cargar_demo_no_funciona_si_debug_esta_desactivado(self):
        with override_settings(DEBUG=False), self.assertRaises(CommandError):
            call_command("cargar_demo", anio=2026, mes=7, stdout=StringIO())

        self.assertFalse(get_user_model().objects.filter(username="demo").exists())

    def test_cargar_demo_es_sintetico_y_repetible_sobre_usuario_demo(self):
        with override_settings(DEBUG=True):
            call_command("cargar_demo", anio=2026, mes=7, stdout=StringIO())
            call_command("cargar_demo", anio=2026, mes=7, stdout=StringIO())

        usuario = get_user_model().objects.get(username="demo")
        self.assertEqual(Item.objects.filter(usuario=usuario).count(), 7)
        self.assertEqual(CostoMensual.objects.filter(item__usuario=usuario).count(), 84)
        self.assertEqual(Ingreso.objects.filter(usuario=usuario).count(), 36)
        self.assertEqual(Movimiento.objects.filter(usuario=usuario).count(), 3)
        self.assertFalse(get_user_model().objects.exclude(pk=usuario.pk).exists())
