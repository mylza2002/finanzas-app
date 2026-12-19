import csv

from django.contrib.auth import get_user_model
from django.core.management.base import BaseCommand, CommandError

from apps.finanzas.importador.excel import importar
from apps.finanzas.services.errores import ReglaDeNegocio


class Command(BaseCommand):
    help = "Importa Finanzas_2026.xlsx a un usuario vacío. Usa --dry-run para simular."

    def add_arguments(self, p):
        p.add_argument("archivo")
        p.add_argument("--usuario", required=True)
        p.add_argument("--anio", type=int, default=2026)
        p.add_argument("--dry-run", action="store_true")
        p.add_argument("--pendientes", help="CSV de salida con lo que requiere revisión manual")

    def handle(self, *a, **o):
        try:
            usuario = get_user_model().objects.get(username=o["usuario"])
            inf = importar(o["archivo"], usuario, o["anio"], o["dry_run"])
        except (get_user_model().DoesNotExist, ReglaDeNegocio) as e:
            raise CommandError(str(e)) from e
        self.stdout.write(
            f"Ítems {inf.items} · costos {inf.costos} · pagos {inf.pagos} · movimientos {inf.movimientos}"
            f" · ingresos {inf.ingresos} · ignoradas {inf.ignoradas} · pendientes {len(inf.pendientes)}"
        )
        for av in inf.avisos:
            self.stdout.write(self.style.WARNING(av))
        if o["pendientes"]:
            with open(o["pendientes"], "w", newline="", encoding="utf-8") as f:
                w = csv.writer(f)
                w.writerow(["hoja", "fila", "motivo", "datos"])
                w.writerows((h, fi, m, repr(d)) for h, fi, m, d in inf.pendientes)
        if o["dry_run"]:
            self.stdout.write(self.style.WARNING("Simulación: no se guardó nada."))
