# 🏢 Informe Ejecutivo de Avance: Diagnóstico de Inventario y Sistema Inteligente de Recomendación de Ventas

- **Para:** Lic. Rosa María Reyes Gómez — *Asesora Empresarial (Vinilos Vidrio y Aluminio S.A. de C.V.)*
- **De:** Roberto Vargas Cervera — *Estadía TSU en Ciencia de Datos (UPY)*
- **Fecha de Corte:** Octubre de 2026
- **Tiempo estimado de lectura:** 6 minutos

---

## 1. ¿Cuál es el objetivo práctico de este proyecto para la empresa?

En **Vinilos Vidrio y Aluminio S.A. de C.V.**, el sistema **MicroSIP** registra diariamente todas las facturas y las existencias de almacén. Sin embargo, los reportes que entrega MicroSIP están diseñados para consulta contable o impresión, por lo que resulta muy laborioso cruzar manualmente seis años de historia para responder dos preguntas clave del negocio:
1. **¿Qué mercancía exacta tenemos estancada en bodega (capital inmovilizado) y cuánto tiempo tardaríamos en venderla al ritmo actual?**
2. **¿A qué clientes de nuestra cartera debemos llamar hoy para ofrecerles esa mercancía estancada con la mayor probabilidad de que sí nos compren?**

Este proyecto automatiza ambas respuestas utilizando el historial real de la empresa desde **enero de 2021 hasta octubre de 2026**.

---

## 2. Paso 1: Auditoría y Cuadre Contable al 100% con MicroSIP

Antes de realizar cualquier análisis, el primer paso fue asegurar que la base de datos del proyecto **cuadrara al centavo exacto** con los reportes oficiales de contabilidad y almacén de MicroSIP:

| Reporte Oficial de MicroSIP (2021–Oct 2026) | Qué se depuró y organizó | Cifra Oficial en MicroSIP | Cifra en nuestro Sistema | Diferencia |
| :--- | :--- | ---: | ---: | :---: |
| **Diario de Ventas** | Se separaron **568 facturas canceladas** (\$2,367,273.93 MXN) para no inflar los ingresos reales, conservando **26,761 facturas activas** (47,678 partidas). | \$68,378,224.28 MXN | \$68,378,224.28 MXN | **\$0.00 MXN (Exacto)** |
| **Diario Punto de Ventas (Mostrador)** | Se consolidaron los acumulados de compra por artículo y cliente quitando cortes de página. | \$17,529,620.36 MXN | \$17,529,620.36 MXN | **\$0.00 MXN (Exacto)** |
| **6 Inventarios Anuales (2021 al 2026)** | Se unificaron los 6 cierres anuales en un **Catálogo Maestro de 3,050 artículos** distribuidos en **116 líneas**. | 2,714 artículos en 2026 (327,375.85 u.) | 2,714 artículos en 2026 (327,375.85 u.) | **0.00 unidades (Exacto)** |
| **10 Reportes de Bodega (Líneas Críticas)** | Se integraron los 10 archivos de familias con lento desplazamiento señaladas por almacén. | 553 bloques de producto | 553 bloques de producto | **Exacto** |

> [!IMPORTANT]
> **Garantía Contable:** Ninguna factura cancelada contamina el análisis y el 100% de las existencias físicas de 2026 coincide con el cierre de MicroSIP.

---

## 3. Paso 2: Radiografía del Inventario 2026 (¿Dónde está detenido el capital?)

Al comparar las ventas de los últimos casi 6 años contra el inventario físico de 2026, descubrimos por qué se ha acumulado mercancía en bodega:
- **Las ventas anuales en pesos se han mantenido estables** entre 2021 y 2026 (alrededor de **\$11.8 millones de MXN netos al año**).
- Sin embargo, **la cantidad de artículos distintos con existencia en bodega creció un 24.15%** (pasó de 2,186 artículos en 2021 a 2,714 en 2026). Es decir, se amplió la variedad de productos, pero muchos dejaron de rotar.

Para clasificar el inventario actual (**2,711 artículos con existencia positiva en 2026**) sin subjetividades, aplicamos una regla comercial transparente basada en **días desde su última venta** y **meses de inventario disponible** (cuántos meses tardaría en agotarse el stock actual al ritmo histórico de venta):

| Clasificación del Inventario Actual (2026) | Criterio Comercial y Contable | Cantidad de Artículos | % del Catálogo con Stock | Unidades Físicas en Bodega | Ventas Históricas Generadas (2021–2026) |
| :--- | :--- | ---: | ---: | ---: | ---: |
| **1a. Sin Venta Histórica (Stock Muerto)** | Tienen existencia física hoy, pero **no registran ni una sola venta** desde enero de 2021. | 1,293 | **47.69%** | 166,570 u. | \$0.00 MXN (0.0%) |
| **1b. Inactivos (Más de 90 días sin venta)** | Sí se vendían antes, pero **llevan 3 meses o más sin facturar** ni una pieza. | 932 | **34.38%** | 92,727 u. | \$13,198,325 MXN (24.8%) |
| **2. Sobrestock (Lento Desplazamiento)** | Llevan entre 1 y 3 meses sin venderse y tienen **inventario acumulado para más de 6 meses**. | 171 | **6.31%** | 15,330 u. | \$3,962,341 MXN (7.4%) |
| **🔴 SUBTOTAL REZAGADO** | **Artículos que requieren estrategia de salida** | **2,396** | **88.38%** | **274,626 u.** | **\$17,160,666 MXN (32.2%)** |
| **🟢 3. Rotación Activa (Saludables)** | **Se venden constantemente (menos de 30 días sin venta o stock equilibrado)** | **315** | **11.62%** | **52,753 u.** | **\$36,113,444 MXN (67.8%)** |
| **TOTAL CON EXISTENCIA EN 2026** | **Total de artículos con stock positivo hoy** | **2,711** | **100.00%** | **327,379 u.** | **\$53,274,109 MXN (100.0%)** |

*(Nota: Los otros \$15.1 millones de MXN para llegar a los \$68.38M totales provienen de 339 artículos que sí se vendieron entre 2021 y 2026 pero que hoy ya tienen existencia en cero).*

### ¿Qué significa esta tabla para el negocio?
- **El 11.6% de los productos sostiene el flujo de efectivo:** Solo **315 artículos de rotación rápida** generan **\$2 de cada \$3 pesos** que entran a la empresa.
- **El 88.4% del catálogo está detenido:** **2,396 artículos** están inmovilizados en almacén.

### Comprobación contra la experiencia del Jefe de Bodega
Cuando comparamos esta clasificación automática contra los **10 archivos de líneas rezagadas que nos entregó bodega** (`Sublimación`, `Imprimax`, `Accesorios CC`, `Planchas`, `Silhouette`, `Equipo Siser`, `Lonas Importación`, `Vinil Signx` y `Transfer`), nuestro sistema **coincidió en el 91.62% de los productos (`503 de 549 artículos`)**. Además, en líneas como `Transfer` o `Vinil Signx`, el sistema tuvo el cuidado de separar los pocos rollos básicos que sí se venden a diario para no ponerlos en liquidación por error.

---

## 4. Paso 3: Cartera de Clientes y Sistema Inteligente de Recomendación

Sacar la mercancía rezagada de los grupos **1b (Inactivos)** y **2 (Sobrestock)** requiere saber **a quién ofrecérsela**. Al analizar la cartera de clientes descubrimos que:
- De los \$68.38 millones vendidos, **el 86.6% (\$59.22 millones de MXN)** proviene de **1,360 clientes con nombre propio (clientes de cartera/recurrentes)**, mientras que el 13.4% restante es venta de mostrador al público general (`VENTA PUBLICO`).
- Esos 1,360 clientes recurrentes tienen hábitos muy claros: compran ciertas líneas cada determinado número de días y dedican un porcentaje fijo de su presupuesto a productos específicos.

### ¿Cómo funciona el modelo de Inteligencia Artificial que construimos?
Analizamos para cada uno de los **1,360 clientes** **21 indicadores comerciales** (hace cuántos días compró, cada cuántos días suele resurtirse de una línea, cuántas facturas lleva en los últimos 3, 6 y 12 meses, y cuánto gasta en promedio). Con esos hábitos entrenamos un modelo inteligente (*Random Forest*) que combina **300 árboles de decisión comercial** para asignarle a cada cliente una **probabilidad del 0% al 100%** de volver a comprar una línea en los próximos 90 días.

### Prueba Real de Efectividad (Sin adivinar)
Para estar 100% seguros de que el sistema funciona antes de entregárselo a los vendedores, **le hicimos una prueba real con el pasado reciente**:
- Le dimos al sistema únicamente las facturas hasta el **11 de julio de 2026** y le pedimos que predijera **qué clientes comprarían cada línea entre julio y octubre de 2026**. Luego comparamos sus predicciones contra las facturas reales de julio a octubre:

| Método para elegir a qué primeros 50 clientes llamar | Clientes que realmente compraron en el trimestre | Efectividad Comercial |
| :--- | :---: | :---: |
| **1. Llamar al azar** (sin análisis) | ~4 a 5 clientes de 50 | **8.8%** |
| **2. Regla tradicional** (*"llamar solo a los que compraron más recientemente"*) | 23 clientes de 50 | **46.0%** |
| **3. Nuestro Sistema de Inteligencia Artificial** | **40 clientes de 50** | **80.0%** |

> [!TIP]
> **Beneficio directo para Ventas:** En lugar de hacer llamadas en frío o guiarse solo por la memoria del vendedor, **8 de cada 10 recomendaciones prioritarias del sistema corresponden a clientes que efectivamente necesitan resurtirse en ese trimestre**.

---

## 5. ¿Qué sigue para cerrar el proyecto? (Última Etapa)

Con los datos conciliados al 100% con MicroSIP, el inventario rezagado identificado y el sistema predictivo validado con un 80% de efectividad en su Top 50, los últimos dos pasos prácticos que estamos por entregar son:
1. **Listado Accionable de Liquidación y Venta Sugerida:** Un archivo claro donde, para cada artículo rezagado o con sobrestock, aparezca la lista ordenada de los clientes con nombre propio que tienen la mayor probabilidad de comprarlo hoy.
2. **Herramienta Visual de Consulta Rápida:** Una pantalla sencilla donde usted, el área de ventas o almacén puedan filtrar cualquier línea o cliente y descargar al instante las recomendaciones de venta del trimestre.
