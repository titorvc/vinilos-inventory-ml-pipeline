# 📊 Resumen Ejecutivo para Asesoras: Optimización de Inventario y Automatización de Estrategias de Venta mediante Ingeniería de Datos e Inteligencia Artificial

- **Autor:** Roberto Vargas Cervera — *TSU en Ciencia de Datos (Universidad Politécnica de Yucatán)*
- **Asesora Empresarial:** Rosa María Reyes Gómez (*Vinilos Vidrio y Aluminio S.A. de C.V.*)
- **Asesora Universitaria:** Zazil Várguez (*Universidad Politécnica de Yucatán*)
- **Alcance del Corte Actual:** Fase `STEP-00` a `STEP-08` (Octubre de 2026)

> [!NOTE]
> **Propósito de este documento:** Brindar a las asesoras una lectura ejecutiva, ágil y 100% autocontenida del proyecto sin necesidad de recorrer decenas de páginas de bitácoras técnicas, conservando todas las métricas, ecuaciones, tablas de conciliación y validaciones del modelo de Machine Learning.

---

## 1. Problemática Operativa y Objetivo del Proyecto

Entre 2021 y 2026, el catálogo de artículos con existencia física en **Vinilos Vidrio y Aluminio S.A. de C.V.** creció un **24.15%** (pasando de 2,186 a 2,714 SKUs), mientras que la facturación neta anual se mantuvo estable alrededor de los **\$11.8 millones de MXN**. Debido a que el sistema ERP **MicroSIP** exporta sus reportes en bloques jerárquicos semi-estructurados (diseñados para revisión visual humana y no para analítica automatizada), la empresa carecía de indicadores continuos de velocidad de rotación y meses de cobertura. Esto derivó en dos problemas críticos:
1. **Inmovilización de capital en almacén:** Acumulación de cientos de artículos de lento desplazamiento (*rezagados*) o sin rotación histórica (*stock muerto*).
2. **Prospección comercial reactiva:** Ausencia de una herramienta cuantitativa que indique a los vendedores qué clientes B2B tienen mayor probabilidad de adquirir esas líneas sobrestockeadas en los próximos 90 días.

**Objetivo General:** Desarrollar un sistema automatizado de Ingeniería de Datos y Aprendizaje Automático (*Machine Learning*) que:
1. Aplane, limpie y concilie al 100% los registros históricos de ventas e inventarios de MicroSIP (`2021–2026`).
2. Clasifique matemáticamente el inventario rezagado y valide su precisión frente a la auditoría física de bodega.
3. Prediga la propensión de recompra a 90 días por cliente B2B y línea de producto mediante un modelo **Random Forest Balanceado** validado fuera de muestra (*Out-of-Time*).

---

## 2. Ingeniería de Datos y Conciliación Contable 100% Exacta (`STEP-00` a `STEP-03`)

Se procesaron **18 libros de Excel** exportados de MicroSIP (`enero de 2021` a `9 de octubre de 2026`) empleando el motor binario `calamine` en Python para superar errores de descriptores XML (`WindowWidth`) nativos de MicroSIP:

- **Aplanado de Ventas y Depuración de Canceladas (`STEP-02`):** El diario de ventas (`DIARIO VENTAS.xlsx`, 103,396 filas no vacías) estructura cada factura como un bloque jerárquico donde el encabezado del documento precede a sus partidas y la marca `"Cancelado"` aparece en la fila inmediata inferior ($i+1$). Mediante detección anticipada (`shift(-1) == "Cancelado"`) y propagación de estado (`ffill()`), se filtraron **568 facturas canceladas** (903 partidas por \$2,367,273.93 MXN), conservando **26,761 facturas válidas** y **47,678 partidas activas** que suman exactamente **\$68,378,224.28 MXN** (diferencia de **\$0.00 MXN** frente al pie de control oficial de MicroSIP).
- **Unificación Longitudinal de Inventarios y Catálogo (`STEP-03`):** Los 6 cortes anuales de inventario (`2021–2026`) se unificaron propagando los encabezados de línea (`Línea: ...`) y corrigiendo dos omisiones aisladas de captura en el ERP (`FW-641` en `DINOC` y unidad `S/U` en `IMP-ANT`), logrando una conciliación del **100%** en artículos y unidades físicas en los 6 años. Se construyó un catálogo maestro de **3,050 SKUs únicos** en **116 líneas**, vinculando por descripción normalizada el **98.88%** de todas las partidas de venta históricas (`47,143 / 47,678`).

| Fuente de Datos MicroSIP | Tabla Relacional Generada | Filas Crudas | Registros Limpios / SKUs | Total de Control Conciliado (Exactitud 100%) |
| :--- | :--- | ---: | ---: | :--- |
| **Diario de Ventas (Ene 2021–Oct 2026)** | `ventas_limpias.csv` | 103,396 | 47,678 partidas (26,761 fact.) | **\$68,378,224.28 MXN** (568 canceladas depuradas) |
| **Diario Punto de Ventas (Acumulado)** | `ventas_mostrador_acumulado.csv` | 21,001 | 17,197 pares cliente–artículo | **\$17,529,620.36 MXN** (315,052.59 unidades) |
| **Reportes Auditados Bodega (10 arch.)** | `ventas_lineas_bodega.csv` | 6,193 | 4,883 pares cliente–artículo | **553 bloques** de artículo en 9 familias de bodega |
| **Inventarios Anuales 2021–2026 (6 arch.)** | `inventarios_2021_2026.csv` | 16,497 | 15,135 registros artículo–año | **2,186 (2021) $\rightarrow$ 2,714 (2026) SKUs**; 327,375.85 u. |
| **Catálogo Maestro Unificado** | `catalogo_articulos.csv` | — | 3,050 SKUs únicos (116 líneas) | **98.88% enlace en ventas** (2,711 SKUs con $S_{2026} > 0$) |

---

## 3. Regla Matemática de Rezago y Validación contra Bodega (`STEP-04` y `STEP-05`)

Para cada artículo $i$ al corte $T_{\max} = \text{9 de octubre de 2026}$ ($W = 69.13\text{ meses}$), se definieron tres indicadores fundamentales:
1. **Recencia de inactividad ($\Delta d_i$):** $\Delta d_i = T_{\max} - t_{\text{última venta}, i}$ (en días).
2. **Velocidad media mensual ($\bar{v}_i$):** $\bar{v}_i = U_{\text{vendidas}, i} / W$ (unidades/mes).
3. **Cobertura de inventario en meses ($C_i$):** $C_i = S_{2026, i} / \bar{v}_i$ (meses necesarios para agotar la existencia actual $S_{2026, i}$ al ritmo histórico $\bar{v}_i$).

Un artículo con existencia física positiva ($S_{2026, i} > 0$) se clasifica como **rezagado (`rezagado = 1`)** si presenta **inactividad prolongada ($\ge 90\text{ días}$)** o **desaceleración con sobrestock ($\ge 30\text{ días}$ sin venta y $\ge 6\text{ meses}$ de cobertura)**:

$$\text{rezagado}_i = \mathbb{I}\Big( S_{2026, i} > 0 \;\land\; \big[ (\Delta d_i \ge 90) \;\lor\; (\Delta d_i \ge 30 \;\land\; C_i \ge 6) \big] \Big)$$

### 3.1. Diagnóstico General del Catálogo 2026 (`STEP-04`)
El análisis reveló una **asimetría de Pareto extrema**:
- Apenas **315 artículos de rotación activa (11.62% del catálogo con stock)** generan el **67.79% (\$36.11 millones de MXN)** de las ventas históricas de productos en existencia.
- En contraste, **2,396 artículos (88.38% del catálogo con stock; 274,626.07 unidades físicas)** se encuentran inmovilizados en rezago:

| Categoría de Rotación | Criterio Operativo | Artículos (SKUs) | % del Stock Activo | Unidades Físicas 2026 | Venta Neta Histórica (MXN) |
| :--- | :--- | ---: | ---: | ---: | ---: |
| `1a_Sin_Venta_Historica` | Con stock ($S_{2026}>0$), cero ventas en 2021–2026 | 1,293 | 47.69% | 166,569.96 | \$0.00 |
| `1b_Inactivo_90d_Mas` | Con stock, con ventas previas, $\Delta d_i \ge 90$ días | 932 | 34.38% | 92,726.60 | \$13,198,324.74 |
| `2_Sobrestock_30_89d` | Con stock, $30 \le \Delta d_i < 90$ y $C_i \ge 6$ meses | 171 | 6.31% | 15,329.51 | \$3,962,340.89 |
| **Subtotal Rezagados** | **Total `rezagado = 1` ($S_{2026} > 0$)** | **2,396** | **88.38%** | **274,626.07** | **\$17,160,665.63** |
| `3_Rotacion_Activa` | **Rotación saludable (`rezagado = 0`, $S_{2026} > 0$)** | **315** | **11.62%** | **52,752.79** | **\$36,113,443.58** |
| **Total con Existencia** | **Catálogo con stock físico positivo en 2026** | **2,711** | **100.00%** | **327,378.85** | **\$53,274,109.21** |

### 3.2. Validación Empírica contra la Auditoría de Bodega (`STEP-05`)
Al contrastar las predicciones de la regla matemática frente a los **10 reportes de líneas críticas seleccionados independientemente por la jefatura de bodega** (9 familias que abarcan 26 líneas de MicroSIP), la regla alcanzó un **90.07% de coincidencia (`408 / 453`)** sobre los artículos con venta listados en dichos reportes y un **91.62% de coincidencia (`503 / 549`)** al evaluar las familias completas en inventario:

| Familia Auditada por Bodega | Con Stock ($S_{2026}>0$) | Detectados Rezagados | Activos | Cat. 1a (Sin Venta) | Cat. 1b ($\ge 90$d) | Cat. 2 (Sobrestock) | Concordancia (% Recall) |
| :--- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| `ARTICULOS PARA SUBLIMACION Y TRANSFER` | 226 | 212 | 14 | 38 | 168 | 6 | **93.81%** |
| `GRUPO IMPRIMAX` (18 sublíneas especiales) | 110 | 109 | 1 | 59 | 46 | 4 | **99.09%** |
| `ACCESORIOS CC` | 94 | 87 | 7 | 37 | 46 | 4 | **92.55%** |
| `PLANCHAS` / `SILHOUETTE` / `EQUIPO SISER` (3 fam.) | 44 | 44 | 0 | 19 | 24 | 1 | **100.00%** |
| `LONAS IMPORTACION` | 37 | 27 | 10 | 3 | 16 | 8 | **72.97%** |
| `VINIL SIGNX` | 31 | 21 | 10 | 4 | 7 | 10 | **67.74%** |
| `TRANSFER` | 7 | 3 | 4 | 0 | 1 | 2 | **42.86%** |
| **Total 9 Familias Auditadas (26 líneas)** | **549** | **503** | **46** | **160** | **308** | **35** | **91.62%** |

> [!TIP]
> **Por qué la regla supera un filtro por línea completa:** En familias de alta rotación como `TRANSFER` o `VINIL SIGNX`, no todos los productos están estancados; la regla distingue quirúrgicamente los rollos básicos que se venden cada semana (`rezagado = 0`) de los anchos o colores específicos sobrestockeados (`rezagado = 1`).

---

## 4. Ingeniería de Variables RFM–Afinidad sin Fuga Temporal (`STEP-06` y `STEP-07`)

Excluyendo las ventas genéricas de mostrador (`VENTA PUBLICO`), se perfilaron los **1,360 clientes B2B nominales** (anonimizados como `C-0001` a `C-1360`), quienes generan el **86.61% (\$59.22 millones de MXN)** del ingreso total de la empresa (donde el Top 10% de clientes concentra el 81.62% de la facturación B2B).

Para entrenar un modelo supervisado que prediga la probabilidad de que el cliente $c$ compre la línea $l$ en los próximos 90 días ($y_{c,l} \in \{0, 1\}$) **garantizando cero fuga de datos del futuro (*zero look-ahead bias*)**, se diseñaron tres cortes cronológicos estrictamente separados:

| Corte Temporal | Fecha Ancla ($T_{\text{anchor}}$) | Ventana Objetivo de 90 Días | Pares $(c, l)$ | Clientes | Líneas | Recompra Positiva ($y=1$) |
| :--- | :--- | :--- | ---: | ---: | ---: | ---: |
| **1. Entrenamiento (`train`)** | `2026-04-12` | `2026-04-13` al `2026-07-11` | 5,402 | 1,267 | 82 | **497 (9.20%)** |
| **2. Prueba Out-of-Time (`test`)** | `2026-07-11` | `2026-07-12` al `2026-10-09` | 5,613 | 1,305 | 82 | **496 (8.84%)** |
| **3. Producción (`prod`)** | `2026-10-09` | Próximos 90 días (Oct 2026–Ene 2027) | 5,823 | 1,352 | 83 | *Por observar (Scoring)* |

Para cada par $(c, l)$ se calcularon **21 variables predictoras** utilizando exclusivamente facturas con fecha $t \le T_{\text{anchor}}$:
- **9 variables RFM globales del cliente:** Recencia global en días, antigüedad, total de facturas, gasto neto acumulado, ticket promedio, diversidad de líneas compradas, facturas en los últimos 90d/180d y gasto en los últimos 90d.
- **10 variables de afinidad y cadencia en la línea:** Días desde la última compra de esa línea, facturas históricas en la línea, unidades, gasto neto en la línea, *share of wallet* monetario ($M_{c,l}/M_c$) y de facturas ($F_{c,l}/F_c$), compras de la línea en los últimos 90d, 180d y 365d, y ciclo promedio de recompra en días ($\bar{\tau}_{c,l}$).
- **2 variables de popularidad base de la línea:** Total de clientes históricos de la línea y facturas de la línea en los últimos 90 días.

---

## 5. Modelo Random Forest Balanceado y Validación Out-of-Time (`STEP-08`)

Se entrenaron tres modelos en el corte `train` (`abril–julio 2026`) y se evaluaron a ciegas en el corte futuro `test` (`julio–octubre 2026`, $N = 5,613$ pares, tasa base = `8.84%`):
1. **Regla Heurística de Recencia:** Ordena por el inverso de los días sin comprar la línea, $1 / (1 + \Delta d_{c,l})$.
2. **Regresión Logística Balanceada:** Modelo lineal estandarizado con penalización $L_2$ y `class_weight="balanced"`.
3. **Random Forest Balanceado:** Ensamble de **300 árboles de decisión** regularizados (`max_depth=6`, `min_samples_leaf=15`, `max_features="sqrt"`) con ponderación de clase (`class_weight="balanced"`) para compensar el desbalance natural (`8.84%` de positivos) sin memorizar el ruido.

### 5.1. Comparativa de Desempeño en Prueba Temporal (`julio–octubre 2026`)

| Modelo Evaluado | ROC-AUC (IC 95%) | PR-AUC (IC 95%) | Precision@50 | Precision@100 | Precision@200 | $F_1$ Balanceado | Matriz Confusión (`TP / FP / TN / FN`) |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| **1. Regla Heurística de Recencia** | 0.8402 `[0.821, 0.855]` | 0.3530 `[0.316, 0.396]` | 46.0% | 53.0% | 50.0% | 0.4169 | `251 / 457 / 4,660 / 245` |
| **2. Regresión Logística Balanceada** | 0.8800 `[0.865, 0.894]` | 0.5022 `[0.457, 0.549]` | **80.0%** | **76.0%** | **68.5%** | 0.3981 | `413 / 1,166 / 3,951 / 83` |
| **3. Random Forest Balanceado** | **0.8818** `[0.866, 0.895]` | **0.4982** `[0.455, 0.544]` | **80.0%** | 74.0% | 66.0% | **0.4716** | **`344 / 619 / 4,498 / 152`** |

### 5.2. Interpretación de Negocio de los Resultados
- **Efectividad Comercial Directa (`Precision@50 = 80.0%`):** De las primeras 50 recomendaciones cliente–línea emitidas por el Random Forest al inicio del trimestre de prueba, **40 se convirtieron en compras reales verificadas** durante esos 90 días (frente a solo ~4.4 aciertos esperados al azar y 23 aciertos con la regla heurística tradicional).
- **Reducción de Falsas Alarmas (`-46.9%` en Falsos Positivos):** Frente a la Regresión Logística, el Random Forest reduce los falsos positivos de `1,166` a `619`, logrando el mayor **$F_1$ balanceado (`0.4716`)** para no saturar al equipo de ventas con llamadas improductivas.
- **Alta Precisión en las Familias Críticas de Bodega (`ROC-AUC = 0.8874`):** Al evaluar el modelo exclusivamente sobre las 26 líneas auditadas por bodega ($N = 759$ pares en prueba, tasa base `5.80%`), el Random Forest alcanza un **$\text{ROC-AUC} = \mathbf{0.8874}$** y un **$\text{PR-AUC} = \mathbf{0.4753}$** (**$8.2\times$ superior al azar**), demostrando que el modelo es especialmente certero en las familias que requieren liquidación prioritaria.
- **Variables Predictoras Dominantes:** El 50.13% del poder predictivo del bosque proviene de cinco variables clave: **días desde la última compra de la línea (`16.42%`)**, **compras de la línea en el último año (`11.19%`)**, **recencia global del cliente (`8.81%`)**, **compras de la línea en 180 días (`7.26%`)** y **frecuencia histórica en la línea (`6.46%`)**.

---

## 6. Conclusiones Ejecutivas y Siguientes Pasos (`STEP-09` y `STEP-10`)

1. **Rigor Metodológico Auditado:** La totalidad de los datos procesados concilia al 100% con los reportes oficiales de MicroSIP y el diseño de validación temporal elimina cualquier posibilidad de fuga de datos (*data leakage*).
2. **Validación Doble (Bodega + Temporal):** La regla de rezago coincide en **91.62%** con el criterio experto de bodega y el modelo Random Forest alcanza un **80.0% de acierto real en el Top 50** de recomendaciones trimestrales.
3. **Siguientes Fases Inmediatas:**
   - **`STEP-09` (Motor de Recomendación Cliente $\times$ SKU Rezagado):** Cruzar las probabilidades de producción ($\hat{p}_{c,l}$) de los 5,823 pares activos al 9 de octubre de 2026 con los 2,396 artículos rezagados para generar la lista accionable `recomendaciones.csv`.
   - **`STEP-10` (Tablero Operativo y Cierre):** Despliegue de interfaz de consulta rápida para el equipo comercial y de almacén de *Vinilos Vidrio y Aluminio S.A. de C.V.*
