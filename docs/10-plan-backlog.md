# Plan por fases y backlog

| Fase | Entregable | Aceptación |
|---|---|---|
| **F1 Entorno** | Repo, entorno Docker, CI verde en PostgreSQL, Ruff, WhiteNoise, login/logout, plantilla base con tema claro/oscuro | `docker compose up` funciona; CI pasa; `/salud/` responde |
| **F2 Datos iniciales** (ruta B seleccionada) | Inicio desde cero, sin Excel: estados vacíos guiados y creación desde la interfaz de ítems, costos fijos, ingresos y gastos (Adicional o ítem variable). La importación Excel queda opcional y fuera de esta fase. | HU-11 cumplida con una cuenta nueva: ve los estados vacíos, puede crear ítems, costos, ingresos y gastos, y cambiar mes/año sin importar nada |
| **F3a Costos · Mes** | Lista de ítems, costos, pagos, Adicional, totales/saldos y detalle variable CRUD con Deshacer | HU-02, HU-05 (vista Mes); paridad con PDF/prototipo; aislamiento y pruebas de vistas/servicios |
| **F3b Costos · Año** | `/costos/anio/`: grilla de 12 meses, mes resaltado, pop-up navegable y acción POST explícita `preparar_anio` | HU-08; GET sin escrituras; solo copia el año calendario anterior; máximo de consultas fijo; prueba PostgreSQL de EXCLUDE visible en CI |
| **F3c Ítems** | Archivar/activar por períodos, lista de inactivos y cambio fijo ⇄ variable con Deshacer | HU-06, HU-07; historia conservada; pruebas de períodos y conversión |
| **F3d Resumen e Ingresos** | Resumen completo, Por pagar, mayores costos, tabla anual, Ingresos por mes y registro rápido + Gasto | HU-01, HU-03; paridad visual; pruebas de vistas |
| **F4 PWA** | Manifest, service worker, instalable, página sin conexión | HU-10; Lighthouse PWA ≥ 90; probado en iPhone y Android |
| **F5 Offline** | Cola IndexedDB, `/api/v1/movimientos/sync/`, estados «pendiente / requiere revisión» | HU-04; pruebas Playwright offline; sin duplicados al reintentar |
| **F6 Producción** | Despliegue, HTTPS, copias y restauración probada, Sentry, límite de login, exportación CSV/Excel | Lista de seguridad completa; restauración demostrada |

## Estado de ejecución

- F1, F2 (ruta B), F3a, F3b y F3-paridad (PR #7) están completadas y fusionadas en `main`.
- F3c está en auditoría técnica en la rama `f3c-ciclo-vida-items`; la implementación espera la aprobación del usuario sobre el modelo temporal del tipo de ítem y las reglas de conversión descritas en la revisión de fase.
- F3d y las fases posteriores aún no han comenzado.

Antes de F6 se debe decidir y documentar la retención de movimientos anulados. Hoy se conservan sin purga automática; definir plazo, proceso de depuración y efecto sobre idempotencia/`client_uuid` antes de automatizar una eliminación.

Dependencias: F1 → F2 → F3a → F3b → F3c → F3d → F4 → F5 → F6 (F4 puede empezar en paralelo al final de F3).

## Backlog posterior
Deudas personales · tarjetas (cupo, saldo, cuotas) · ingresos recurrentes y fuentes personalizadas con archivar/activar · vista lista para móvil · comparativo entre años · hogar con varios miembros · notificaciones de pagos por vencer · pago parcial de ítems variables.

## Decisiones confirmadas
1. En v1 cada usuario ve solo sus propios datos; no se comparte un hogar.
2. No habrá pago parcial de ítems variables en v1.
3. La exportación CSV/Excel va en F6.
4. Proveedor y dominio se deciden antes de F6; desarrollar localmente con Docker hasta F5.
5. Copias diarias con retención de 14 días; proveedor concreto por decidir antes de F6.
6. Moneda única: COP.
