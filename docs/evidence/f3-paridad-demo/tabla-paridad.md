# Comparación de paridad: app y prototipo DEMO

La [comparación Playwright](comparacion.html) contiene pares de capturas a 1280 px y 390 px, en tema claro y oscuro, para Resumen, Costos Mes (Mercado desplegado), Costos Año (diálogo abierto), Ingresos y modal + Gasto. Ambas páginas usan el SEED sintético para noviembre de 2026. Los archivos `390-*.png` tienen viewport real de 390 px; la tabla anual se desplaza dentro de su contenedor.

## Criterios de aceptación

| Criterio | Estado | Evidencia |
|---|---|---|
| Totales como filas al final de la tabla, con los rótulos del prototipo | Cumplido | `partials/costos_mes_panel.html`; `CostosMesTests.test_totales_son_filas_de_tabla_y_adicional_inicia_plegado`. |
| Saldo actual verde si es ≥ 0 y rojo si es negativo | Cumplido | `partials/costos_mes_panel.html`; `ShellTests.test_resumen_aplica_clase_de_saldo_segun_signo`. |
| Alta de ítem compacta | Cumplido | `partials/costos_mes_panel.html`; `CostosMesTests.test_alta_compacta_crea_variable_y_activa_item_existente`. |
| Barra de secciones en píldoras y única capa fija | Cumplido | `app.css` (`.section-nav`, `.site-header`); `inicio.html` contiene exactamente los tres botones; comparación móvil y escritorio. |
| Año y Mes globales, sin botón Ver ni selectores locales | Cumplido | `base.html`; `ShellTests.test_selectores_globales_son_los_unicos_selectores_de_periodo`. Rutas profundas conservan sus query params. |
| Rótulos del Resumen y título con nombre del mes | Cumplido | `inicio.html`; `ShellTests.test_shell_principal_tiene_tres_secciones_y_solo_renderiza_resumen`; `DemoCommandTests.test_cargar_demo_reproduce_los_totales_del_prototipo_en_noviembre`. |
| «Continúa registrando» ausente cuando hay datos | Cumplido | `ShellTests.test_continua_registrando_no_aparece_con_datos`. |
| Botón flotante abajo a la derecha y modal de + Gasto | Cumplido | `inicio.html`, `app.css` (`.floating-expense-button`); `ShellTests.test_dialogo_gasto_tiene_modal_campos_etiquetas_y_mes_actual` y `test_registro_rapido_guarda_gasto_y_vuelve_a_resumen`; Playwright verifica foco inicial, Escape, fondo y retorno de foco. |
| Guardar, cancelar, clic fuera y Escape en + Gasto | Cumplido | Guardar: `ShellTests.test_registro_rapido_guarda_gasto_y_vuelve_a_resumen`; Cancelar, fondo y Escape: `scripts/playwright_f3_paridad.py::verify_expense_dialog`. |
| Carga diferida devuelve solo el panel al recibir HX-Request | Cumplido | `views.py`; `ShellTests.test_respuestas_htmx_son_fragmentos_y_navegacion_normal_pagina_completa` comprueba fragmento y `Vary: HX-Request`. |
| Cifras de noviembre | Cumplido | `test_demo.py`: total 3.035.000; pagado 1.560.000; pendiente 1.475.000; adicionales 120.000; ingresos 6.200.000; saldo actual 4.520.000; saldo proyectado 3.045.000. |

## Diferencias concretas

| Diferencia | Dónde | Motivo | Resolución |
|---|---|---|---|
| Los botones de icono ⊖ (archivar) y ⇄ (cambiar fijo/variable) que aparecen junto a los ítems del prototipo no están en la app. | Costos Mes y Año | Son operaciones del ciclo de vida de ítems, no están incluidas en esta entrega. | F3c |
| El prototipo muestra selectores locales de mes en Costos e Ingresos; la app no los muestra y usa solamente Año/Mes globales. | Costos Mes, Costos Año e Ingresos | Es intencional para cumplir el criterio de selectores globales únicos y mantener sincronizada la URL. | Intencional |
| En Ingresos, el prototipo enseña un resumen más compacto por mes; la app abre el acordeón seleccionado con saldos, categorías y formularios de registro. | Ingresos | La app conserva las operaciones rápidas y los detalles editables; el ajuste visual de Resumen e Ingresos está en la entrega correspondiente. | F3d |
| El título del diálogo anual añade el año y la app ofrece «Abrir vista Mes»; el prototipo muestra solo nombre de ítem y mes. | Diálogo Costos Año | La app conserva el año visible en enlaces profundos y un atajo a la ruta estable mensual. | Intencional |
| Los registros del diálogo app presentan botones de texto «Guardar» y «Eliminar»; el prototipo usa × para borrar y un + sin texto. | Diálogo Costos Año | Los botones de texto dejan visible la acción y admiten nombre accesible directo. | Intencional |
| El prototipo muestra «Respaldo de datos» y «Restaurar datos del Excel»; esas acciones no están en la app. | Resumen | La restauración y exportación pertenecen al cierre de producción y la importación de Excel sigue opcional. | F6 |
| La fila «Sin mes asignado» aparece únicamente en el prototipo. | Costos Mes | Es un residuo sintético de importación del Excel. El modelo exige mes 1–12; `cargar_demo` la omite y los datos importados sin mes válido van al informe de pendientes de `docs/07-migracion-excel.md`. No altera los totales de noviembre. | Intencional |

La barra de Costos usa los botones compactos existentes y el resumen conserva sus tarjetas/rótulos de la referencia. Las diferencias de controles de ítems se asignan arriba a F3c; las de información mensual de Ingresos a F3d; las de respaldo/importación a F6.

## Consultas y tamaño de los fragmentos diferidos

Medición local con Django Test Client, usuario `demo`, SEED sintético, `HX-Request: true`, noviembre de 2026. El tamaño es el cuerpo HTML sin comprimir, en KiB (1024 bytes); no incluye encabezados HTTP.

| Sección al abrir | Consultas SQL | HTML transferido |
|---|---:|---:|
| Costos Mes | 16 | 29,01 KiB |
| Costos Año | 9 | 143,38 KiB |
| Ingresos | 9 | 21,18 KiB |

`ShellTests.test_consultas_no_crecen_con_items_en_carga_inicial_y_secciones` compara 1 y 25 ítems; la cantidad de consultas permanece igual. `ShellTests.test_seccion_htmx_omite_shell_y_reduce_kilobytes` y `test_respuestas_htmx_son_fragmentos_y_navegacion_normal_pagina_completa` comprueban que HX recibe el fragmento y la respuesta incluye `Vary: HX-Request`. La ruta normal sigue devolviendo el documento completo.
