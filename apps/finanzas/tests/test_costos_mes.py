from datetime import date, timedelta
from unittest.mock import patch

from django.contrib.auth import get_user_model
from django.test import TestCase
from django.urls import reverse
from django.utils import timezone

from ..models import Item, Movimiento
from ..services.movimientos import registrar_movimiento
from ..services.periodos import activo_en, archivar, crear_item, tipo_en


class CostosMesBase(TestCase):
    def setUp(self):
        self.usuario = get_user_model().objects.create_user("ana", password="Clave-de-prueba-123")
        self.client.force_login(self.usuario)
        self.anio = 2026
        self.mes = 3
        self.periodo = {"anio": str(self.anio), "mes": str(self.mes)}


class CostosMesTests(CostosMesBase):
    def test_totales_son_filas_de_tabla_y_adicional_inicia_plegado(self):
        response = self.client.get(reverse("costos"), self.periodo)

        self.assertContains(response, 'class="cost-totals"')
        self.assertNotContains(response, 'class="totals-card"')
        self.assertContains(response, "Total + adicionales")
        self.assertContains(response, "Disponible (ingresos)")
        self.assertContains(response, "Saldo actual (lo que tienes hoy)")
        self.assertContains(response, "Adicional <small>… extra</small>")

    def test_alta_compacta_crea_variable_y_activa_item_existente(self):
        creado = self.client.post(
            reverse("crear_item"),
            {
                **self.periodo,
                "origen": "pagina_unica",
                "tipo_selector": "checkbox",
                "modo": "nuevo",
                "nombre": "Mercado demo",
                "variable": "1",
            },
        )
        self.assertRedirects(creado, "/?anio=2026&mes=3")
        variable = Item.objects.get(usuario=self.usuario, nombre="Mercado demo")
        self.assertEqual(tipo_en(variable, self.anio, self.mes), Item.Tipo.VARIABLE)

        inactivo = crear_item(self.usuario, "Seguro", Item.Tipo.FIJO, self.anio, 1)
        archivar(inactivo, self.anio, 1)
        activado = self.client.post(
            reverse("crear_item"),
            {
                **self.periodo,
                "origen": "pagina_unica",
                "modo": "activar",
                "item_id": str(inactivo.id),
            },
        )
        self.assertRedirects(activado, "/?anio=2026&mes=3")
        self.assertTrue(activo_en(inactivo, self.anio, self.mes))

    def test_muestra_costos_pago_adicional_totales_y_detalle_variable(self):
        fijo = crear_item(self.usuario, "Internet", "fijo", self.anio, self.mes)
        variable = crear_item(self.usuario, "Mercado", "variable", self.anio, self.mes)
        self.client.post(reverse("fijar_costo", args=(fijo.id, self.anio, self.mes)), {"monto": 80_000})
        self.client.post(
            reverse("marcar_pago", args=(fijo.id, self.anio, self.mes)), {"pagado": "true"}
        )
        detalle, _ = registrar_movimiento(
            self.usuario, anio=self.anio, mes=self.mes, item=variable, monto=40_000, descripcion="Fruta"
        )
        registrar_movimiento(
            self.usuario, anio=self.anio, mes=self.mes, monto=12_000, descripcion="Bus"
        )

        response = self.client.get(reverse("costos"), self.periodo)

        self.assertContains(response, "Internet")
        self.assertContains(response, "Mercado")
        self.assertContains(response, "Adicional")
        self.assertContains(response, "Fruta")
        self.assertContains(response, "$80.000")
        self.assertContains(response, "$40.000")
        self.assertContains(response, "$12.000")
        self.assertContains(response, "Saldo actual (lo que tienes hoy)")
        self.assertContains(response, "Saldo si pagas lo pendiente")
        self.assertContains(response, "✓ Pagado")
        self.assertTrue(Movimiento.objects.filter(pk=detalle.id).exists())

    def test_edita_elimina_y_deshace_un_gasto_variable(self):
        variable = crear_item(self.usuario, "Mercado", "variable", self.anio, self.mes)
        movimiento, _ = registrar_movimiento(
            self.usuario, anio=self.anio, mes=self.mes, item=variable, monto=25_000, descripcion="Fruta"
        )

        response = self.client.post(
            reverse("gestionar_movimiento", args=(movimiento.id,)),
            {**self.periodo, "accion": "editar", "descripcion": "Verdura", "monto": "30_000"},
        )
        self.assertRedirects(response, "/costos/?anio=2026&mes=3")
        movimiento.refresh_from_db()
        self.assertEqual((movimiento.descripcion, movimiento.monto), ("Verdura", 30_000))

        response = self.client.post(
            reverse("gestionar_movimiento", args=(movimiento.id,)),
            {**self.periodo, "accion": "eliminar"},
            follow=True,
        )
        movimiento.refresh_from_db()
        self.assertIsNotNone(movimiento.anulado_en)
        self.assertContains(response, "Deshacer")
        self.assertFalse(Movimiento.objects.filter(pk=movimiento.id, anulado_en__isnull=True).exists())

        response = self.client.post(
            reverse("deshacer_movimiento", args=(movimiento.id,)), self.periodo, follow=True
        )
        movimiento.refresh_from_db()
        self.assertIsNone(movimiento.anulado_en)
        self.assertContains(response, "Verdura")

    def test_usuario_no_puede_marcar_pago_de_item_ajeno(self):
        otro = get_user_model().objects.create_user("bo", password="pw")
        item = crear_item(otro, "Privado", "fijo", self.anio, self.mes)

        response = self.client.post(
            reverse("marcar_pago", args=(item.id, self.anio, self.mes)), {"pagado": "true"}
        )

        self.assertEqual(response.status_code, 404)


class CostosMesErroresTests(CostosMesBase):
    def test_periodo_invalido_vuelve_al_mes_actual(self):
        with patch("apps.finanzas.views.timezone.localdate", return_value=date(2026, 12, 1)):
            response = self.client.get(reverse("costos"), {"anio": "x", "mes": "13"})

        self.assertContains(response, "Diciembre 2026")

    def test_rechaza_tipo_item_invalido_y_forma_costo_variable(self):
        response = self.client.post(
            reverse("crear_item"),
            {**self.periodo, "nombre": "Inválido", "tipo": "otro"},
        )
        self.assertEqual(response.status_code, 422)
        variable = crear_item(self.usuario, "Mercado", "variable", self.anio, self.mes)
        response = self.client.post(
            reverse("fijar_costo", args=(variable.id, self.anio, self.mes)), {"monto": "500"}
        )
        self.assertEqual(response.status_code, 422)

    def test_pago_rechaza_item_inactivo_y_metodos_no_post(self):
        item = crear_item(self.usuario, "Internet", "fijo", self.anio, 4)
        response = self.client.post(
            reverse("marcar_pago", args=(item.id, self.anio, self.mes)), {"pagado": "true"}
        )
        self.assertEqual(response.status_code, 422)
        for name, args in (
            ("fijar_costo", (item.id, self.anio, self.mes)),
            ("marcar_pago", (item.id, self.anio, self.mes)),
            ("registrar_gasto", ()),
            ("gestionar_movimiento", (item.id,)),
            ("deshacer_movimiento", (item.id,)),
        ):
            with self.subTest(name=name):
                self.assertEqual(self.client.get(reverse(name, args=args)).status_code, 405)

    def test_registro_gasto_invalido_y_accion_desconocida_muestran_error(self):
        response = self.client.post(
            reverse("registrar_gasto"), {**self.periodo, "item": "", "descripcion": "", "monto": "0"}
        )
        self.assertEqual(response.status_code, 422)
        response = self.client.post(
            reverse("gestionar_movimiento", args=(999,)), {**self.periodo, "accion": "otra"}
        )
        self.assertEqual(response.status_code, 422)

    def test_edicion_y_borrado_ajenos_devuelven_422(self):
        otro = get_user_model().objects.create_user("mateo", password="pw")
        movimiento, _ = registrar_movimiento(otro, anio=self.anio, mes=self.mes, monto=100)
        for accion, datos in (
            ("editar", {"descripcion": "Prueba", "monto": "100"}),
            ("eliminar", {}),
        ):
            with self.subTest(accion=accion):
                response = self.client.post(
                    reverse("gestionar_movimiento", args=(movimiento.id,)),
                    {**self.periodo, "accion": accion, **datos},
                )
                self.assertEqual(response.status_code, 422)

    def test_deshacer_expirado_y_sesion_con_movimiento_inexistente(self):
        movimiento, _ = registrar_movimiento(self.usuario, anio=self.anio, mes=self.mes, monto=100)
        Movimiento.objects.filter(pk=movimiento.id).update(anulado_en=timezone.now() - timedelta(seconds=6))
        session = self.client.session
        session["movimiento_para_deshacer"] = movimiento.id
        session.save()
        response = self.client.post(reverse("deshacer_movimiento", args=(movimiento.id,)), self.periodo)
        self.assertEqual(response.status_code, 422)

        session = self.client.session
        session["movimiento_para_deshacer"] = 999
        session.save()
        response = self.client.get(reverse("costos"), self.periodo)
        self.assertEqual(response.status_code, 200)
        self.assertNotIn("movimiento_para_deshacer", self.client.session)

