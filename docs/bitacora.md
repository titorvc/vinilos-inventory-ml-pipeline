# Bitácora de documentación (auto-doc)

| Paso | Fecha | Archivos modificados | Resumen |
|---|---|---|---|
| STEP-00 | 2026-10-29 | `content/chapter3.tex`, `refs.bib` | Documentación de recuperación de los 18 archivos Excel de MicroSIP y configuración del entorno Python con calamine. |
| STEP-01 | 2026-10-29 | `content/chapter3.tex`, `content/chapter4.tex` | Documentación de la inspección estructural (`src/00_inspeccion.py`) y tabla resumen de dimensiones y formatos de los 18 archivos en Resultados. |
| STEP-02 | 2026-10-29 | `titlepages.tex`, `upyreportmain.tex`, `content/chapter3.tex`, `content/chapter4.tex` | Portada actualizada (título en inglés, autor Roberto Vargas Cervera, asesoras Rosa María Reyes Gómez y Zazil Várguez) y documentación del aplanado/limpieza de ventas (`src/01_ventas_limpieza.py`) con tabla de conciliación contable exacta. |
| STEP-03 | 2026-10-29 | `content/chapter3.tex`, `content/chapter4.tex` | Documentación de la unificación de los 6 cortes anuales de inventario 2021–2026 (`src/02_inventarios_unificacion.py`), catálogo maestro (`3,050` claves, `116` líneas) y cruce con ventas (`98.88%` de transacciones vinculadas). |
| STEP-04 | 2026-10-29 | `content/chapter3.tex`, `content/chapter4.tex` | Documentación de ingeniería de características por artículo y regla matemática de rezago (`src/03_articulos_rezago.py`, `articulos.csv`), identificando `2,396` artículos rezagados (`88.38%` del stock activo) frente a `315` de rotación activa. |
| STEP-05 | 2026-10-29 | `content/chapter3.tex`, `content/chapter4.tex` | Validación de la regla de rezago contra los 10 reportes focalizados de bodega (`src/04_validacion_bodega.py`), demostrando una concordancia del `91.62%` (`503/549`) en las 9 familias auditadas y `90.07%` (`408/453`) en los artículos con ventas consolidadas. |
| STEP-06 | 2026-10-29 | `content/chapter3.tex`, `content/chapter4.tex`, `Figures/*.png` | Análisis Exploratorio de Datos (`src/05_eda_graficas.py`), generación de 3 figuras a 300 DPI (`eda_sales_trend.png`, `eda_slow_moving_pareto.png`, `eda_warehouse_validation.png`) e integración en el reporte LaTeX. |
| STEP-07 | 2026-10-29 | `content/chapter3.tex`, `content/chapter4.tex` | Ingeniería de características de clientes (`src/06_clientes_features.py`, `clientes_rfm.csv`, `clientes_features.csv`) con anonimización `C-0001`..`C-1360`, 21 variables RFM/afinidad y partición temporal estricta (`train`, `test`, `prod`). |
| STEP-08 | 2026-10-29 | `content/chapter3.tex`, `content/chapter4.tex`, `refs.bib`, `Figures/rf_validation_curves.png` | Entrenamiento y validación temporal out-of-time del modelo Random Forest (`src/07_modelo_random_forest.py`, `rf_model.joblib`, `ROC-AUC = 0.8818`, `PR-AUC = 0.4982`, `P@50 = 80.0%`, `F1 = 0.4716`), comparativa con Regresión Logística y Heurística de Recencia, y análisis por subpoblaciones (familias auditadas vs resto del catálogo). |


