from django.contrib.auth import get_user_model
from django.db import connection
from django.test import Client, TestCase
from django.test.utils import CaptureQueriesContext
from django.urls import reverse

from apps.finanzas.models import Ingreso, Item, ItemPeriodo, Movimiento
from apps.finanzas.services.costos import fijar_costo
from apps.finanzas.services.periodos import crear_item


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

    def test_continua_registrando_no_aparece_con_datos(self):
        Item.objects.create(usuario=self.usuario, nombre="Arriendo", tipo=Item.Tipo.FIJO)

        response = self.client.get(reverse("inicio"))

        self.assertNotContains(response, "Continúa registrando")

    def test_dialogo_gasto_tiene_modal_campos_etiquetas_y_mes_actual(self):
        response = self.client.get(reverse("inicio"), {"anio": 2026, "mes": 11})

        self.assertContains(response, 'id="quick-expense-dialog"')
        self.assertContains(response, 'aria-modal="true"')
        self.assertContains(response, 'data-dialog-open="quick-expense-dialog"')
        self.assertContains(response, "Valor (COP)")
        self.assertContains(response, "Destino")
        self.assertContains(response, "Descripción")
        self.assertContains(response, "Mes: <strong>Noviembre 2026</strong>")
        self.assertContains(response, "Cancelar")
        self.assertContains(response, "Guardar gasto")

    def test_registro_rapido_guarda_gasto_y_vuelve_a_resumen(self):
        response = self.client.post(
            reverse("registrar_gasto"),
            {"anio": 2026, "mes": 11, "origen": "pagina_unica", "item": "", "descripcion": "Café demo", "monto": 8_000},
        )

        self.assertRedirects(response, "/?anio=2026&mes=11")
        gasto = Movimiento.objects.get(usuario=self.usuario)
        self.assertEqual((gasto.anio, gasto.mes, gasto.monto, gasto.descripcion), (2026, 11, 8_000, "Café demo"))

    def test_resumen_aplica_clase_de_saldo_segun_signo(self):
        Ingreso.objects.create(
            usuario=self.usuario,
            anio=2026,
            mes=11,
            categoria=Ingreso.Categoria.SUELDO,
            monto=100,
        )
        positivo = self.client.get(reverse("inicio"), {"anio": 2026, "mes": 11})
        self.assertContains(positivo, "balance-positive")

        Movimiento.objects.create(usuario=self.usuario, anio=2026, mes=11, monto=200, descripcion="Gasto demo")
        negativo = self.client.get(reverse("inicio"), {"anio": 2026, "mes": 11})
        self.assertContains(negativo, "balance-negative")

    def test_resumen_incluye_por_pagar_mayores_costos_y_tabla_anual(self):
        item = crear_item(self.usuario, "Arriendo demo", Item.Tipo.FIJO, 2026, 11)
        fijar_costo(item, 2026, 11, 900_000)
        Ingreso.objects.create(
            usuario=self.usuario,
            anio=2026,
            mes=11,
            categoria=Ingreso.Categoria.SUELDO,
            monto=6_200_000,
        )

        response = self.client.get(reverse("inicio"), {"anio": 2026, "mes": 11})

        self.assertContains(response, "Por pagar en Noviembre")
        self.assertContains(response, "Mayores costos de Noviembre")
        self.assertContains(response, "Diciembre")
        self.assertContains(response, "$900.000")
        self.assertContains(response, 'name="pagado" value="true"')

    def test_ingresos_muestra_los_doce_acordeones_y_abre_mes_seleccionado(self):
        response = self.client.get(reverse("ingresos"), {"anio": 2026, "mes": 11})
        contenido = response.content.decode()

        self.assertEqual(contenido.count('class="card income-month"'), 12)
        self.assertIn('<strong>Noviembre</strong>', contenido)
        self.assertIn('<strong>Diciembre</strong>', contenido)
        self.assertEqual(contenido.count('class="card income-month" open'), 1)

    def test_alta_rapida_de_ingreso_en_categoria_y_mes_global(self):
        response = self.client.post(
            reverse("ingresos"),
            {
                "anio": 2026,
                "mes": 11,
                "categoria": Ingreso.Categoria.ADICIONAL,
                "descripcion": "Prima demo",
                "monto": 700_000,
            },
        )

        self.assertRedirects(response, "/ingresos/?anio=2026&mes=11")
        ingreso = Ingreso.objects.get(usuario=self.usuario)
        self.assertEqual(
            (ingreso.anio, ingreso.mes, ingreso.categoria, ingreso.descripcion, ingreso.monto),
            (2026, 11, Ingreso.Categoria.ADICIONAL, "Prima demo", 700_000),
        )

    def test_htmx_y_alpine_se_cargan_desde_static_local_sin_cdn(self):
        response = self.client.get(reverse("inicio"))

        self.assertContains(response, "/static/finanzas/vendor/htmx-2.0.11.min.js")
        self.assertContains(response, "/static/finanzas/vendor/alpine-3.17.4.min.js")
        self.assertNotContains(response, "cdn.jsdelivr.net")
        self.assertNotContains(response, "unpkg.com")

    def test_no_hay_referencias_a_cdn_en_plantillas(self):
        for ruta in (reverse("inicio"), reverse("costos"), reverse("costos_anio"), reverse("ingresos")):
            with self.subTest(ruta=ruta):
                response = self.client.get(ruta)
                self.assertNotContains(response, "cdn.")
                self.assertNotContains(response, "unpkg.com")

    def test_respuestas_htmx_son_fragmentos_y_navegacion_normal_pagina_completa(self):
        fragmentos = {
            reverse("costos"): b'id="cost-month-panel"',
            reverse("costos_anio"): b'id="cost-year-panel"',
            reverse("ingresos"): b'id="income-panel"',
        }
        for ruta in (reverse("inicio"), *fragmentos):
            for es_htmx in (False, True):
                with self.subTest(ruta=ruta, es_htmx=es_htmx):
                    headers = {"HTTP_HX_REQUEST": "true"} if es_htmx else {}
                    response = self.client.get(ruta, {"anio": 2026, "mes": 11}, **headers)
                    self.assertEqual(response.status_code, 200)
                    self.assertIn("hx-request", response.headers.get("Vary", "").lower())
                    if es_htmx and ruta != reverse("inicio"):
                        self.assertNotContains(response, "<!doctype html>")
                        self.assertIn(fragmentos[ruta], response.content)
                    else:
                        self.assertContains(response, "<!doctype html>")

    def test_selectores_globales_son_los_unicos_selectores_de_periodo(self):
        response = self.client.get(reverse("inicio"))

        self.assertContains(response, 'id="global-anio"')
        self.assertContains(response, 'id="global-mes"')
        for ruta in (reverse("costos"), reverse("costos_anio"), reverse("ingresos"), reverse("gastos")):
            with self.subTest(ruta=ruta):
                response = self.client.get(ruta, {"anio": 2026, "mes": 11})
                self.assertNotContains(response, 'class="period-picker"')
                self.assertNotContains(response, ">Ver</button>")

    def test_seccion_htmx_omite_shell_y_reduce_kilobytes(self):
        query = {"anio": 2026, "mes": 11}
        pagina = self.client.get(reverse("costos"), query)
        with CaptureQueriesContext(connection) as consultas:
            fragmento = self.client.get(reverse("costos"), query, HTTP_HX_REQUEST="true")

        self.assertEqual(fragmento.status_code, 200)
        self.assertIn(b'id="cost-month-panel"', fragmento.content)
        self.assertNotIn(b"<!doctype html>", fragmento.content.lower())
        self.assertLess(len(fragmento.content), len(pagina.content))
        self.assertGreater(len(consultas), 0)

    def test_secciones_diferidas_muestran_reintentar_si_falla_la_peticion(self):
        response = self.client.get(reverse("inicio"))

        self.assertContains(response, "/static/finanzas/sections.js")
        self.assertContains(response, "No se pudo cargar Costos y pagos")
        self.assertContains(response, "No se pudo cargar Ingresos")
        self.assertContains(response, 'data-load-error hidden role="alert"')
        self.assertEqual(response.content.count(b">Reintentar</button>"), 2)

    def test_post_htmx_requiere_csrf_y_usa_token_de_cabecera(self):
        cliente = Client(enforce_csrf_checks=True)
        cliente.force_login(self.usuario)
        ruta = reverse("crear_item")
        datos = {"anio": 2026, "mes": 11, "nombre": "Prueba CSRF", "tipo": "fijo"}

        rechazado = cliente.post(ruta, datos, HTTP_HX_REQUEST="true")
        self.assertEqual(rechazado.status_code, 403)

        cliente.get(reverse("inicio"))
        token = cliente.cookies["csrftoken"].value
        aceptado = cliente.post(
            ruta,
            datos,
            HTTP_HX_REQUEST="true",
            HTTP_X_CSRFTOKEN=token,
        )
        self.assertEqual(aceptado.status_code, 302)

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
