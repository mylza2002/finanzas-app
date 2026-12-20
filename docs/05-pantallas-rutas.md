# Pantallas, rutas y fragmentos

Referencia visual: PDF págs. 3–10. Comportamiento de referencia ejecutable: `referencia/prototipo_finanzas.html`.

## Estado global de la interfaz
En F2, `anio` y `mes` viajan en la URL (`?anio=2026&mes=11`) y cada pantalla mensual ofrece selectores HTML que recargan esa ruta. Los valores por defecto son el año y mes actuales (zona America/Bogota). El selector global con HTMX (`hx-get` + `hx-push-url`) y recordar período en sesión son parte de F3. Elegir un año sin datos y llamar a `preparar_anio` queda en F3b.

## Pantallas: rutas implementadas y propuestas
| Pantalla | Ruta GET | Estado / fase |
|---|---|---|
| Resumen | `/` y alias `/resumen/` | Implementada en F2: tarjetas básicas y estado vacío. Por pagar, mayores costos y tabla anual: F3d |
| Costos y pagos · Mes | `/costos/` | F3a: lista de ítems, costo, marca de pago, fila Adicional, totales/saldos y detalle variable con alta/edición/borrado y Deshacer |
| Costos y pagos · Año | `/costos/anio/?anio=2026&mes=11` | F3b: grilla anual con total por ítem, costos/pagos por mes, mes seleccionado y pop-up mensual; al abrir llama `preparar_anio` |
| Ingresos | `/ingresos/` | Implementada en F2 con alta. Acordeón y navegación por meses: F3d |
| Gastos | GET `/gastos/`; POST `/movimientos/` | Implementada en F2: lista y alta de gasto; F3a agrega edición y borrado/Deshacer al detalle de Costos |
| Alta de ítem | POST `/items/` | Implementada en F2; el formulario se presenta en `/costos/` |
| Registro rápido | modal (fragmento) | Propuesto para F3d; hasta entonces «+ Gasto» abre `/gastos/` |
Las secciones plegables con Alpine y la navegación HTMX descrita más adelante son propuestas para sus entregas F3; aún no están implementadas.

## Acciones y rutas
Las rutas implementadas aceptan POST con CSRF y redirigen a su pantalla mensual. Las interacciones HTMX que refrescan fragmentos se implementarán en F3.

| Acción | Endpoint | Estado / servicio |
|---|---|---|---|
| Fijar costo | POST `/costos/{item}/{anio}/{mes}/costo/` | Implementada: `costos.fijar_costo` |
| Marcar/desmarcar pago | POST `/costos/{item}/{anio}/{mes}/pago/` | F3a: `costos.marcar_pago` |
| Abrir costos del año | GET `/costos/anio/?anio={anio}&mes={mes}` | F3b: vista anual; prepara costos fijos idempotentemente y permite abrir/cerrar el detalle mensual |
| Agregar movimiento | POST `/movimientos/` | Implementada: `movimientos.registrar_movimiento` |
| Editar movimiento | POST `/movimientos/{id}/` con `accion=editar` | F3a: `movimientos.editar_movimiento` |
| Borrar / deshacer movimiento | POST `/movimientos/{id}/` (`accion=eliminar`) y `/movimientos/{id}/deshacer/` | F3a: borrado lógico y `movimientos.restaurar_movimiento` por 5 s |
| Crear ítem | POST `/items/` | Implementada: `periodos.crear_item` |
| Archivar / activar | POST `/items/{id}/archivar/`, `/activar/` | F3c: `periodos.archivar` / `activar` |
| Cambiar tipo | POST `/items/{id}/tipo/` | F3c: `conversion.cambiar_tipo` |
| Crear ingreso | POST `/ingresos/` | Implementada: `ingresos.registrar_ingreso` |
| Editar / borrar ingreso | `/ingresos/{id}/` | F3d; pendiente de implementar |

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
| Año nuevo sin datos | La grilla muestra los ítems existentes con costo $0; si hay un año anterior, ofrecer copiar los costos fijos (`preparar_anio`) | F3b; aún no implementado |
Mientras no haya ítems, «+ Gasto» solo ofrece el destino «Adicional».
