# Modelo de datos

Implementado en `apps/finanzas/models.py` (fuente de verdad) y migraciones `0001`, `0002`.

| Tabla | Campos clave | Restricciones |
|---|---|---|
| `item` | usuario, nombre, tipo (`fijo`/`variable`), redondeado, orden | UNIQUE(usuario, lower(nombre)) — incluye archivados |
| `itemperiodo` | item, desde (día 1), hasta (día 1, NULL = abierto) | CHECK hasta ≥ desde; **EXCLUDE gist** sin traslape (solo PostgreSQL) |
| `costomensual` | item, anio, mes, monto ≥ 0, pagado | UNIQUE(item, anio, mes); CHECK mes 1..12. `monto` se ignora en variables |
| `movimiento` | usuario, item (NULL = Adicional), anio, mes, descripcion, monto > 0, ocurrido_en, client_uuid, creado_en, `anulado_en` nullable | CHECK mes, monto; UNIQUE(usuario, client_uuid) si no nulo; índices (usuario,anio,mes) e (item,anio,mes); FK `PROTECT` a item; borrado lógico: NULL activo, timestamp anulado |
| `ingreso` | usuario, anio, mes, categoria (`sueldo`/`adicional`/`descuento`), descripcion, monto > 0 | CHECK mes, monto; índice (usuario,anio,mes) |

## Relaciones
`usuario 1─N item 1─N itemperiodo` · `item 1─N costomensual` · `item 1─N movimiento (nullable)` · `usuario 1─N movimiento/ingreso`.

## Notas
- Los ítems **no** tienen `usuario` en `costomensual`: se accede vía `item__usuario`.
- El **descuento** se guarda en positivo y se resta al calcular.
- Año nuevo: `services.anios.preparar_anio` copia `monto` de fijos (sin `pagado`).
- Borrado de ítems: no se expone; se **archiva**. El admin puede borrar solo ítems sin movimientos (`PROTECT`).
- Zona horaria: `ocurrido_en` en UTC; `anio/mes` los decide el cliente según la fecha local de la compra (o el mes seleccionado).
- Los movimientos anulados se conservan con `anulado_en` y quedan fuera de resúmenes, pagos pendientes y conversiones. `restaurar_movimiento` permite recuperarlos desde la app solo durante 5 segundos; después un administrador puede restaurarlos limpiando `anulado_en`. No existe purga automática. El `client_uuid` de un registro anulado sigue ocupado y no se reutiliza.
- `preparar_anio` solo copia `CostoMensual` de ítems fijos, nunca copia movimientos activos ni anulados.
- Cualquier cambio: migración + actualización de esta tabla + ADR si altera una decisión.
