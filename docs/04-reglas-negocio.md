# Reglas de negocio y fórmulas

Implementadas en `services/` y cubiertas por `tests/`. Notación: *m* = (año, mes).

## Fórmulas (`services/calculos.py`)
| Concepto | Fórmula |
|---|---|
| `costo(ítem, m)` | 0 si el ítem no está activo en m; fijo → `costomensual.monto`; variable → base del episodio efectivo en m + Σ movimientos activos asociados a ese episodio |
| Total | Σ costo de ítems activos |
| Pagado | Σ costo de ítems con `pagado = true` |
| Pendiente | Total − Pagado |
| Adicionales | Σ movimientos con `item IS NULL` |
| Ingresos | Σ sueldo + Σ adicional − Σ descuento |
| Gastado | Pagado + Adicionales |
| **Saldo actual** | Ingresos − Pagado − Adicionales |
| Saldo proyectado | Ingresos − Total − Adicionales |
| Por pagar | ítems activos con costo > 0 y no pagados |

**Matices importantes (cubiertos por `test_saldo_actual_solo_baja_con_lo_pagado_y_los_adicionales`):**
1. Un **adicional** resta del saldo actual de inmediato.
2. Un movimiento en un ítem variable **no pagado** no cambia el saldo actual; sí lo cambia al marcarlo pagado.
3. Si el ítem variable **ya está pagado**, cada movimiento nuevo aumenta lo pagado y baja el saldo (la marca cubre todo el costo del mes). Es el comportamiento del prototipo; confirmar con el responsable si debería existir pago parcial (ver preguntas abiertas).

## Períodos de actividad (`services/periodos.py`)
- Activo en m ⇔ algún período contiene m (`desde ≤ m ≤ hasta` o `hasta` nulo). El tipo efectivo y, si es variable, el episodio se resuelven desde ese único período.
- **Crear** ítem → período `[m, ∞)`. Nombre único sin distinguir mayúsculas, incluso entre archivados.
- **Archivar** en m → `hasta = m` del período que lo contiene (se ve hasta m inclusive). Si no está activo en m → `ReglaDeNegocio`.
- **Activar** en m → propone el último tipo conocido. Si hay un período posterior del mismo tipo, adelanta su `desde` a m; si difiere, crea un tramo hasta el mes previo y deja intacto el período futuro. Si no hay período posterior, abre `[m, ∞)`. Los meses intermedios quedan inactivos.
- Nada se borra: los datos fuera de período reaparecen si el período se extiende.
- Las mutaciones coordinan primero el bloqueo del ítem y luego período/episodio y finalmente costo/movimiento. La exclusión PostgreSQL impide solapamientos; un destino fijo o inactivo no admite movimientos.

## Registro de gastos (`services/movimientos.py`)
Valor entero > 0; mes 1..12; si hay ítem: del mismo usuario, **variable** y **activo** en el mes; sin ítem = Adicional. Con `client_uuid` repetido devuelve el existente (idempotente). La edición conserva el usuario, período y destino; valida monto entero positivo y descripción de hasta 200 caracteres. El borrado es lógico y se puede deshacer durante 5 segundos; movimientos anulados no suman a costos ni saldos.

## Conversión fijo ⇄ variable (`services/conversion.py`, ADR 010)
La conversión empieza inclusivamente en el mes seleccionado y divide solo el período activo. Los meses anteriores y períodos futuros independientes conservan tipo y valores. Fijo→variable crea un episodio nuevo y bases mensuales para costos existentes (incluido cero); no crea compras. Variable→fijo consolida base + movimientos activos del episodio por mes en `CostoMensual`, conservando la marca de pago y los movimientos. Otra conversión crea otro episodio; sus movimientos no mezclan ni duplican los de episodios previos. No se crean bases para meses sin datos.

## Año nuevo (`services/anios.py`)
La acción POST explícita copia costos fijos solo del año calendario inmediatamente anterior (sin pagos, movimientos ni ingresos). GET no prepara ni escribe. Es idempotente y no encadena años intermedios sin datos.

## Validaciones de entrada
Montos enteros ≥ 0 (costo) o > 0 (movimiento, ingreso); nombre de ítem no vacío; descripción ≤ 200; mes 1..12.

## Mapa pruebas ↔ reglas
`test_periodos.py` (ciclo de vida/EXCLUDE) · `test_calculos.py` (fórmulas, saldo, por pagar, archivado, aislamiento, anual) · `test_reglas.py` y `test_f3c_dominio.py` (episodios, conversiones, migración de reglas, Deshacer) · `test_migracion_f3c.py` (equivalencia y reversión) · `test_f3c_concurrencia.py` (conexiones PostgreSQL independientes) · `test_edicion_movimientos.py` (edición, borrado lógico y Deshacer) · `test_costos_mes.py` (vista mensual, pagos, detalles y aislamiento) · `test_importador.py` (Excel).
