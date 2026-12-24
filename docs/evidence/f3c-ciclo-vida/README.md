# Evidencia F3c

Capturas Playwright tomadas el 24 de diciembre de 2026 con PostgreSQL aislado y el usuario `demo`, cargado mediante `manage.py cargar_demo --anio 2026`. No contienen datos financieros reales.

Se capturaron las secciones integradas, el diálogo anual y el modal `+ Gasto` a 1280 px y 390 px, con tema claro y oscuro. Los temas se verifican contra `html[data-theme]` antes de guardar cada imagen.

La suite Django verifica los botones ⊖/⇄ y las operaciones asociadas en Mes y Año. La comprobación Playwright valida la carga diferida, reintento tras error de red y los diálogos; queda anotada en el PR una discrepancia del panel diferido en el navegador que requiere revisión antes de declarar la interfaz cerrada.
