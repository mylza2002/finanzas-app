# Arquitectura

## Stack
| Capa | Tecnología | Motivo |
|---|---|---|
| Lenguaje / framework | Python 3.12 · Django 5.2 LTS | Login, admin, ORM, migraciones y seguridad incluidos |
| Base de datos | PostgreSQL 16 | Integridad (CHECK, UNIQUE, EXCLUDE), consultas agregadas, copias PITR |
| Interfaz | Plantillas Django + HTMX + Alpine.js | Interacción en línea sin SPA; acordeones/pop-up en cliente |
| PWA | Service worker (Workbox) + IndexedDB (`idb`) + manifest | Instalable y cola de gastos offline |
| Servidor | Gunicorn tras HTTPS (proxy de la plataforma) + WhiteNoise para estáticos | Simple y estable |
| API (solo sincronización/consulta ligera) | Django Ninja o vistas JSON | Contrato en docs/06 |
| Calidad | Ruff, coverage, GitHub Actions, Playwright (e2e offline) | docs/08 |

## Capas (regla: el flujo va hacia abajo)
`vistas / API` → `services/` (reglas de negocio, transacciones) → `models` (datos + restricciones) → BD.
- **Vistas**: autenticación, validar entrada (forms), llamar un servicio, devolver HTML/fragmento HTMX o JSON.
- **Servicios**: funciones puras de dominio; únicos que escriben. Lanzan `ReglaDeNegocio` (→ 4xx con mensaje).
- **Modelos**: estructura y restricciones declarativas. Sin lógica de negocio.

```
config/            settings, urls, wsgi/asgi
apps/finanzas/
  models.py  admin.py
  services/        periodos · calculos · costos · movimientos · conversion · anios · errores
  importador/      excel.py        (+ management/commands/importar_excel.py)
  views/ forms/ templates/ static/   (base de acceso en F1; pantallas en F3)
  api/             sincronización offline (F5)
  tests/
docs/  referencia/
```

## Escalabilidad
- App **sin estado** (sesiones en BD o Redis): se escala horizontalmente agregando procesos.
- Índices ya definidos: `movimiento(usuario,anio,mes)`, `movimiento(item,anio,mes)`, `costomensual(anio,mes)`, `ingreso(usuario,anio,mes)`.
- `detalle_mes` hace ~3 consultas; `resumen_anual` ~60. Si una pantalla lo necesita, reemplazar por agregaciones `GROUP BY (mes)` en una sola consulta (mantener las mismas pruebas).
- Pool de conexiones (`CONN_MAX_AGE`; PgBouncer si hay muchas réplicas). Paginar listas largas. Caché de fragmentos solo si se mide necesidad.
- Camino de crecimiento: multiusuario por hogar (`Hogar` + membresías), cola de tareas (Celery/RQ) para importaciones y reportes.

## Estabilidad
- Restricciones en BD (CHECK mes 1..12, montos, UNIQUE de costo por mes y de `client_uuid`, EXCLUDE de períodos).
- Transacciones atómicas en conversiones, importación y altas con validación.
- **Idempotencia** de la sincronización (UUID generado en el cliente).
- Migraciones hacia adelante y reversibles; sin migraciones destructivas sin copia previa.
- Healthcheck `/salud/`, logs estructurados, Sentry, copias diarias verificadas (docs/09).
- `DEBUG=0` fuerza HTTPS, cookies seguras y HSTS.

## Seguridad
Sesiones + CSRF; contraseñas con validadores de Django; limitación de intentos de login (django-axes o equivalente); aislamiento por usuario en cada consulta; cabeceras de seguridad; dependencias fijadas y revisadas (Dependabot). Datos financieros: no registrar montos en logs de error.

## Decisiones (ADR)
| ADR | Decisión | Motivo |
|---|---|---|
| 001 | Django en lugar de FastAPI | App de formularios; admin y seguridad incluidos; API posible después |
| 002 | Capa `services/` | Probar reglas sin HTTP; reutilizar en vistas, API, importador |
| 003 | **Un solo `CostoMensual` para todos los ítems** (cambia respecto al PDF, que proponía costo + pago separados) | La marca de pago aplica a fijos y variables; menos tablas |
| 004 | Períodos como fechas (primer día del mes) | Consultas y restricción EXCLUDE nativas de PostgreSQL |
| 005 | Dinero entero en pesos | Sin errores de redondeo; COP no usa decimales |
| 006 | HTMX + Alpine | Sin SPA; el servidor es la fuente de cálculo |
| 007 | Offline solo para **agregar** gastos | Sin conflictos de edición; menor riesgo |
| 008 | Mes absoluto (año·12+mes) solo como detalle de implementación del prototipo; en BD, fechas | Claridad |
