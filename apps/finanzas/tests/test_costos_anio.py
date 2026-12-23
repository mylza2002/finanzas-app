from datetime import date
from unittest.mock import patch

from django.contrib.auth import get_user_model
from django.test import RequestFactory, TestCase
from django.urls import reverse

from ..models import CostoMensual
from ..services.costos import fijar_costo, marcar_pago
from ..services.movimientos import registrar_movimiento
from ..services.periodos import archivar, crear_item
from ..views import costos_anio


class CostosAnioTests(TestCase):
    def setUp(self):
        self.usuario = get_user_model().objects.create_user("ana", password="Clave-de-prueba-123")
        self.client.force_login(self.usuario)

    def test_prepara_costos_fijos_sin_copiar_pago_y_muestra_grilla_de_12_meses(self):
        item = crear_item(self.usuario, "Internet", "fijo", 2025, 5)
        fijar_costo(item, 2025, 5, 90_000)
        marcar_pago(item, 2025, 5, True)

        response = self.client.get(reverse("costos_anio"), {"anio": 2026, "mes": 5})

        self.assertFalse(CostoMensual.objects.filter(item=item, anio=2026).exists())
        self.assertContains(response, "Preparar año con los costos fijos del anterior")
        self.client.post(
            reverse("preparar_costos_anio"), {"anio": 2026, "mes": 5}, follow=True
        )
        costo_copiado = CostoMensual.objects.get(item=item, anio=2026, mes=5)
        self.assertEqual((costo_copiado.monto, costo_copiado.pagado), (90_000, False))
        self.assertContains(response, "Internet")
        self.assertContains(response, "Mayo 2026")
        self.assertContains(response, "month-dialog")
        self.assertContains(response, 'href="/costos/anio/?anio=2026&amp;mes=4&amp;popup=1"')
        self.assertContains(response, 'href="/costos/anio/?anio=2026&amp;mes=6&amp;popup=1"')
        self.assertEqual(response.content.count(b'class="month-selected"'), 11)

    def test_enlaces_del_dialogo_anual_conservan_la_ruta_profunda(self):
        response = self.client.get(
            reverse("costos_anio"),
            {"anio": 2026, "mes": 11},
            HTTP_HX_REQUEST="true",
        )

        self.assertContains(response, 'hx-get="/costos/anio/?anio=2026&amp;mes=12&amp;popup=1"')

    def test_dialogo_anual_muestra_el_item_variable_y_sus_movimientos(self):
        variable = crear_item(self.usuario, "Mercado", "variable", 2026, 1)
        registrar_movimiento(self.usuario, anio=2026, mes=11, item=variable, monto=250_000, descripcion="Plaza")
        registrar_movimiento(self.usuario, anio=2026, mes=11, item=variable, monto=195_000, descripcion="Fruta")

        response = self.client.get(
            reverse("costos_anio"),
            {"anio": 2026, "mes": 11, "popup": 1, "item": variable.id},
            HTTP_HX_REQUEST="true",
        )

        self.assertContains(response, "Mercado / Noviembre 2026")
        self.assertContains(response, "$445.000")
        self.assertContains(response, "Plaza")
        self.assertContains(response, "Fruta")

    def test_get_anual_no_escribe_y_preparar_requiere_post(self):
        item = crear_item(self.usuario, "Internet", "fijo", 2025, 5)
        fijar_costo(item, 2025, 5, 90_000)

        self.client.get(reverse("costos_anio"), {"anio": 2026})
        get_preparar = self.client.get(reverse("preparar_costos_anio"), {"anio": 2026})

        self.assertEqual(get_preparar.status_code, 405)
        self.assertFalse(CostoMensual.objects.filter(item=item, anio=2026).exists())

    def test_preparar_no_copia_item_fijo_inactivo_en_el_mes_destino(self):
        item = crear_item(self.usuario, "Internet", "fijo", 2025, 5)
        fijar_costo(item, 2025, 5, 90_000)
        archivar(item, 2025, 12)

        response = self.client.get(reverse("costos_anio"), {"anio": 2026, "mes": 5})
        self.assertContains(response, "Preparar año con los costos fijos del anterior")
        self.client.post(reverse("preparar_costos_anio"), {"anio": 2026, "mes": 5})

        self.assertFalse(CostoMensual.objects.filter(item=item, anio=2026).exists())

    def test_oculta_preparar_si_el_anio_anterior_no_tiene_costos_fijos(self):
        response = self.client.get(reverse("costos_anio"), {"anio": 2026, "mes": 5})

        self.assertNotContains(response, "Preparar año con los costos fijos del anterior")
        self.assertContains(response, "No hay costos fijos en 2025 para preparar.")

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
        self.assertFalse(CostoMensual.objects.filter(item=propio, anio=2026).exists())
        self.client.post(reverse("preparar_costos_anio"), {"anio": 2026, "mes": 3})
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

    def test_vista_anual_usa_maximo_siete_consultas_sin_crecer_con_items(self):
        request_factory = RequestFactory()
        for cantidad in (1, 25):
            for numero in range(cantidad):
                crear_item(self.usuario, f"Ítem {cantidad}-{numero}", "fijo", 2026, 1)
            request = request_factory.get("/costos/anio/", {"anio": "2026", "mes": "1"})
            request.user = self.usuario

            with self.assertNumQueries(7):
                response = costos_anio(request)

            self.assertEqual(response.status_code, 200)
