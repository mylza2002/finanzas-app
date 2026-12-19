from ..services.errores import ReglaDeNegocio
from ..services.periodos import activar, activo_en, archivar, crear_item
from .base import Base


class PeriodosTests(Base):
    def test_nuevo_item_activo_solo_desde_su_mes(self):
        i = self.item(anio=2026, mes=3)
        self.assertFalse(activo_en(i, 2026, 2))
        self.assertTrue(activo_en(i, 2026, 3))
        self.assertTrue(activo_en(i, 2027, 1))

    def test_archivar_se_ve_hasta_el_mes(self):
        i = self.item()
        archivar(i, 2026, 11)
        self.assertTrue(activo_en(i, 2026, 11))
        self.assertFalse(activo_en(i, 2026, 12))

    def test_activar_deja_huecos_sin_activar(self):
        i = self.item()
        archivar(i, 2026, 11)
        activar(i, 2027, 2)
        self.assertFalse(activo_en(i, 2026, 12))
        self.assertFalse(activo_en(i, 2027, 1))
        self.assertTrue(activo_en(i, 2027, 2))
        self.assertEqual(i.periodos.count(), 2)

    def test_activar_extiende_periodo_futuro_hacia_atras(self):
        i = self.item(mes=6)
        activar(i, 2026, 3)
        self.assertTrue(activo_en(i, 2026, 4))
        self.assertEqual(i.periodos.count(), 1)

    def test_archivar_inactivo_falla(self):
        i = self.item(mes=6)
        with self.assertRaises(ReglaDeNegocio):
            archivar(i, 2026, 2)

    def test_nombre_unico_sin_distinguir_mayusculas_ni_archivados(self):
        i = self.item("Mercado")
        archivar(i, 2026, 1)
        with self.assertRaises(ReglaDeNegocio):
            crear_item(self.u, "mercado", "fijo", 2026, 5)
