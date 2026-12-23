# Comparación de paridad: app y prototipo DEMO

Capturas Playwright a 1280 px, noviembre de 2026, tema claro y oscuro: [comparacion.html](comparacion.html). Ambos lados usan únicamente el SEED sintético. La fila «Sin mes asignado» se marca como diferencia intencional: es un residuo de importación del Excel; la app no carga gastos sin mes y estos datos corresponden al informe de pendientes de `docs/07-migracion-excel.md`.

| Criterio | Estado | Evidencia / diferencia |
|---|---|---|
| Barra de tres secciones en una línea | Cumplida | Las capturas muestran Resumen, Costos y pagos e Ingresos. |
| Sin «Costos · Año» ni «Gastos» en la barra | Cumplida | La vista Año está en el conmutador de Costos; + Gasto es acción flotante. |
| Selectores globales Año y Mes, mes por nombre | Cumplida | Cabecera en las ocho capturas. |
| Título del Resumen con nombre del mes | Cumplida | «Noviembre 2026». |
| Rótulos de las tarjetas del Resumen | Cumplida | Ingresos, Gastado (pagado + adicionales), Saldo actual y Pendiente por pagar. |
| Saldo actual verde si es ≥ 0 y rojo si es negativo | Cumplida | Valor de noviembre verde en ambos temas; regla también probada en interfaz. |
| «Continúa registrando» solo en estado vacío | Cumplida | No aparece con el SEED; estado vacío cubierto por pruebas. |
| Totales en filas bajo la tabla de ítems, con rótulos del prototipo | Cumplida | Costos Mes: Total, Pagado, Pendiente por pagar, Adicionales, Total + adicionales, Disponible (ingresos), Saldo actual (lo que tienes hoy), Saldo si pagas lo pendiente. |
| Fila compacta «+ Ítem nuevo / ↺ Activar…» | Cumplida | Visible al final de la tabla en captura de Costos Mes. |
| Barra fija sin cabecera fija y sin contenido tapado | Cumplida | Comparación de capturas; barra permanece arriba al desplazar. |
| Texto, relleno y tarjetas basados en CSS del prototipo | Parcial | Colores y estructura se reutilizan. En la app algunos botones de acciones tienen más relleno/contraste que los controles del prototipo. |
| Adicional plegado | Cumplida | Costos Mes muestra `▸ Adicional … extra`. |
| Costos Año y diálogo de detalle | Parcial | Grilla de 12 meses y diálogo aparecen en ambas imágenes; los controles y organización interior no coinciden por completo. |
| Ingresos por mes y detalle seleccionado | Parcial | Sección y acordeones coinciden funcionalmente; la app conserva formularios operativos que hacen algunas filas más densas que el prototipo. |
| Bloque «Sin mes asignado» | Diferencia intencional | Solo aparece en prototipo DEMO como residuo Excel. Se omite en la app y en `cargar_demo`; los importados sin mes se documentan como pendientes (docs/07). |
| Bloque «Respaldo de datos» y «Restaurar datos del Excel» | Pendiente | El prototipo lo incluye bajo Resumen; la app todavía no ofrece esa interfaz. |
| Cifras de noviembre de 2026 | Cumplida | Prueba de `cargar_demo`: total 3.035.000; pagado 1.560.000; pendiente 1.475.000; adicionales 120.000; ingresos 6.200.000; saldo actual 4.520.000; saldo proyectado 3.045.000. |

Las diferencias visuales restantes no cambian el significado de los importes ni el tratamiento de datos. La fila sin mes es intencional; respaldo/restauración y los ajustes de densidad/controles quedan pendientes.
