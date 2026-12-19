# Despliegue y operación

## Variables de entorno
| Variable | Uso |
|---|---|
| `SECRET_KEY` | Obligatoria en producción |
| `DEBUG` | `0` en producción |
| `ALLOWED_HOSTS`, `CSRF_TRUSTED_ORIGINS` | Dominios de la app |
| `POSTGRES_DB/USER/PASSWORD/HOST/PORT` | Conexión a PostgreSQL |
| `SECURE_SSL_REDIRECT` | `1` salvo que el proxy ya redirija |
| `SENTRY_DSN` | (a agregar) monitoreo de errores |

## Entornos
Local: `Copy-Item .env.example .env` y `docker compose up --build` (PostgreSQL + web), o SQLite para pruebas. Crea la primera cuenta con `docker compose exec web python manage.py createsuperuser`. Abre `/accounts/login/`; `/salud/` es el healthcheck. El contenedor usa Python 3.12 y WhiteNoise para servir estáticos. Producción: plataforma gestionada (Render o Railway, por decidir antes de F6) con PostgreSQL administrado.

## Despliegue
1. Construir imagen → ejecutar `python manage.py migrate` como paso de *release* antes de arrancar.
2. `collectstatic` en la construcción; estáticos con WhiteNoise.
3. Gunicorn (3 workers por defecto; ajustar a CPU).
4. HTTPS con certificado de la plataforma; dominio propio.

## Copias y recuperación
Copia diaria automática + PITR si el proveedor lo ofrece; retención ≥ 14 días. **Probar la restauración** al menos una vez antes de cargar datos reales y trimestralmente. Exportación manual en CSV/Excel (F6).

## Monitoreo
`/salud/` como *uptime check*; Sentry para excepciones; logs estructurados (sin montos ni datos personales); alerta si el espacio o las conexiones superan el 80 %.

## Lista de seguridad antes de publicar
`DEBUG=0` · `SECRET_KEY` única · HTTPS y HSTS · cookies seguras · límite de intentos de login · usuarios con contraseña fuerte · admin solo para el responsable · dependencias actualizadas · copia restaurada con éxito.

## Runbook breve
- *La app no responde*: revisar `/salud/`, logs y conexiones a la BD; reiniciar proceso; si fue una migración, revertir release.
- *Datos erróneos*: corregir desde el admin; para cambios masivos, un comando versionado con prueba.
- *Restaurar*: nueva instancia de BD desde la copia → apuntar `POSTGRES_*` → verificar totales de un mes conocido.
