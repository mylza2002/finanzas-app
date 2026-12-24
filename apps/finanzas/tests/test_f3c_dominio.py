from datetime import date, timedelta
from unittest.mock import patch

from django.contrib.auth import get_user_model
from django.test import TestCase
from django.urls import reverse

from ..models import BaseVariableMensual, CostoMensual, Item, ItemPeriodo, Movimiento
from ..services.calculos import resumen_mes
from ..services.conversion import cambiar_tipo
from ..services.costos import fijar_costo, marcar_pago
from ..services.errores import ReglaDeNegocio
from ..services.movimientos import registrar_movimiento
from ..services.operaciones_items import deshacer_operacion
from ..services.periodos import activar, archivar, crear_item, tipo_en
from .base import Base


class ConversionTemporalTests(Base):
    def test_cambio_desde_mes_seleccionado_conserva_mes_anterior_y_periodo_futuro(self):
        item = self.item("Servicio", Item.Tipo.FIJO, 2027, 1)
        primero = item.periodos.get()
        primero.hasta = date(2027, 6, 1)
        primero.save(update_fields=["hasta"])
        ItemPeriodo.objects.create(item=item, desde=date(2027, 9, 1), tipo=Item.Tipo.FIJO)
        fijar_costo(item, 2027, 1, 65_000)
        fijar_costo(item, 2027, 2, 70_000)
        fijar_costo(item, 2027, 3, 80_000)
        fijar_costo(item, 2027, 4, 90_000)
        antes = [resumen_mes(self.u, 2027, mes).total for mes in range(1, 13)]

        cambiar_tipo(item, 2027, 3)

        self.assertEqual([tipo_en(item, 2027, mes) for mes in (1, 2, 3, 4, 7, 8, 9)],
                         ["fijo", "fijo", "variable", "variable", None, None, "fijo"])
        self.assertEqual([resumen_mes(self.u, 2027, m).total for m in (1, 2, 3, 4, 9)],
                         [antes[m - 1] for m in (1, 2, 3, 4, 9)])
        self.assertEqual(BaseVariableMensual.objects.filter(episodio__item=item).count(), 2)
        self.assertFalse(Movimiento.objects.filter(item=item).exists())

    def test_conversiones_repetidas_mismo_mes_aislan_episodios_y_mantienen_total(self):
        item = self.item("Arriendo")
        fijar_costo(item, 2026, 4, 65_000)
        marcar_pago(item, 2026, 4, True)

        cambiar_tipo(item, 2026, 4)
        episodio_1 = item.periodos.get(tipo=Item.Tipo.VARIABLE).episodio_variable
        registrar_movimiento(self.u, item=item, anio=2026, mes=4, monto=15_000)
        self.assertEqual(resumen_mes(self.u, 2026, 4).total, 80_000)

        cambiar_tipo(item, 2026, 4)
        self.assertEqual(resumen_mes(self.u, 2026, 4).total, 80_000)
        fijar_costo(item, 2026, 4, 100_000)
        cambiar_tipo(item, 2026, 4)
        periodo_actual = item.periodos.get(desde=date(2026, 4, 1))
        episodio_2 = periodo_actual.episodio_variable

        self.assertNotEqual(episodio_1.id, episodio_2.id)
        self.assertEqual(resumen_mes(self.u, 2026, 4).total, 100_000)
        self.assertEqual(resumen_mes(self.u, 2026, 4).pagado, 100_000)
        self.assertEqual(
            list(Movimiento.objects.filter(item=item).values_list("episodio_variable_id", "monto")),
            [(episodio_1.id, 15_000)],
        )
        self.assertEqual(BaseVariableMensual.objects.get(episodio=episodio_2, anio=2026, mes=4).monto, 100_000)

    def test_variable_a_fijo_conserva_movimientos_pago_y_costos_futuros(self):
        item = self.item("Mercado", Item.Tipo.VARIABLE)
        registrar_movimiento(self.u, item=item, anio=2026, mes=1, monto=30_000)
        registrar_movimiento(self.u, item=item, anio=2026, mes=2, monto=40_000)
        marcar_pago(item, 2026, 1, True)
        antes = [resumen_mes(self.u, 2026, mes).total for mes in (1, 2)]

        cambiar_tipo(item, 2026, 1)

        self.assertEqual([resumen_mes(self.u, 2026, mes).total for mes in (1, 2)], antes)
        self.assertTrue(CostoMensual.objects.get(item=item, anio=2026, mes=1).pagado)
        self.assertEqual(CostoMensual.objects.get(item=item, anio=2026, mes=2).monto, 40_000)
        self.assertEqual(Movimiento.objects.filter(item=item).count(), 2)

    def test_base_cero_y_mes_sin_datos_no_crean_registros_artificiales(self):
        item = self.item("Cero")
        CostoMensual.objects.create(item=item, anio=2026, mes=1, monto=0)
        cambiar_tipo(item, 2026, 1)
        episodio = item.periodos.get().episodio_variable

        self.assertTrue(BaseVariableMensual.objects.filter(episodio=episodio, anio=2026, mes=1, monto=0).exists())
        self.assertFalse(BaseVariableMensual.objects.filter(episodio=episodio, mes=2).exists())
        self.assertFalse(CostoMensual.objects.filter(item=item, anio=2026, mes=2).exists())

    def test_no_convierte_item_inactivo(self):
        item = self.item("Temporal", Item.Tipo.FIJO, 2026, 1)
        archivar(item, 2026, 3)

        with self.assertRaisesRegex(ReglaDeNegocio, "inactivo"):
            cambiar_tipo(item, 2026, 4)

    def test_reactivacion_con_tipo_distinto_respeta_periodo_futuro(self):
        item = self.item("Servicio", Item.Tipo.FIJO, 2026, 1)
        periodo = item.periodos.get()
        periodo.hasta = date(2026, 6, 1)
        periodo.save(update_fields=["hasta"])
        futuro = ItemPeriodo.objects.create(item=item, desde=date(2026, 9, 1), tipo=Item.Tipo.FIJO)

        reactivado = activar(item, 2026, 7, Item.Tipo.VARIABLE)

        self.assertEqual((reactivado.desde, reactivado.hasta, reactivado.tipo),
                         (date(2026, 7, 1), date(2026, 8, 1), Item.Tipo.VARIABLE))
        self.assertEqual(futuro.desde, date(2026, 9, 1))
        self.assertEqual(tipo_en(item, 2026, 9), Item.Tipo.FIJO)

    def test_deshacer_archivo_es_idempotente_y_rechaza_cambios_posteriores(self):
        item = self.item("Archivo")
        archivar(item, 2026, 3)
        operacion = item.operaciones.get(tipo="archivar")
        deshacer_operacion(self.u, operacion.id)
        self.assertTrue(tipo_en(item, 2026, 4))
        with self.assertRaisesRegex(ReglaDeNegocio, "revertida"):
            deshacer_operacion(self.u, operacion.id)

        archivar(item, 2026, 3)
        operacion = item.operaciones.filter(tipo="archivar").latest("id")
        fijar_costo(item, 2026, 3, 25_000)
        with self.assertRaisesRegex(ReglaDeNegocio, "cambió después"):
            deshacer_operacion(self.u, operacion.id)
        self.assertEqual(tipo_en(item, 2026, 4), None)
        self.assertEqual(CostoMensual.objects.get(item=item, anio=2026, mes=3).monto, 25_000)

    def test_deshacer_operacion_expira_en_servidor(self):
        item = self.item("Archivo")
        archivar(item, 2026, 3)
        operacion = item.operaciones.get(tipo="archivar")
        instante_tarde = operacion.vence_en + timedelta(seconds=1)
        with patch("apps.finanzas.services.operaciones_items.timezone.now", return_value=instante_tarde):
            with self.assertRaisesRegex(ReglaDeNegocio, "terminó"):
                deshacer_operacion(self.u, operacion.id)
        operacion.refresh_from_db()
        self.assertEqual(operacion.estado, "expirada")

    def test_deshacer_operacion_ajena_es_rechazado(self):
        item = self.item("Archivo")
        archivar(item, 2026, 3)
        operacion = item.operaciones.get(tipo="archivar")
        otro = type(self.u).objects.create_user("otro", password="x")
        with self.assertRaisesRegex(ReglaDeNegocio, "esta cuenta"):
            deshacer_operacion(otro, operacion.id)


class CicloVidaInterfazTests(TestCase):
    def setUp(self):
        self.usuario = get_user_model().objects.create_user("ui_f3c", password="Clave-de-prueba-123")
        self.client.force_login(self.usuario)

    def test_controles_de_archivo_conversion_y_bloque_inactivos_en_mes_y_anio(self):
        fijo = crear_item(self.usuario, "Internet", Item.Tipo.FIJO, 2026, 1)
        variable = crear_item(self.usuario, "Mercado", Item.Tipo.VARIABLE, 2026, 1)
        archivar(variable, 2026, 3)

        mes = self.client.get(reverse("costos"), {"anio": 2026, "mes": 3})
        self.assertContains(mes, "Archivar Internet después de Marzo 2026")
        self.assertContains(mes, "Cambiar tipo de Internet desde Marzo 2026")
        self.assertContains(mes, "Ítems inactivos en Marzo 2026")
        self.assertContains(mes, "Mercado")
        anio = self.client.get(reverse("costos_anio"), {"anio": 2026, "mes": 3})
        self.assertContains(anio, "Cambiar tipo de Internet desde Marzo 2026")
        self.assertContains(anio, "Ítems inactivos en Marzo 2026")

        response = self.client.post(
            reverse("operar_item", args=(fijo.id, 2026, 3, "convertir")),
            {"anio": 2026, "mes": 3},
            follow=True,
        )
        self.assertRedirects(response, "/?anio=2026&mes=3")
        self.assertEqual(tipo_en(fijo, 2026, 3), Item.Tipo.VARIABLE)
        self.assertContains(response, "Deshacer")

    def test_modal_gasto_solo_ofrece_variables_activas_del_mes(self):
        activo = crear_item(self.usuario, "Mercado", Item.Tipo.VARIABLE, 2026, 3)
        futuro = crear_item(self.usuario, "Viaje", Item.Tipo.VARIABLE, 2026, 4)
        fijo = crear_item(self.usuario, "Arriendo", Item.Tipo.FIJO, 2026, 1)

        response = self.client.get(reverse("inicio"), {"anio": 2026, "mes": 3})
        form = response.context["gasto_form"]
        self.assertEqual(list(form.fields["item"].queryset), [activo])
        rechazado = self.client.post(
            reverse("registrar_gasto"),
            {"anio": 2026, "mes": 3, "item": str(futuro.id), "monto": 10_000, "descripcion": "Demo"},
        )
        self.assertEqual(rechazado.status_code, 422)
        self.assertFalse(Movimiento.objects.exists())
        self.assertEqual(tipo_en(fijo, 2026, 3), Item.Tipo.FIJO)
