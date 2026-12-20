from ..models import Ingreso
from ..services.errores import ReglaDeNegocio
from ..services.ingresos import registrar_ingreso
from .base import Base


class IngresosServiceTests(Base):
    def test_registra_ingreso_entero_y_limpia_descripcion(self):
        ingreso = registrar_ingreso(
            self.u,
            anio=2026,
            mes=3,
            categoria=Ingreso.Categoria.SUELDO,
            monto=3_250_000,
            descripcion="  Pago mensual  ",
        )

        self.assertEqual(ingreso.monto, 3_250_000)
        self.assertEqual(ingreso.descripcion, "Pago mensual")

    def test_rechaza_monto_categoria_y_mes_invalidos(self):
        datos = {"anio": 2026, "mes": 1, "categoria": Ingreso.Categoria.SUELDO, "monto": 0}
        with self.assertRaises(ReglaDeNegocio):
            registrar_ingreso(self.u, **datos)
        datos.update(monto=100, categoria="desconocida")
        with self.assertRaises(ReglaDeNegocio):
            registrar_ingreso(self.u, **datos)
        datos.update(categoria=Ingreso.Categoria.SUELDO, mes=13)
        with self.assertRaises(ReglaDeNegocio):
            registrar_ingreso(self.u, **datos)
