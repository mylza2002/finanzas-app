import csv
import os
import tempfile
from io import StringIO

from django.contrib.auth import get_user_model
from django.core.management import CommandError, call_command
from django.test import TestCase
from openpyxl import Workbook


class ComandoImportarTests(TestCase):
    def setUp(self):
        self.user = get_user_model().objects.create_user(username="ana", password="clave")

    def crear_libro_minimo(self, ruta):
        libro = Workbook()
        libro.active.title = "Ingresos"
        libro.create_sheet("Costo_mes")["A2"] = ""
        libro.create_sheet("Gastos")
        gastos = libro.create_sheet("Gastos por mes")
        gastos.append(["Mes", "Ítem", "Monto", "Costo", "Total"])
        gastos.append(["Desconocido", "Ítem sin importar", 100, None, None])
        adicionales = libro.create_sheet("Adicionales por mes")
        adicionales.append(["Mes", "Descripción", "Valor"])
        adicionales.append([None, None, None])
        adicionales.append([None, None, None])
        libro.save(ruta)

    def test_importa_en_simulacion_y_escribe_pendientes_csv(self):
        with tempfile.TemporaryDirectory() as directorio:
            archivo = os.path.join(directorio, "finanzas.xlsx")
            pendientes = os.path.join(directorio, "pendientes.csv")
            self.crear_libro_minimo(archivo)
            salida = StringIO()

            call_command(
                "importar_excel",
                archivo,
                "--usuario",
                self.user.username,
                "--dry-run",
                "--pendientes",
                pendientes,
                stdout=salida,
            )

            self.assertIn("pendientes 1", salida.getvalue())
            self.assertIn("Simulación: no se guardó nada.", salida.getvalue())
            with open(pendientes, encoding="utf-8", newline="") as contenido:
                filas = list(csv.reader(contenido))
            self.assertEqual(filas[0], ["hoja", "fila", "motivo", "datos"])
            self.assertEqual(filas[1][2], "mes inválido")

    def test_usuario_inexistente_se_convierte_en_error_de_comando(self):
        with self.assertRaises(CommandError):
            call_command("importar_excel", "no-existe.xlsx", "--usuario", "desconocido")
