# Pantalla única, rutas y fragmentos

La estructura y los estilos se comparan con `referencia/prototipo_finanzas.html`; el PDF de `referencia/Finanzas_prototipo_y_notas_de_desarrollo.pdf` aporta las anotaciones de comportamiento de las págs. 3 a 10. Si difieren visualmente, prevalece el prototipo DEMO; el comportamiento sigue `docs/04-reglas-negocio.md` y este documento.

## Estructura y navegación objetivo

- Cabecera no queda fija al desplazar y contiene los selectores globales de Año y Mes por nombre. Años disponibles: los que tienen datos, el actual y el siguiente; en un año nuevo, un botón POST explícito prepara costos fijos del año calendario anterior. Cambiar Mes abre ese mes y cierra los demás acordeones de Ingresos. Los selectores actualizan contenido sin botón, URL y valores locales.
- Barra con tres botones: Resumen, Costos y pagos e Ingresos. Cada botón abre su sección si está plegada y desplaza la página hasta ella. Las secciones usan ▸/▾ y su estado de apertura vive en memoria; al iniciar solo Resumen está abierta.
- La URL conserva `anio` y `mes` (`/?anio=2026&mes=11`) y permite enlaces profundos a la sección y vista elegidas. El botón flotante **+ Gasto** abre el modal descrito en el PDF, p. 10; Gastos no es una sección independiente.
- Solo la barra de secciones permanece fija al desplazar; la cabecera no crea una segunda capa fija. El contenido respeta la zona segura en móvil. Se conservan los temas claro y oscuro, el foco visible y los controles accesibles.

## Rutas

Los paths existentes no se renombrarán. `/` sirve la página única. Las rutas profundas de Costos e Ingresos siguen estables como enlaces y endpoints de fragmentos HTMX; con `HX-Request` sirven solo el panel y en navegación normal conservan el documento completo.

| Ruta estable | Comportamiento actual |
|---|---|
| `/` y `/resumen/` | Página única, Resumen abierto al iniciar. |
| `/costos/?anio={año}&mes={mes}` | Panel Mes; fragmento al usar `HX-Request`, documento completo en navegación normal. |
| `/costos/anio/?anio={año}&mes={mes}` | Panel Año; fragmento al usar `HX-Request`, documento completo en navegación normal. |
| `/costos/anio/preparar/` (POST) | Copia explícitamente costos fijos elegibles del año anterior; GET no escribe. |
| `/ingresos/?anio={año}&mes={mes}` | Doce acordeones mensuales; el mes global seleccionado abre. Responde fragmento HTMX o documento completo. |
| `/gastos/?anio={año}&mes={mes}` | Ruta profunda conservada; la operación principal es el modal `+ Gasto` en `/`. |
| `/movimientos/` (POST) | Registra un gasto desde el modal o la fila de un ítem variable. |
| `/items/<id>/<año>/<mes>/{archivar,activar,convertir}/` (POST) | Archiva, reactiva con tipo elegido o convierte desde el mes global; requiere login y CSRF. |
| `/items/operaciones/<id>/deshacer/` (POST) | Deshace una operación de ciclo de vida durante 5 s si el ítem no cambió después. |

Las operaciones POST de costos, pagos, movimientos e ingresos mantienen sus endpoints y validación CSRF actuales. HTMX actualiza fragmentos del shell. La URL refleja Año y Mes seleccionados; la vista completa y el fragmento comparten URL y llevan `Vary: HX-Request`.

## Contenido visual y comportamiento

- **Resumen:** encabezado con nombre del mes; tarjetas Ingresos, Gastado (pagado + adicionales), Saldo actual y Pendiente por pagar; Saldo actual verde si es ≥ 0 y rojo si es negativo. Sin pendientes muestra «Todo pagado ✓». Incluye mayores costos y tabla anual. «Continúa registrando» aparece solo cuando aún no hay datos.
- **Costos y pagos · Mes:** conmutador Mes | Año, ítems activos, costos, estado de pago, Adicional y totales/saldos. Cada fila activa tiene ⊖ y ⇄; archivar confirma el mes final inclusivo y muestra cuántos costos, pagos y gastos futuros quedarán inactivos (sin borrarlos). El tipo cambia desde el mes global. El bloque plegable final lista ítems inactivos, tipo sugerido, períodos y reactivación con elección de tipo.
- **Costos y pagos · Año:** la fila del ítem tiene ⊖ y ⇄ para el mes resaltado; se conserva la grilla y el diálogo. La lista plegable de inactivos se actualiza con el mes seleccionado.
- **Ítems · Costos:** el Deshacer de archivo, activación y conversión vence en 5 s en el servidor. Si hay cambios posteriores de costos, pagos, movimientos o período, se rechaza sin restauración ciega. Una conversión variable usa bases separadas (no movimientos con descripción técnica).
- **Ingresos:** disponible anual y subtotales por categoría; acordeones por mes, con solo el mes elegido abierto al cambiar de mes. Sueldo, Adicional y Descuento tienen registros editables, borrado y alta rápida; Descuento se registra en positivo y se resta.
- **+ Gasto:** botón flotante fijo abajo a la derecha en escritorio y móvil. Destino filtra por usuario, actividad y tipo variable del período global; la validación del servicio repite esas reglas. El cambio de período global refresca la lista del modal. Adicional sigue disponible como destino.
- Errores de negocio muestran aviso en la misma página. Las acciones de pago, archivado, tipo y borrado conservan sus reglas de Deshacer definidas por servicio.

## Estados vacíos

| Sección | Estado vacío y acción |
|---|---|
| Resumen | Tarjetas en $0, aviso «Empieza registrando tus ingresos y tus costos» y acciones a Costos e Ingresos. La tarjeta «Continúa registrando» solo se muestra aquí. |
| Costos y pagos | «Aún no tienes ítems» y formulario inline para crear un ítem fijo o variable. En Año nuevo muestra ítems con $0 y ofrece copiar costos fijos del año calendario anterior con `preparar_anio` mediante POST explícito. |
| Ingresos | Mes abierto con Sueldo, Adicional y Descuento vacíos y su línea de alta. |
| + Gasto | Si no hay ítems variables activos, Destino ofrece Adicional. |

## Estado por entrega

Costos y pagos, Resumen e Ingresos se muestran dentro de la página única con carga HTMX diferida. El bloque `Sin mes asignado` que aparece en el prototipo DEMO es un residuo de la importación del Excel. La aplicación no admite movimientos sin un mes válido, por eso `cargar_demo` omite esa fila; en una importación, los datos de origen sin mes válido van al informe de pendientes de `docs/07-migracion-excel.md`. Es una diferencia intencional y no cambia las cifras de noviembre de 2026.
