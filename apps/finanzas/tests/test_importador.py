import os
import tempfile

from openpyxl import Workbook

from ..importador.excel import importar, mes_de
from ..models import Ingreso, Item, Movimiento
from ..services.errores import ReglaDeNegocio
from ..services.periodos import tipo_en
from .base import Base


def libro(ruta):
    wb = Workbook()
    ing = wb.active
    ing.title = "Ingresos"
    for m in range(12):
        ing.cell(m + 2, 2, 5_500_000)
    for fila, (mes, v, o) in enumerate(
        [
            ("Octubre", 700_000, "Prima"),
            ("Noviembre", -200_000, "Seguridad"),
            ("Enero ", 100, "Extra"),
            ("???", 50, "Raro"),
        ],
        2,
    ):
        ing.cell(fila, 6, mes)
        ing.cell(fila, 7, v)
        ing.cell(fila, 8, o)
    cm = wb.create_sheet("Costo_mes")
    gs = wb.create_sheet("Gastos")
    cm["A2"] = "Arriendo"
    gs["A2"] = "Arriendo"
    gs["B2"] = 900_000
    cm["A3"] = "Variable"
    gs["A3"] = "Variable"
    cm["A4"] = "Total"
    for m in range(1, 13):
        cm.cell(2, 1 + m, 900_000)
        cm.cell(3, 1 + m, "=SUMIFS(x)")
        gs.cell(2, 2 + m, 1 if m <= 10 else 0)
        gs.cell(3, 2 + m, 1 if m == 1 else 0)
    gm = wb.create_sheet("Gastos por mes")
    gm.append(["Mes", "Ítem", "Monto", "Costo", "Total"])
    for f in (
        ["Enero ", "Variable", 250_000],
        ["Febrero-", "Variable", None, 100_000],
        ["x", "Variable", 999],
        ["???", "Variable", 10],
        ["Marzo", "Inexistente", 10],
    ):
        gm.append(f)
    am = wb.create_sheet("Adicionales por mes")
    am.append(["h"])
    am.append(["h"])
    am.append(["Enero", "Taxi", 120_000])
    am.append(["", "Sin mes", 5_000])
    wb.save(ruta)


class ImportadorTests(Base):
    def test_normaliza_meses(self):
        self.assertEqual((mes_de("Enero "), mes_de("Febrero-"), mes_de("x"), mes_de(None)), (1, 2, None, None))

    def test_importa_y_reporta_pendientes(self):
        with tempfile.TemporaryDirectory() as d:
            ruta = os.path.join(d, "t.xlsx")
            libro(ruta)
            inf = importar(ruta, self.u, 2026)
        self.assertEqual((inf.items, inf.costos, inf.pagos), (2, 24, 11))
        self.assertEqual(tipo_en(Item.objects.get(nombre="Variable"), 2026, 1), "variable")
        self.assertEqual((inf.movimientos, inf.ignoradas, len(inf.pendientes)), (3, 1, 4))
        self.assertEqual(Movimiento.objects.filter(item__nombre="Variable").count(), 2)
        self.assertEqual(inf.ingresos, 15)
        self.assertEqual(Ingreso.objects.get(categoria="descuento").monto, 200_000)

    def test_dry_run_no_guarda_y_usuario_con_datos_falla(self):
        with tempfile.TemporaryDirectory() as d:
            ruta = os.path.join(d, "t.xlsx")
            libro(ruta)
            importar(ruta, self.u, dry_run=True)
            self.assertEqual(Item.objects.count(), 0)
            importar(ruta, self.u)
            with self.assertRaises(ReglaDeNegocio):
                importar(ruta, self.u)
