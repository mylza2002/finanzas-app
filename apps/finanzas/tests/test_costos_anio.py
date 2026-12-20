from datetime import date
from unittest.mock import patch

from django.contrib.auth import get_user_model
from django.test import TestCase
from django.urls import reverse

from ..models import CostoMensual
from ..services.costos import fijar_costo, marcar_pago
from ..services.periodos import crear_item


class CostosAnioTests(TestCase):
    def setUp(self):
        self.usuario = get_user_model().objects.create_user("ana", password="Clave-de-prueba-123")
        self.client.force_login(self.usuario)

    def test_prepara_costos_fijos_sin_copiar_pago_y_muestra_grilla_de_12_meses(self):
        item = crear_item(self.usuario, "Internet", "fijo", 2025, 5)
        fijar_costo(item, 2025, 5, 90_000)
        marcar_pago(item, 2025, 5, True)

        response = self.client.get(reverse("costos_anio"), {"anio": 2026, "mes": 5})

        costo_copiado = CostoMensual.objects.get(item=item, anio=2026, mes=5)
        self.assertEqual((costo_copiado.monto, costo_copiado.pagado), (90_000, False))
        self.assertContains(response, "Internet")
        self.assertContains(response, "Mayo 2026")
        self.assertContains(response, "month-dialog")
        self.assertContains(response, 'href="?anio=2026&amp;mes=4"')
        self.assertContains(response, 'href="?anio=2026&amp;mes=6"')
        self.assertEqual(response.content.count(b'class="month-selected"'), 11)

    def test_abrir_de_nuevo_es_idempotente_y_filtra_datos_de_otro_usuario(self):
        propio = crear_item(self.usuario, "Internet", "fijo", 2025, 3)
        fijar_costo(propio, 2025, 3, 80_000)
        otro = get_user_model().objects.create_user("bo", password="pw")
        ajeno = crear_item(otro, "Privado", "fijo", 2025, 3)
        fijar_costo(ajeno, 2025, 3, 700_000)

        response = self.client.get(reverse("costos_anio"), {"anio": 2026})
        self.client.get(reverse("costos_anio"), {"anio": 2026})

        self.assertContains(response, "Internet")
        self.assertNotContains(response, "Privado")
        self.assertEqual(CostoMensual.objects.filter(item=propio, anio=2026).count(), 1)
        self.assertFalse(CostoMensual.objects.filter(item=ajeno, anio=2026).exists())

    def test_anio_o_mes_invalidos_vuelven_a_periodo_actual(self):
        with patch("apps.finanzas.views.timezone.localdate", return_value=date(2026, 8, 1)):
            response = self.client.get(reverse("costos_anio"), {"anio": "x", "mes": "13"})

        self.assertContains(response, "Agosto 2026")

    def test_ruta_anual_exige_login(self):
        self.client.logout()
        response = self.client.get(reverse("costos_anio"))
        self.assertEqual(response.status_code, 302)
        self.assertIn(reverse("login"), response.url)
