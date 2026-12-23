from datetime import date

from django.contrib.auth import get_user_model
from django.test import TestCase
from django.urls import reverse

from ..models import CostoMensual, Ingreso, Item, ItemPeriodo, Movimiento


class InterfazInicioTests(TestCase):
    def setUp(self):
        self.usuario = get_user_model().objects.create_user("lucia", password="Clave-de-prueba-123")
        self.client.force_login(self.usuario)
        self.periodo = {"anio": "2026", "mes": "3"}

    def test_resumen_vacio_muestra_rutas_guiadas(self):
        response = self.client.get(reverse("inicio"), self.periodo)

        self.assertContains(response, "Empieza registrando tus ingresos y tus costos")
        self.assertContains(response, "Crea tu primer ítem")
        self.assertContains(response, "Registra tu sueldo")
        self.assertContains(response, "$0")

    def test_ingresos_vacios_muestran_las_tres_categorias(self):
        response = self.client.get(reverse("ingresos"), self.periodo)

        self.assertContains(response, "Sueldo")
        self.assertContains(response, "Adicional")
        self.assertContains(response, "Descuento")
        self.assertContains(response, "Aún no hay registros", count=36)

    def test_flujo_crea_item_costo_ingreso_y_gasto(self):
        response = self.client.post(
            reverse("crear_item"),
            {**self.periodo, "accion": "crear_item", "nombre": "Internet", "tipo": "fijo"},
        )
        self.assertRedirects(response, "/costos/?anio=2026&mes=3")
        item = Item.objects.get(usuario=self.usuario)
        self.assertTrue(ItemPeriodo.objects.filter(item=item, desde=date(2026, 3, 1)).exists())

        self.client.post(
            reverse("fijar_costo", args=(item.id, 2026, 3)),
            {"monto": 95_000},
        )
        self.assertTrue(CostoMensual.objects.filter(item=item, anio=2026, mes=3, monto=95_000).exists())

        response = self.client.post(
            reverse("ingresos"),
            {**self.periodo, "categoria": "sueldo", "descripcion": "Salario", "monto": 2_500_000},
        )
        self.assertEqual(response.status_code, 302)
        self.assertTrue(Ingreso.objects.filter(usuario=self.usuario, monto=2_500_000).exists())

        self.client.post(
            reverse("registrar_gasto"),
            {**self.periodo, "item": "", "descripcion": "Transporte", "monto": 12_000},
        )
        self.assertTrue(Movimiento.objects.filter(usuario=self.usuario, item=None, monto=12_000).exists())

        variable = Item.objects.create(usuario=self.usuario, nombre="Mercado", tipo=Item.Tipo.VARIABLE)
        ItemPeriodo.objects.create(item=variable, desde=date(2026, 1, 1))
        self.client.post(
            reverse("registrar_gasto"),
            {**self.periodo, "item": variable.id, "descripcion": "Fruta", "monto": 30_000},
        )
        self.assertTrue(Movimiento.objects.filter(usuario=self.usuario, item=variable, monto=30_000).exists())

    def test_no_expone_items_ni_permite_registro_de_otra_cuenta(self):
        otro = get_user_model().objects.create_user("mateo", password="Clave-de-prueba-123")
        item = Item.objects.create(usuario=otro, nombre="Privado", tipo=Item.Tipo.VARIABLE)
        ItemPeriodo.objects.create(item=item, desde=date(2026, 1, 1))

        respuesta = self.client.get(reverse("gastos"), self.periodo)
        self.assertNotContains(respuesta, "Privado")
        respuesta = self.client.post(
            reverse("registrar_gasto"),
            {**self.periodo, "item": item.id, "descripcion": "Prueba", "monto": 100},
        )
        self.assertEqual(respuesta.status_code, 422)
        self.assertFalse(Movimiento.objects.exists())

    def test_errores_de_monto_se_presentan_en_el_formulario(self):
        response = self.client.post(
            reverse("ingresos"),
            {**self.periodo, "categoria": "sueldo", "descripcion": "", "monto": 0},
        )
        self.assertEqual(response.status_code, 422)
        self.assertContains(response, "Asegúrese de que este valor sea mayor o igual a 1", status_code=422)
