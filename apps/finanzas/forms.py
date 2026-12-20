from django import forms

from .models import Ingreso, Item


class PeriodoForm(forms.Form):
    anio = forms.IntegerField(min_value=1900, max_value=9999)
    mes = forms.IntegerField(min_value=1, max_value=12)


class ItemForm(PeriodoForm):
    nombre = forms.CharField(max_length=120)
    tipo = forms.ChoiceField(choices=Item.Tipo.choices)


class CostoForm(forms.Form):
    monto = forms.IntegerField(min_value=0, label="Valor mensual (COP)")


class IngresoForm(PeriodoForm):
    categoria = forms.ChoiceField(choices=Ingreso.Categoria.choices, label="Tipo de ingreso")
    descripcion = forms.CharField(max_length=200, required=False, label="Descripción")
    monto = forms.IntegerField(min_value=1, label="Valor (COP)")


class GastoForm(PeriodoForm):
    item = forms.ModelChoiceField(
        queryset=Item.objects.none(), required=False, empty_label="Adicional", label="Destino"
    )
    descripcion = forms.CharField(max_length=200, required=False, label="Descripción")
    monto = forms.IntegerField(min_value=1, label="Valor (COP)")

    def __init__(self, *args, usuario, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["item"].queryset = Item.objects.filter(usuario=usuario, tipo=Item.Tipo.VARIABLE)


class MovimientoEdicionForm(forms.Form):
    descripcion = forms.CharField(max_length=200, required=False, label="Descripción")
    monto = forms.IntegerField(min_value=1, label="Valor (COP)")


class PagoForm(forms.Form):
    pagado = forms.BooleanField(required=False)
