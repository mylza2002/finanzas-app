# Plan por fases y backlog

| Fase | Entregable | Aceptación |
|---|---|---|
| **F1 Entorno** | Repo, entorno Docker, CI verde en PostgreSQL, Ruff, WhiteNoise, login/logout, plantilla base con tema claro/oscuro | `docker compose up` funciona; CI pasa; `/salud/` responde |
| **F2 Datos iniciales** (dos rutas, se puede hacer una o ambas) | **A) Importar el Excel** (opcional): informe, CSV de pendientes y forma de resolverlos. **B) Inicio desde cero**: estados vacíos guiados y creación de ítems, ingresos y gastos desde la interfaz | A: checklist de `docs/07`, diferencias solo las documentadas. B: HU-11 cumplida con una cuenta nueva y sin importar nada |
| **F3 Pantallas** | Resumen, Costos y pagos (Mes y Año, detalle, inactivos, fijo ⇄ variable), Ingresos, selectores Año/Mes, registro rápido | HU-01, 02, 03, 05, 06, 07, 08; paridad con el PDF; pruebas de vistas |
| **F4 PWA** | Manifest, service worker, instalable, página sin conexión | HU-10; Lighthouse PWA ≥ 90; probado en iPhone y Android |
| **F5 Offline** | Cola IndexedDB, `/api/v1/movimientos/sync/`, estados «pendiente / requiere revisión» | HU-04; pruebas Playwright offline; sin duplicados al reintentar |
| **F6 Producción** | Despliegue, HTTPS, copias y restauración probada, Sentry, límite de login, exportación CSV/Excel | Lista de seguridad completa; restauración demostrada |

Dependencias: F1 → F2 → F3 → F4 → F5 → F6 (F4 puede empezar en paralelo al final de F3).

## Backlog posterior
Deudas personales · tarjetas (cupo, saldo, cuotas) · ingresos recurrentes y fuentes personalizadas con archivar/activar · vista lista para móvil · comparativo entre años · hogar con varios miembros · notificaciones de pagos por vencer · pago parcial de ítems variables.

## Preguntas abiertas (resolver con el responsable)
1. ¿Será de una sola persona o de un hogar (varios usuarios con los mismos datos)?
2. ¿Los ítems variables necesitan **pago parcial**? Hoy la marca «pagado» cubre todo el costo del mes.
3. ¿Se requiere exportar a Excel/CSV desde la fase F3 o basta en F6?
4. ¿Dominio y proveedor de hosting preferidos?
5. ¿Retención y ubicación de las copias de seguridad?
6. ¿Moneda única (COP) o multimoneda?
