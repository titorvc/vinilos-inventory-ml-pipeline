# Guía de Presentación y Defensa — Estadía TSU (UPY)

**Proyecto:** *Inventory Optimization and Sales Strategy Automation through Data Engineering and Artificial Intelligence*  
**Empresa:** Vinilos Vidrio y Aluminio S.A. de C.V.  
**Autor:** Roberto Vargas Cervera  
**Asesora Interna:** Zazil Várguez | **Asesora Externa:** Rosa María Reyes Gómez  
**Fecha de entrega:** 4 de diciembre de 2026

---

## 1. Estructura de Diapositivas (12 slides · 12–15 minutos)

| # | Título sugerido | Duración | Contenido clave (datos verificados) | Apoyo visual |
|---|---|---|---|---|
| 1 | **Portada** | 30 s | Título, autor, UPY, Vinilos Vidrio y Aluminio S.A. de C.V., asesoras. | Logos UPY / Gobierno |
| 2 | **Contexto y Problema** | 1 min | Distribuidora B2B en MicroSIP (2021–2026). Crecimiento del catálogo superó controles de rotación: capital inmovilizado en inventario rezagado y seguimiento comercial manual. | Diagrama simple del cuello de botella |
| 3 | **Objetivos y Metodología** | 1 min | Objetivo general (ETL + regla de rezago + ML + LLM + Dashboard). Metodología Kanban e hitos cumplidos (Oct 9 ETL, Oct 30 ML, Nov 20 LLM, Dic 4 Despliegue). | Línea de tiempo de 4 hitos |
| 4 | **Arquitectura del Pipeline** | 1 min | Flujo end-to-end: 18 Excel de MicroSIP → ETL (`calamine`/`pandas`) → Regla de rezago → Feature Store RFM (21 variables) → Balanced Random Forest → Scoring → Gemini API + Fallback → Streamlit Cloud. | Diagrama de bloques |
| 5 | **Ingeniería de Datos y Conciliación** | 1.5 min | 18 libros jerárquicos (ene 2021–oct 2026) aplanados con **0% de discrepancia** contable tras depurar 568 facturas canceladas: **47,678 líneas válidas** (**$68,378,224.28 MXN**), catálogo maestro de **3,050 SKUs** en **116 líneas** (**98.88%** de cruce). | `Figures/eda_sales_trend.png` |
| 6 | **Regla de Rezago y Hallazgo Pareto** | 1.5 min | Doble condición: recencia $\Delta d_i \ge 90$ días **o** cobertura $C_i \ge 6$ meses. Resultado: **88.38%** del stock activo (**2,396 / 2,711 SKUs**, 274,626.07 unidades) está rezagado; solo el **11.62%** (**315 SKUs**) genera el **67.79%** de los ingresos. | `Figures/eda_slow_moving_pareto.png` |
| 7 | **Validación Empírica con Bodega** | 1 min | Contraste independiente contra 10 reportes focalizados de bodega (9 familias auditadas): **91.62% de concordancia** (**503 / 549 artículos**) y **90.07%** en artículos con ventas consolidadas. | `Figures/eda_warehouse_validation.png` |
| 8 | **Modelo Predictivo (Random Forest)** | 1.5 min | 1,360 clientes B2B anonimizados (`C-0001`–`C-1360`), 21 variables RFM y afinidad de línea, partición temporal estricta *out-of-time* (sin *data leakage*). Balanced Random Forest: **ROC-AUC = 0.8818** (0.8874 en familias auditadas), **PR-AUC = 0.4982** (**5.6× lift** sobre tasa base 8.84%), **Precision@50 = 80.0%**, **F1 = 0.4716** vs. 0.3981 en Regresión Logística (**-46.9% falsos positivos**). | `Figures/rf_validation_curves.png` |
| 9 | **Scoring Comercial y Guiones WhatsApp** | 1 min | Cruce de predicciones `prod` con 2,396 SKUs rezagados = **191,902 pares evaluados**. `score_prioridad` = 75% `prob_compra_90d` + 25% urgencia de rezago → Top-5 por cliente (**6,358 filas**, 1,348 clientes) y **Top-300 global** (score medio 0.9568). Generación de **50 guiones** con Gemini (`gemini-2.5-flash`) + respaldo determinista offline. | Ejemplo anonimizado (`C-0001`) |
| 10 | **Demo en Vivo: Dashboard Streamlit** | 3 min | Recorrido real por las 4 pestañas en modo privado (`?privacy=1`). *(Ver guion en Sección 2).* | Navegador en vivo |
| 11 | **Seguridad y Despliegue en la Nube** | 45 s | Paquete `deploy_cloud/` en Streamlit Community Cloud, acceso protegido por contraseña (`APP_PASSWORD` con `hmac.compare_digest` en `st.secrets`), anonimización en vivo (`?privacy=1`), pruebas headless `AppTest` con **0 excepciones**. | Captura de pantalla de login / arquitectura |
| 12 | **Conclusiones y Trabajo Futuro** | 1 min | 3 logros clave (conciliación 100%, validación bodega 91.62%, Precision@50 80%) + 3 recomendaciones (cadencia mensual de ETL, integrar `costo promedio` en MXN, registrar tasa de conversión de campañas WhatsApp). | Resumen visual |

---

## 2. Guion de Demo en Vivo (3 minutos)

> **IMPORTANTE:** Abrir el dashboard con el parámetro **`?privacy=1`** al final de la URL (por ejemplo, `https://<tu-app>.streamlit.app/?privacy=1` o `http://localhost:8501/?privacy=1`) para que los nombres reales de clientes B2B aparezcan automáticamente enmascarados como `C-0001`–`C-1360` en el proyector.

1. **Acceso seguro (20 s):** Mostrar brevemente la pantalla de contraseña (`APP_PASSWORD`), iniciar sesión y señalar en el panel lateral que la opción *Ocultar nombres de clientes* ya está activa gracias a `?privacy=1`.
2. **Pestaña 1 — `A quién vender hoy` (50 s):**
   - Mostrar la guía rápida de 3 pasos y las tarjetas prioritarias listas para el vendedor.
   - Filtrar por una línea de producto en el sidebar y mostrar cómo se actualiza el ranking y la gráfica de probabilidad vs. urgencia.
   - Mencionar el botón de descarga CSV para seguimiento en Excel.
3. **Pestaña 2 — `Personalizar WhatsApp` (50 s):**
   - Seleccionar un cliente anonimizado (`C-XXXX`), mostrar el mensaje sugerido y cambiar el tono (*Cordial* / *Entrega inmediata* / *Precio especial*) haciendo clic en **Cambiar redacción**.
   - Explicar que usa Gemini API si hay clave configurada, o la plantilla contextual determinista sin fallar nunca.
   - Señalar el botón verde de envío directo (`wa.me`).
4. **Pestaña 3 — `Inventario en bodega` (30 s):**
   - Mostrar las tarjetas KPI globales, el gráfico de dona (88.38% rezagado vs. 11.62% activo) y el Top-15 de líneas.
5. **Pestaña 4 — `Respaldo del sistema` (30 s):**
   - Cerrar la demo mostrando el sustento científico al jurado: métricas *out-of-time* (`ROC-AUC 0.8818`, `P@50 80.0%`), importancia de variables Gini, auditoría de las 9 familias de bodega y curvas ROC/PR.

---

## 3. Banco de Preguntas y Respuestas del Jurado (Q&A)

1. **¿Por qué eligieron Random Forest en lugar de Regresión Logística o Redes Neuronales?**
   - *Respuesta:* Comparamos Balanced Random Forest contra Regresión Logística y una heurística de recencia en validación temporal *out-of-time*. Random Forest superó en todas las métricas (`ROC-AUC = 0.8818`, `F1 = 0.4716` vs. `0.3981`), reduciendo los falsos positivos comerciales en **46.9%**. Frente a redes neuronales, con 1,360 clientes y 21 variables tabulares, los ensambles de árboles generalizan mejor, no requieren escalado frágil y ofrecen interpretabilidad directa vía importancia Gini para explicar decisiones al área comercial.

2. **¿Cómo garantizaron que no hubiera *data leakage* (fuga de datos) en el modelo?**
   - *Respuesta:* Aplicamos una partición cronológica estricta (`train`, `test`, `prod`). Todas las variables RFM y de afinidad por línea se calcularon exclusivamente con transacciones anteriores a la fecha de corte de cada ventana, prediciendo compras en los 90 días posteriores sin ver información futura.

3. **¿No es demasiado alto que el 88.38% del inventario sea rezagado? ¿Es realista?**
   - *Respuesta:* Sí, y está validado de dos maneras: primero por la distribución Pareto de las ventas (el 11.62% activo genera el 67.79% de la facturación histórica de $68.38M MXN) y segundo por la auditoría independiente de bodega, donde nuestra regla matemática coincidió en un **91.62% (503/549)** con los listados que el propio personal de almacén identificó físicamente como rezagados.

4. **¿Qué significa exactamente `Precision@50 = 80.0%` para el negocio?**
   - *Respuesta:* Significa que, de las 50 recomendaciones prioritarias que el sistema entrega al equipo de ventas, **40 clientes efectivamente realizaron una recompra real** en la ventana de prueba de 90 días, frente a una tasa base aleatoria del 8.84% (un *lift* de ~5.6× en PR-AUC).

5. **¿Cómo resolvieron las limitaciones de los reportes exportados de MicroSIP?**
   - *Respuesta:* MicroSIP exporta diarios jerárquicos con encabezados agrupados, celdas combinadas y notas de cancelación intercaladas. Construimos parsers deterministas con `calamine` y `pandas` que reconstruyen la estructura tabular, filtran 568 facturas canceladas y verifican **conciliación exacta (0% diferencia)** contra los totales de control del ERP.

6. **¿Por qué ponderaron 75% probabilidad de compra y 25% urgencia de rezago en el `score_prioridad`?**
   - *Respuesta:* Priorizar solo la urgencia de bodega sugeriría artículos que nadie quiere comprar (desgastando al cliente B2B). Al dar 75% de peso a la propensión de recompra del cliente y 25% a la urgencia del SKU, aseguramos ofertas comercialmente relevantes que además liberan el inventario más crítico.

7. **¿Qué ocurre si la API de Gemini se cae, se acaba la cuota o no hay internet?**
   - *Respuesta:* Implementamos un patrón resiliente: la app llama a Gemini (`gemini-2.5-flash`) vía librería estándar `urllib` sin dependencias pesadas, y ante cualquier error o ausencia de `GEMINI_API_KEY` activa automáticamente un generador de plantillas contextuales determinista con tres tonos comerciales, garantizando 100% de disponibilidad.

8. **¿Cómo protegieron los datos confidenciales de Vinilos Vidrio y Aluminio?**
   - *Respuesta:* En tres capas: (1) el repositorio público de código excluye por `.gitignore` todos los archivos crudos de MicroSIP y PII; (2) el despliegue en Streamlit Cloud vive en un repositorio privado protegido por contraseña (`APP_PASSWORD` validada con `hmac.compare_digest` desde `st.secrets`); y (3) el dashboard y el reporte académico usan claves anonimizadas `C-0001`–`C-1360` (activables con `?privacy=1`).

9. **¿Cómo verificaron la calidad del dashboard antes de entregarlo?**
   - *Respuesta:* Ejecutamos pruebas automatizadas *headless* con `streamlit.testing.v1.AppTest` cubriendo bloqueo por contraseña incorrecta, inicio de sesión, activación de modo privacidad (`?privacy=1`), y renderizado de las 4 pestañas, logrando **0 excepciones, 0 errores y 0 advertencias de deprecación**, además de validar integridad SHA-256 entre los 7 CSVs del pipeline y `deploy_cloud/`.

10. **¿Cuál sería el siguiente paso para escalar esto en producción?**
    - *Respuesta:* Tres acciones inmediatas: (1) correr el ETL mensualmente al cierre de MicroSIP, (2) exportar el `costo promedio` para ponderar el rezago en pesos inmovilizados (MXN) y no solo en piezas, y (3) registrar en una bitácora simple los resultados de cada contacto de WhatsApp (contactado/cotizado/vendido) para medir el ROI real y reentrenar el modelo.

---

## 4. Checklist Pre-Defensa (3–4 de diciembre)

- [ ] **Overleaf:** Subir los archivos actualizados (`content/chapter3.tex`, `content/chapter4.tex`, `content/conclusions.tex`) y compilar el PDF final.
- [ ] **Fecha en portada (`upyreportmain.tex`):** Verificar si deseas cambiar `\date{October 2026}` a `\date{December 2026}` en Overleaf antes de exportar el PDF.
- [ ] **Captura opcional del dashboard:** Abrir la app con `?privacy=1`, tomar captura de pantalla, guardarla como `Figures/dashboard_overview.png` en Overleaf y descomentar el bloque `\begin{figure}` al final de `content/chapter4.tex`.
- [ ] **Push a `deploy_cloud`:** Ejecutar `git -C deploy_cloud push` para publicar el soporte `?privacy=1` en Streamlit Community Cloud.
- [ ] **Prueba de red 15 min antes:** Abrir la URL de Streamlit Cloud con `?privacy=1`, probar la contraseña y verificar que no esté dormida (*wake up* la app). Tener respaldo local listo con `.venv/bin/streamlit run app.py` por si falla el Wi-Fi del aula.
