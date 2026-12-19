from django.contrib.auth import get_user_model
from django.test import TestCase

from ..models import Ingreso, Item
from ..services.periodos import crear_item


class Base(TestCase):
    def setUp(self):
        self.u = get_user_model().objects.create_user("ana", "a@x.co", "pw")

    def item(self, nombre="Arriendo", tipo=Item.Tipo.FIJO, anio=2026, mes=1):
        return crear_item(self.u, nombre, tipo, anio, mes)

    def ingreso(self, cat, monto, mes=11, anio=2026):
        return Ingreso.objects.create(usuario=self.u, anio=anio, mes=mes, categoria=cat, monto=monto)
