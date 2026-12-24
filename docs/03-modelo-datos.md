# Modelo de datos

Implementado en `apps/finanzas/models.py` (fuente de verdad) y migraciones `0001`–`0003`.

| Tabla | Campos clave | Restricciones |
|---|---|---|
| `item` | usuario, nombre, redondeado, orden, versión de coordinación | UNIQUE(usuario, lower(nombre)) — incluye archivados |
| `itemperiodo` | item, desde (día 1), hasta (día 1, NULL = abierto), tipo, episodio variable nullable OneToOne | CHECK hasta ≥ desde y tipo/episodio coherentes; **EXCLUDE gist** sin traslape (solo PostgreSQL) |
| `episodiovariable` | item, creado_en | Una etapa identificable que sobrevive a su cierre; puede quedar sin período efectivo si la conversión ocurre en el primer mes |
| `basevariablemensual` | episodio, anio, mes, monto entero ≥ 0 | UNIQUE(episodio, anio, mes); CHECK mes 1..12 y monto ≥ 0; no es movimiento real |
| `operacionitem` | usuario, item, tipo, creada_en, vence_en, estado, version_resultante, estado_previo mínimo | Índice (usuario, estado, vence_en); se usa para Deshacer 5 s y detectar cambios posteriores |
| `costomensual` | item, anio, mes, monto ≥ 0, pagado | UNIQUE(item, anio, mes); CHECK mes 1..12. `monto` se ignora en variables |
| `movimiento` | usuario, item (NULL = Adicional), episodio variable nullable, anio, mes, descripcion, monto > 0, ocurrido_en, client_uuid, creado_en, `anulado_en` nullable | CHECK mes, monto; UNIQUE(usuario, client_uuid) si no nulo; índices (usuario,anio,mes), (item,anio,mes), episodio; FKs `PROTECT`; borrado lógico: NULL activo, timestamp anulado |
| `ingreso` | usuario, anio, mes, categoria (`sueldo`/`adicional`/`descuento`), descripcion, monto > 0 | CHECK mes, monto; índice (usuario,anio,mes) |

## Relaciones
`usuario 1─N item 1─N itemperiodo` · `item 1─N episodovariable` · `itemperiodo 0..1─1 episodio efectivo` · `episodio 1─N base mensual/movimiento` · `item 1─N costomensual/operacion` · `usuario 1─N movimiento/ingreso/operacion`.

## Notas
- Los ítems **no** tienen `usuario` en `costomensual`: se accede vía `item__usuario`.
- El **descuento** se guarda en positivo y se resta al calcular.
- Año nuevo: `services.anios.preparar_anio` copia `monto` de fijos (sin `pagado`).
- Borrado de ítems: no se expone; se **archiva**. El admin puede borrar solo ítems sin movimientos (`PROTECT`).
- Zona horaria: `ocurrido_en` en UTC; `anio/mes` los decide el cliente según la fecha local de la compra (o el mes seleccionado).
- Los movimientos anulados se conservan con `anulado_en` y quedan fuera de resúmenes, pagos pendientes y conversiones. `restaurar_movimiento` permite recuperarlos desde la app solo durante 5 segundos; después un administrador puede restaurarlos limpiando `anulado_en`. No existe purga automática. El `client_uuid` de un registro anulado sigue ocupado y no se reutiliza.
- `preparar_anio` solo copia `CostoMensual` de ítems fijos, nunca copia movimientos activos ni anulados.
- Cualquier cambio: migración + actualización de esta tabla + ADR si altera una decisión.

## Contrato aprobado para F3c (ADR 010)

- `ItemPeriodo.tipo` será la fuente de verdad para cada mes. `Item.tipo` queda transitorio solo mientras se adaptan todas sus dependencias; después se elimina.
- Cada período pertenece a un ítem y tiene intervalo inclusivo sin traslapes. `ItemPeriodo` variable apunta mediante referencia nullable OneToOne a un episodio. El episodio pertenece al ítem y se conserva aunque deje de ser efectivo; así sobreviven también conversiones repetidas en el mismo mes.
- Las bases mensuales se relacionan con un episodio, son únicas por episodio/año/mes y contienen solo el monto base entero de una conversión. No son movimientos ni aparecen como compras.
- Un movimiento de ítem tendrá relación nullable al episodio variable efectivo en que se registró. Adicional no lleva episodio. Los movimientos históricos actualmente fijos o fuera de un período siguen sin asociación y no se contabilizan por la migración.
- `OperacionItem` guardará actor, ítem, clase de operación, ejecución, vencimiento, estado mínimo para revertir, versión para detectar cambios posteriores y estado de ejecución/reversión/expiración; no copiará el historial financiero completo.
- Resolución de `(ítem, año, mes)`: el dominio obtiene como máximo un período activo; su tipo determina si se usa `CostoMensual` o la base del episodio más sus movimientos activos. Un mes inactivo no produce costo.
- Restricciones e índices planificados: EXCLUDE de período por ítem, unicidad de base por episodio/año/mes, como máximo un episodio efectivo por ítem/mes, e índices de episodio por ítem/intervalo y movimientos por episodio/año/mes.
- La migración copia el tipo global a cada período y crea episodios iniciales para períodos variables. Conserva identificadores, costos y pagos. La reversión abortará si los datos nuevos contienen tipos múltiples o asociaciones/bases que el esquema anterior no pueda representar.
