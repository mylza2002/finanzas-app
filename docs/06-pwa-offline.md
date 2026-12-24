# PWA y registro de gastos sin conexión

**Alcance offline (decisión ADR-007):** sin conexión solo se pueden **agregar gastos**. Consultar muestra lo último visto en solo lectura. Editar costos, pagos o ítems requiere conexión.

## Instalabilidad
HTTPS obligatorio · `manifest.webmanifest` (`name`, `short_name`, `start_url=/resumen/`, `display=standalone`, `theme_color`, íconos 192/512 y *maskable*) · service worker registrado en `/` · pasar Lighthouse PWA.
iOS: se instala con «Agregar a pantalla de inicio»; las notificaciones y el almacenamiento más estable solo funcionan con la app instalada. Pedir `navigator.storage.persist()`. **Probar en iPhone real.**

## Service worker (Workbox)
- *Precache*: shell (CSS, JS, íconos, plantilla de «sin conexión»).
- Navegaciones HTML: *network-first* con respaldo a la última copia (marcar «actualizado hace…»).
- Estáticos: *cache-first* con versionado. `GET /api/v1/destinos/` (ítems variables activos + «Adicional»): *stale-while-revalidate*, para que el formulario funcione sin señal.
- Nunca cachear respuestas `POST` ni de `/admin/`.

## Cola local (IndexedDB, librería `idb`)
Almacén `cola` con clave `client_uuid`:
`{ client_uuid, anio, mes, item_id|null, monto, descripcion, ocurrido_en, estado: pendiente|enviando|rechazado|anulado, motivo? }`
- `client_uuid` = `crypto.randomUUID()` al guardar. `anio/mes` según la fecha local de la compra o el mes elegido.
- El destino cacheado incluirá el identificador del episodio variable efectivo junto al ítem/período observado. F5 debe enviar esa identidad/version al sincronizar; si la actividad, tipo o episodio cambió mientras estaba offline, el servidor no reasigna el gasto al episodio nuevo y responde `rechazado` con motivo para conservarlo en revisión.
- La interfaz muestra los pendientes en el mes con etiqueta «pendiente de sincronizar»; se pueden editar o borrar mientras no se envíen.

## Sincronización
Disparadores: evento `online`, apertura de la app, `visibilitychange`, y Background Sync cuando exista (Android; **no** en iOS). Reintentos con espera exponencial.

`POST /api/v1/movimientos/sync/` (sesión + CSRF; cuerpo JSON, hasta 100 elementos)
```json
{ "movimientos": [ { "client_uuid": "…", "anio": 2026, "mes": 11, "item_id": 12, "monto": 25000,
                     "descripcion": "Pollo", "ocurrido_en": "2026-11-20T14:03:00-05:00" } ] }
```
Respuesta `200` (por elemento):
```json
{ "resultados": [ { "client_uuid": "…", "estado": "creado|duplicado|rechazado|anulado", "id": 987, "motivo": "El ítem no está activo en ese mes" } ] }
```
Servidor: usa `registrar_movimiento` (idempotente), resolviendo el tipo y episodio por el mes real del gasto. `duplicado` se trata como éxito. Si el `client_uuid` ya pertenece a un movimiento con `anulado_en` no nulo, responde `anulado` (no `rechazado`); el cliente elimina esa entrada de su cola sin pedir revisión ni recrear el movimiento. Un episodio cambiado o un período inactivo responde `rechazado` con motivo y el cliente conserva «requiere revisión»; nunca se reasigna silenciosamente. Sesión vencida (`401/403`): conservar la cola y pedir iniciar sesión; no descartar nada.

El endpoint de sincronización se implementa en F5; este estado forma parte del contrato objetivo.

## Saldo mostrado offline
Mostrar totales provisionales (último saldo conocido − pendientes locales) rotulados «provisional». El saldo oficial es el del servidor tras sincronizar.

## Pruebas
Playwright con `context.set_offline(true)`: guardar 3 gastos offline → reconectar → verificar 3 movimientos sin duplicados; repetir la sincronización → 0 nuevos; destino archivado → «requiere revisión». Prueba manual en iPhone y Android instalados. Lighthouse PWA ≥ 90.
