# 📘 Manual de Comprensión Profunda: Teoría y Práctica de los Pasos `STEP-06`, `STEP-07` y `STEP-08` (y Decisión 90 vs. 120 Días)

**Proyecto:** Diagnóstico de Inventario Rezagado y Sistema Inteligente de Recomendación Comercial B2B  
**Empresa:** Vinilos Vidrio y Aluminio S.A. de C.V.  
**Autor:** Roberto Vargas Cervera — TSU en Cienc[text](command:workbench.trust.manage)ia de Datos (UPY)  

> [!IMPORTANT]
> **Propósito de este documento:** Este manual está diseñado como tu libro de consulta personal. No solo explica *qué* hicimos en los pasos 6, 7 y 8, sino **toda la teoría matemática, estadística y de Machine Learning** que hay detrás de cada decisión, explicada desde cero, paso a paso y conectada con los números reales de tu proyecto.

---

## 🧭 Parte 0: ¿Qué es mejor para tu proyecto: 90 días o 120 días?

Antes de entrar a la teoría de los pasos 6 al 8, resolvamos la duda estratégica sobre cambiar la definición de producto rezagado de **90 días (1 trimestre)** a **120 días (1 cuatrimestre)**.

### 1. ¿Qué pasa en los datos si cambiamos de 90 a 120 días?

Recordemos que nuestra regla matemática de rezago (`STEP-04`, archivo `src/03_articulos_rezago.py`) evalúa dos condiciones sobre los **2,711 artículos con existencia física en 2026**:
1. **Condición 1 (Inactividad Pura):** El artículo lleva $\ge X$ días sin facturarse.
2. **Condición 2 (Sobrestock / Baja Rotación):** El artículo lleva $\ge 30$ días sin venderse **Y** tiene stock acumulado para más de **12.14 meses** ($Q_{75}$).

Al simular el cambio de $X = 90$ a $X = 120$ días en tu base de datos real, ocurre lo siguiente:

| Indicador en el Catálogo Activo (`2,711` SKUs) | Con **90 días** (Actual) | Con **120 días** (Opción A: Cond. 1 $\ge 120\text{d}$) | Con **120 días** (Opción B: Cond. 1 $\ge 120\text{d}$ y Cond. 2 $\ge 60\text{d}$) |
| :--- | :---: | :---: | :---: |
| **Artículos que cumplen Condición 1** | `2,225` ($82.07\%$) | `2,170` ($80.04\%$) | `2,170` ($80.04\%$) |
| — *1a. Sin ninguna venta en 2021–2026* | `1,293` | `1,293` | `1,293` |
| — *1b. Con venta previa pero inactivos $\ge X$ días* | `932` | `877` (*55 SKUs menos*) | `877` |
| **Exclusivos por Condición 2 (Sobrestock)** | `171` | `218` (*absorbe 47 de los 55*) | `104` |
| **Total Artículos Rezagados (`rezagado = 1`)** | **`2,396` ($88.38\%$)** | **`2,388` ($88.09\%$)** | **`2,274` ($83.88\%$)** |
| **Total Rotación Activa (`rezagado = 0`)** | **`315` ($11.62\%$)** | **`323` ($11.91\%$)** | **`437` ($16.12\%$)** |
| **Concordancia vs. Conteo de Bodega (`549` SKUs)** | **`503 / 549` ($91.62\%$)** | **`503 / 549` ($91.62\%$)** | **`482 / 549` ($87.80\%$)** |

### 2. Ventajas y Desventajas de cada opción

```mermaid
flowchart LR
    subgraph Opcion90["Opción 1: Mantener 90 Días (Recomendada)"]
        A1["Estándar Contable Trimestral (Q1, Q2, Q3, Q4)"] --> A2["Simetría total con el Modelo ML (que predice a 90 días)"]
        A2 --> A3["91.62% de coincidencia con Bodega y 0 cambios en reportes"]
    end
    subgraph Opcion120["Opción 2: Cambiar a 120 Días"]
        B1["Más indulgente con productos de temporada"] --> B2["Si tu asesora empresarial siente que 3 meses es poco tiempo"]
        B2 --> B3["Cambian solo 8 artículos (o 122 en Opción B)"]
    end
```

#### ✅ ¿Por qué **90 días** es la opción más sólida técnica y académicamente (Recomendada)?
1. **Simetría Matemática con el Modelo (`STEP-07` y `STEP-08`):** Todo tu sistema predictivo está construido en **ventanas trimestrales de 90 días**:
   - Las variables dinámicas miden `compras_linea_90d` y `facturas_cliente_90d`.
   - El corte de entrenamiento a prueba es exactamente de **90 días** (`12 de abril` $\rightarrow$ `11 de julio` $\rightarrow$ `9 de octubre`).
   - La variable objetivo que predice el Random Forest es `compro_90d` (probabilidad de compra en los próximos **90 días**).
   - Si un sinodal en tu defensa te pregunta: *"¿Por qué definiste rezago a los 90 días y predices a 90 días?"*, tu respuesta es impecable: **porque el ciclo operativo y contable estándar B2B es el trimestre (90 días)**.
2. **Estándar Financiero y Contable (NIF C-4 / Rotación Trimestral):** En contabilidad y administración de almacenes, los estados financieros intermedios y las provisiones de inventario lento se revisan por **trimestre (Q1, Q2, Q3, Q4 = 90 días)**.

#### 🔄 ¿En qué único caso te convendría cambiar a **120 días**?
- **Únicamente si tu asesora empresarial (Lic. Rosa María) te pide explícitamente:** *"Oye Roberto, en Vinilos tardamos 4 meses en resurtir contenedores importados, así que para nosotros algo no es rezagado hasta que cumple 120 días"*.
- Si ella te dice eso, cambiarlo nos toma **1 minuto**, pero mientras no te lo pida, **mantener 90 días mantiene una coherencia matemática perfecta de principio a fin**.

---

## 📊 Parte 1: Profundización Teórica y Práctica del `STEP-06` (Análisis Exploratorio de Datos - EDA)

**Archivo de código:** [`src/05_eda_graficas.py`](file:///home/titorvc/.gemini/antigravity/scratch/Vinilos_Project/src/05_eda_graficas.py)

### 1.1 ¿Qué es realmente el EDA en Ciencia de Datos?
Muchos estudiantes creen que el EDA (*Exploratory Data Analysis*, formalizado por el matemático **John Tukey en 1977**) consiste simplemente en "hacer gráficas para rellenar el reporte". **Eso es falso.**

En ingeniería de Machine Learning, el EDA tiene **tres objetivos científicos**:
1. **Auditar la distribución estadística de los datos:** ¿Los datos siguen una campana normal (Gaussiana) o están fuertemente sesgados (*skewed*)?
2. **Detectar dinámicas temporales (Series de Tiempo):** ¿El negocio está creciendo, cayendo o tiene ciclos estacionales?
3. **Justificar las decisiones del modelo posterior:** Cada gráfica del `STEP-06` existe para demostrar **por qué** diseñamos el `STEP-07` y el `STEP-08` de esa manera.

---

### 1.2 Teoría detrás de la Figura 1: Series de Tiempo, Descomposición por Canal y Media Móvil (`eda_sales_trend.png`)

En esta gráfica analizamos los **$198,180,295.00\text{ MXN}$** vendidos a lo largo de **69 meses** (enero 2021 a octubre 2026).

#### A. ¿Qué es una Serie de Tiempo y por qué fluctúa?
Una serie de tiempo $Y_t$ (el ingreso del mes $t$) se compone teóricamente de tres elementos:
$$Y_t = T_t + S_t + \varepsilon_t$$
- **$T_t$ (Tendencia / *Trend*):** La dirección a largo plazo del negocio (por ejemplo, el crecimiento fuerte post-pandemia entre 2021 y 2023 y la estabilización en 2024–2026).
- **$S_t$ (Estacionalidad / *Seasonality*):** Patrones que se repiten cada año en los mismos meses (por ejemplo, en diciembre bajan las compras industriales por cierre fiscal y vacaciones; en verano suben por remodelaciones y rotulación comercial).
- **$\varepsilon_t$ (Ruido aleatorio / *Noise*):** Variaciones impredecibles de un mes específico (un pedido extraordinario o una semana con lluvias).

#### B. ¿Qué es la Media Móvil Simple de 3 meses ($\text{SMA}_3$) que graficamos con la línea roja?
Como el ruido mensual $\varepsilon_t$ hace que la gráfica suba y baje como "dientes de sierra", aplicamos un **filtro de suavizado** llamado **Media Móvil de orden $k=3$**:
$$\text{SMA}_3(t) = \frac{Y_t + Y_{t-1} + Y_{t-2}}{3}$$
- **¿Qué hace matemáticamente?** Atenúa las variaciones bruscas de un solo mes y revela la **tendencia estructural ($T_t$)** del trimestre.
- **¿Por qué separamos Facturas B2B ($89.25\%$) vs. Mostrador ($10.75\%$)?**
  - Porque en el Punto de Venta Mostrador casi todo se registra bajo la etiqueta genérica `VENTA PUBLICO`. No sabemos quién es la persona física.
  - En cambio, el **$89.25\%$ del dinero** entra por **Facturas B2B**, donde sí tenemos el nombre fiscal único de los **`1,360` clientes**. Esto demuestra estadísticamente que modelar a los clientes de Facturas cubre casi el $90\%$ de la economía de la empresa.

---

### 1.3 Teoría detrás de la Figura 2: Distribución de Pareto y Asimetría de Inventario (`eda_slow_moving_pareto.png`)

#### A. La Ley de Pareto (Principio 80/20) y las Distribuciones de Cola Larga (*Long-Tail*)
En la naturaleza (estatura de las personas, errores de medición), los datos siguen una **Distribución Normal** (campana simétrica donde la mayoría está cerca del promedio).
Sin embargo, en economía y comercio (ventas por artículo, riqueza, inventario estancado), los datos siguen una **Distribución de Pareto (Ley de Potencias / *Power Law*)**:
- Un porcentaje muy pequeño de artículos genera la inmensa mayoría de las ventas (**productos estrella / Clase A**).
- Una "cola larga" (*long tail*) de miles de artículos tiene ventas esporádicas o nulas (**productos Clase C / Rezagados**).

#### B. ¿Por qué en `03_articulos_rezago.py` usamos la Mediana y el Percentil 75 ($Q_{75}$) en lugar del Promedio (Media)?
Mira este ejemplo numérico sencillo para entender por qué el **promedio aritmético ($\mu$)** falla en inventarios:
- Imagina 5 productos cuyos meses de cobertura son: `1 mes`, `2 meses`, `3 meses`, `4 meses` y un producto estancado con `500 meses`.
- Si calculas el **promedio**, te da: $(1+2+3+4+500)/5 = \mathbf{102\text{ meses}}$. ¡El promedio está completamente distorsionado por un solo valor extremo (*outlier*)!
- En cambio, si ordenas los datos y tomas la **Mediana ($Q_{50}$, el valor de en medio)**, te da **`3 meses`**.
- **Los Cuantiles o Percentiles ($Q_{50}, Q_{75}$):** Son **estadísticos robustos** (no se dejan engañar por valores extremos).
  - En nuestros datos reales, la **mediana ($Q_{50}$)** de cobertura de los artículos que sí se venden es de **$3.18\text{ meses}$**.
  - El **Percentil 75 ($Q_{75}$, tercer cuartil)** es **$12.14\text{ meses}$**. Esto significa que el $25\%$ más lento del catálogo tiene inventario acumulado para **más de un año completo** al ritmo actual de ventas.

---

### 1.4 Teoría detrás de la Figura 3: Validación Empírica vs. Verdad de Campo (`eda_warehouse_validation.png`)

En Machine Learning, cuando creas una regla de etiquetado (en nuestro caso, definir qué es "rezagado"), necesitas validarla contra una **referencia externa independiente (*Ground Truth* o Verdad de Campo)**.
- El personal de bodega hizo un levantamiento físico en 10 archivos Excel (9 familias: *Dinoc, Fasara, Reflectivos, Cintas, Mantas, Dual Color, Enmascarar, Pizarrones, Colores Especiales*).
- De los **`549` códigos con existencia positiva** en esas 9 familias, nuestra fórmula matemática clasificó como rezagados a **`503` ($91.62\%$ de sensibilidad/concordancia)**.
- ¿Y qué pasó con los otros `46` códigos ($8.38\%$)? La gráfica demuestra que esos 46 códigos tuvieron ventas en los últimos 30 días y tienen cobertura menor a 6 meses. Es decir, el algoritmo no "falló", sino que **depuró el sesgo humano** (en bodega veían cajas de esa familia y asumieron que toda la familia estaba estancada, cuando 46 códigos sí se estaban vendiendo bien).

---

## 🧬 Parte 2: Profundización Teórica y Práctica del `STEP-07` (Ingeniería de Características y Partición Temporal)

**Archivo de código:** [`src/06_clientes_features.py`](file:///home/titorvc/.gemini/antigravity/scratch/Vinilos_Project/src/06_clientes_features.py)

### 2.1 ¿Qué es la Ingeniería de Características (*Feature Engineering*)?
Los algoritmos de Machine Learning (como Random Forest o Regresión Logística) **no saben leer tablas de facturas crudas**. No puedes meterle 130,275 filas de facturas directamente y pedirle que adivine el futuro.
La **Ingeniería de Características** es el arte y la ciencia de transformar eventos históricos crudos (fechas, montos, folios) en un **vector numérico de estado $\mathbf{x} = [x_1, x_2, \dots, x_{21}]$** que resuma toda la psicología y el comportamiento comercial de un cliente frente a una línea de producto en un instante del tiempo $T$.

---

### 2.2 El Problema de la Escasez (*Sparsity*) y la Agregación Jerárquica `(Cliente, Línea)`

#### ¿Por qué el modelo predice la Línea y no el SKU individual?
En los sistemas de recomendación existen dos niveles de granularidad:
1. **Nivel Artículo (`Cliente` $\times$ `SKU`):** Hay `1,360` clientes y `3,050` artículos $= 4,148,000$ combinaciones posibles. Pero por definición, un artículo **rezagado** casi no tiene ventas recientes (muchos llevan `1,293` días sin una sola factura). Si intentas entrenar un algoritmo para predecir si el cliente `C-0045` comprará el SKU `FW-641` que nadie ha comprado en 3 años, la columna objetivo $y$ tendría puros ceros (`0, 0, 0, 0...`). En álgebra y estadística, una matriz con más de $99.9\%$ de ceros se llama **matriz dispersa o escasa (*sparse matrix*)**, y ningún modelo supervisado puede aprender de cero ejemplos positivos.
2. **Nivel Línea (`Cliente` $\times$ `Línea`):** Agrupamos los `3,050` artículos en sus familias comerciales (ej. `DINOC`, `VINIL DE CORTE`, `LAMINA DE ACRILICO`, `CINTA DOBLE CARA`). A este nivel:
   - Un cliente que rotula camionetas o fabrica anuncios luminosos compra recurrentemente la **línea** `VINIL DE CORTE` o `LAMINA DE ACRILICO`, aunque cambie de color o grosor en cada proyecto.
   - Así obtenemos **`6,037` pares activos `(Cliente, Línea)`** con una tasa positiva sana del **$8.60\% - 8.84\%$** (`519` a `552` compras reales por trimestre), lo cual permite que el Random Forest aprenda con altísima precisión estadística.

---

### 2.3 Anatomía Matemática de las 21 Variables Predictoras (`FEATURE_COLS`)

Para cualquier fecha de corte $T$ (por ejemplo, $T_{\text{train}} = \text{12 de abril de 2026}$), filtramos únicamente las facturas ocurridas en $t \le T$ y construimos 3 familias de variables:

#### Familia 1: El Modelo RFM Global del Cliente (9 variables)
Originado en el marketing cuantitativo directo (Cullinan, 1977; Fader et al., 2005), el modelo **RFM** sostiene que el valor futuro de un cliente está gobernado por tres fuerzas:
1. **Recencia ($R$ — `recencia_cliente_dias`):**
   $$R_c(T) = T - \max_{i \in \mathcal{F}_c(T)} (t_i)$$
   Días transcurridos desde la última factura del cliente $c$ hasta el día de corte $T$. **Intuición:** Un cliente que compró hace 5 días está "caliente" y operando; uno que lleva 900 días sin comprar probablemente cerró su negocio o se fue con la competencia.
2. **Frecuencia ($F$ — `frecuencia_cliente_facturas`):** Número total de facturas distintas pagadas por el cliente $c$ hasta $T$. Mide la **lealtad transaccional**.
3. **Valor Monetario ($M$ — `monto_cliente_total` y `ticket_promedio_cliente`):**
   $$\text{Ticket Promedio}_c(T) = \frac{\sum \text{Importe Neto}_c(T)}{F_c(T)}$$
   Distingue entre un taller pequeño que compra $\$500\text{ MXN}$ por visita y una constructora que factura $\$45,000\text{ MXN}$ por pedido.
4. **Antigüedad (`antiguedad_cliente_dias`):** $T - \min(t_i)$. Cuántos días lleva siendo cliente de Vinilos desde su primera compra.
5. **Amplitud de Canasta (`lineas_distintas_cliente`):** Cuántas líneas diferentes ha comprado históricamente (mide su apertura a comprar distintos tipos de materiales).
6. **Velocidad Reciente (`facturas_cliente_90d`, `facturas_cliente_180d`, `monto_cliente_90d`):**
   - *¿Por qué no basta con la frecuencia histórica total?* Imagina un cliente que compró 100 facturas en 2021 y 2022, pero en 2025 y 2026 compró `0`. Su frecuencia total es altísima (`100`), pero su `facturas_cliente_90d` es `0`. Al darle al modelo tanto la historia acumulada como la ventana reciente de 90 y 180 días, el árbol detecta de inmediato si un cliente está **acelerando** o **frenando** sus compras.

#### Familia 2: Afinidad y Ritmo Cliente–Línea (10 variables)
Aquí medimos la relación específica entre el cliente $c$ y la línea $l$:
1. **Recencia en la Línea (`dias_ultima_compra_linea`):** $T - t_{\text{última}(c,l)}$. Resultó ser la **variable #1 más importante del modelo ($17.8\%$ de importancia Gini)**.
2. **Volumen Histórico en la Línea (`frecuencia_linea_facturas`, `unidades_linea_total`, `monto_linea_total`).**
3. **Participación de Bolsillo / Afinidad Relativa (`afinidad_monto_pct` y `afinidad_facturas_pct`):**
   $$\text{Afinidad Monto}_{c,l} = \frac{\text{Monto gastado por } c \text{ en la línea } l}{\text{Monto total gastado por } c \text{ en toda la tienda}} \in [0, 1]$$
   - **Ejemplo práctico:** Dos clientes han gastado $\$20,000\text{ MXN}$ en `VINIL DE CORTE`. Pero para el Cliente A eso representa el **$95\%$ de todas sus compras** (es un rotulista dedicado), mientras que para el Cliente B representa solo el **$2\%$** (fue un encargo aislado). La variable `afinidad_monto_pct` le revela al modelo para quién esa línea es **vital**.
4. **El Ciclo Inter-Compra (`ciclo_promedio_linea_dias`):**
   $$\text{Ciclo}_{c,l} = \begin{cases} \dfrac{t_{\text{última}(c,l)} - t_{\text{primera}(c,l)}}{F_{c,l} - 1} & \text{si } F_{c,l} > 1 \\[8pt] \max(30,\; T - t_{\text{primera}(c,l)}) & \text{si } F_{c,l} = 1 \end{cases}$$
   - **Intuición matemática:** Es el tiempo promedio entre pedido y pedido. Cuando los árboles del Random Forest combinan `ciclo_promedio_linea_dias` ($12.1\%$ de importancia) con `dias_ultima_compra_linea` ($17.8\%$), aprenden a detectar el **punto exacto de reabastecimiento** de cada cliente.
5. **Inercia Multi-Horizonte en la Línea (`compras_linea_90d`, `compras_linea_180d`, `compras_linea_365d`):** Cuántas facturas de esa línea ha comprado en los últimos 3, 6 y 12 meses.

#### Familia 3: Gravedad o Popularidad de la Línea (2 variables)
- `popularidad_linea_clientes` (cuántos clientes distintos en toda la empresa han comprado esa línea hasta $T$) y `popularidad_linea_facturas_90d` (cuántas facturas tuvo esa línea en toda la empresa en los últimos 90 días).
- **¿Por qué sirven?** Porque hay líneas de alta demanda estacional o alta tracción comercial donde la probabilidad base de recompra es naturalmente mayor que en líneas de nicho extremo.

---

### 2.4 ¿Qué es la Fuga de Datos (*Data Leakage*) y por qué la Validación *Out-of-Time* es la única correcta aquí?

Este es uno de los conceptos que **más impresionan a los sinodales de Ciencia de Datos** cuando lo explicas bien.

#### ❌ El error común: `train_test_split` aleatorio
En cursos básicos de programación se enseña a tomar una tabla y partirla al azar: 80% entrenamiento y 20% prueba (`train_test_split(X, y, test_size=0.2)`).
Si hiciéramos eso en una base de datos transaccional que va de 2021 a 2026, cometeríamos **dos errores fatales de Fuga de Datos (*Data Leakage*)**:
1. **Fuga en las variables ($X$):** Si calculas el `monto_cliente_total` sumando hasta octubre de 2026, las variables $X$ ya contienen información de compras que ocurrieron en el futuro.
2. **Fuga temporal entre filas:** Estarías entrenando al modelo con compras de **septiembre de 2026** para "predecir" compras que ocurrieron en **mayo de 2026** (usando el futuro para adivinar el pasado).

#### ✅ Nuestra solución: Partición Cronológica Estricta (*Out-of-Time Validation*)

```mermaid
flowchart LR
    H1["Historia: Ene 2021 – 12 Abr 2026\n(Cálculo de X_train: 21 variables)"] --> Y1["Ventana Objetivo Train:\n13 Abr – 11 Jul 2026 (90d)\n¿Compró? y_train (0 o 1)"]
    Y1 --> H2["Historia: Ene 2021 – 11 Jul 2026\n(Cálculo de X_test: 21 variables)"]
    H2 --> Y2["Examen Final Out-of-Time:\n12 Jul – 09 Oct 2026 (90d)\n¿Compró? y_test (0 o 1)"]
    Y2 --> H3["Historia Completa al 09 Oct 2026\n(Cálculo de X_prod: 21 variables)"]
    H3 --> Y3["Predicción Futura Real:\nOct 2026 – Ene 2027 (90d)\nScore de Producción"]
```

- En `train` ($T_{\text{train}} = \text{2026-04-12}$), el código filtra `hist = vta[vta["fecha"] <= "2026-04-12"]`. Para esa función, **todo lo ocurrido después del 12 de abril no existe**. Luego observa quién compró entre el **13 de abril y el 11 de julio** para ponerle etiqueta `y = 1` o `y = 0`.
- En `test` ($T_{\text{test}} = \text{2026-07-11}$), el modelo se enfrenta a una ventana temporal completamente futura (**12 de julio al 9 de octubre de 2026**). Por eso las métricas que reportamos son **100% honestas y libres de fuga de datos**.

---

## 🌲 Parte 3: Profundización Teórica y Práctica del `STEP-08` (Random Forest, Baselines y Evaluación)

**Archivo de código:** [`src/07_modelo_random_forest.py`](file:///home/titorvc/.gemini/antigravity/scratch/Vinilos_Project/src/07_modelo_random_forest.py)

Para defender el `STEP-08` como un experto, entendamos desde la base cómo funciona un árbol de decisión, qué es la Impureza de Gini, cómo nace un Bosque Aleatorio (*Random Forest*), cómo funcionan los pesos balanceados y qué mide cada curva.

---

### 3.1 De un Árbol de Decisión a un Bosque Aleatorio (*Random Forest*)

#### A. ¿Cómo aprende un Árbol de Decisión? (El criterio de Impureza de Gini)
Un árbol de decisión (algoritmo **CART**, *Classification and Regression Trees*, Breiman et al., 1984) busca dividir los datos haciendo preguntas binarias de tipo:
> *"¿`dias_ultima_compra_linea` $\le 65.5$?"* $\rightarrow$ Sí (rama izquierda) / No (rama derecha).

Pero, **¿cómo sabe la computadora qué variable elegir y en qué número exacto cortar?**
Usa una fórmula matemática llamada **Impureza de Gini ($G$)**.
Imagina una caja (un nodo del árbol $m$) con clientes donde una proporción $p_1$ sí compró ($y=1$) y una proporción $p_0 = 1 - p_1$ no compró ($y=0$). La impureza de Gini de esa caja es:
$$G(m) = 1 - \left(p_0^2 + p_1^2\right) = 2 p_1 (1 - p_1)$$
- **Caso 1 (Nodo Puro, $G = 0$):** Si en esa caja el $100\%$ compró ($p_1 = 1, p_0 = 0$), entonces $G = 1 - (0^2 + 1^2) = \mathbf{0}$. No hay ninguna duda ni mezcla.
- **Caso 2 (Máxima Impureza / Caos total, $G = 0.50$):** Si en la caja hay mitad compradores y mitad no-compradores ($p_1 = 0.5, p_0 = 0.5$), entonces $G = 1 - (0.25 + 0.25) = \mathbf{0.50}$.
- **¿Qué hace el árbol en cada paso?** Prueba todas las variables y puntos de corte posibles y elige **aquella pregunta que logre la mayor reducción en la Impureza de Gini ($\Delta G$)** al separar los datos en dos hijos (izquierdo y derecho).
- **¿Qué es la "Importancia de Variables de Gini" (*Feature Importance*) que graficamos en el Panel (c)?** Es simplemente la suma de **cuánta Impureza de Gini logró reducir cada variable** a lo largo de todos los cortes de los 500 árboles, expresada en porcentaje (de modo que las 21 variables suman $100\%$). Por eso sabemos que `dias_ultima_compra_linea` aporta el **$17.8\%$** de todo el poder de decisión del bosque.

#### B. El Problema de un solo Árbol y la Solución de Breiman (2001): *Bagging + Subespacios Aleatorios*
Un solo árbol de decisión profundo tiene un gran defecto: tiene **alta varianza** (es muy inestable y tiende a memorizar el ruido del conjunto de entrenamiento, lo que llamamos *overfitting*).
En 2001, **Leo Breiman** creó el algoritmo **Random Forest** combinando dos ideas brillantes:
1. **Bootstrap Aggregating (*Bagging*):** En lugar de entrenar un solo árbol, creamos $B = 500$ árboles. Para entrenar cada árbol $b$, tomamos una **muestra aleatoria con reemplazo (*bootstrap sample*)** de los datos de entrenamiento.
2. **Aleatoriedad en las Variables (`max_features = "sqrt"`):** En cada nodo donde el árbol va a buscar la mejor pregunta, **no le permitimos ver las 21 variables**, sino que sorteamos al azar solo $\lfloor\sqrt{21}\rfloor = 4$ variables candidatas.
   - *¿Por qué hacemos esto?* Si las 21 variables estuvieran disponibles siempre, los 500 árboles elegirían siempre la misma variable #1 (`dias_ultima_compra_linea`) en la raíz y serían 500 árboles casi idénticos (correlacionados). Al obligarlos a elegir entre subconjuntos de 4 variables al azar, cada árbol descubre combinaciones distintas (por ejemplo, un árbol descubre el patrón de `ciclo_promedio` + `afinidad_monto`, otro descubre `compras_180d` + `ticket_promedio`).
3. **Promediado de Probabilidades (Votación Suave / *Soft Voting*):**
   Para predecir la probabilidad de que el cliente $c$ compre la línea $l$, cada árbol $b$ emite su probabilidad $\hat{p}_b(\mathbf{x}_{c,l})$ y el bosque calcula el promedio exacto de los 500 árboles:
   $$\hat{P}(y_{c,l} = 1 \mid \mathbf{x}_{c,l}) = \frac{1}{500} \sum_{b=1}^{500} \hat{p}_b(\mathbf{x}_{c,l})$$
   Por la Ley de los Grandes Números, al promediar 500 árboles descorrelacionados, **los errores individuales se cancelan entre sí** y la varianza se desploma sin perder precisión.

---

### 3.2 El Problema del Desbalance de Clases y el Aprendizaje Sensible al Costo (`class_weight="balanced_subsample"`)

En nuestro conjunto de entrenamiento (`6,037` pares):
- **`519` pares** son compras reales ($y=1 \rightarrow \mathbf{8.60\%}$).
- **`5,518` pares** son no-compras ($y=0 \rightarrow \mathbf{91.40\%}$).

Si entrenas un modelo estándar sin pesos, el modelo nota que diciendo *"nadie va a comprar nada"* acierta el $91.40\%$ de las veces, pero **no sirve para nada comercialmente**.
Para corregirlo sin inventar datos artificiales (como SMOTE, que puede meter ruido sintético en variables financieras), usamos **Aprendizaje Sensible al Costo (*Cost-Sensitive Learning*)** mediante `class_weight="balanced_subsample"`.

#### ¿Cuál es la fórmula exacta del peso $w_k$?
Para cada clase $k \in \{0, 1\}$ en la muestra de cada árbol, `scikit-learn` asigna un peso inversamente proporcional a su frecuencia:
$$w_k = \frac{N}{2 \cdot N_k}$$
Sustituyendo nuestros números reales de entrenamiento ($N = 6,037$, $N_1 = 519$, $N_0 = 5,518$):
- Peso para la clase positiva ($y=1$):
  $$w_1 = \frac{6,037}{2 \times 519} = \mathbf{5.816}$$
- Peso para la clase negativa ($y=0$):
  $$w_0 = \frac{6,037}{2 \times 5,518} = \mathbf{0.547}$$
- **Razón de castigo ($w_1 / w_0$):** $5.816 / 0.547 = \mathbf{10.63\times}$.
- **Significado práctico:** Al calcular la Impureza de Gini en cada nodo y las probabilidades en las hojas, **cada comprador real ($y=1$) vale por 10.63 clientes inactivos**, obligando al bosque a encontrar con lupa a todos los compradores verdaderos.

---

### 3.3 ¿Con quién compitió el Random Forest? Los 2 Modelos Base (*Baselines*)

En Ciencia de Datos rigurosa, nunca presentas un modelo complejo sin demostrar que supera a alternativas más simples. Por eso en [`07_modelo_random_forest.py`](file:///home/titorvc/.gemini/antigravity/scratch/Vinilos_Project/src/07_modelo_random_forest.py#L173-L212) pusimos a competir 3 enfoques:

1. **Baseline 1 — Regla Heurística de Recencia:**
   $$S_{\text{heur}}(c, l) = \frac{1}{1 + \frac{\text{dias\_ultima\_compra\_linea}}{90}}$$
   Simula lo que haría un vendedor humano sin IA: ordenar la lista empezando por quien compró hace menos días.
2. **Baseline 2 — Regresión Logística Balanceada con Regularización $L_2$ (`C=0.1`):**
   - **¿Cómo funciona la Regresión Logística?** Es un modelo lineal que multiplica cada variable estandarizada $z_j$ por un peso $\beta_j$, los suma y los pasa por la **función sigmoide (logística)** para convertir el resultado en una probabilidad entre $0$ y $1$:
     $$P(y=1 \mid \mathbf{z}) = \sigma(\beta_0 + \beta_1 z_1 + \dots + \beta_{21} z_{21}) = \frac{1}{1 + e^{-(\beta_0 + \mathbf{\beta}^\top \mathbf{z})}}$$
   - **Detalle técnico vital (Cero Fuga en el Escalador):** La Regresión Logística requiere que todas las variables estén en la misma escala (`StandardScaler`: restar la media $\mu$ y dividir entre la desviación estándar $\sigma$). En nuestro código usamos un `Pipeline` donde el `StandardScaler` se ajusta **exclusivamente con `X_train`** (`lr_pipe.fit(X_train, y_train)`), jamás viendo `X_test`.
3. **Modelo Principal — Random Forest Sensible al Costo (`500` árboles, `max_depth=8`, `min_samples_leaf=10`).**

---

### 3.4 Guía Maestra para Interpretar Todas las Métricas del `STEP-08`

Cuando el modelo emite una probabilidad $\hat{p} \in [0, 1]$ para los **`6,247` casos del examen `test`**, lo evaluamos de dos formas: **por umbral de clasificación ($\tau = 0.50$)** y **por calidad de ordenamiento/ranking (curvas y Top-$K$)**.

#### A. La Matriz de Confusión (en $\tau = 0.50$)
Cuando decimos: *"Si $\hat{p} \ge 0.50$ predecimos que SÍ comprará ($\hat{y}=1$), si no, que NO comprará ($\hat{y}=0$)"*, aparecen 4 cuadrantes:

| Realidad \ Predicción del Modelo | Predice que NO compra ($\hat{y}=0$) | Predice que SÍ compra ($\hat{y}=1$) |
| :--- | :---: | :---: |
| **En realidad NO compró ($y=0$: `5,695` casos)** | **Verdadero Negativo (`TN`)**<br>RF: **`5,115`** \| LR: `4,602` | **Falso Positivo (`FP` - Falsa Alarma)**<br>RF: **`580`** \| LR: `1,093` |
| **En realidad SÍ compró ($y=1$: `552` casos)** | **Falso Negativo (`FN` - Venta Perdida)**<br>RF: **`195`** \| LR: `101` | **Verdadero Positivo (`TP` - Acierto Real)**<br>RF: **`357`** \| LR: `451` |

De estos 4 números nacen todas las métricas puntuales:
1. **Precisión (*Precision* / Valor Predictivo Positivo):**
   $$\text{Precision} = \frac{\text{TP}}{\text{TP} + \text{FP}} = \frac{357}{357 + 580} = \mathbf{38.10\%} \quad (\text{vs. } 29.21\% \text{ en Regresión Logística})$$
   *Pregunta que responde:* "De todos los clientes que el modelo marcó con alerta de compra, ¿qué porcentaje realmente compró?".
2. **Exhaustividad (*Recall* / Sensibilidad / *True Positive Rate*):**
   $$\text{Recall (TPR)} = \frac{\text{TP}}{\text{TP} + \text{FN}} = \frac{357}{357 + 195} = \mathbf{64.67\%}$$
   *Pregunta que responde:* "De las 552 compras que realmente ocurrieron en ese trimestre, ¿qué porcentaje logró capturar el modelo?".
3. **Puntaje $F_1$ ($F_1\text{-Score}$):**
   $$F_1 = 2 \cdot \frac{\text{Precision} \times \text{Recall}}{\text{Precision} + \text{Recall}} = \mathbf{0.4716} \quad (\text{vs. } 0.3863 \text{ en Regresión Logística})$$
   Es la **media armónica** entre Precisión y Recall. ¿Por qué media armónica y no promedio normal? Porque la media armónica castiga severamente a los modelos extremos (como la Regresión Logística, que infló su Recall a costa de disparar `1,093` falsas alarmas `FP`). Al bajar los Falsos Positivos de `1,093` a **`580` ($-46.9\%$)**, el Random Forest logró un $F_1$ muy superior ($0.4716$).

#### B. Curva ROC y $\text{ROC-AUC} = 0.8818$ (Panel a de la Figura 4)
- La curva **ROC** (*Receiver Operating Characteristic*) grafica en el eje vertical la tasa de aciertos positivos ($\text{TPR} = \text{Recall}$) y en el eje horizontal la tasa de falsas alarmas ($\text{FPR} = \frac{\text{FP}}{\text{FP} + \text{TN}}$) para **todos los umbrales posibles de $0.00$ a $1.00$**.
- El área bajo esa curva ($\text{ROC-AUC}$) mide la **capacidad global de discriminación**:
  - $0.5000 =$ Lanzar una moneda al aire (línea diagonal punteada).
  - $\mathbf{0.8818} =$ Nuestro Random Forest (con intervalo de confianza al 95% por *bootstrap* de $[0.8691, 0.8950]$).
  - $1.0000 =$ Oráculo perfecto.

#### C. Curva Precision–Recall y $\text{PR-AUC} = 0.4982$ (Panel b de la Figura 4)
- **¿Por qué incluimos PR-AUC además de ROC-AUC?**
  En problemas desbalanceados (donde el $91.16\%$ son negativos `TN`), la tasa de falsos positivos $\text{FPR} = \frac{\text{FP}}{\text{FP} + \text{TN}}$ tiene un denominador enorme (`5,695`), por lo que parece pequeña aunque haya muchos `FP`.
- En cambio, la curva **Precision–Recall** no usa `TN` en ningún lado: enfrenta directamente **Precisión vs. Recall**.
- En esta gráfica, el azar puro no es $0.50$, sino la **tasa base positiva ($8.84\%$ o $0.0884$)** marcada con la línea roja horizontal. Nuestro Random Forest alcanzó un **$\text{PR-AUC} = \mathbf{0.4982}$**, superando en **$5.6\times$** el azar y venciendo tanto a la Regresión Logística ($0.4832$) como a la Heurística de Recencia ($0.3388$).

#### D. $\text{Precision@K}$: La Métrica Operativa de Ventas ($\text{P@50} = 80.0\%$)
En la vida real, el equipo de ventas de Vinilos usa una lista priorizada (el **ranking de mayor a menor probabilidad**):
$$\text{Precision@}K = \frac{1}{K} \sum_{r=1}^{K} y_{(r)}$$
donde $y_{(r)}$ es el resultado real del par colocado en el lugar $r$ del ranking del modelo.
- **En el Top 50 ($\text{P@50}$):** De las primeras 50 recomendaciones del Random Forest, **40 clientes compraron efectivamente esa línea en ese trimestre ($80.0\%$)**, frente a solo 23 aciertos ($46.0\%$) usando la regla tradicional de recencia.
- **En el Top 100 ($\text{P@100}$):** **72 aciertos reales de 100 ($72.0\%$)** vs. 49 de la regla de recencia ($49.0\%$).

#### E. ¿Qué es el Intervalo de Confianza por *Bootstrap* (`400` réplicas) que programamos en `07_modelo_random_forest.py`?
En la línea 105 de [`07_modelo_random_forest.py`](file:///home/titorvc/.gemini/antigravity/scratch/Vinilos_Project/src/07_modelo_random_forest.py#L105-L120) programamos la función `bootstrap_ci`.
- **¿Para qué sirve?** Un científico de datos no solo reporta un número fijo ($\text{ROC-AUC} = 0.8818$), sino el **margen de incertidumbre estadística** al 95% de confianza: $[0.8691, 0.8950]$.
- **¿Cómo funciona?** Toma los `6,247` resultados de prueba y realiza **400 sorteos con reemplazo** (creando 400 conjuntos de prueba simulados de tamaño `6,247`), calcula el AUC en cada uno y extrae el percentil $2.5\%$ y el percentil $97.5\%$. Así demostramos que, incluso en el peor escenario estadístico ($0.8691$), el modelo sigue estando muy por encima de la regla heurística ($0.8226$).

#### F. Evaluación por Subpoblación (*Slice Analysis*): ¿Funciona igual de bien en las líneas rezagadas de Bodega?
Un sinodal agudo podría preguntarte: *"Oye, tu modelo tiene $\text{ROC-AUC} = 0.8818$ en todo el catálogo, ¿pero qué tal si solo acierta en las líneas rápidas y falla en las familias rezagadas de bodega?"*.
Por eso en las líneas 214–239 de [`07_modelo_random_forest.py`](file:///home/titorvc/.gemini/antigravity/scratch/Vinilos_Project/src/07_modelo_random_forest.py#L214-L239) separamos el examen en dos rebanadas (*slices*):
1. **Las 26 líneas que contienen los productos auditados por bodega (`2,380` pares):** El Random Forest alcanzó un **$\text{ROC-AUC} = \mathbf{0.8920}$** (¡aún más alto que el promedio general!) y un **$\text{Precision@50} = \mathbf{76.0\%}$**.
2. **Las otras 56 líneas del catálogo (`3,867` pares):** Alcanzó un **$\text{ROC-AUC} = \mathbf{0.8758}$** y **$\text{Precision@50} = \mathbf{78.0\%}$**.
- **Conclusión blindada:** El modelo mantiene un desempeño sobresaliente ($\approx 0.89$ AUC) específicamente sobre el inventario rezagado que la empresa necesita liquidar.
