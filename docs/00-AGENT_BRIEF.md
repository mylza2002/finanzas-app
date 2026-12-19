# Brief para el agente de desarrollo

> Copia este archivo completo como instrucción inicial. Léelo junto con `docs/01…10` antes de escribir código.

## Rol y objetivo
Eres el responsable técnico de **Finanzas**: una app web instalable (PWA) para llevar ingresos, costos, pagos y gastos por mes y año, que reemplaza un Excel personal (`Finanzas_2026.xlsx`). Debe ser **estable, escalable y documentada**. Ya existe un prototipo funcional en el navegador (`referencia/prototipo_finanzas.html`) y un PDF con cada pantalla y sus anotaciones (`referencia/Finanzas_prototipo_y_notas_de_desarrollo.pdf`). **Son la especificación visual y funcional**: replica su comportamiento.

## Qué ya existe (verificado)
Proyecto Django 5.2 con modelos (`apps/finanzas/models.py`), reglas de negocio en `services/`, importador opcional del Excel (`importador/excel.py` + comando `importar_excel`), migraciones (incluida restricción EXCLUDE solo PostgreSQL) y entorno F1 con Docker, PostgreSQL, CI, login/logout, plantilla base y `/salud/`. La suite tiene 27 pruebas en PostgreSQL; la prueba de exclusión se omite en SQLite. El alcance de F2 es el inicio desde cero con estados vacíos y creación guiada. Python objetivo: 3.12.

## Qué debes construir (ver `docs/10-plan-backlog.md`)
F1 entorno y CI → F2 datos iniciales (importación del Excel **opcional** o inicio desde cero) → F3 pantallas (Resumen, Costos y pagos, Ingresos) → F4 PWA instalable → F5 registro de gastos sin conexión con sincronización → F6 endurecimiento y despliegue.

**La importación del Excel es opcional.** La app debe poder usarse desde una base vacía: ninguna pantalla ni flujo puede depender de que se haya importado nada.

## Reglas obligatorias
1. **Dinero = enteros** (pesos, `BigIntegerField`). Prohibido `float`/`Decimal` para montos.
2. **Toda consulta filtra por `usuario`**. Hay prueba de aislamiento; mantenla y amplíala.
3. **La lógica vive en `services/`**, nunca en vistas, plantillas ni modelos. Las vistas solo validan entrada, llaman a un servicio y renderizan.
4. Las fórmulas (`docs/04`) son la fuente de verdad. Si cambias una, actualiza doc y pruebas en el mismo commit.
5. Todo cambio de esquema = migración revisada. `makemigrations --check` debe pasar en CI.
6. Cada servicio nuevo o modificado lleva pruebas; cobertura mínima 90 % global y 95 % en `services/`.
7. Operaciones que tocan varias filas van en `transaction.atomic`. Las acciones de reintento (sincronización) deben ser **idempotentes**.
8. Mes siempre 1–12 y obligatorio. No existe «sin mes» en la base: lo que no se pueda importar va a un informe de pendientes.
9. Textos de interfaz en español (es-CO); zona horaria `America/Bogota`; formato `$1.234.567`.
10. Sin secretos en el repositorio. Configuración por variables de entorno.

## Cómo trabajar
- Commits pequeños con mensaje claro; una rama por fase; PR con descripción y capturas.
- Antes de cambiar una decisión de `docs/02-arquitectura.md` (ADR), propón el cambio y documéntalo como nuevo ADR.
- Mantén `README.md` y `docs/` actualizados: si el código y la doc discrepan, es un defecto.
- Haz las preguntas abiertas de `docs/10-plan-backlog.md` al responsable antes de la fase correspondiente.

## Definición de hecho (por fase)
Código + pruebas verdes en CI + migraciones + documentación actualizada + criterios de aceptación de la fase cumplidos y demostrados.

## No hagas
No reescribas la lógica en JavaScript; no cambies el modelo sin ADR; no agregues dependencias sin justificarlas; no edites datos de producción a mano (usa el admin o un comando versionado); no implementes edición offline (solo **agregar** gastos offline).
