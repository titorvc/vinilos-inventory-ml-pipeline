# 💾 Punto de Control de Sesión (`Vinilos_Project`)

**Última actualización:** 2 de noviembre de 2026 (`12:55 CST`)  
**Última Conversación:** `b20e5534-a0c3-4951-a0ca-7b47d836f6de`  
**Directorio del Proyecto:** `/home/titorvc/.gemini/antigravity/scratch/Vinilos_Project`

## 1. Estado del Pipeline (`STEP-00` a `STEP-08` Completados)
- Se conserva el umbral de **90 días** (1 trimestre) en `src/03_articulos_rezago.py` por simetría con el horizonte predictivo de 90 días (`compro_90d`) y el corte contable trimestral (`2,396` artículos rezagados = `88.38%` del stock activo; concordancia con bodega = `91.62%`).
- `STEP-06` (EDA), `STEP-07` (`clientes_features.csv`, 21 variables RFM/afinidad con partición temporal `train`/`test`/`prod`) y `STEP-08` (`rf_model.joblib`, `ROC-AUC = 0.8818`, `PR-AUC = 0.4982`, `Precision@50 = 80.0%`, `F1 = 0.4716`) completados y documentados.

## 2. Guías y Entregables Activos
- Manual profundo (`STEP-06` a `STEP-08` + análisis 90 vs. 120 días): `docs/Guia_Profunda_Pasos_06_07_08_Teoria_y_Practica.md` y `/home/titorvc/Downloads/Guia_Profunda_Pasos_06_07_08_Teoria_y_Practica.md`.
- Guía maestra general (`STEP-00` a `STEP-08`): `docs/Guia_Maestra_Estudio_y_Defensa_ML.md` y `/home/titorvc/Downloads/Guia_Maestra_Estudio_y_Defensa_ML.md`.
- Reportes UPY (ES/EN) y Resúmenes Ejecutivos (Asesora Académica UPY y Asesora Empresarial/Contadora Vinilos) sincronizados en `/home/titorvc/Downloads/`.

## 3. Próximo Paso al Reanudar
- Resolver posibles dudas de lectura del manual o iniciar **`STEP-09` (Customer–item scoring and ranking)**.
