from django.contrib.auth import get_user_model
from django.db import connection
from django.test import TestCase
from django.test.utils import CaptureQueriesContext
from django.urls import reverse

from apps.finanzas.models import Item, ItemPeriodo


class ShellTests(TestCase):
    def setUp(self):
        self.usuario = get_user_model().objects.create_user("ana", password="Clave-de-prueba-123")
        self.client.force_login(self.usuario)

    def test_shell_principal_tiene_tres_secciones_y_solo_renderiza_resumen(self):
        response = self.client.get(reverse("inicio"), {"anio": 2026, "mes": 11})

        self.assertEqual(response.content.count(b"data-section-button"), 3)
        self.assertContains(response, "Noviembre 2026")
        self.assertContains(response, 'id="section-resumen-content"')
        self.assertContains(response, 'id="section-costos-content"')
        self.assertContains(response, 'id="section-ingresos-content"')
        self.assertNotContains(response, 'id="cost-month-panel"')
        self.assertNotContains(response, 'id="cost-year-panel"')
        self.assertNotContains(response, 'id="income-panel"')
        self.assertContains(response, 'aria-expanded="true"')
        self.assertEqual(response.content.count(b'aria-expanded="false"'), 2)

    def test_htmx_y_alpine_se_cargan_desde_static_local_sin_cdn(self):
        response = self.client.get(reverse("inicio"))

        self.assertContains(response, "/static/finanzas/vendor/htmx-2.0.11.min.js")
        self.assertContains(response, "/static/finanzas/vendor/alpine-3.17.4.min.js")
        self.assertNotContains(response, "cdn.jsdelivr.net")
        self.assertNotContains(response, "unpkg.com")

    def test_rutas_profunda_existentes_se_conservan(self):
        self.assertEqual(reverse("inicio"), "/")
        self.assertEqual(reverse("resumen"), "/resumen/")
        self.assertEqual(reverse("costos"), "/costos/")
        self.assertEqual(reverse("costos_anio"), "/costos/anio/")
        self.assertEqual(reverse("ingresos"), "/ingresos/")
        self.assertEqual(reverse("gastos"), "/gastos/")

    def test_consultas_no_crecen_con_items_en_carga_inicial_y_secciones(self):
        def medir(url):
            with CaptureQueriesContext(connection) as consultas:
                response = self.client.get(url, {"anio": 2026, "mes": 11})
            self.assertEqual(response.status_code, 200)
            return len(consultas)

        def agregar_items(desde, cantidad):
            for indice in range(desde, desde + cantidad):
                item = Item.objects.create(
                    usuario=self.usuario,
                    nombre=f"Ítem {indice}",
                    tipo=Item.Tipo.FIJO,
                )
                ItemPeriodo.objects.create(item=item, desde="2020-01-01")

        rutas = {
            "inicio": reverse("inicio"),
            "costos_mes": reverse("costos"),
            "costos_anio": reverse("costos_anio"),
            "ingresos": reverse("ingresos"),
        }
        agregar_items(0, 1)
        conteos_uno = {nombre: medir(url) for nombre, url in rutas.items()}

        agregar_items(1, 24)
        conteos_veinticinco = {nombre: medir(url) for nombre, url in rutas.items()}

        self.assertEqual(conteos_uno, conteos_veinticinco)
        self.assertLessEqual(conteos_uno["inicio"], 15)
        self.assertLessEqual(conteos_uno["costos_mes"], 20)
        self.assertLessEqual(conteos_uno["costos_anio"], 20)
        self.assertLessEqual(conteos_uno["ingresos"], 20)
