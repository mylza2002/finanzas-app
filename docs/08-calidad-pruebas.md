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
- `test_f3c_concurrencia.py` usa `TransactionTestCase`, conexiones independientes y barrera para probar carreras de conversión y conversión/registro de gasto en PostgreSQL; no se omite en CI.
- `test_migracion_f3c.py` compara resultados y pagos tras migrar, comprueba movimientos históricos no atribuibles y prueba reversión cuando el estado sigue representable.
- Validación local F3c con Python 3.12/PostgreSQL 16: 104 pruebas, 91 % de cobertura total; incluye EXCLUDE y las dos carreras de PostgreSQL sin omisiones. Ruff, `manage.py check` y `makemigrations --check --dry-run` pasan.
- Playwright valida reintento HTMX, recuperación, foco, Escape, clic fuera y `aria-modal`. Evidencia sintética 1280/390 y claro/oscuro en `docs/evidence/f3c-ciclo-vida/`.
- Pendiente de cierre: la respuesta del panel diferido observada en navegador omite ⊖/⇄, mientras la respuesta completa y las pruebas del cliente Django sí los incluyen; reproducir y corregir antes de sacar F3c de borrador.
- Las vistas Mes/Año verifican límites de consultas constantes; para Año se permite una consulta fija adicional (9 en total) para resolver bases e impactos de archivo, sin crecimiento por ítem.
- Añadir una prueba de «no hay `float` en montos» y de aislamiento por usuario en cada vista nueva.
- Datos de prueba sintéticos; nunca el Excel real en el repo.
## Definición de hecho de un PR
Pruebas verdes · cobertura sin bajar · migraciones incluidas · docs actualizadas · capturas si hay UI · sin dependencias nuevas injustificadas.
