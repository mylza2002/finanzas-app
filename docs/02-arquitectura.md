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
- `detalle_mes` hace ~3 consultas; `datos_anuales` agrupa costos, movimientos e ingresos en un máximo de 5 consultas, constante respecto a la cantidad de ítems.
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
| 009 | Borrado lógico de movimientos con ventana de Deshacer | La interfaz permite corregir un borrado accidental durante 5 s sin perder el rastro ni romper unicidad/idempotencia. `Movimiento.anulado_en` guarda la fecha de anulación; NULL significa activo. No hay depuración automática. |
| 010 | Tipo temporal por período y episodios variables | El tipo de un ítem puede cambiar en el tiempo sin reinterpretar meses anteriores. Los episodios dan identidad a cada etapa variable y permiten conservar bases y movimientos históricos sin mezclarlos en conversiones repetidas. |

### ADR 010 — Tipo temporal y episodios de conversión

- **Estado:** aprobado para F3c.
- **Contexto:** `Item.tipo` era global. Cambiarlo reinterpretaba todos los meses y la conversión repetida podía volver a sumar movimientos de una etapa variable anterior. Los períodos futuros e inactivos también necesitan conservar su tipo y límites propios.
- **Fuente de verdad:** `ItemPeriodo.tipo` determina FIJO o VARIABLE para cada mes cubierto por el período. El dominio resuelve conjuntamente período activo, tipo y episodio. `Item.tipo` se mantiene únicamente durante la migración/adaptación de dependencias y se elimina cuando no haya lecturas ni escrituras restantes.
- **Modelo aprobado:** cada `ItemPeriodo` pertenece a un `Item` y almacena un intervalo inclusivo sin traslapes, tipo y una referencia nullable única al episodio variable efectivo. `EpisodioVariable` pertenece al ítem y puede sobrevivir sin período efectivo cuando se convierte en su primer mes; sus movimientos y bases permanecen históricos. Cada base mensual es única por episodio/año/mes, es un entero no negativo y se distingue de un gasto real. Los movimientos de ítem se asocian al episodio efectivo al registrarse; los movimientos adicionales no tienen episodio. Un episodio referenciado por un período variable es efectivo para cada mes cubierto; cerrar o reemplazar ese tramo no altera episodios pasados. La EXCLUDE de períodos y la referencia OneToOne impiden más de un tramo/episodio efectivo por ítem y mes.
- **Conversión:** empieza inclusivamente en el mes global. Se divide únicamente el período activo afectado; los períodos futuros independientes y huecos no cambian. FIJO → VARIABLE crea una etapa nueva con bases solo para meses del tramo que ya tengan costo fijo. VARIABLE → FIJO consolida por mes la base más movimientos activos del episodio efectivo, conserva pagos y movimientos, y cierra ese episodio. Una nueva conversión crea otro episodio y nunca reutiliza movimientos de etapas anteriores. Las bases no son movimientos ni aparecen como compras en informes.
- **Datos existentes:** la migración copia el tipo global a períodos existentes y crea episodios iniciales para preservar los resultados actuales. Los movimientos de ítems actualmente variables se asignan al período que los cubre; movimientos fuera de períodos o de ítems actualmente fijos permanecen sin episodio y no empiezan a contabilizarse. Costos y estados de pago no se reescriben. No se inventa tipo histórico anterior al que el esquema anterior almacenaba. Se compara el resultado de cálculos antes y después.
- **Reversión:** se permite revertir solo si para cada ítem todos sus períodos representables tienen un tipo único y no hay movimientos/bases cuya asociación se perdería. Si no, la migración inversa aborta con error explícito antes de borrar datos.
- **Concurrencia:** las mutaciones de un ítem bloquean primero la fila `Item` con `select_for_update()`, luego filas de período/episodio y finalmente costos/movimientos, siempre en ese orden. Registro, edición, anulación, costos, pagos, conversión, archivo, activación y Deshacer usan la misma coordinación. EXCLUDE y unicidades son la última barrera de integridad.
- **Deshacer:** un registro de operación guarda actor, ítem, acción, vencimiento de cinco segundos, estado mínimo necesario para revertir y una versión de conflicto. Se revierte atómicamente una sola vez y solo si no hay cambios posteriores incompatibles. No es Event Sourcing y no copia saldos ni el conjunto completo de registros financieros. Los registros mínimos de operación se conservan sin purga automática; no contienen montos salvo los costos mensuales puntuales que la reversión debe restaurar. No se purga información financiera.
- **F5:** una sincronización deberá resolver período, tipo y episodio para el mes real del gasto. Si el cliente no demuestra que ese episodio coincide con el que conocía, no se reasigna el movimiento: se devuelve para revisión y se conserva pendiente. La cola offline no se implementa en F3c.
- **Consecuencias:** costos, movimientos, pagos y saldos históricos permanecen intactos; el modelo incorpora consultas y restricciones adicionales. Las pruebas PostgreSQL cubren exclusión, episodios y concurrencia. Las oportunidades de optimización se miden al cierre de F3, sin refactorización general en esta fase.

### ADR 009 — Borrado lógico de movimientos

- **Motivo:** conservar trazabilidad y permitir Deshacer durante cinco segundos. Un borrado físico perdería el registro y liberaría `client_uuid`, haciendo posible duplicar silenciosamente un gasto sincronizado.
- **Campo:** `Movimiento.anulado_en` (`DateTimeField`, nullable). La anulación escribe la hora UTC; restaurar dentro de cinco segundos lo vuelve a NULL. El vencimiento de Deshacer solo cierra la acción en la interfaz/servicio: no borra el registro.
- **Consumo:** `detalle_mes` y la suma de Adicional en `resumen_mes` filtran `anulado_en IS NULL`; `resumen_anual` usa `datos_anuales`, que agrupa solo movimientos activos. `por_pagar` usa `detalle_mes`. `cambiar_tipo` ignora anulados al crear movimientos de fijo a variable y al sumar variable a fijo. `preparar_anio` copia exclusivamente filas `CostoMensual` de ítems fijos, no consulta ni copia movimientos. El registro por `client_uuid` encuentra también filas anuladas y rechaza reutilizar ese UUID, en vez de devolver el gasto eliminado como si siguiera activo.
- **Recuperación/retención:** tras cinco segundos no se puede Deshacer desde la aplicación. Un administrador puede encontrar el registro filtrando anulados y restaurarlo editando `anulado_en` a vacío/NULL. No hay tarea ni política de purga; se conserva hasta una eliminación administrativa explícita.
- **Migración:** `0003_movimiento_anulado_en` solo añade una columna nullable sin valor por defecto; las filas existentes quedan con NULL y conservan su estado activo. Es reversible al eliminar esa columna.

### Deuda de seguridad — Content Security Policy y Alpine

- La aplicación todavía no envía una cabecera Content-Security-Policy. La compilación estándar de Alpine usa `Function()` para evaluar expresiones de atributos y una CSP estricta requiere permitir `'unsafe-eval'` en `script-src`.
- Antes de habilitar CSP, evaluar la compilación CSP de Alpine.js y trasladar la lógica de expresiones complejas a componentes registrados. La compilación CSP puede ejecutar expresiones comunes sin `'unsafe-eval'`; confirmar compatibilidad con las expresiones actuales mediante pruebas del navegador antes de cambiar el archivo estático.
- Referencia: [Alpine.js — CSP Build](https://alpinejs.dev/advanced/csp).
