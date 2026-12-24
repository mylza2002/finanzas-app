from django.contrib.auth import get_user_model
from django.db import connection
from django.db.migrations.executor import MigrationExecutor
from django.test import TransactionTestCase

from ..services.calculos import resumen_mes


class MigracionTipoTemporalTests(TransactionTestCase):
    migrate_from = ("finanzas", "0003_movimiento_anulado_en")
    migrate_to = ("finanzas", "0006_retirar_tipo_global_item")

    def setUp(self):
        super().setUp()
        self.executor = MigrationExecutor(connection)
        self.executor.migrate([self.migrate_from])
        apps = self.executor.loader.project_state([self.migrate_from]).apps
        Usuario = apps.get_model("auth", "User")
        Item = apps.get_model("finanzas", "Item")
        Periodo = apps.get_model("finanzas", "ItemPeriodo")
        Costo = apps.get_model("finanzas", "CostoMensual")
        Movimiento = apps.get_model("finanzas", "Movimiento")
        self.usuario_id = Usuario.objects.create(username="migracion-f3c").pk
        variable = Item.objects.create(usuario_id=self.usuario_id, nombre="Variable", tipo="variable")
        fijo = Item.objects.create(usuario_id=self.usuario_id, nombre="Fijo", tipo="fijo")
        Periodo.objects.create(item=variable, desde="2026-01-01", hasta="2026-03-01")
        Periodo.objects.create(item=fijo, desde="2026-01-01", hasta="2026-03-01")
        Costo.objects.create(item=variable, anio=2026, mes=1, monto=700, pagado=True)
        Costo.objects.create(item=fijo, anio=2026, mes=1, monto=500, pagado=False)
        Movimiento.objects.create(usuario_id=self.usuario_id, item=variable, anio=2026, mes=1, monto=300)
        Movimiento.objects.create(usuario_id=self.usuario_id, item=fijo, anio=2026, mes=1, monto=900)
        Movimiento.objects.create(usuario_id=self.usuario_id, item=variable, anio=2026, mes=5, monto=800)
        self.executor = MigrationExecutor(connection)
        self.executor.migrate([self.migrate_to])

    def tearDown(self):
        MigrationExecutor(connection).migrate([self.migrate_to])
        super().tearDown()

    def test_migracion_conserva_costos_pagos_movimientos_y_resultados(self):
        usuario = get_user_model().objects.get(pk=self.usuario_id)
        self.assertEqual(resumen_mes(usuario, 2026, 1).total, 800)
        self.assertEqual(resumen_mes(usuario, 2026, 1).pagado, 300)
        self.assertEqual(resumen_mes(usuario, 2026, 2).total, 0)
        self.assertEqual(resumen_mes(usuario, 2026, 5).total, 0)

        Item = self.executor.loader.project_state([self.migrate_to]).apps.get_model("finanzas", "Item")
        Episodio = self.executor.loader.project_state([self.migrate_to]).apps.get_model(
            "finanzas", "EpisodioVariable"
        )
        Movimiento = self.executor.loader.project_state([self.migrate_to]).apps.get_model("finanzas", "Movimiento")
        variable = Item.objects.get(usuario_id=self.usuario_id, nombre="Variable")
        self.assertEqual(Episodio.objects.filter(item_id=variable.pk).count(), 1)
        self.assertEqual(
            Movimiento.objects.filter(usuario_id=self.usuario_id, item_id=variable.pk, episodio_variable__isnull=True)
            .values_list("mes", flat=True)
            .get(),
            5,
        )

    def test_reversion_es_posible_si_tipo_y_datos_siguen_representables(self):
        self.executor = MigrationExecutor(connection)
        self.executor.migrate([self.migrate_from])
        apps = self.executor.loader.project_state([self.migrate_from]).apps
        Item = apps.get_model("finanzas", "Item")
        self.assertEqual(Item.objects.get(nombre="Variable").tipo, "variable")
        self.executor = MigrationExecutor(connection)
        self.executor.migrate([self.migrate_to])
