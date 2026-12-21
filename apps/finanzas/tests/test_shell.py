from django.contrib.auth import get_user_model
from django.test import TestCase
from django.urls import reverse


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
