"""
STEP-07: Customer-level RFM and Customer–Line Affinity Feature Engineering with Strict Temporal Splits.
Constructs:
1. `data/processed/clientes_rfm.csv`: Global customer RFM table with deterministic anonymized IDs (`C-0001`..`C-1360`).
2. `data/processed/clientes_features.csv`: Supervised Customer–Line dataset across three chronological anchors:
   - `split = 'train'`: Features up to T_train = 2026-04-12 | Target `compro_90d` in (2026-04-12, 2026-07-11]
   - `split = 'test'` : Features up to T_test  = 2026-07-11 | Target `compro_90d` in (2026-07-11, 2026-10-09]
   - `split = 'prod'` : Features up to T_prod  = 2026-10-09 | For 90-day forward scoring (Oct 2026 - Jan 2027)
3. `reports/06_clientes_features_resumen.txt`: Audit log of feature distributions and class balance.
"""

from pathlib import Path
import numpy as np
import pandas as pd

PROC_DIR = Path("data/processed")
REP_DIR = Path("reports")

PROC_DIR.mkdir(parents=True, exist_ok=True)
REP_DIR.mkdir(parents=True, exist_ok=True)

FEATURE_COLS = [
    "recencia_cliente_dias",
    "antiguedad_cliente_dias",
    "frecuencia_cliente_facturas",
    "monto_cliente_total",
    "ticket_promedio_cliente",
    "lineas_distintas_cliente",
    "facturas_cliente_90d",
    "facturas_cliente_180d",
    "monto_cliente_90d",
    "dias_ultima_compra_linea",
    "frecuencia_linea_facturas",
    "unidades_linea_total",
    "monto_linea_total",
    "afinidad_monto_pct",
    "afinidad_facturas_pct",
    "compras_linea_90d",
    "compras_linea_180d",
    "compras_linea_365d",
    "ciclo_promedio_linea_dias",
    "popularidad_linea_clientes",
    "popularidad_linea_facturas_90d",
]


def build_snapshot_features(
    vta: pd.DataFrame,
    t_cut: pd.Timestamp,
    t_end: pd.Timestamp | None,
    split_name: str,
    client_id_map: dict[str, str],
) -> pd.DataFrame:
    """Compute leak-free RFM and customer-line affinity features strictly using transactions <= t_cut."""
    hist = vta[vta["fecha"] <= t_cut].copy()

    # 1. Global customer RFM up to t_cut
    cust_global = (
        hist.groupby("cliente", as_index=False)
        .agg(
            primera_compra_c=("fecha", "min"),
            ultima_compra_c=("fecha", "max"),
            frecuencia_cliente_facturas=("folio", "nunique"),
            monto_cliente_total=("importe_neto", "sum"),
            lineas_distintas_cliente=("linea", "nunique"),
        )
    )
    cust_global["recencia_cliente_dias"] = (
        t_cut - cust_global["ultima_compra_c"]
    ).dt.days.astype(float)
    cust_global["antiguedad_cliente_dias"] = (
        t_cut - cust_global["primera_compra_c"]
    ).dt.days.astype(float)
    cust_global["ticket_promedio_cliente"] = (
        cust_global["monto_cliente_total"]
        / cust_global["frecuencia_cliente_facturas"].clip(lower=1)
    )

    # Recent 90d and 180d global activity
    h90 = hist[hist["fecha"] > (t_cut - pd.Timedelta(days=90))]
    h180 = hist[hist["fecha"] > (t_cut - pd.Timedelta(days=180))]
    h365 = hist[hist["fecha"] > (t_cut - pd.Timedelta(days=365))]

    c90 = (
        h90.groupby("cliente", as_index=False)
        .agg(
            facturas_cliente_90d=("folio", "nunique"),
            monto_cliente_90d=("importe_neto", "sum"),
        )
    )
    c180 = (
        h180.groupby("cliente", as_index=False)
        .agg(facturas_cliente_180d=("folio", "nunique"))
    )

    cust_global = (
        cust_global.merge(c90, on="cliente", how="left")
        .merge(c180, on="cliente", how="left")
        .fillna({"facturas_cliente_90d": 0.0, "monto_cliente_90d": 0.0, "facturas_cliente_180d": 0.0})
    )

    # 2. Customer-Line pair features up to t_cut
    cl_agg = (
        hist.groupby(["cliente", "linea"], as_index=False)
        .agg(
            primera_compra_cl=("fecha", "min"),
            ultima_compra_cl=("fecha", "max"),
            frecuencia_linea_facturas=("folio", "nunique"),
            unidades_linea_total=("unidades", "sum"),
            monto_linea_total=("importe_neto", "sum"),
        )
    )
    cl_agg["dias_ultima_compra_linea"] = (
        t_cut - cl_agg["ultima_compra_cl"]
    ).dt.days.astype(float)
    span_cl = (cl_agg["ultima_compra_cl"] - cl_agg["primera_compra_cl"]).dt.days.astype(float)
    cl_agg["ciclo_promedio_linea_dias"] = np.where(
        cl_agg["frecuencia_linea_facturas"] > 1,
        span_cl / (cl_agg["frecuencia_linea_facturas"] - 1),
        (t_cut - cl_agg["primera_compra_cl"]).dt.days.astype(float).clip(lower=30.0),
    )

    cl90 = (
        h90.groupby(["cliente", "linea"], as_index=False)["folio"]
        .nunique()
        .rename(columns={"folio": "compras_linea_90d"})
    )
    cl180 = (
        h180.groupby(["cliente", "linea"], as_index=False)["folio"]
        .nunique()
        .rename(columns={"folio": "compras_linea_180d"})
    )
    cl365 = (
        h365.groupby(["cliente", "linea"], as_index=False)["folio"]
        .nunique()
        .rename(columns={"folio": "compras_linea_365d"})
    )

    # 3. Line popularity features up to t_cut
    line_pop = (
        hist.groupby("linea", as_index=False)
        .agg(popularidad_linea_clientes=("cliente", "nunique"))
    )
    line_pop90 = (
        h90.groupby("linea", as_index=False)["folio"]
        .nunique()
        .rename(columns={"folio": "popularidad_linea_facturas_90d"})
    )

    df = (
        cl_agg.merge(
            cust_global.drop(columns=["primera_compra_c", "ultima_compra_c"]),
            on="cliente",
            how="left",
        )
        .merge(cl90, on=["cliente", "linea"], how="left")
        .merge(cl180, on=["cliente", "linea"], how="left")
        .merge(cl365, on=["cliente", "linea"], how="left")
        .merge(line_pop, on="linea", how="left")
        .merge(line_pop90, on="linea", how="left")
    )

    for col in [
        "compras_linea_90d",
        "compras_linea_180d",
        "compras_linea_365d",
        "popularidad_linea_facturas_90d",
    ]:
        df[col] = df[col].fillna(0.0)

    df["afinidad_monto_pct"] = (
        df["monto_linea_total"] / df["monto_cliente_total"].clip(lower=0.01)
    ).clip(0.0, 1.0)
    df["afinidad_facturas_pct"] = (
        df["frecuencia_linea_facturas"] / df["frecuencia_cliente_facturas"].clip(lower=1.0)
    ).clip(0.0, 1.0)

    # 4. Target variable `compro_90d` in (t_cut, t_end]
    if t_end is not None:
        fut = vta[(vta["fecha"] > t_cut) & (vta["fecha"] <= t_end)]
        fut_pairs = fut[["cliente", "linea"]].drop_duplicates().copy()
        fut_pairs["compro_90d"] = 1
        df = df.merge(fut_pairs, on=["cliente", "linea"], how="left")
        df["compro_90d"] = df["compro_90d"].fillna(0).astype(int)
    else:
        df["compro_90d"] = -1  # Unobserved future window for production scoring

    df["split"] = split_name
    df["fecha_corte"] = t_cut.strftime("%Y-%m-%d")
    df["cliente_id"] = df["cliente"].map(client_id_map)

    ordered_cols = [
        "split",
        "fecha_corte",
        "cliente_id",
        "cliente",
        "linea",
        *FEATURE_COLS,
        "compro_90d",
    ]
    return df[ordered_cols].reset_index(drop=True)


def main():
    vta = pd.read_csv(PROC_DIR / "ventas_limpias.csv")
    vta["fecha"] = pd.to_datetime(vta["fecha"])

    # Filter to named B2B/repeat customers (excluding generic walk-in counter label VENTA PUBLICO)
    vta_named = vta[vta["cliente"] != "VENTA PUBLICO"].copy()

    # Build deterministic anonymized customer ID table (sorted by total net revenue descending)
    rfm_full = (
        vta_named.groupby("cliente", as_index=False)
        .agg(
            primera_compra=("fecha", "min"),
            ultima_compra=("fecha", "max"),
            frecuencia_facturas=("folio", "nunique"),
            lineas_compradas=("linea", "nunique"),
            articulos_distintos=("articulo", "nunique"),
            unidades_totales=("unidades", "sum"),
            monto_neto_total=("importe_neto", "sum"),
        )
        .sort_values("monto_neto_total", ascending=False)
        .reset_index(drop=True)
    )
    t_max = vta["fecha"].max()
    rfm_full["recencia_dias"] = (t_max - rfm_full["ultima_compra"]).dt.days
    rfm_full["ticket_promedio"] = (
        rfm_full["monto_neto_total"] / rfm_full["frecuencia_facturas"]
    )
    rfm_full["cliente_id"] = [f"C-{i+1:04d}" for i in range(len(rfm_full))]
    rfm_full["primera_compra"] = rfm_full["primera_compra"].dt.strftime("%Y-%m-%d")
    rfm_full["ultima_compra"] = rfm_full["ultima_compra"].dt.strftime("%Y-%m-%d")

    rfm_cols = [
        "cliente_id",
        "cliente",
        "primera_compra",
        "ultima_compra",
        "recencia_dias",
        "frecuencia_facturas",
        "ticket_promedio",
        "lineas_distintas" if "lineas_distintas" in rfm_full else "lineas_compradas",
        "articulos_distintos",
        "unidades_totales",
        "monto_neto_total",
    ]
    rfm_full = rfm_full[rfm_cols]
    rfm_full.to_csv(PROC_DIR / "clientes_rfm.csv", index=False)

    client_id_map = dict(zip(rfm_full["cliente"], rfm_full["cliente_id"]))

    # Filter to catalog-linked product lines for Customer-Line modeling
    vta_model = vta_named[vta_named["linea"] != "SIN_LINEA_INV"].copy()

    t_prod = t_max                                  # 2026-10-09
    t_test = t_max - pd.Timedelta(days=90)          # 2026-07-11
    t_train = t_max - pd.Timedelta(days=180)        # 2026-04-12

    df_train = build_snapshot_features(vta_model, t_train, t_test, "train", client_id_map)
    df_test = build_snapshot_features(vta_model, t_test, t_prod, "test", client_id_map)
    df_prod = build_snapshot_features(vta_model, t_prod, None, "prod", client_id_map)

    full_features = pd.concat([df_train, df_test, df_prod], ignore_index=True)
    full_features.to_csv(PROC_DIR / "clientes_features.csv", index=False)

    # Check for any NaN/null values across all 21 features
    null_counts = int(full_features[FEATURE_COLS].isna().sum().sum())

    lines = [
        "===== RESUMEN STEP-07: INGENIERÍA DE CARACTERÍSTICAS (RFM Y AFINIDAD CLIENTE-LÍNEA) =====",
        f"Total clientes identificados anonimizados (C-0001..C-{len(rfm_full):04d}) : {len(rfm_full):,}",
        f"Total variables predictoras (features X)                         : {len(FEATURE_COLS)}",
        f"Valores nulos en matriz de características                       : {null_counts}",
        "",
        "--- Partición Temporal Estricta (Cero Fuga de Datos / Zero Data Leakage) ---",
        f"1. TRAIN (Corte: {t_train.strftime('%Y-%m-%d')} -> Target: 2026-04-13 a 2026-07-11):",
        f"   - Pares (cliente, línea) : {len(df_train):,}",
        f"   - Clientes únicos        : {df_train['cliente_id'].nunique():,}",
        f"   - Líneas únicas          : {df_train['linea'].nunique():,}",
        f"   - Clase positiva (y=1)   : {int(df_train['compro_90d'].sum()):,} ({df_train['compro_90d'].mean()*100:.2f}%)",
        "",
        f"2. TEST  (Corte: {t_test.strftime('%Y-%m-%d')} -> Target: 2026-07-12 a 2026-10-09):",
        f"   - Pares (cliente, línea) : {len(df_test):,}",
        f"   - Clientes únicos        : {df_test['cliente_id'].nunique():,}",
        f"   - Líneas únicas          : {df_test['linea'].nunique():,}",
        f"   - Clase positiva (y=1)   : {int(df_test['compro_90d'].sum()):,} ({df_test['compro_90d'].mean()*100:.2f}%)",
        "",
        f"3. PROD  (Corte: {t_prod.strftime('%Y-%m-%d')} -> Horizonte futuro 90 días):",
        f"   - Pares (cliente, línea) : {len(df_prod):,}",
        f"   - Clientes únicos        : {df_prod['cliente_id'].nunique():,}",
        f"   - Líneas únicas          : {df_prod['linea'].nunique():,}",
        "",
        "--- Top 10 Clientes B2B Anonimizados por Monto Histórico (clientes_rfm.csv) ---",
        rfm_full.drop(columns=["cliente"]).head(10).to_string(index=False),
    ]
    report_text = "\n".join(lines)
    print(report_text)
    (REP_DIR / "06_clientes_features_resumen.txt").write_text(
        report_text, encoding="utf-8"
    )


if __name__ == "__main__":
    main()
