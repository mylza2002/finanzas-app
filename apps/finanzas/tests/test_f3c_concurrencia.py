from concurrent.futures import ThreadPoolExecutor
from threading import Barrier
from unittest import skipUnless

from django.contrib.auth import get_user_model
from django.db import close_old_connections, connection
from django.test import TransactionTestCase

from ..models import CostoMensual, Item, OperacionItem
from ..services.calculos import resumen_mes
from ..services.conversion import cambiar_tipo
from ..services.costos import fijar_costo
from ..services.errores import ReglaDeNegocio
from ..services.movimientos import registrar_movimiento
from ..services.periodos import crear_item, tipo_en


@skipUnless(connection.vendor == "postgresql", "Requiere bloqueos reales y conexiones PostgreSQL independientes")
class ConcurrenciaItemPostgreSQLTests(TransactionTestCase):
    reset_sequences = True

    def setUp(self):
        self.usuario = get_user_model().objects.create_user("concurrencia", password="x")
        self.item = crear_item(self.usuario, "Internet", Item.Tipo.FIJO, 2026, 4)
        fijar_costo(self.item, 2026, 4, 100_000)

    def _en_paralelo(self, *operaciones):
        barrera = Barrier(len(operaciones))

        def ejecutar(operacion):
            close_old_connections()
            try:
                barrera.wait(timeout=5)
                return operacion()
            finally:
                close_old_connections()

        with ThreadPoolExecutor(max_workers=len(operaciones)) as pool:
            return list(pool.map(ejecutar, operaciones))

    def test_dos_conversiones_concurrentes_serializan_y_no_duplican(self):
        def convertir():
            item = Item.objects.get(pk=self.item.pk)
            return cambiar_tipo(item, 2026, 4).tipo

        resultados = self._en_paralelo(convertir, convertir)

        self.item.refresh_from_db()
        self.assertEqual(resultados.count(Item.Tipo.VARIABLE), 1)
        self.assertEqual(resultados.count(Item.Tipo.FIJO), 1)
        self.assertEqual(tipo_en(self.item, 2026, 4), Item.Tipo.FIJO)
        self.assertEqual(resumen_mes(self.usuario, 2026, 4).total, 100_000)
        self.assertEqual(OperacionItem.objects.filter(item=self.item, tipo="convertir").count(), 2)
        self.assertEqual(CostoMensual.objects.get(item=self.item, anio=2026, mes=4).monto, 100_000)

    def test_conversion_y_movimiento_concurrentes_no_mezclan_episodios(self):
        def convertir():
            return cambiar_tipo(Item.objects.get(pk=self.item.pk), 2026, 4).tipo

        def gastar():
            usuario = get_user_model().objects.get(pk=self.usuario.pk)
            item = Item.objects.get(pk=self.item.pk)
            try:
                return registrar_movimiento(usuario, item=item, anio=2026, mes=4, monto=20_000)[0]
            except ReglaDeNegocio:
                return None

        resultado_conversion, resultado_gasto = self._en_paralelo(convertir, gastar)

        self.assertEqual(resultado_conversion, Item.Tipo.VARIABLE)
        self.assertIn(resumen_mes(self.usuario, 2026, 4).total, (100_000, 120_000))
        if resultado_gasto:
            self.assertEqual(resultado_gasto.episodio_variable_id, self.item.periodos.get().episodio_variable_id)
            self.assertEqual(resumen_mes(self.usuario, 2026, 4).total, 120_000)
        else:
            self.assertEqual(resumen_mes(self.usuario, 2026, 4).total, 100_000)
