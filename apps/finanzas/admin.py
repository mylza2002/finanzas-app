from django.contrib import admin

from .models import CostoMensual, Ingreso, Item, ItemPeriodo, Movimiento


class PeriodoInline(admin.TabularInline):
    model = ItemPeriodo
    fields = ("desde", "hasta", "tipo", "episodio_variable")
    readonly_fields = fields
    extra = 0

    def has_add_permission(self, request, obj=None):
        return False

    def has_delete_permission(self, request, obj=None):
        return False


@admin.register(Item)
class ItemAdmin(admin.ModelAdmin):
    list_display = ("nombre", "usuario", "redondeado", "orden")
    inlines = [PeriodoInline]


@admin.register(Movimiento)
class MovimientoAdmin(admin.ModelAdmin):
    list_display = ("anio", "mes", "item", "descripcion", "monto", "usuario", "anulado_en")
    list_filter = ("anio", "mes", "item", "anulado_en")


admin.site.register([CostoMensual, Ingreso])
