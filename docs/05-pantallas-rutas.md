# Pantalla única, rutas y fragmentos

La referencia de producto es el PDF de `referencia/Finanzas_prototipo_y_notas_de_desarrollo.pdf`, págs. 3–10, junto con `referencia/prototipo_finanzas.html`. Cuando este documento anterior describa una pantalla por ruta, prevalece la referencia. El objetivo de F3-paridad es una sola página con tres secciones plegables: **Resumen**, **Costos y pagos** (conmutador Mes | Año) e **Ingresos**. Solo Resumen abre inicialmente.

## Estructura y navegación objetivo

- Cabecera fija con selectores globales de Año y Mes por nombre. Años disponibles: los que tienen datos, el actual y el siguiente; en un año nuevo, un botón POST explícito prepara costos fijos del año calendario anterior. Cambiar Mes abre ese mes y cierra los demás acordeones de Ingresos. Los selectores actualizan contenido sin botón, URL y valores locales.
- Barra con tres botones: Resumen, Costos y pagos e Ingresos. Cada botón abre su sección si está plegada y desplaza la página hasta ella. Las secciones usan ▸/▾ y su estado de apertura vive en memoria; al iniciar solo Resumen está abierta.
- La URL conserva `anio` y `mes` (`/?anio=2026&mes=11`) y permite enlaces profundos a la sección y vista elegidas. El botón flotante **+ Gasto** abre el modal descrito en el PDF, p. 10; Gastos no es una sección independiente.
- La cabecera permanece arriba al desplazar, respetando la zona segura en móvil. Se conservan los temas claro y oscuro, el foco visible y los controles accesibles.

## Rutas

Los paths existentes no se renombrarán. Mientras F3-paridad está pendiente, varias rutas todavía muestran páginas separadas; el destino después de F3-paridad es que abran la página compartida en el estado correspondiente.

| Ruta estable | Estado actual | Destino después de F3-paridad |
|---|---|---|
| `/` y `/resumen/` | Resumen separado | Página compartida, Resumen abierto |
| `/costos/?anio={año}&mes={mes}` | Costos Mes separado | Página compartida, Costos abierto en Mes |
| `/costos/anio/?anio={año}&mes={mes}` | Costos Año separado | Página compartida, Costos abierto en Año y mes indicado |
| `/costos/anio/preparar/` (POST) | Pendiente en F3b | Copia explícitamente costos fijos del año inmediatamente anterior; GET no escribe |
| `/ingresos/?anio={año}&mes={mes}` | Ingresos separado | Página compartida, Ingresos abierto |
| `/gastos/?anio={año}&mes={mes}` | Lista/formulario separado | Página compartida con modal + Gasto abierto |
| `/movimientos/` (POST) | Registra movimiento | Se conserva como destino del modal |

Las operaciones POST de costos, pagos, movimientos e ingresos mantienen sus endpoints y validación CSRF actuales. HTMX puede actualizar fragmentos del shell; no debe crear rutas de pantalla incompatibles con los paths anteriores. La URL debe reflejar Año y Mes seleccionados.

## Contenido visual y comportamiento

- **Resumen:** encabezado con nombre del mes; tarjetas Ingresos, Gastado (pagado + adicionales), Saldo actual y Pendiente por pagar; Saldo actual verde si es ≥ 0 y rojo si es negativo. Sin pendientes muestra «Todo pagado ✓». Incluye mayores costos y tabla anual. «Continúa registrando» aparece solo cuando aún no hay datos.
- **Costos y pagos · Mes:** conmutador Mes | Año, ítems activos, costos, estado de pago, Adicional y totales/saldos. Detalle variable en línea: alta y edición guardan al salir del campo; Enter confirma alta; valor vacío lleva el foco al campo. Borrar muestra aviso con Deshacer. La apertura del detalle por ítem persiste al cambiar de mes mientras la página siga abierta. Incluye lista plegable de inactivos y acciones de ítems (F3c).
- **Costos y pagos · Año:** grilla de 12 meses; columna seleccionada resaltada en encabezado, ítems y totales; al abrir o cambiar mes/vista se desplaza hasta ella. Ítems fuera de período muestran «—». Costos fijos editables y pago por mes. Celdas variables y Adicional abren pop-up con título Ítem · Mes, ‹/› (circular), ✕ y cierre al tocar fuera; en móvil aparece desde abajo. El pop-up muestra total y registros editables con línea de alta. Un botón POST explícito ejecuta `preparar_anio`; GET nunca copia. Solo usa costos del año calendario inmediatamente anterior, sin encadenar desde años anteriores.
- **Ítems · Costos:** archivar cierra el período al final del mes elegido sin borrar historia. Activar desde mes adelanta un período futuro o abre uno nuevo. Fijo ⇄ variable conserva registros, usa «Valor fijo anterior» al convertir y permite Deshacer. La lista de inactivos distingue archivados y aún no creados; no permite duplicar nombres.
- **Ingresos:** disponible anual y subtotales por categoría; acordeones por mes, con solo el mes elegido abierto al cambiar de mes. Sueldo, Adicional y Descuento tienen registros editables, borrado y alta rápida; Descuento se registra en positivo y se resta.
- **+ Gasto:** botón flotante fijo abajo a la derecha en escritorio y móvil. Abre un modal con Valor obligatorio, Destino (ítems variables activos del mes o Adicional), Descripción opcional y Mes (por defecto el mes actual real). Guarda en el año seleccionado, avisa el importe y período; Cancelar o tocar fuera cierra.
- Errores de negocio muestran aviso en la misma página. Las acciones de pago, archivado, tipo y borrado conservan sus reglas de Deshacer definidas por servicio.

## Estados vacíos

| Sección | Estado vacío y acción |
|---|---|
| Resumen | Tarjetas en $0, aviso «Empieza registrando tus ingresos y tus costos» y acciones a Costos e Ingresos. La tarjeta «Continúa registrando» solo se muestra aquí. |
| Costos y pagos | «Aún no tienes ítems» y formulario inline para crear un ítem fijo o variable. En Año nuevo muestra ítems con $0 y ofrece copiar costos fijos del año calendario anterior con `preparar_anio` mediante POST explícito. |
| Ingresos | Mes abierto con Sueldo, Adicional y Descuento vacíos y su línea de alta. |
| + Gasto | Si no hay ítems variables activos, Destino ofrece Adicional. |

## Estado por entrega

F3a implementó el contenido y operaciones de Costos Mes en una pantalla independiente. F3b implementó Costos Año y su pop-up en otra pantalla. **La navegación como página única, los controles globales, los acordeones de sección, el modal flotante de gasto y la paridad visual quedan pendientes de F3-paridad**, que debe integrar esas entregas sin cambiar las rutas públicas.
