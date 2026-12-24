"""Modelo de datos. Dinero = enteros en pesos (BigIntegerField). Los meses se guardan como
(anio, mes 1..12); los períodos de actividad usan el primer día del mes (DateField)."""

from django.conf import settings
from django.db import models
from django.db.models import F, Q
from django.db.models.functions import Lower


class Item(models.Model):
    class Tipo(models.TextChoices):
        FIJO = "fijo", "Fijo"
        VARIABLE = "variable", "Variable"

    usuario = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="items")
    nombre = models.CharField(max_length=120)
    redondeado = models.BigIntegerField(default=0, help_text='Columna "Valores redondeados" del Excel')
    orden = models.PositiveIntegerField(default=0)
    version = models.PositiveBigIntegerField(default=0, help_text="Versión de coordinación para operaciones de dominio")

    class Meta:
        ordering = ["orden", "id"]
        constraints = [models.UniqueConstraint(Lower("nombre"), "usuario", name="uq_item_usuario_nombre_ci")]

    def __str__(self):
        return self.nombre


class ItemPeriodo(models.Model):
    """Meses en los que un ítem está activo: [desde, hasta] inclusivo; hasta nulo = sin fin."""

    item = models.ForeignKey(Item, on_delete=models.CASCADE, related_name="periodos")
    desde = models.DateField()
    hasta = models.DateField(null=True, blank=True)
    tipo = models.CharField(max_length=10, choices=Item.Tipo.choices, default=Item.Tipo.FIJO)
    episodio_variable = models.OneToOneField(
        "EpisodioVariable", null=True, blank=True, on_delete=models.PROTECT, related_name="periodo_efectivo"
    )

    class Meta:
        ordering = ["desde"]
        constraints = [
            models.CheckConstraint(
                condition=Q(hasta__isnull=True) | Q(hasta__gte=F("desde")), name="ck_periodo_hasta_ge_desde"
            ),
            models.CheckConstraint(
                condition=(
                    Q(tipo=Item.Tipo.FIJO, episodio_variable__isnull=True)
                    | Q(tipo=Item.Tipo.VARIABLE, episodio_variable__isnull=False)
                ),
                name="ck_periodo_tipo_episodio",
            ),
        ]
        # En PostgreSQL se añade además una restricción EXCLUDE contra traslapes (migración 0002).

    def __str__(self):
        return (
            f"{self.item} · {self.desde:%Y-%m} a {self.hasta:%Y-%m}"
            if self.hasta
            else f"{self.item} · {self.desde:%Y-%m} en adelante"
        )


class EpisodioVariable(models.Model):
    """Identidad histórica de una etapa variable, incluso después de dejar de ser efectiva."""

    item = models.ForeignKey(Item, on_delete=models.PROTECT, related_name="episodios_variables")
    creado_en = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"{self.item} · episodio variable {self.pk}"


class BaseVariableMensual(models.Model):
    episodio = models.ForeignKey(EpisodioVariable, on_delete=models.PROTECT, related_name="bases")
    anio = models.PositiveSmallIntegerField()
    mes = models.PositiveSmallIntegerField()
    monto = models.BigIntegerField(default=0)

    class Meta:
        constraints = [
            models.UniqueConstraint(fields=["episodio", "anio", "mes"], name="uq_base_episodio_anio_mes"),
            models.CheckConstraint(condition=Q(mes__gte=1, mes__lte=12), name="ck_base_mes"),
            models.CheckConstraint(condition=Q(monto__gte=0), name="ck_base_monto"),
        ]
        indexes = [models.Index(fields=["anio", "mes"])]

    def __str__(self):
        return f"Base {self.episodio} · {self.anio}-{self.mes:02d} · {self.monto}"


class OperacionItem(models.Model):
    class Estado(models.TextChoices):
        EJECUTADA = "ejecutada", "Ejecutada"
        REVERTIDA = "revertida", "Revertida"
        EXPIRADA = "expirada", "Expirada"

    class Tipo(models.TextChoices):
        ARCHIVAR = "archivar", "Archivar"
        ACTIVAR = "activar", "Activar"
        CONVERTIR = "convertir", "Convertir"

    usuario = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="operaciones_items")
    item = models.ForeignKey(Item, on_delete=models.PROTECT, related_name="operaciones")
    tipo = models.CharField(max_length=12, choices=Tipo.choices)
    creada_en = models.DateTimeField(auto_now_add=True)
    vence_en = models.DateTimeField()
    estado = models.CharField(max_length=10, choices=Estado.choices, default=Estado.EJECUTADA)
    version_resultante = models.PositiveBigIntegerField()
    estado_previo = models.JSONField()

    class Meta:
        indexes = [models.Index(fields=["usuario", "estado", "vence_en"])]

    def __str__(self):
        return f"{self.get_tipo_display()} · {self.item} · {self.estado}"


class CostoMensual(models.Model):
    """Costo y marca de pago de un ítem en un mes. Para ítems variables `monto` se ignora
    (el costo es la suma de sus movimientos); `pagado` aplica a todos."""

    item = models.ForeignKey(Item, on_delete=models.CASCADE, related_name="costos")
    anio = models.PositiveSmallIntegerField()
    mes = models.PositiveSmallIntegerField()
    monto = models.BigIntegerField(default=0)
    pagado = models.BooleanField(default=False)

    class Meta:
        constraints = [
            models.UniqueConstraint(fields=["item", "anio", "mes"], name="uq_costo_item_anio_mes"),
            models.CheckConstraint(condition=Q(mes__gte=1, mes__lte=12), name="ck_costo_mes"),
            models.CheckConstraint(condition=Q(monto__gte=0), name="ck_costo_monto"),
        ]
        indexes = [models.Index(fields=["anio", "mes"])]

    def __str__(self):
        return f"{self.item} · {self.anio}-{self.mes:02d}"


class Movimiento(models.Model):
    """Gasto individual con descripción. item NULL = categoría «Adicional»."""

    usuario = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="movimientos")
    item = models.ForeignKey(Item, null=True, blank=True, on_delete=models.PROTECT, related_name="movimientos")
    episodio_variable = models.ForeignKey(
        EpisodioVariable, null=True, blank=True, on_delete=models.PROTECT, related_name="movimientos"
    )
    anio = models.PositiveSmallIntegerField()
    mes = models.PositiveSmallIntegerField()
    descripcion = models.CharField(max_length=200, blank=True)
    monto = models.BigIntegerField()
    ocurrido_en = models.DateTimeField(null=True, blank=True, help_text="Momento real de la compra (offline)")
    client_uuid = models.UUIDField(null=True, blank=True, help_text="Idempotencia de la sincronización offline")
    creado_en = models.DateTimeField(auto_now_add=True)
    anulado_en = models.DateTimeField(null=True, blank=True, help_text="Borrado lógico; permite Deshacer durante 5 s")

    class Meta:
        constraints = [
            models.CheckConstraint(condition=Q(mes__gte=1, mes__lte=12), name="ck_mov_mes"),
            models.CheckConstraint(condition=Q(monto__gt=0), name="ck_mov_monto"),
            models.UniqueConstraint(
                fields=["usuario", "client_uuid"],
                condition=Q(client_uuid__isnull=False),
                name="uq_mov_usuario_client_uuid",
            ),
        ]
        indexes = [models.Index(fields=["usuario", "anio", "mes"]), models.Index(fields=["item", "anio", "mes"])]

    def __str__(self):
        destino = self.item or "Adicional"
        return f"{self.descripcion or destino} · {self.anio}-{self.mes:02d} · {self.monto}"


class Ingreso(models.Model):
    class Categoria(models.TextChoices):
        SUELDO = "sueldo", "Sueldo"
        ADICIONAL = "adicional", "Adicional"
        DESCUENTO = "descuento", "Descuento"

    usuario = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="ingresos")
    anio = models.PositiveSmallIntegerField()
    mes = models.PositiveSmallIntegerField()
    categoria = models.CharField(max_length=10, choices=Categoria.choices)
    descripcion = models.CharField(max_length=200, blank=True)
    monto = models.BigIntegerField(help_text="Siempre positivo; el descuento se resta al calcular")

    class Meta:
        constraints = [
            models.CheckConstraint(condition=Q(mes__gte=1, mes__lte=12), name="ck_ing_mes"),
            models.CheckConstraint(condition=Q(monto__gt=0), name="ck_ing_monto"),
        ]
        indexes = [models.Index(fields=["usuario", "anio", "mes"])]

    def __str__(self):
        return f"{self.get_categoria_display()} · {self.anio}-{self.mes:02d} · {self.monto}"
