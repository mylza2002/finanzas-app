# Pantallas, rutas y fragmentos

Referencia visual: PDF págs. 3–10. Comportamiento de referencia ejecutable: `referencia/prototipo_finanzas.html`.

## Estado global de la interfaz
`anio` y `mes` viajan en la URL (`?anio=2026&mes=11`) y se recuerdan en sesión. Los selectores de la cabecera cambian la URL (HTMX `hx-get` + `hx-push-url`). Valores por defecto: año y mes actuales (zona America/Bogota). Elegir un año sin datos llama a `preparar_anio`.

## Pantallas
| Pantalla | Ruta GET | Contenido |
|---|---|---|
| Resumen | `/` (`/resumen/` alias) | Tarjetas (Ingresos, Gastado, Saldo actual, Pendiente), «Por pagar», «Mayores costos», tabla anual |
| Costos y pagos · Mes | `/costos/` | Lista de ítems del mes con costo y pago; fila Adicional; totales; inactivos; alta de ítem |
| Costos y pagos · Año | `/costos/anio/` | Grilla 12 meses con mes resaltado y pop-up de detalle |
| Ingresos | `/ingresos/` | Acordeón por mes con Sueldo/Adicional/Descuento |
| Gastos | `/gastos/` | Lista del mes y formulario de gasto; + Gasto enlaza aquí |
| Registro rápido | modal (fragmento, F3) | Valor, destino, descripción, mes |
Las secciones son plegables (estado en Alpine, no persistido); solo Resumen abre al inicio.

## Acciones (todas `POST` con CSRF; responden con el fragmento a refrescar)
| Acción | Endpoint | Servicio | Refresca |
|---|---|---|---|
| Fijar costo | `/costos/{item}/{anio}/{mes}/costo/` | `costos.fijar_costo` | fila + totales |
| Marcar/desmarcar pago | `/costos/{item}/{anio}/{mes}/pago/` | `costos.marcar_pago` | fila + totales + «Por pagar» |
| Agregar movimiento | `/movimientos/` | `movimientos.registrar_movimiento` | detalle del ítem + fila + totales |
| Editar / borrar movimiento | `/movimientos/{id}/` (PATCH/DELETE) | (crear servicios `editar_`/`eliminar_movimiento`) | ídem; el borrado ofrece Deshacer |
| Crear ítem | `/items/` (formulario de Costos y pagos) | `periodos.crear_item` | lista + inactivos |
| Archivar / activar | `/items/{id}/archivar/`, `/activar/` | `periodos.archivar` / `activar` | lista + inactivos (Deshacer) |
| Cambiar tipo | `/items/{id}/tipo/` | `conversion.cambiar_tipo` | lista (Deshacer) |
| Ingreso alta/edición/borrado | `/ingresos/…` | (crear servicios) | acordeón del mes + resumen |

F2 habilita altas de ítems en `/items/`, costos fijos por la ruta documentada, ingresos en `/ingresos/` y gastos en `/movimientos/` desde el formulario `/gastos/`. El gasto sin ítem se registra como «Adicional».

## Comportamientos a respetar
- Edición en línea: guardar al salir del campo (`hx-trigger="change"`), sin botón.
- Errores de `ReglaDeNegocio` → HTTP 422 con mensaje mostrado en un aviso; nunca pantalla de error.
- **Deshacer** (5 s): para borrar, archivar y cambiar tipo. Implementarlo con borrado lógico o transacción compensatoria; no con instantáneas del estado completo (en el prototipo eran del navegador).
- Tabla anual: desplazarse al mes seleccionado al abrir; ítems fuera de período muestran «—».
- Pop-up de detalle (vista Año): modal con ‹ › entre meses, ✕ y clic fuera para cerrar; en móvil sube desde abajo.
- Accesibilidad: botones de icono (⊖ ⇄ ✕ ‹ ›) con `aria-label`; foco visible; contraste en modo oscuro.

## Estados vacíos (usuario nuevo, sin importar nada)
| Pantalla | Qué ve | Acción principal |
|---|---|---|
| Resumen | Tarjetas en $0 y un aviso «Empieza registrando tus ingresos y tus costos» con dos botones | Ir a Ingresos · Ir a Costos y pagos |
| Costos y pagos | «Aún no tienes ítems» | Formulario de alta de ítem (nombre, fijo/variable) |
| Ingresos | Mes actual abierto con las tres categorías vacías | Línea «+ descripción / valor» de Sueldo |
| Año nuevo sin datos | La grilla muestra los ítems existentes con costo $0; si hay un año anterior, ofrecer copiar los costos fijos (`preparar_anio`) | — |
Mientras no haya ítems, «+ Gasto» solo ofrece el destino «Adicional».
