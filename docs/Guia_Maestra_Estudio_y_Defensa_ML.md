# Guía Maestra de Estudio, Fundamentación Técnica y Curso Intensivo de Machine Learning
**Proyecto de Estadía TSU en Ciencia de Datos (UPY)**  
**Título:** *Optimización de Inventario y Automatización de Estrategias de Venta mediante Ingeniería de Datos e Inteligencia Artificial*  
**Autor:** Roberto Vargas Cervera  
**Asesora Empresarial:** Rosa María Reyes Gómez (*Vinilos Vidrio y Aluminio S.A. de C.V.*)  
**Asesora Universitaria:** Zazil Várguez (*Universidad Politécnica de Yucatán*)

---

> [!IMPORTANT]
> **Propósito de este documento:** Esta guía fue diseñada específicamente para ti. Su objetivo es que comprendas al 100% **qué se hizo, cómo se hizo y por qué se hizo así** en cada etapa del proyecto, y que domines los conceptos de **Machine Learning (Aprendizaje Automático)** desde cero para defender tu proyecto con total seguridad ante tu asesora universitaria (enfoque matemático/metodológico) y tu asesora empresarial (enfoque comercial/financiero).

---

## Parte 1. El Mapa General del Proyecto (El "Gran Porqué")

Antes de ver código o fórmulas, entiende la historia completa de tu proyecto en **tres actos**:

```mermaid
flowchart LR
    A["Acto 1: Ingeniería de Datos\n(Pasos 0 al 3)\nConvertir reportes humanos\nde MicroSIP en tablas limpias"] --> B["Acto 2: Diagnóstico de Inventario\n(Pasos 4 al 6)\nDetectar qué mercancía está\nrezagada y validarlo con Bodega"]
    B --> C["Acto 3: Inteligencia Artificial\n(Pasos 7 y 8)\nPredecir con Random Forest\nqué cliente comprará qué línea"]
```

1. **El Problema de la Empresa:** *Vinilos Vidrio y Aluminio S.A. de C.V.* usa el sistema ERP **MicroSIP**. Entre 2021 y octubre de 2026 facturó **$68,378,224.28 MXN**, pero acumula miles de productos en almacén que no rotan (capital congelado y espacio ocupado). Cuando quieren hacer promociones para sacar esa mercancía, no saben a qué cliente ofrecerle qué producto de forma científica.
2. **La Barrera Técnica (Ingeniería de Datos):** Los archivos Excel que exporta MicroSIP **no son bases de datos**; son reportes diseñados para imprimirse en papel (tienen encabezados de empresa repetidos, facturas mezcladas con sus artículos abajo, renglones que dicen `"Cancelado"`, subtotales intermedios). Si metes esos Excel directo a Python o a un modelo de IA, todo falla o da números falsos.
3. **La Solución en Dos Motores:**
   - **Motor 1 (Regla Matemática de Rezago — Pasos 4 y 5):** Audita los `3,050` artículos del catálogo y clasifica cuáles están **rezagados** (`2,396` artículos = `88.38%` de los productos con existencia en 2026) frente a los que sí rotan (`315` artículos = `11.62%`, que generan el `67.79%` del dinero).
   - **Motor 2 (Modelo Predictivo Random Forest — Pasos 7 y 8):** Analiza el historial de los `1,360` clientes empresariales (B2B) y calcula la **probabilidad exacta** de que un cliente $c$ compre una línea de producto $l$ en los próximos 90 días, logrando un **80% de acierto en el Top 50 de recomendaciones**.

---

## Parte 2. Fundamentación Paso por Paso (`STEP-00` a `STEP-08`)

Aquí tienes la explicación detallada de qué hace cada script, qué problema resolvió y por qué se tomó cada decisión.

---

### `STEP-00` y `STEP-01`: Recuperación e Inspección Estructural (`src/00_inspeccion.py`)

* **¿Qué teníamos?** 18 archivos Excel crudos (`.xlsx`) exportados de MicroSIP en la carpeta `data/raw/`.
* **¿Qué problema técnico había?**
  1. Varios archivos (como `DIARIO VENTAS.xlsx`, con `145,519` filas) son pesados y tienen estilos XML antiguos de MicroSIP. La librería tradicional `openpyxl` es lenta en Python para esto.
  2. No todos los 18 archivos tienen la misma estructura.
* **¿Cómo se resolvió y por qué?**
  - Usamos el motor **`python-calamine`** (escrito en lenguaje Rust), que lee archivos `.xlsx` hasta 10 veces más rápido que `openpyxl` sin consumir memoria extra.
  - Programamos [00_inspeccion.py](file:///home/titorvc/.gemini/antigravity/scratch/Vinilos_Project/src/00_inspeccion.py) para escanear automáticamente las dimensiones y primeros renglones de los 18 archivos sin modificarlos jamás (**Regla de oro de Ciencia de Datos:** *los datos crudos `data/raw/` son inmutables; nunca se sobreescriben*).
* **¿Qué descubrimos?** Que los 18 archivos se dividen en **4 familias estructurales**:
  1. **Diario de Ventas a 2 niveles (`DIARIO VENTAS.xlsx`):** `145,519` filas donde se alternan encabezados de factura y renglones de artículos.
  2. **Cortes Anuales de Inventario (`INVENTARIO 2021` a `2026`):** 6 archivos (`15,180` filas en total) con la foto del stock físico cada año.
  3. **Ventas Acumuladas Mostrador (`VENTAS MOSTRADOR.xlsx`):** `25,650` filas agrupadas por `Cliente -> Artículos acumulados`.
  4. **10 Reportes Focalizados de Bodega (`IMPRIMAX`, `LONAS IMP`, `SIGNX`, `PLANCHAS`, etc.):** Reportes que el jefe de almacén sacó manualmente sobre familias que él sospechaba que estaban estancadas.

---

### `STEP-02`: Aplanado y Limpieza Contable de Ventas (`src/01_ventas_limpieza.py`)

* **¿Qué hace este paso?** Convierte el reporte jerárquico `DIARIO VENTAS.xlsx` (`145,519` filas desordenadas) en una tabla plana perfecta (`ventas_limpias.csv` con `47,678` renglones de artículos vendidos).
* **¿Por qué era difícil? (El formato de MicroSIP):**
  En `DIARIO VENTAS.xlsx`, una factura se ve así en las filas del Excel:
  - **Fila 100 (Encabezado de factura):** Columna A = `2021-01-04`, Columna B = `FEC0006045`, Columna C = `915` (ID cliente), Columna D = `NOMBRE DEL CLIENTE`, Columna E = `$1,500.00` (Total factura).
  - **Fila 101 (Si está cancelada):** Columna A = `"Cancelado"`.
  - **Fila 102 (Artículo 1 vendido en esa factura):** Columna B = `5` (unidades), Columna C = `VINIL BLANCO...`, Columna F = `$1,293.10` (venta neta sin IVA).
  - **Fila 103 (Artículo 2 vendido en esa factura):** ...
* **¿Cómo funciona el algoritmo que usamos? (Máquina de Estados con *Forward-Fill*):**
  1. **Detección vectorial de canceladas (`shift(-1)`):** Antes de extraer artículos, revisamos si la fila inmediatamente inferior (`fila + 1`) al encabezado de una factura tenía la palabra `"Cancelado"` en la primera columna. Descubrimos **`568` facturas canceladas** (que contenían `903` renglones de artículos por `$2,367,273.93 MXN`). Si no las hubiéramos filtrado, habríamos inflado las ventas en más de 2.3 millones de pesos con ventas que nunca existieron.
  2. **Propagación hacia abajo (*Forward-Fill*):** Cada vez que el script lee un encabezado de factura activa, "guarda en memoria" la fecha, el folio y el cliente, y se los pega a todos los artículos que aparecen debajo hasta que empieza la siguiente factura.
* **¿Cómo sabemos que quedó 100% exacto? (Conciliación Contable):**
  Al final de `DIARIO VENTAS.xlsx` (fila `145,514`), MicroSIP imprime su propio gran total contable: **`$68,378,224.28 MXN`**. Al sumar las `26,761` facturas activas que nuestro script dejó en `ventas_limpias.csv`, la suma dio **`$68,378,224.28 MXN`**. Diferencia: **`$0.00` (cero centavos de error)**.

---

### `STEP-03`: Unificación de Inventarios 2021–2026 y Catálogo Maestro (`src/02_inventarios_unificacion.py`)

* **¿Qué hace este paso?** Une los 6 archivos anuales de inventario (`2021` a `2026`) en una sola serie de tiempo (`inventarios_2021_2026.csv` con `15,135` registros) y construye el catálogo maestro (`catalogo_articulos.csv` con `3,050` productos únicos organizados en `116` líneas de producto).
* **¿Qué problema oculto ("Caso Borde") encontramos y cómo lo resolvimos?**
  Cuando hicimos la primera prueba para extraer los productos de los archivos de inventario, nuestra suma difería del total de MicroSIP por exactamente **61 unidades** cada año. ¿Por qué?
  Al auditar fila por fila, descubrimos dos errores de captura humana en el ERP de la empresa:
  1. El artículo `DINOC FW-641 3M DE 1.22 MT` (`12` unidades) **no tenía clave de artículo** en la columna A (`NaN`).
  2. El artículo `IMP-ANT` (`ANTICIPO IMPRESION`, `49` unidades) **no tenía unidad de medida** en la columna H (`NaN`).
  - **Solución:** En lugar de exigir que las columnas A y H no estuvieran vacías, identificamos las filas de artículo por la presencia del nombre en la columna C y existencia numérica en la columna G, imputando la clave `'FW-641'` y la unidad `'S/U'` (Sin Unidad). Con eso, **los 6 años (`2021` a `2026`) cuadraron con `0.00000` de discrepancia** contra los totales de MicroSIP.
* **Cruce con Ventas:** En `DIARIO VENTAS.xlsx` solo viene el *nombre* del artículo, pero no su *clave* ni su *línea* (familia). Cruzamos el catálogo de inventario contra `ventas_limpias.csv` mediante el nombre normalizado y logramos vincular el **`98.88%` de todas las ventas (`47,143` de `47,678` renglones)** con su clave y línea de producto.

---

### `STEP-04`: Tabla Analítica de Artículos y Regla Matemática de Rezago (`src/03_articulos_rezago.py`)

* **¿Qué hace este paso?** Crea `articulos.csv` (`3,050` artículos $\times$ `24` columnas) y clasifica matemáticamente qué productos están sanos y cuáles están rezagados.
* **¿Cómo se diseñó la Regla Matemática de Rezago?**
  Para cada artículo $i$ que tiene existencia física hoy en almacén ($S_{i, 2026} > 0$, que son `2,711` artículos), calculamos tres indicadores clave al corte del `2026-10-09`:
  1. **Días sin venta ($\Delta d_i$):** Cuántos días han pasado desde la última vez que alguien compró ese artículo.
  2. **Velocidad mensual de venta ($\bar{v}_i$):** Promedio de unidades vendidas por mes durante los últimos 12 meses.
  3. **Meses de inventario ($M_i = S_{i, 2026} / \bar{v}_i$):** Al ritmo actual de ventas, ¿cuántos meses tardaría la empresa en vaciar el stock que tiene hoy en bodega?
* **Las 4 Categorías de Rotación (Jerarquía de Decisión):**
  - **`1a_Sin_Venta_Historica` (`rezagado = 1`):** Tiene stock hoy ($S_{2026} > 0$), pero **jamás se ha vendido** entre 2021 y 2026 (`1,293` artículos = `47.69%`).
  - **`1b_Inactivo_90d_Mas` (`rezagado = 1`):** Sí se vendió alguna vez, pero lleva **$\ge 90\text{ días}$ sin una sola venta** (`932` artículos = `34.38%`).
  - **`2_Sobrestock_30_89d` (`rezagado = 1`):** Se vendió hace entre 30 y 89 días, pero tiene **más de 6 meses de inventario acumulado ($M_i > 6$)** o lleva 12 meses casi detenido (`171` artículos = `6.31%`).
  - **`3_Rotacion_Activa` (`rezagado = 0`):** Se vendió en los últimos 30 días o rota saludablemente con $\le 6\text{ meses}$ de stock (`315` artículos = `11.62%`).
* **Hallazgo de Negocio Brutal (Efecto Pareto):**
  El **`88.38%` de los productos con stock (`2,396` de `2,711`) están rezagados**, mientras que solo **`315` productos (`11.62%`) tienen rotación activa**, ¡pero esos `315` productos generan **`$36,113,443.58 MXN` (`67.79%` de los ingresos de productos en stock)**!

---

### `STEP-05`: Validación contra los 10 Reportes Focalizados de Bodega (`src/04_validacion_bodega.py`)

* **¿Por qué existe este paso?** En ciencia de datos aplicada, si tú inventas una fórmula matemática (`STEP-04`), tus asesores te van a preguntar: *"¿Y cómo sabes que tu fórmula de rezago coincide con la realidad física del almacén?"*.
* **¿Cómo lo validamos?**
  El encargado de bodega había exportado manualmente 10 archivos Excel (`ACCESORIOS CC`, `ARTICULOS SUBLIMACION`, `EQUIPO SISER`, `IMPRIMAX`, `LONAS IMP`, `PLANCHAS`, `SIGNX`, `SILHOUETTE` y 2 de `TRANSFER`) porque sabía empíricamente que esas 9 familias tenían mercancía atorada.
  - Descubrimos que el archivo `IMPRIMAX(1).xlsx` decía en su encabezado `Grupo: IMPRIMAX`, el cual agrupa **18 sub-líneas brasileñas** (`SILVER MAX`, `GOLD MADEIRAS`, `GOLD MAX JATEADO`, etc.). En total, las 9 familias equivalen a **26 líneas de MicroSIP**.
  - Cruzamos nuestra etiqueta `rezagado = 1` contra los artículos con existencia en esas 9 familias:
    - En los `453` artículos con stock que aparecieron explícitamente en los reportes de bodega, nuestra regla matemática clasificó como rezagados a **`408` (`90.07%` de concordancia / *recall*)**.
    - Si incluimos los artículos con stock de esas mismas 26 líneas que ni siquiera tuvieron ventas para aparecer en el reporte de ventas de bodega (`549` artículos en total), la concordancia sube a **`91.62%` (`503 / 549`)**.
  - **¿Y qué pasó con el `9.93%` restante (`45` artículos)?** No fue un error de nuestra regla: demostramos que dentro de una familia estancada (por ejemplo, `LONAS IMP`), existen unos pocos rollos estrella (como la *Lona Front 13oz de 3.20m*) que se venden todas las semanas. El jefe de bodega sacó el reporte por familia completa, pero nuestro algoritmo fue capaz de separar el grano de la paja a nivel de artículo individual (SKU).

---

### `STEP-06`: Análisis Exploratorio de Datos y Gráficas (`src/05_eda_graficas.py`)

* **¿Qué hace este paso?** Genera las 3 figuras de calidad de publicación (300 DPI) del Capítulo 4 (`eda_sales_trend.png`, `eda_slow_moving_pareto.png` y `eda_warehouse_validation.png`) y demuestra visualmente tres cosas:
  1. Las ventas de la empresa son estables ($\approx \$11.4\text{M} - \$12.7\text{M MXN}$ al año), pero el número de SKUs con existencia creció de `1,724` en 2021 a `2,711` en 2026 (**acumulación de cola larga**: entran productos nuevos que se quedan estancados).
  2. La asimetría de Pareto entre el `88.4%` de SKUs rezagados y el `11.6%` de SKUs activos.
  3. La validación familia por familia contra el criterio de bodega (`90.07%` / `91.62%`) y la concentración de ingresos en clientes B2B (donde el Top 20% de los `1,360` clientes genera el **`89.03%`** de toda la facturación B2B).

---

## Parte 3. Curso Intensivo de Machine Learning (Para Entender y Defender `STEP-07` y `STEP-08`)

Si nunca has estudiado Machine Learning a fondo, lee esta sección con calma. Está escrita para que cualquier concepto técnico que esté en tu reporte te resulte completamente familiar y lógico.

---

### 1. ¿Qué problema exacto resuelve nuestro modelo de Machine Learning?

Ya sabemos por el `STEP-04` qué productos están rezagados. Ahora la pregunta comercial es:
> **"Si quiero vender un producto de la línea $l$ (por ejemplo, `LONAS IMP` o `SILVER MAX`), ¿a cuál de mis 1,360 clientes empresariales ($c$) le debo llamar hoy para tener la mayor probabilidad de que me compre en los próximos 90 días?"**

En Machine Learning, esto se formula como un problema de **Clasificación Binaria Supervisada**:
* **¿Por qué "Supervisada"?** Porque le enseñamos al algoritmo usando ejemplos del pasado donde **ya sabemos qué pasó realmente** (sabemos si el cliente compró o no en los 90 días siguientes).
* **¿Por qué "Clasificación Binaria"?** Porque la respuesta que queremos predecir ($y$, llamada *variable objetivo* o *target*) solo tiene dos valores posibles:
  - $y = 1$: El cliente $c$ **SÍ compró** al menos un artículo de la línea $l$ en los siguientes 90 días.
  - $y = 0$: El cliente $c$ **NO compró** nada de la línea $l$ en los siguientes 90 días.
* **Pero queremos más que un 1 o un 0:** No solo queremos un "Sí/No"; queremos la **probabilidad de compra** $\hat{p}_{c,l} \in [0\%, 100\%]$ (por ejemplo, `0.84` = 84% de probabilidad) para poder **ordenar (rankear)** a los clientes del más probable al menos probable.

---

### 2. ¿Qué es una "observación" (fila) y qué son las "Features" ($X$) en `STEP-07`?

En el script [06_clientes_features.py](file:///home/titorvc/.gemini/antigravity/scratch/Vinilos_Project/src/06_clientes_features.py):
* Primero quitamos a `VENTA PUBLICO` (ventas de mostrador sin nombre de cliente) y anonimizamos a los **`1,360` clientes empresariales reales** con códigos `C-0001` (el que más ha comprado en la historia) hasta `C-1360` (para proteger datos sensibles de la empresa).
* Cada fila de nuestra tabla `clientes_features.csv` representa un **par histórico $(\text{Cliente } c, \text{Línea } l)$**. Por ejemplo: `Fila 1 = (Cliente C-0001, Línea LONAS IMP)`.
* Para que el modelo aprenda a predecir si `(C-0001, LONAS IMP)` volverá a comprar en los próximos 90 días, le calculamos **21 pistas numéricas** (llamadas **Features** o variables predictoras, representadas por el vector $\mathbf{x}_{c,l}$). Esas 21 variables se dividen en 3 grupos muy intuitivos:

| Grupo de Variables | ¿Qué miden en español simple? | Ejemplos de las 21 columnas en tu código |
| :--- | :--- | :--- |
| **1. RFM Global del Cliente (9 variables)** | ¿Qué tan buen cliente es $c$ en general con la empresa? (**R**ecencia = hace cuántos días vino; **F**recuencia = cuántas facturas tiene; **M**onto = cuánto dinero gasta). | `recencia_cliente_dias` ($\Delta d_c$), `frecuencia_cliente_facturas` ($F_c$), `monto_cliente_total` ($M_c$), `ticket_promedio_cliente`, `facturas_cliente_90d`, `monto_cliente_90d`. |
| **2. Afinidad y Ritmo Cliente–Línea (10 variables)** | ¿Qué tan fanático es el cliente $c$ específicamente de la línea $l$ y cada cuántos días suele resurtirse? | `dias_ultima_compra_linea` ($\Delta d_{c,l}$), `compras_linea_90d`, `compras_linea_180d`, `compras_linea_365d`, `ciclo_promedio_linea_dias` ($\bar{\tau}_{c,l}$), `share_monto_linea` ($M_{c,l}/M_c$). |
| **3. Popularidad Base de la Línea (2 variables)** | ¿Qué tan popular es la línea $l$ entre todos los clientes de la empresa? | `clientes_historicos_linea`, `facturas_linea_global_90d`. |

---

### 3. El Concepto Más Importante para tu Defensa: *Data Leakage* (Fuga de Datos) y Partición Temporal (`STEP-07`)

> [!WARNING]
> **Pregunta clásica de asesora universitaria (Zazil Várguez):** *"Roberto, ¿cómo dividiste tus datos en entrenamiento y prueba? ¿Usaste un 80/20 aleatorio (`train_test_split`)?"*  
> **Tu respuesta ganadora:** *"No, maestra. En series de tiempo transaccionales, hacer un corte aleatorio provoca **Data Leakage (fuga de información del futuro)**, porque usaríamos compras de agosto o septiembre de 2026 para calcular promedios y predecir compras de mayo de 2026. Por eso diseñamos una **Partición Temporal Estricta (Out-of-Time Validation)** con tres fechas de corte (anclas)."*

Mira este diagrama para que nunca se te olvide cómo dividimos el tiempo en `STEP-07`:

```mermaid
flowchart TD
    subgraph T1["1. Split de ENTRENAMIENTO (train: 5,402 pares)"]
        A1["Historia usada para calcular las 21 Features (X)\nDesde 2021-01-04 hasta 2026-04-12"] --> B1["Ventana Objetivo (Target y = compro_90d)\nDel 2026-04-13 al 2026-07-11 (90 días)\nPositivos reales: 497 (9.20%)"]
    end
    subgraph T2["2. Split de PRUEBA TEMPORAL (test: 5,613 pares)"]
        A2["Historia usada para calcular las 21 Features (X)\nDesde 2021-01-04 hasta 2026-07-11"] --> B2["Ventana de Evaluación Out-of-Time (Target y)\nDel 2026-07-12 al 2026-10-09 (90 días)\nPositivos reales: 496 (8.84%)"]
    end
    subgraph T3["3. Split de PRODUCCIÓN (prod: 5,823 pares)"]
        A3["Toda la Historia Disponible (X)\nDesde 2021-01-04 hasta 2026-10-09"] --> B3["Predicción hacia el Futuro Comercial\nPróximos 90 días (Octubre - Enero)\nGenera recomendaciones reales"]
    end
    T1 --> T2 --> T3
```

**¿Por qué este diseño es impecable?**
1. Cuando entrenamos el modelo en `train`, el modelo "vive" en el **12 de abril de 2026** y aprende qué pasó entre el **13 de abril y el 11 de julio de 2026**. No tiene ni idea de qué ocurrió después del 11 de julio.
2. Cuando evaluamos al modelo en `test`, nos paramos en el **11 de julio de 2026**, le pedimos al modelo que prediga quién comprará entre el **12 de julio y el 9 de octubre de 2026**, y comparamos sus predicciones contra las facturas reales de julio–octubre. **Cero trampa, cero fuga de datos.**

---

### 4. ¿Cómo funciona un Árbol de Decisión y qué es un *Random Forest* (`STEP-08`)?

#### A) El bloque básico: Un Árbol de Decisión
Imagina que eres un vendedor experto y quieres adivinar si un cliente comprará una línea en los próximos 90 días haciendo preguntas de "Sí / No" en cascada:
1. **Pregunta 1 (Nodo Raíz):** *¿Pasaron menos de 60 días desde su última compra en esta línea (`dias_ultima_compra_linea <= 60`)?*
   - Si **SÍ**: pasa a la Pregunta 2A (*¿Compró más de 3 veces en el último año?*).
   - Si **NO**: pasa a la Pregunta 2B (*¿Su gasto en los últimos 90 días en la tienda es mayor a $10,000?*).

**¿Cómo decide la computadora qué pregunta hacer primero?** Usa una fórmula matemática llamada **Impureza de Gini**.
* La **Impureza de Gini** mide qué tan "mezclada" está una caja de datos. Si en un grupo el 50% compró ($y=1$) y el 50% no compró ($y=0$), la mezcla es máxima (Gini alto = `0.50`). Si logras hacer una pregunta que separe a un grupo donde el 90% sí compró, la impureza baja muchísimo.
* El árbol prueba todas las 21 variables y elige la pregunta que **más reduzca la Impureza de Gini**. Por eso, en la gráfica `(c)` de `rf_validation_curves.png`, las variables más importantes se miden por **Importancia Relativa de Gini** (cuánto ayudó cada variable a purificar las decisiones del bosque):
  1. `dias_ultima_compra_linea` (**16.42%** de importancia total)
  2. `compras_linea_365d` (**11.19%**)
  3. `recencia_cliente_dias` (**8.81%**)
  4. `compras_linea_180d` (**7.26%**)
  5. `frecuencia_linea_facturas` (**6.46%**)
  *(Solo estas 5 variables explican más del **50%** de la capacidad predictiva del modelo).*

#### B) El problema de un solo árbol y el poder del *Random Forest* (Bosque Aleatorio)
Si dejas que **un solo árbol** haga miles de preguntas sin límite de profundidad, el árbol termina "memorizando" a cada cliente individual (por ejemplo: *"Si gastó exactamente $1,234.56 y vino hace 17 días, entonces sí"*). En Machine Learning, memorizar el pasado y fallar en el futuro se llama **Sobreajuste (*Overfitting*)**.

Para evitarlo, Leo Breiman inventó en 2001 el **Random Forest (Bosque Aleatorio)**, que usamos en `src/07_modelo_random_forest.py`:
1. En lugar de 1 árbol, entrenamos **$B = 300$ árboles distintos** (`n_estimators=300`).
2. **Bagging (Bootstrap Aggregation):** Cada árbol se entrena con una muestra aleatoria con reemplazo de los datos de entrenamiento.
3. **Aleatoriedad de Variables (`max_features="sqrt"`):** En cada pregunta de un árbol, no se le permite ver las 21 variables al mismo tiempo, sino solo una muestra aleatoria de $\sqrt{21} \approx 4$ o $5$ variables. Así obligamos a que unos árboles se fijen en la recencia, otros en el monto, otros en el ciclo de compra, etc.
4. **Regularización (Poda del árbol):** Limitamos cada árbol a máximo **6 niveles de preguntas de profundidad (`max_depth=6`)** y exigimos que cada hoja final tenga al menos **15 clientes (`min_samples_leaf=15`)**. Así ningún árbol puede memorizar a un cliente aislado.
5. **Votación Promedio (Ecuación 3.5 de tu reporte):** Cuando queremos predecir la probabilidad de que el cliente $c$ compre la línea $l$, los 300 árboles emiten su probabilidad individual y tomamos el promedio:
   $$\hat{p}_{c, l} = \frac{1}{300} \sum_{b=1}^{300} \hat{p}_b(y_{c, l} = 1 \mid \mathbf{x}_{c, l})$$

---

### 5. ¿Qué es el Desbalance de Clases y qué hace `class_weight="balanced"`?

En nuestra tabla de entrenamiento (`train`), de los `5,402` pares cliente–línea, solo **`497` (`9.20%`)** compraron en los siguientes 90 días, mientras que **`4,905` (`90.80%`)** NO compraron. En `test`, solo el **`8.84%`** compró.

* **¿Qué pasa si entrenas un modelo normal sin ajustar esto?** El modelo descubre que diciendo siempre *"Nadie va a comprar ($y=0$)"* acierta el `91.16%` de las veces (*Accuracy* engañoso del 91%), ¡pero detecta `0` clientes compradores!
* **Nuestra solución (`class_weight="balanced"`):** Le dimos a cada ejemplo positivo ($y=1$) un peso matemático $\approx 10\text{ veces}$ mayor que a un ejemplo negativo ($y=0$) durante el entrenamiento. Es decir: equivocarse dejando ir a un comprador real le "duele" 10 veces más al algoritmo que equivocarse recomendando a alguien que no compró.

---

### 6. Cómo Interpretar Todas las Métricas del Capítulo 4 (Tabla 4.7 y Figura 4.4)

Para demostrar científicamente que nuestro Random Forest funciona, en el `STEP-08` no lo evaluamos solo: lo pusimos a competir en el conjunto de prueba temporal (`test`: julio a octubre de 2026, `5,613` pares) contra dos rivales:
1. **Modelo 1 — Regla Heurística de Recencia (El método tradicional):** Ordenar a los clientes simplemente por quién compró más recientemente esa línea ($1 / (1 + \Delta d_{c,l})$).
2. **Modelo 2 — Regresión Logística Balanceada:** Un modelo matemático lineal clásico (suma ponderada de las 21 variables).
3. **Modelo 3 — Nuestro Random Forest Balanceado:** El ensamble no lineal de 300 árboles.

Aquí tienes el significado exacto de cada columna de la **Tabla 4.7** de tu reporte:

#### A) La Matriz de Confusión (al corte de probabilidad `0.50`)
Para el Random Forest obtuvimos: **`TP = 344` / `FP = 619` / `TN = 4,498` / `FN = 152`**:
* **TP (*True Positives* / Verdaderos Positivos = `344`):** Pares cliente–línea que el modelo predijo que comprarían y **SÍ compraron** en la vida real entre julio y octubre de 2026.
* **TN (*True Negatives* / Verdaderos Negativos = `4,498`):** Pares que el modelo dijo que no comprarían y efectivamente **NO compraron**.
* **FP (*False Positives* / Falsos Positivos = `619`):** Pares a los que el modelo les vio alto potencial de compra (porque tenían buen historial), pero en esos 90 días **no compraron**. *(Ojo comercial: la Regresión Logística tuvo `1,166` falsos positivos; nuestro Random Forest redujo esas falsas alarmas en un **46.9%**).*
* **FN (*False Negatives* / Falsos Negativos = `152`):** Compras sorpresa de clientes que llevaban mucho tiempo inactivos y el modelo no marcó sobre el umbral de 0.50.

#### B) *Recall*, *Precision* y *$F_1$-Score Balanceado*
* **Recall (Sensibilidad = $\frac{TP}{TP + FN} = \frac{344}{496} = 69.35\%$):** De todas las 496 compras reales que ocurrieron en ese trimestre, ¿qué porcentaje logró capturar nuestro modelo? Capturó casi **7 de cada 10 compras reales (`69.35%`)**.
* **Precision (Valor Predictivo Positivo = $\frac{TP}{TP + FP} = \frac{344}{344 + 619} = 35.72\%$):** Cuando el modelo levanta la bandera sobre el umbral 0.50, acierta el `35.72%` de las veces (4 veces más alto que elegir clientes al azar, que solo da `8.84%`).
* **$F_1$-Score (`0.4716`):** Es la media armónica entre *Precision* y *Recall* ($F_1 = \frac{2 \cdot \text{Prec} \cdot \text{Rec}}{\text{Prec} + \text{Rec}}$). Resume en un solo número el equilibrio entre no perder ventas y no saturar a los vendedores con falsas alarmas. **Random Forest ganó claramente con `0.4716`** (superando a la Heurística `0.4169` y a la Regresión Logística `0.3981`).

#### C) ROC-AUC (`0.8818`) y PR-AUC (`0.4982`) — Las curvas de la Figura 4.4
* **ROC-AUC (`0.8818` en rango de `0.50` a `1.00`):** Mide la probabilidad de que, si tomas al azar un cliente que **sí compró** y uno que **no compró**, el Random Forest le haya asignado un puntaje más alto al que sí compró. Un valor de **`0.8818`** significa que en el **88.18% de los casos** el modelo ordena correctamente a un comprador por encima de un no-comprador (superando el `0.8402` de la regla heurística).
* **PR-AUC (`0.4982` contra tasa base de `0.0884`):** Cuando los datos están desbalanceados (solo `8.84%` de positivos), la curva **Precision–Recall (PR-AUC)** es la métrica más exigente. Si eligieras clientes al azar, tu PR-AUC sería `0.0884` (la línea punteada roja en la gráfica `b`). Nuestro modelo obtuvo **`0.4982`**, lo que representa un **impulso (*lift*) de 5.6 veces sobre el azar** (y muy superior al `0.3530` de la regla de recencia).

#### D) Precision@K (`P@50 = 80.0%`, `P@100 = 74.0%`) — La métrica que enamora a la empresa
* En la vida real, la empresa no va a hacer 5,000 llamadas telefónicas en una semana; el equipo de ventas va a tomar **las primeras 50 o 100 recomendaciones con mayor probabilidad** que arroje tu sistema.
* **`Precision@50 = 80.0%`:** Significa que de los **Top 50 pares cliente–línea** con mayor puntaje asignado por tu modelo el 11 de julio de 2026, **40 terminaron comprando realmente** en los siguientes 90 días (mientras que con la regla tradicional de recencia solo acertaban el `46.0%`, es decir, 23 de 50).
* **`Precision@100 = 74.0%`:** De los Top 100 recomendados, **74 compraron realmente**.

#### E) *Slice Analysis* (Tabla 4.8 — Familias Auditadas por Bodega vs. Resto del Catálogo)
* Para estar seguros de que el modelo no solo acierta en productos fáciles (como vinilos básicos), dividimos la evaluación en dos subgrupos (*slices*):
  1. **Las 26 líneas de las 9 familias estancadas que auditó bodega (`759` pares en `test`):** Aquí la tasa natural de compra es de apenas `5.80%`. Aun así, el Random Forest logró un **$\text{ROC-AUC} = 0.8874$** (¡incluso más alto que en el resto del catálogo!) y un **$\text{PR-AUC} = 0.4753$** (**8.2 veces mejor que el azar**).
  2. **Las otras 56 líneas del catálogo (`4,854` pares en `test`):** Logró $\text{ROC-AUC} = 0.8806$ y $\text{P@50} = 80.0\%$.

---

## Parte 4. Simulador de Defensa: Preguntas y Respuestas ante tus Asesoras

Estudia estas 6 preguntas; cubren exactamente lo que te preguntarán tanto en la UPY como en la empresa:

1. **Pregunta (Asesora UPY - Zazil Várguez):** *"¿Por qué elegiste Random Forest y no una red neuronal profunda o simplemente quedarte con la Regresión Logística?"*
   - **Respuesta:** *"Evaluamos ambos extremos en el `STEP-08`. Primero comparamos contra una Regresión Logística balanceada: aunque la Regresión Logística logró buen ROC-AUC (`0.8800`), generó `1,166` falsos positivos porque asume una frontera lineal entre las variables RFM. El Random Forest captura interacciones no lineales (por ejemplo, que una recencia de 45 días es buena si el ciclo histórico del cliente es de 60 días, pero mala si su ciclo era de 7 días), reduciendo los falsos positivos en un **46.9%** (`619` vs `1,166`) y elevando el $F_1$ balanceado de `0.3981` a `0.4716`. Además, a diferencia de una red neuronal (caja negra), Random Forest nos entrega la importancia exacta de Gini por variable y funciona de forma óptima en datos tabulares de tamaño mediano (`11,015` muestras históricas)."*

2. **Pregunta (Asesora UPY - Zazil Várguez):** *"¿Cómo controlaste el sobreajuste (overfitting) en el Random Forest?"*
   - **Respuesta:** *"Mediante tres candados de regularización en los hiperparámetros: limitamos la profundidad máxima de cada árbol a `max_depth = 6`, exigimos un mínimo de `min_samples_leaf = 15` observaciones por nodo hoja, y restringimos cada partición a `max_features = 'sqrt'` ($\approx 4$ variables por corte) sobre `300` árboles. Con esto, la brecha de ROC-AUC entre entrenamiento (`0.9597`) y prueba temporal fuera de muestra (`0.8818`) se mantuvo controlada en `0.0779`."*

3. **Pregunta (Asesora Empresarial - Rosa María Reyes Gómez):** *"Roberto, en palabras simples para el negocio: ¿qué tan confiable es tu regla de rezago y cuánto inventario parado tenemos?"*
   - **Respuesta:** *"Analizamos los `3,050` artículos del catálogo desde 2021 hasta octubre de 2026. De los `2,711` artículos que hoy tienen existencia física en almacén, el **88.38% (`2,396` artículos)** están rezagados (`1,293` sin venta histórica en 6 años, `932` con más de 90 días sin moverse y `171` con sobrestock mayor a 6 meses). Solo `315` artículos (`11.62%`) tienen rotación activa y sostienen el `67.79%` de las ventas. Además, validamos nuestra fórmula contra los 10 reportes de familias que sacó bodega (`IMPRIMAX`, `LONAS IMP`, `SIGNX`, etc.) y nuestra regla coincidió en el **90.07% al 91.62%** de los casos."*

4. **Pregunta (Asesora Empresarial - Rosa María Reyes Gómez):** *"¿Y qué gana el equipo de ventas usando tu modelo de Inteligencia Artificial en vez de llamar a los clientes que compraron hace poco?"*
   - **Respuesta:** *"Lo probamos con las ventas reales de julio a octubre de 2026: si el equipo de ventas toma una lista de 50 llamadas usando solo la regla tradicional de quién compró hace menos días, aciertan en **23 de las 50 llamadas (46%)**. Usando el ranking de nuestro modelo Random Forest, aciertan en **40 de las 50 llamadas (`Precision@50 = 80%`)**, casi duplicando la efectividad comercial sin hacer más llamadas."*

5. **Pregunta (Ambas Asesoras):** *"¿Por qué el modelo predice primero a nivel de 'Cliente × Línea de Producto' en el `STEP-08` en lugar de predecir directamente cada uno de los 3,050 artículos?"*
   - **Respuesta:** *"Por un principio estadístico fundamental: los artículos rezagados, por definición, llevan más de 90 días sin venderse o tienen poquísimas transacciones individuales (alta dispersión / *sparsity*). Si entrenáramos un clasificador directamente sobre un SKU que se vendió 2 veces en 5 años, no habría señal estadística suficiente. En cambio, al predecir primero la propensión del cliente hacia la **línea de producto** (`82` líneas activas en B2B, donde sí hay ciclos de recompra claros con $\text{ROC-AUC} = 0.8818$), podemos luego cruzar esa probabilidad con los artículos rezagados específicos de esa línea para recomendarle al cliente el SKU exacto en promoción."*
