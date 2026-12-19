# Finanzas

App web (PWA) para llevar ingresos, costos, pagos y gastos por mes y año. **Estado:** F2 en desarrollo sobre `f2-inicio-desde-cero`: el alcance es comenzar sin Excel, con estados vacíos guiados y formularios para ítems, costos, ingresos y gastos. PWA, sincronización offline y despliegue siguen pendientes. La importación del Excel es opcional.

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

Los estáticos se sirven con WhiteNoise. El login y el logout usan las vistas de autenticación de Django; cerrar sesión requiere POST y protección CSRF. El tema automático sigue la preferencia del sistema y permite elegir claro u oscuro. Después de ingresar puedes navegar por Resumen, Costos, Ingresos y Gastos; los datos creados quedan asociados a tu cuenta. Todos los valores se guardan como pesos enteros (COP).

El prototipo HTML de referencia está incluido con datos iniciales vacíos. El PDF de pantallas se mantiene como material local y no se versiona porque contiene ejemplos derivados del libro financiero.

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
