from django.db import migrations, models


class Migration(migrations.Migration):
    dependencies = [("finanzas", "0002_exclusion_periodos_postgres")]

    operations = [
        migrations.AddField(
            model_name="movimiento",
            name="anulado_en",
            field=models.DateTimeField(
                blank=True,
                help_text="Borrado lógico; permite Deshacer durante 5 s",
                null=True,
            ),
        ),
    ]
