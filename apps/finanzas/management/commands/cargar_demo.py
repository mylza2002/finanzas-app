import json
from pathlib import Path

from django.conf import settings
from django.contrib.auth import get_user_model
from django.core.management.base import BaseCommand, CommandError
from django.db import transaction

from apps.finanzas.models import (
    BaseVariableMensual,
    EpisodioVariable,
    Ingreso,
    Item,
    ItemPeriodo,
    Movimiento,
    OperacionItem,
)
from apps.finanzas.services.costos import fijar_costo, marcar_pago
from apps.finanzas.services.ingresos import registrar_ingreso
from apps.finanzas.services.movimientos import registrar_movimiento
from apps.finanzas.services.periodos import crear_item


class Command(BaseCommand):
    help = "Carga el SEED sintético del prototipo DEMO para capturas y pruebas locales."

    def add_arguments(self, parser):
        parser.add_argument("--anio", type=int, default=2026)

    @transaction.atomic
    def handle(self, *args, **options):
        if not settings.DEBUG:
            raise CommandError("cargar_demo solo está disponible con DEBUG=1.")

        anio = options["anio"]
        if not 1900 <= anio <= 9999:
            raise CommandError("Usa un año entre 1900 y 9999.")

        seed = json.loads(Path(__file__).with_name("demo_seed.json").read_text(encoding="utf-8"))
        usuario, creado = get_user_model().objects.get_or_create(username="demo")
        if creado:
            usuario.set_password("demo-local-only")
            usuario.save(update_fields=["password"])

        # Repetir el comando reconstruye solo la cuenta sintética demo.
        Movimiento.objects.filter(usuario=usuario).delete()
        Ingreso.objects.filter(usuario=usuario).delete()
        OperacionItem.objects.filter(usuario=usuario).delete()
        item_ids = list(Item.objects.filter(usuario=usuario).values_list("pk", flat=True))
        episode_ids = list(EpisodioVariable.objects.filter(item_id__in=item_ids).values_list("pk", flat=True))
        BaseVariableMensual.objects.filter(episodio_id__in=episode_ids).delete()
        ItemPeriodo.objects.filter(item_id__in=item_ids).delete()
        EpisodioVariable.objects.filter(pk__in=episode_ids).delete()
        Item.objects.filter(usuario=usuario).delete()

        items = {}
        for orden, definition in enumerate(seed["items"]):
            tipo = Item.Tipo.VARIABLE if definition["v"] else Item.Tipo.FIJO
            item = crear_item(usuario, definition["n"], tipo, anio, 1)
            item.orden = orden
            item.redondeado = definition["p"]
            item.save(update_fields=["orden", "redondeado"])
            items[item.nombre] = item

        for nombre, costos in seed["costo"].items():
            if next(definition["v"] for definition in seed["items"] if definition["n"] == nombre):
                continue
            for mes, monto in enumerate(costos, start=1):
                fijar_costo(items[nombre], anio, mes, monto)

        for nombre, pagos in seed["pag"].items():
            for mes, pagado in enumerate(pagos, start=1):
                marcar_pago(items[nombre], anio, mes, bool(pagado))

        for mes_index, destino, monto, descripcion in seed["gas"]:
            # El residuo sin mes del prototipo se conserva en su importación, no en la app.
            if mes_index < 0:
                continue
            registrar_movimiento(
                usuario,
                anio=anio,
                mes=mes_index + 1,
                item=None if destino == "Adicional" else items[destino],
                monto=monto,
                descripcion=descripcion,
            )

        categorias = {
            "Sueldo": Ingreso.Categoria.SUELDO,
            "Adicional": Ingreso.Categoria.ADICIONAL,
            "Descuento": Ingreso.Categoria.DESCUENTO,
        }
        for mes_index, categoria, monto, descripcion in seed["ing"]:
            registrar_ingreso(
                usuario,
                anio=anio,
                mes=mes_index + 1,
                categoria=categorias[categoria],
                monto=monto,
                descripcion=descripcion,
            )

        self.stdout.write(
            self.style.SUCCESS(
                f"SEED sintético del prototipo DEMO cargado para {anio}: "
                f"{len(items)} ítems, {sum(r[0] >= 0 for r in seed['gas'])} gastos, "
                f"{len(seed['ing'])} ingresos."
            )
        )
        self.stdout.write("Usuario demo; contraseña inicial: demo-local-only (si se creó ahora).")
