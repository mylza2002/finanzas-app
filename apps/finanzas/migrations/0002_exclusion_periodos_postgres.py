"""Solo PostgreSQL: impide períodos traslapados del mismo ítem (en SQLite lo garantiza services.periodos)."""

from django.db import migrations

SQL_UP = [
    "CREATE EXTENSION IF NOT EXISTS btree_gist",
    "ALTER TABLE finanzas_itemperiodo ADD CONSTRAINT ex_periodo_sin_traslape EXCLUDE USING gist "
    "(item_id WITH =, daterange(desde, hasta, '[]') WITH &&)",
]
SQL_DOWN = ["ALTER TABLE finanzas_itemperiodo DROP CONSTRAINT IF EXISTS ex_periodo_sin_traslape"]


def aplicar(sqls):
    def run(apps, schema_editor):
        if schema_editor.connection.vendor == "postgresql":
            for s in sqls:
                schema_editor.execute(s)

    return run


class Migration(migrations.Migration):
    dependencies = [("finanzas", "0001_initial")]
    operations = [migrations.RunPython(aplicar(SQL_UP), aplicar(SQL_DOWN))]
