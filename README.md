# Finanzas

App web instalable (PWA) para llevar ingresos, costos, pagos y gastos por mes y año. **Estado:** F1, F2 ruta B, F3a, F3b y F3-paridad (PR #7) completadas y fusionadas; F3c se implementa en `f3c-ciclo-vida-items`. No empezar F3d antes de aprobar su PR. La importación del Excel es opcional.

## Empezar
```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements-dev.txt
python manage.py migrate
python manage.py createsuperuser
python manage.py check
python manage.py test
python manage.py runserver
```
El proyecto requiere Python 3.12. Para ejecutar con PostgreSQL y Docker Compose:

```powershell
Copy-Item .env.example .env
docker compose up --build
```

En otra terminal, crea la primera cuenta con `docker compose exec web python manage.py createsuperuser`. Abre <http://localhost:8000/accounts/login/>. `/salud/` responde `{"estado":"ok"}`. Para detener los servicios, usa `Ctrl+C`; `docker compose down` conserva los datos y `docker compose down -v` elimina el volumen local de PostgreSQL.

Los estáticos se sirven con WhiteNoise. El login y el logout usan las vistas de autenticación de Django; cerrar sesión requiere POST y protección CSRF. El tema automático sigue la preferencia del sistema y permite elegir claro u oscuro. Después de ingresar, la ruta `/` muestra Resumen, Costos y pagos e Ingresos en una sola página; los selectores globales Año y Mes actualizan el periodo. Las secciones Costos, Costos Año e Ingresos también mantienen sus rutas profundas como fragmentos HTMX. Los datos creados quedan asociados a tu cuenta. Todos los valores se guardan como pesos enteros (COP).

El tipo de cada ítem lo determina su período de actividad, no un tipo global. Las conversiones se aplican desde el mes seleccionado, preservan los meses anteriores y mantienen bases de conversión separadas de gastos reales. El detalle del modelo y las restricciones están en el ADR 010.

`referencia/prototipo_finanzas.html` contiene el prototipo DEMO con datos sintéticos. En desarrollo, `cargar_demo` reproduce su SEED para capturas; omite intencionalmente la fila "Sin mes asignado", que es un residuo de importación y se trata en el informe de pendientes de `docs/07-migracion-excel.md`.

```powershell
$env:DEBUG = "1"
python manage.py cargar_demo --anio 2026
```

El comando solo funciona con `DEBUG=1`, solo reconstruye el usuario `demo` y no se usa en migraciones ni en producción. En noviembre de 2026 reproduce los importes de control documentados en `apps/finanzas/tests/test_demo.py`.

El PDF de pantallas se versiona en `referencia/` y contiene ejemplos sintéticos. Las capturas de comparación Playwright se guardan en `docs/evidence/f3-paridad-demo/` y usan exclusivamente el usuario demo.

## Importar el Excel (opcional)
Si empiezas desde cero no lo necesitas: la app funciona con la base vacía.
```bash
python manage.py importar_excel Finanzas_2026.xlsx --usuario ana --anio 2026 --dry-run --pendientes pendientes.csv
```
## Estructura
`config/` · `apps/finanzas/{models,services,importador,tests}` · `docs/` · `referencia/` (prototipo HTML y PDF de pantallas).

## Documentación (leer en orden)
| Archivo | Contenido |
|---|---|
| `docs/00-AGENT_BRIEF.md` | **Instrucciones para el agente** y reglas obligatorias |
| `docs/01-producto-alcance.md` | Glosario, alcance, historias y aceptación |
| `docs/02-arquitectura.md` | Stack, capas, escalabilidad, estabilidad, seguridad, ADR |
| `docs/03-modelo-datos.md` | Tablas, restricciones, índices |
| `docs/04-reglas-negocio.md` | Fórmulas y reglas (con mapa a pruebas) |
| `docs/05-pantallas-rutas.md` | Pantallas, rutas, acciones y fragmentos |
| `docs/06-pwa-offline.md` | PWA, cola offline, contrato de sincronización |
| `docs/07-migracion-excel.md` | Mapeo, hallazgos y validación de la importación |
| `docs/08-calidad-pruebas.md` | Estrategia de pruebas y CI |
| `docs/09-despliegue-operacion.md` | Variables, despliegue, copias, monitoreo |
| `docs/10-plan-backlog.md` | Fases, criterios de aceptación, backlog, preguntas abiertas |
