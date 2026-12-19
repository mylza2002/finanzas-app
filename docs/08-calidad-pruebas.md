# Calidad y pruebas

| Nivel | Qué | Herramienta | Meta |
|---|---|---|---|
| Unitarias | `services/` y modelos | `manage.py test` (Django) | ≥ 95 % en `services/` |
| Integración | Vistas + HTMX, API de sincronización, permisos | Django test client | Cada endpoint: éxito, validación, 401/403, aislamiento por usuario |
| Migraciones | `makemigrations --check`; aplicar en PostgreSQL limpio y sobre copia de datos | CI | Sin cambios pendientes |
| E2E | Registro rápido, marcar pago, offline/sync | Playwright | Flujos HU-02, HU-03, HU-04 |
| PWA | Instalabilidad y rendimiento | Lighthouse | ≥ 90 |
| Estático | Lint y formato | Ruff | Sin errores |

## Comandos
```
pip install -r requirements-dev.txt
ruff check .
python manage.py check
python manage.py makemigrations --check --dry-run
python manage.py collectstatic --noinput
python manage.py test
coverage run manage.py test && coverage report --fail-under=90
```

CI ejecuta estos chequeos en Python 3.12 y PostgreSQL 16. Las pruebas unitarias también pueden ejecutarse localmente con SQLite.
## Reglas
- Escribir primero la prueba de la regla; casos límite: mes 1 y 12, cambio de año, ítem inactivo, meses sin datos, montos grandes (BigInt).
- Las pruebas corren en SQLite (rápidas); **además** en PostgreSQL en CI (restricción EXCLUDE, `Lower()` único).
- `test_periodos.py` contiene una prueba que solo se ejecuta en PostgreSQL y comprueba que la restricción EXCLUDE rechaza dos períodos traslapados del mismo ítem.
- Añadir una prueba de «no hay `float` en montos» y de aislamiento por usuario en cada vista nueva.
- Datos de prueba sintéticos; nunca el Excel real en el repo.
## Definición de hecho de un PR
Pruebas verdes · cobertura sin bajar · migraciones incluidas · docs actualizadas · capturas si hay UI · sin dependencias nuevas injustificadas.
