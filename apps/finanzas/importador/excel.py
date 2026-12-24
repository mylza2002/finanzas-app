"""Importa Finanzas_2026.xlsx. Ver docs/07-migracion-excel.md. Nada se pierde en silencio: lo que no
puede importarse (mes inválido, ítem desconocido) queda en Informe.pendientes para revisión manual."""

from dataclasses import dataclass, field

from django.db import transaction
from openpyxl import load_workbook

from ..models import CostoMensual, Ingreso, Item, Movimiento
from ..services.errores import ReglaDeNegocio
from ..services.movimientos import registrar_movimiento
from ..services.periodos import crear_item, tipo_en

MESES = [
    "Enero",
    "Febrero",
    "Marzo",
    "Abril",
    "Mayo",
    "Junio",
    "Julio",
    "Agosto",
    "Septiembre",
    "Octubre",
    "Noviembre",
    "Diciembre",
]
FIN_ITEMS = ("total", "adicional", "ingreso", "saldo", "pendiente", "pagado")


def mes_de(texto):
    if not isinstance(texto, str):
        return None
    t = texto.strip().strip("-").strip().capitalize()
    return MESES.index(t) + 1 if t in MESES else None


def num(x):
    return isinstance(x, (int, float)) and not isinstance(x, bool)


@dataclass
class Informe:
    items: int = 0
    costos: int = 0
    pagos: int = 0
    movimientos: int = 0
    ingresos: int = 0
    ignoradas: int = 0
    pendientes: list = field(default_factory=list)  # (hoja, fila, motivo, datos)
    avisos: list = field(default_factory=list)


def importar(ruta, usuario, anio: int = 2026, dry_run: bool = False) -> Informe:
    if Item.objects.filter(usuario=usuario).exists():
        raise ReglaDeNegocio("El usuario ya tiene datos; importa sobre un usuario vacío")
    wf, wv = load_workbook(ruta), load_workbook(ruta, data_only=True)
    cf, cv, gs = wf["Costo_mes"], wv["Costo_mes"], wv["Gastos"]
    inf, por_nombre = Informe(), {}
    with transaction.atomic():
        r = 2
        while True:
            nombre = cv.cell(r, 1).value
            if not nombre or str(nombre).strip().lower().startswith(FIN_ITEMS):
                break
            nombre = str(nombre).strip()
            if str(gs.cell(r, 1).value or "").strip() != nombre:
                inf.avisos.append(f"Fila {r}: el nombre en Gastos difiere de Costo_mes ({nombre})")
            variable = str(cf.cell(r, 2).value or "").upper().startswith("=SUMIFS")
            red = gs.cell(r, 2).value
            tipo = Item.Tipo.VARIABLE if variable else Item.Tipo.FIJO
            item = crear_item(
                usuario,
                nombre,
                tipo,
                anio,
                1,
                redondeado=int(red) if num(red) else 0,
            )
            item.orden = r
            item.save(update_fields=["orden"])
            por_nombre[nombre.lower()] = item
            filas = []
            for m in range(1, 13):
                v = cv.cell(r, 1 + m).value
                flag = gs.cell(r, 2 + m).value
                pagado = num(flag) and flag > 0
                filas.append(
                    CostoMensual(
                        item=item,
                        anio=anio,
                        mes=m,
                        pagado=pagado,
                        monto=0 if variable or not num(v) else max(int(v), 0),
                    )
                )
                inf.pagos += pagado
            CostoMensual.objects.bulk_create(filas)
            inf.items += 1
            inf.costos += len(filas)
            r += 1

        for fila, (a, b, c, d, e, *_) in enumerate(
            wv["Gastos por mes"].iter_rows(min_row=2, max_col=5, values_only=True), 2
        ):
            if b is None:
                continue
            monto = next((x for x in (d, c, e) if num(x)), 0)
            if str(a).strip().lower() == "x" or monto <= 0:
                inf.ignoradas += 1
                continue
            m, item = mes_de(a), por_nombre.get(str(b).strip().lower())
            if m is None:
                inf.pendientes.append(("Gastos por mes", fila, "mes inválido", (a, b, monto)))
            elif item is None or tipo_en(item, anio, m) != Item.Tipo.VARIABLE:
                inf.pendientes.append(("Gastos por mes", fila, "ítem desconocido o no variable", (a, b, monto)))
            else:
                registrar_movimiento(
                    usuario, item=item, anio=anio, mes=m, monto=int(monto), descripcion="Importado del Excel"
                )
                inf.movimientos += 1

        for fila, (a, b, c) in enumerate(
            wv["Adicionales por mes"].iter_rows(min_row=3, max_col=3, values_only=True), 3
        ):
            if not num(c) or c <= 0:
                inf.ignoradas += b is not None
                continue
            m = mes_de(a)
            if m is None:
                inf.pendientes.append(("Adicionales por mes", fila, "mes inválido", (a, b, c)))
                continue
            Movimiento.objects.create(usuario=usuario, anio=anio, mes=m, monto=int(c), descripcion=str(b or "")[:200])
            inf.movimientos += 1

        wi = wv["Ingresos"]
        for m in range(1, 13):
            v = wi.cell(1 + m, 2).value
            if num(v) and v > 0:
                Ingreso.objects.create(
                    usuario=usuario, anio=anio, mes=m, categoria="sueldo", monto=int(v), descripcion="Sueldo"
                )
                inf.ingresos += 1
        for fila in range(2, wi.max_row + 1):
            mes_txt, v, origen = (wi.cell(fila, c).value for c in (6, 7, 8))
            if not num(v) or v == 0:
                continue
            m = mes_de(mes_txt)
            if m is None:
                inf.pendientes.append(("Ingresos", fila, "mes inválido", (mes_txt, origen, v)))
                continue
            Ingreso.objects.create(
                usuario=usuario,
                anio=anio,
                mes=m,
                monto=abs(int(v)),
                descripcion=str(origen or "")[:200],
                categoria="descuento" if v < 0 else "adicional",
            )
            inf.ingresos += 1
        if dry_run:
            transaction.set_rollback(True)
    return inf
