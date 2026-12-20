# Producto y alcance

**Finanzas** permite a cada usuario llevar sus propios datos mes a mes: ingresos, costos de servicios con marca de pago, gastos variables con detalle y gastos adicionales; ver cuánto dinero tiene **hoy** y cuánto quedaría al pagar lo pendiente. En v1 no se comparten datos entre usuarios.

## Glosario
| Término | Significado |
|---|---|
| Ítem | Servicio o rubro de costo (Arriendo, Internet, Mercado…). **Fijo**: un valor por mes. **Variable**: suma de movimientos con descripción |
| Período de actividad | Rango de meses en que un ítem existe. Fuera de él no se ve, no suma y no admite registros; sus datos se conservan |
| Movimiento | Gasto individual (descripción + valor) de un ítem variable o «Adicional» (sin ítem) |
| Adicional | Gasto extra ya realizado; no lleva marca de pago |
| Pagado | Marca por ítem y mes. Solo lo pagado descuenta del saldo actual |
| Ingreso | Sueldo, Adicional (suma) o Descuento (resta) |
| Saldo actual | Ingresos − pagado − adicionales |

## Alcance (v1)
Resumen · Costos y pagos (vistas Mes y Año, detalle de variables, archivar/activar ítems, fijo ⇄ variable) · Ingresos · filtro global Año/Mes · registro rápido «+ Gasto» · PWA instalable · registro de gastos sin conexión con sincronización · importación **opcional** del Excel 2026 · respaldo/exportación.
## Fuera de v1 (backlog)
Deudas personales, tarjetas, ingresos recurrentes, comparativo entre años, vista lista en móvil, multiusuario compartido (hogar).

## Historias de usuario y aceptación
| ID | Historia | Aceptación |
|---|---|---|
| HU-01 | Ver mi saldo actual del mes | Coincide con `resumen_mes().saldo_actual`; cambia al marcar pagos y al registrar adicionales |
| HU-02 | Marcar un servicio como pagado | Un toque; refleja Pagado/Pendiente/Saldo sin recargar la página |
| HU-03 | Registrar un gasto en segundos | Modal con valor, destino, descripción y mes; guarda y avisa |
| HU-04 | Registrar un gasto sin señal | Se guarda localmente, aparece «pendiente», se sincroniza al volver la conexión sin duplicados |
| HU-05 | Ver el detalle de lo que compone un ítem variable | Desplegable por ítem (vista Mes) y pop-up (vista Año) con alta/edición/borrado y Deshacer |
| HU-06 | Archivar un ítem sin perder historia | Se ve hasta el mes elegido; meses anteriores intactos; reactivable desde otro mes/año |
| HU-07 | Cambiar un ítem de fijo a variable y viceversa | Totales conservados; sin duplicados; Deshacer |
| HU-08 | Ver cualquier mes de cualquier año | Selector global Año/Mes; año nuevo copia costos fijos |
| HU-09 | Importar mi Excel | Informe con lo importado y lo pendiente; totales verificables (docs/07) |
| HU-10 | Instalar la app en el celular | Pasa Lighthouse PWA; abre en pantalla completa |
| HU-11 | Empezar desde cero, sin Excel | Un usuario nuevo ve estados vacíos guiados («Crea tu primer ítem», «Registra tu sueldo»), puede crear ítems, costos, ingresos y gastos, y usar todos los meses y años sin haber importado nada |

Las pantallas, textos y estados exactos están en el PDF de referencia (págs. 3–10).
