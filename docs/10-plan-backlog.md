# Plan por fases y backlog

| Fase | Entregable | Aceptación |
|---|---|---|
| **F1 Entorno** | Repo, entorno Docker, CI verde en PostgreSQL, Ruff, WhiteNoise, login/logout, plantilla base con tema claro/oscuro | `docker compose up` funciona; CI pasa; `/salud/` responde |
| **F2 Datos iniciales** (ruta B seleccionada) | Inicio desde cero, sin Excel: estados vacíos guiados y creación desde la interfaz de ítems, costos fijos, ingresos y gastos (Adicional o ítem variable). La importación Excel queda opcional y fuera de esta fase. | HU-11 cumplida con una cuenta nueva: ve los estados vacíos, puede crear ítems, costos, ingresos y gastos, y cambiar mes/año sin importar nada |
| **F3 Pantallas** | Resumen, Costos y pagos (Mes y Año, detalle, inactivos, fijo ⇄ variable), Ingresos, selectores Año/Mes, registro rápido | HU-01, 02, 03, 05, 06, 07, 08; paridad con el PDF; pruebas de vistas |
| **F4 PWA** | Manifest, service worker, instalable, página sin conexión | HU-10; Lighthouse PWA ≥ 90; probado en iPhone y Android |
| **F5 Offline** | Cola IndexedDB, `/api/v1/movimientos/sync/`, estados «pendiente / requiere revisión» | HU-04; pruebas Playwright offline; sin duplicados al reintentar |
| **F6 Producción** | Despliegue, HTTPS, copias y restauración probada, Sentry, límite de login, exportación CSV/Excel | Lista de seguridad completa; restauración demostrada |

Dependencias: F1 → F2 → F3 → F4 → F5 → F6 (F4 puede empezar en paralelo al final de F3).

## Backlog posterior
Deudas personales · tarjetas (cupo, saldo, cuotas) · ingresos recurrentes y fuentes personalizadas con archivar/activar · vista lista para móvil · comparativo entre años · hogar con varios miembros · notificaciones de pagos por vencer · pago parcial de ítems variables.

## Decisiones confirmadas
1. En v1 cada usuario ve solo sus propios datos; no se comparte un hogar.
2. No habrá pago parcial de ítems variables en v1.
3. La exportación CSV/Excel va en F6.
4. Proveedor y dominio se deciden antes de F6; desarrollar localmente con Docker hasta F5.
5. Copias diarias con retención de 14 días; proveedor concreto por decidir antes de F6.
6. Moneda única: COP.
