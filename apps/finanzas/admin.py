from django.contrib import admin

from .models import CostoMensual, Ingreso, Item, ItemPeriodo, Movimiento


class PeriodoInline(admin.TabularInline):
    model = ItemPeriodo
    extra = 0


@admin.register(Item)
class ItemAdmin(admin.ModelAdmin):
    list_display = ("nombre", "tipo", "usuario", "redondeado")
    inlines = [PeriodoInline]


@admin.register(Movimiento)
class MovimientoAdmin(admin.ModelAdmin):
    list_display = ("anio", "mes", "item", "descripcion", "monto", "usuario", "anulado_en")
    list_filter = ("anio", "mes", "item", "anulado_en")


admin.site.register([CostoMensual, Ingreso])
