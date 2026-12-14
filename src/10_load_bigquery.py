#!/usr/bin/env python3
"""
10_load_bigquery.py — Anonymized Data Warehouse Loader for Vinilos_Project (GCP BigQuery)

Reads processed CSV outputs from data/processed/, strips all PII columns (`cliente`),
normalizes sentinel values (`inf`, `SIN_VENTA` -> NULL), loads 8 clustered tables into
BigQuery (`vinilos_analytics`) via the official google-cloud-bigquery SDK, and creates
3 analytical SQL views.

Usage:
    .venv/bin/python src/10_load_bigquery.py --project-id vinilos-analytics-2026 --location us-central1
    .venv/bin/python src/10_load_bigquery.py --dry-run
"""

from __future__ import annotations

import argparse
import os
import sys
from dataclasses import dataclass
from pathlib import Path

import numpy as np
import pandas as pd

BASE_DIR = Path(__file__).resolve().parent.parent
PROCESSED_DIR = BASE_DIR / "data" / "processed"
DEFAULT_PROJECT = os.environ.get("GCP_PROJECT_ID", "vinilos-analytics-2026")
DEFAULT_DATASET = os.environ.get("BQ_DATASET", "vinilos_analytics")
DEFAULT_LOCATION = os.environ.get("GCP_REGION", "us-central1")
ATTRIBUTION_LABELS = {"datacloud": "antigravity"}

PII_COLUMNS = {"cliente", "telefono", "email", "rfc", "direccion", "guion_whatsapp"}
SENTINEL_STRINGS = {"SIN_VENTA", "inf", "-inf", "Infinity", "-Infinity", "NaN", "nan"}
DATE_COLUMNS = {"primera_venta", "ultima_venta", "primera_compra", "ultima_compra", "fecha_corte"}


@dataclass(frozen=True)
class TableSpec:
    table_name: str
    csv_filename: str
    clustering_fields: tuple[str, ...] = ()


TABLES: tuple[TableSpec, ...] = (
    TableSpec("articulos", "articulos.csv", ("linea", "categoria_rezago")),
    TableSpec("inventarios_2021_2026", "inventarios_2021_2026.csv", ("anio", "linea")),
    TableSpec("clientes_rfm", "clientes_rfm.csv", ("cliente_id",)),
    TableSpec("predicciones_test", "predicciones_test.csv", ("linea", "cliente_id")),
    TableSpec("ranking_cliente_articulo", "ranking_cliente_articulo.csv", ("linea", "cliente_id")),
    TableSpec("top_oportunidades_rezago", "top_oportunidades_rezago.csv", ("linea", "cliente_id")),
    TableSpec("validacion_bodega_resumen", "validacion_bodega_resumen.csv", ()),
    TableSpec("rf_feature_importances", "rf_feature_importances.csv", ()),
)


def sanitize_dataframe(df: pd.DataFrame) -> pd.DataFrame:
    """Drop PII columns and normalize sentinel strings/infinities/dates for BigQuery."""
    cols_to_drop = [c for c in df.columns if c.lower() in PII_COLUMNS]
    clean = df.drop(columns=cols_to_drop, errors="ignore").copy()

    num_cols = clean.select_dtypes(include=[np.number]).columns
    if len(num_cols) > 0:
        clean[num_cols] = clean[num_cols].replace([np.inf, -np.inf], np.nan)

    obj_cols = clean.select_dtypes(include=["object", "string"]).columns
    for col in obj_cols:
        clean[col] = clean[col].replace(list(SENTINEL_STRINGS), np.nan)

    for col in DATE_COLUMNS.intersection(clean.columns):
        clean[col] = pd.to_datetime(clean[col], errors="coerce").dt.date

    remaining_pii = [c for c in clean.columns if c.lower() in PII_COLUMNS]
    if remaining_pii:
        raise ValueError(f"PII columns detected after sanitization: {remaining_pii}")

    return clean


def ensure_dataset(client, project_id: str, dataset: str, location: str) -> None:
    from google.cloud import bigquery

    ds_id = f"{project_id}.{dataset}"
    ds = bigquery.Dataset(ds_id)
    ds.location = location
    ds.description = "Vinilos ERP Anonymized Inventory & ML Analytics Warehouse"
    ds.labels = dict(ATTRIBUTION_LABELS)
    client.create_dataset(ds, exists_ok=True)
    print(f"[OK] Dataset ready: {ds_id} ({location})")


def load_tables(
    client,
    project_id: str,
    dataset: str,
    location: str,
    dry_run: bool = False,
) -> dict[str, int]:
    row_counts: dict[str, int] = {}
    for spec in TABLES:
        src = PROCESSED_DIR / spec.csv_filename
        if not src.exists():
            print(f"[SKIP] Missing source file: {src}")
            continue

        raw_df = pd.read_csv(src, low_memory=False)
        clean_df = sanitize_dataframe(raw_df)
        row_counts[spec.table_name] = len(clean_df)

        table_id = f"{project_id}.{dataset}.{spec.table_name}"
        if dry_run:
            print(
                f"[DRY-RUN] Load {table_id}: {len(clean_df):,} rows "
                f"({len(clean_df.columns)} cols, clustering={list(spec.clustering_fields)})"
            )
            continue

        from google.cloud import bigquery

        job_config = bigquery.LoadJobConfig(
            write_disposition=bigquery.WriteDisposition.WRITE_TRUNCATE,
            autodetect=True,
            labels=dict(ATTRIBUTION_LABELS),
        )
        if spec.clustering_fields:
            job_config.clustering_fields = list(spec.clustering_fields)

        job = client.load_table_from_dataframe(
            clean_df,
            table_id,
            location=location,
            job_config=job_config,
        )
        job.result()
        print(
            f"[OK] Loaded {spec.table_name}: {len(clean_df):,} rows "
            f"({len(clean_df.columns)} cols, PII stripped)"
        )
    return row_counts


def create_views(
    client,
    project_id: str,
    dataset: str,
    location: str,
    dry_run: bool = False,
) -> None:
    fq = f"`{project_id}.{dataset}`"
    views: dict[str, str] = {
        "v_rezago_por_linea": f"""
            CREATE OR REPLACE VIEW {fq}.v_rezago_por_linea AS
            SELECT
                linea,
                COUNT(*) AS total_skus,
                COUNTIF(rezagado = 1) AS skus_rezagados,
                ROUND(SAFE_DIVIDE(COUNTIF(rezagado = 1), COUNT(*)) * 100, 2) AS pct_rezago,
                ROUND(SUM(COALESCE(existencia_actual, 0)), 2) AS existencia_total,
                ROUND(SUM(IF(rezagado = 1, COALESCE(existencia_actual, 0), 0)), 2) AS existencia_rezagada,
                ROUND(AVG(IF(rezagado = 1, dias_sin_venta, NULL)), 1) AS prom_dias_sin_venta_rezago
            FROM {fq}.articulos
            GROUP BY linea
            ORDER BY skus_rezagados DESC
        """,
        "v_top_oportunidades_anon": f"""
            CREATE OR REPLACE VIEW {fq}.v_top_oportunidades_anon AS
            SELECT
                t.cliente_id,
                t.linea,
                t.clave_articulo,
                t.articulo,
                t.existencia_actual,
                t.categoria_rezago,
                ROUND(t.prob_compra_90d, 4) AS prob_compra_90d,
                ROUND(t.score_prioridad, 4) AS score_prioridad,
                t.rank_cliente,
                r.recencia_dias,
                r.frecuencia_facturas,
                ROUND(r.monto_neto_total, 2) AS monto_historico_cliente
            FROM {fq}.top_oportunidades_rezago AS t
            LEFT JOIN {fq}.clientes_rfm AS r
                ON t.cliente_id = r.cliente_id
            ORDER BY t.score_prioridad DESC
        """,
        "v_modelo_resumen_deciles": f"""
            CREATE OR REPLACE VIEW {fq}.v_modelo_resumen_deciles AS
            WITH scored AS (
                SELECT
                    compro_90d,
                    prob_rf,
                    prob_lr,
                    NTILE(10) OVER (ORDER BY prob_rf DESC) AS decil_rf
                FROM {fq}.predicciones_test
            )
            SELECT
                decil_rf,
                COUNT(*) AS pares_cliente_linea,
                SUM(compro_90d) AS compras_reales,
                ROUND(AVG(compro_90d) * 100, 2) AS tasa_conversion_pct,
                ROUND(AVG(prob_rf) * 100, 2) AS prob_rf_prom_pct,
                ROUND(AVG(prob_lr) * 100, 2) AS prob_lr_prom_pct
            FROM scored
            GROUP BY decil_rf
            ORDER BY decil_rf ASC
        """,
    }

    for view_name, sql in views.items():
        if dry_run:
            print(f"[DRY-RUN] Create view {project_id}.{dataset}.{view_name}")
            continue
        from google.cloud import bigquery

        job_config = bigquery.QueryJobConfig(labels=dict(ATTRIBUTION_LABELS))
        client.query(sql.strip(), location=location, job_config=job_config).result()
        print(f"[OK] Created view {project_id}.{dataset}.{view_name}")


def parse_args(argv: list[str]) -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Load anonymized Vinilos_Project tables and SQL views into BigQuery."
    )
    parser.add_argument("--project-id", default=DEFAULT_PROJECT)
    parser.add_argument("--dataset", default=DEFAULT_DATASET)
    parser.add_argument("--location", default=DEFAULT_LOCATION)
    parser.add_argument("--dry-run", action="store_true")
    return parser.parse_args(argv)


def main(argv: list[str] | None = None) -> int:
    args = parse_args(argv if argv is not None else sys.argv[1:])
    print(f"Target BigQuery Warehouse: {args.project_id}.{args.dataset} ({args.location})")

    client = None
    if not args.dry_run:
        from google.cloud import bigquery

        client = bigquery.Client(project=args.project_id, location=args.location)
        ensure_dataset(client, args.project_id, args.dataset, args.location)
    else:
        print(f"[DRY-RUN] Ensure dataset {args.project_id}.{args.dataset} in {args.location}")

    counts = load_tables(client, args.project_id, args.dataset, args.location, dry_run=args.dry_run)
    create_views(client, args.project_id, args.dataset, args.location, dry_run=args.dry_run)
    print(f"\nDone. Total tables processed: {len(counts)} ({sum(counts.values()):,} rows).")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
