from uuid import NAMESPACE_URL, uuid5

from django.conf import settings
from django.contrib.auth import get_user_model
from django.core.management.base import BaseCommand, CommandError
from django.utils import timezone

from apps.finanzas.models import Ingreso, Item
from apps.finanzas.services.costos import fijar_costo, marcar_pago
from apps.finanzas.services.ingresos import registrar_ingreso
from apps.finanzas.services.movimientos import registrar_movimiento
from apps.finanzas.services.periodos import activar, activo_en, crear_item


class Command(BaseCommand):
    help = "Carga datos financieros sintéticos para capturas y pruebas locales."

    def add_arguments(self, parser):
        hoy = timezone.localdate()
        parser.add_argument("--anio", type=int, default=hoy.year)
        parser.add_argument("--mes", type=int, default=hoy.month)

    def handle(self, *args, **options):
        if not settings.DEBUG:
            raise CommandError("cargar_demo solo está disponible con DEBUG=1.")

        anio, mes = options["anio"], options["mes"]
        if not 1900 <= anio <= 9999 or not 1 <= mes <= 12:
            raise CommandError("Usa un año válido y un mes entre 1 y 12.")

        usuario, creado = get_user_model().objects.get_or_create(username="demo")
        if creado:
            usuario.set_password("demo-local-only")
            usuario.save(update_fields=["password"])

        fijos = (
            ("Arriendo demo", 900_000, True),
            ("Servicios públicos demo", 210_000, False),
            ("Seguro demo", 1_150_000, False),
            ("Curso demo", 1_380_000, True),
            ("Suscripción demo", 120_000, False),
        )
        variables = (
            ("Mercado demo", 550_000, True),
            ("Ghost demo", 200_000, True),
        )
        items_fijos = [
            (self._item(usuario, nombre, Item.Tipo.FIJO, anio), monto, pagado)
            for nombre, monto, pagado in fijos
        ]
        items_variables = [
            (self._item(usuario, nombre, Item.Tipo.VARIABLE, anio), monto, pagado)
            for nombre, monto, pagado in variables
        ]

        for numero in range(1, 13):
            for item, monto, pagado in items_fijos:
                fijar_costo(item, anio, numero, monto)
                marcar_pago(item, anio, numero, pagado if numero == mes else False)
            for item, _, pagado in items_variables:
                marcar_pago(item, anio, numero, pagado if numero == mes else False)

        for numero in range(1, 13):
            self._ingreso(usuario, anio, numero, Ingreso.Categoria.SUELDO, "Sueldo demo", 5_500_000)
            adicional = 900_000 if numero == mes else 818_181 + (9 if numero == 1 else 0)
            descuento = 200_000 if numero == mes else 118_181 + (9 if numero == 1 else 0)
            self._ingreso(usuario, anio, numero, Ingreso.Categoria.ADICIONAL, "Ingreso adicional demo", adicional)
            self._ingreso(usuario, anio, numero, Ingreso.Categoria.DESCUENTO, "Descuento demo", descuento)

        for item, monto, _ in items_variables:
            descripcion = f"Compra sintética · {item.nombre}"
            identificador = uuid5(NAMESPACE_URL, f"finanzas-demo:{usuario.pk}:{anio}:{mes}:{item.nombre}")
            registrar_movimiento(
                usuario,
                anio=anio,
                mes=mes,
                item=item,
                monto=monto,
                descripcion=descripcion,
                client_uuid=identificador,
            )
        identificador = uuid5(NAMESPACE_URL, f"finanzas-demo:{usuario.pk}:{anio}:{mes}:adicional")
        registrar_movimiento(
            usuario,
            anio=anio,
            mes=mes,
            monto=120_000,
            descripcion="Farmacia demo",
            client_uuid=identificador,
        )

        self.stdout.write(self.style.SUCCESS(f"Datos sintéticos listos para demo en {mes:02}/{anio}."))
        self.stdout.write("Usuario: demo")
        if creado:
            self.stdout.write("Contraseña inicial: demo-local-only")
        else:
            self.stdout.write("Se conservó la contraseña existente del usuario demo.")

    @staticmethod
    def _item(usuario, nombre, tipo, anio):
        item = Item.objects.filter(usuario=usuario, nombre=nombre).first()
        if item is None:
            return crear_item(usuario, nombre, tipo, anio, 1)
        if item.tipo != tipo:
            item.tipo = tipo
            item.save(update_fields=["tipo"])
        if not activo_en(item, anio, 1):
            activar(item, anio, 1)
        return item

    @staticmethod
    def _ingreso(usuario, anio, mes, categoria, descripcion, monto):
        if not Ingreso.objects.filter(
            usuario=usuario,
            anio=anio,
            mes=mes,
            categoria=categoria,
            descripcion=descripcion,
        ).exists():
            registrar_ingreso(
                usuario,
                anio=anio,
                mes=mes,
                categoria=categoria,
                descripcion=descripcion,
                monto=monto,
            )
        else:
            Ingreso.objects.filter(
                usuario=usuario,
                anio=anio,
                mes=mes,
                categoria=categoria,
                descripcion=descripcion,
            ).update(monto=monto)
