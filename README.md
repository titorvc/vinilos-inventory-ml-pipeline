# Predictive Inventory & Customer Affinity Pipeline (Vinilos ERP)

End-to-end **Data Engineering & Machine Learning Pipeline** designed to reconcile multi-year MicroSIP ERP exports (`2021–2026`), classify slow-moving (*rezagado*) inventory assets, engineer leak-free temporal customer RFM & category-affinity features, and train an out-of-time validated **Random Forest** classifier to power targeted commercial retention campaigns.

## Key Engineering Highlights

- **ERP Reconciliation & ETL (`src/01_ventas_limpieza.py`, `src/02_inventarios_unificacion.py`):** Flattens hierarchical MicroSIP exports across **124,000+ sales rows** and **6 yearly inventory snapshots** (`3,050` master catalog SKUs across `116` product lines), enforcing exact accounting reconciliation (`$85.9M+ MXN` combined revenue) and filtering cancelled invoices.
- **Mathematical Slow-Moving Stock Rule (`src/03_articulos_rezago.py`, `src/04_validacion_bodega.py`):** Segments `2,711` active stock items using dual dormancy (`>= 90 days` without sale) and stock-coverage thresholds (`coverage >= 6 months`), achieving **91.62% concordance (Recall)** against physical warehouse audits.
- **Zero-Leakage Temporal Feature Store (`src/06_clientes_features.py`):** Constructs `21` behavioral RFM, inter-purchase cycle, and customer-line affinity predictors for `1,360` anonymized B2B customers (`C-0001`..`C-1360`) across strict chronological splits (`train <= 2026-04-12`, `test <= 2026-07-11`, `prod <= 2026-10-09`).
- **Out-of-Time Random Forest Validation (`src/07_modelo_random_forest.py`):**
  - **Test ROC-AUC:** `0.8818` (95% bootstrap CI `[0.8658, 0.8949]`)
  - **Test PR-AUC:** `0.4982` (`5.6x` lift over base rate)
  - **Precision@50:** `80.0%` | **Precision@100:** `74.0%`
- **Google Cloud Platform / BigQuery Data Warehouse (`src/10_load_bigquery.py`, `app.py`):**
  - Idempotent Python loader (`google-cloud-bigquery`) that strictly strips PII (`cliente`), normalizes `inf`/`SIN_VENTA` to SQL `NULL`, and publishes **8 clustered tables** (`31,846` rows) + **3 analytical SQL views** (`v_rezago_por_linea`, `v_top_oportunidades_anon`, `v_modelo_resumen_deciles`) into `vinilos-analytics-2026.vinilos_analytics` (`us-central1`, BigQuery Sandbox).
  - Opt-in live BigQuery backend in `app.py` (`USE_BIGQUERY=1`) with automatic fallback to local processed CSVs.

## Repository Structure

```text
├── src/
│   ├── 00_inspeccion.py                 # Structural inspection of raw MicroSIP Excel exports
│   ├── 01_ventas_limpieza.py            # Hierarchical sales journal parser & accounting reconciler
│   ├── 02_inventarios_unificacion.py    # 2021-2026 inventory unifier & master catalog builder
│   ├── 03_articulos_rezago.py           # Item-level metrics & slow-moving classification rule
│   ├── 04_validacion_bodega.py          # Concordance validation against physical warehouse lists
│   ├── 05_eda_graficas.py               # Publication-grade 300 DPI Exploratory Data Analysis plots
│   ├── 06_clientes_features.py          # Anonymized B2B RFM & customer-line temporal feature store
│   ├── 07_modelo_random_forest.py       # Out-of-time Random Forest training, calibration & evaluation
│   ├── 08_scoring_ranking.py            # Customer-item priority scoring & ranking
│   ├── 09_llm_scripts.py                # Personalized WhatsApp sales script generator
│   └── 10_load_bigquery.py              # Anonymized BigQuery warehouse loader & analytical SQL views
├── reports/
│   ├── figures/                         # 300 DPI EDA & ROC/PR/Calibration validation curves
│   └── 02..07_*_resumen.txt             # Anonymized statistical & model evaluation summaries
├── docs/                                # Technical methodology & defense guides
└── requirements.txt                     # Reproducible Python dependencies
```

> **Data Privacy Note:** Raw ERP exports (`data/raw/*.xlsx`) and customer-identifiable tables are excluded via `.gitignore` to protect corporate confidentiality. All metrics and reports in this repository use anonymized customer identifiers (`C-0001`..`C-1360`).
