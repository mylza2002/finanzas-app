# Migración desde Finanzas_2026.xlsx (opcional)

> Es un camino **opcional** para quien ya lleva sus cuentas en el Excel. Quien empiece desde cero no necesita nada de este documento (ver HU-11 y `docs/10`, fase F2, ruta B).

Comando: `python manage.py importar_excel archivo.xlsx --usuario ana --anio 2026 [--dry-run] [--pendientes pendientes.csv]`
Requiere un usuario **sin datos**. Es transaccional (todo o nada). Código: `importador/excel.py`; pruebas: `tests/test_importador.py`.

## Mapeo
| Hoja / rango | Destino |
|---|---|
| `Costo_mes` col A (filas 2…, hasta «Total») | `Item` (+ período desde enero del año). **Variable** si la fórmula de la col B empieza por `=SUMIFS` |
| `Costo_mes` B…M | `CostoMensual.monto` de ítems fijos (valores calculados) |
| `Gastos` col B / C…N | `Item.redondeado` / `CostoMensual.pagado` (1/0) |
| `Gastos por mes` (A mes, B ítem, C monto, D costo, E total) | `Movimiento` del ítem variable. Importe = D, si no C, si no E (octubre usa la columna «Costo») |
| `Adicionales por mes` (A mes, B descripción, C valor) | `Movimiento` sin ítem (Adicional) |
| `Ingresos` B2:B13 | `Ingreso` sueldo por mes |
| `Ingresos` F:H (mes, valor, origen) | `Ingreso` adicional; **valor negativo → `descuento` en positivo** |

## Normalización y pendientes
Meses: se quitan espacios y guiones («Enero », «Febrero-»). Filas con mes `x` se **ignoran** (ya estaban en otra hoja). Lo que no pueda importarse (mes vacío o inválido, ítem desconocido o no variable) **no se pierde**: va a `Informe.pendientes` y al CSV para corregirlo a mano (admin o comando).

## Hallazgos conocidos del Excel original (comparación esperada)
- Algunas filas de ítems variables **no sumaban** en el Excel por errores de escritura del mes; la app las suma tras normalizar el mes.
- Algunos adicionales no tienen mes válido y quedan como pendientes para asignar mes.
- En octubre las fórmulas leen la columna «Costo» y no «Monto».

## Checklist de validación tras importar
1. Informe: comparar la cantidad de ítems, costos y pagos con el libro de origen.
2. Por mes, comparar con el Excel: total de costos, adicionales, ingresos y saldo; documentar las diferencias de normalización.
3. Resolver todos los pendientes y volver a comparar.
4. Verificar ítems variables: suma de movimientos = columna del Excel (salvo hallazgos).
5. Guardar el informe y el CSV de pendientes en `docs/anexos/` (sin datos sensibles si el repo es público).
