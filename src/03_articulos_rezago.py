"""
STEP-04: Item-level feature engineering and Slow-Moving ('Rezagado') classification rule.
Generates `data/processed/articulos.csv` and `reports/03_articulos_rezago_resumen.txt`.
"""

import re
from pathlib import Path
import numpy as np
import pandas as pd

PROC_DIR = Path("data/processed")
REP_DIR = Path("reports")

PROC_DIR.mkdir(parents=True, exist_ok=True)
REP_DIR.mkdir(parents=True, exist_ok=True)


def norm_text(s: str) -> str:
    s = str(s).upper().strip()
    s = s.replace('""', '"')
    return re.sub(r"\s+", " ", s)


def main():
    cat = pd.read_csv(PROC_DIR / "catalogo_articulos.csv")
    vta = pd.read_csv(PROC_DIR / "ventas_limpias.csv")
    pv = pd.read_csv(PROC_DIR / "ventas_mostrador_acumulado.csv")

    vta["fecha"] = pd.to_datetime(vta["fecha"])
    t_min = vta["fecha"].min()
    t_max = vta["fecha"].max()
    total_days = int((t_max - t_min).days)
    total_months = total_days / 30.4375  # ~69.125 months (Jan 4, 2021 to Oct 9, 2026)

    # 1. Aggregate transactional sales (Facturas) by clave_articulo
    vta_linked = vta[vta["clave_articulo"] != "SIN_CLAVE_INV"].copy()
    agg_fac = (
        vta_linked.groupby("clave_articulo", as_index=False)
        .agg(
            primera_venta=("fecha", "min"),
            ultima_venta=("fecha", "max"),
            num_facturas=("folio", "nunique"),
            clientes_unicos_fac=("cliente", "nunique"),
            unidades_vendidas=("unidades", "sum"),
            importe_neto_total=("importe_neto", "sum"),
            precio_unitario_prom=("precio_unitario", "mean"),
        )
    )

    # 2. Aggregate cumulative POS sales (Mostrador) by normalized item description
    cat["art_norm"] = cat["articulo"].map(norm_text)
    pv["art_norm"] = pv["articulo"].map(norm_text)
    agg_pv = (
        pv.groupby("art_norm", as_index=False)
        .agg(
            unidades_mostrador=("unidades", "sum"),
            importe_mostrador=("importe_neto", "sum"),
            clientes_unicos_pv=("cliente", "nunique"),
        )
    )

    # 3. Merge onto master catalog
    df = (
        cat.merge(agg_fac, on="clave_articulo", how="left")
        .merge(agg_pv, on="art_norm", how="left")
        .drop(columns=["art_norm"])
    )

    df["existencia_actual"] = df["existencia_2026"]
    for col in [
        "num_facturas",
        "clientes_unicos_fac",
        "unidades_vendidas",
        "importe_neto_total",
        "unidades_mostrador",
        "importe_mostrador",
        "clientes_unicos_pv",
    ]:
        df[col] = df[col].fillna(0.0)

    df["num_facturas"] = df["num_facturas"].astype(int)
    df["clientes_unicos_fac"] = df["clientes_unicos_fac"].astype(int)
    df["clientes_unicos_pv"] = df["clientes_unicos_pv"].astype(int)

    # 4. Compute recency (dias_sin_venta) and monthly sales velocity
    df["dias_sin_venta"] = (
        (t_max - df["ultima_venta"]).dt.days.fillna(total_days).astype(int)
    )
    df["primera_venta"] = df["primera_venta"].dt.strftime("%Y-%m-%d").fillna("SIN_VENTA")
    df["ultima_venta"] = df["ultima_venta"].dt.strftime("%Y-%m-%d").fillna("SIN_VENTA")

    df["venta_mensual"] = df["unidades_vendidas"] / total_months
    df["meses_cobertura"] = np.where(
        df["venta_mensual"] > 0,
        df["existencia_actual"] / df["venta_mensual"],
        np.where(df["existencia_actual"] > 0, np.inf, 0.0),
    )

    # 5. Compute 75th percentile of finite coverage among items with positive stock in 2026
    in_stock_mask = df["existencia_actual"] > 0
    finite_cov = df.loc[
        in_stock_mask & np.isfinite(df["meses_cobertura"]), "meses_cobertura"
    ]
    q75_cov = float(finite_cov.quantile(0.75))
    median_cov = float(finite_cov.quantile(0.50))

    # 6. Slow-Moving ('Rezagado') Business Rule
    #    Candidate items must have positive current stock in 2026 (existencia_actual > 0).
    #    - Condition 1: dias_sin_venta >= 90 (includes items never sold in 2021-2026)
    #    - Condition 2: dias_sin_venta >= 30 AND (meses_cobertura >= 6.0 OR meses_cobertura >= Q75)
    df["condicion_1_inactividad_90d"] = (
        in_stock_mask & (df["dias_sin_venta"] >= 90)
    ).astype(int)
    df["condicion_2_sobrestock_30d"] = (
        in_stock_mask
        & (df["dias_sin_venta"] >= 30)
        & ((df["meses_cobertura"] >= 6.0) | (df["meses_cobertura"] >= q75_cov))
    ).astype(int)
    df["rezagado"] = (
        (df["condicion_1_inactividad_90d"] == 1)
        | (df["condicion_2_sobrestock_30d"] == 1)
    ).astype(int)

    # Detailed mutually-exclusive category for reporting & EDA
    conds = [
        ~in_stock_mask,
        in_stock_mask & (df["unidades_vendidas"] == 0),
        in_stock_mask & (df["unidades_vendidas"] > 0) & (df["dias_sin_venta"] >= 90),
        in_stock_mask & (df["dias_sin_venta"] < 90) & (df["condicion_2_sobrestock_30d"] == 1),
    ]
    choices = [
        "0_Sin_Existencia_2026",
        "1a_Sin_Venta_Historica",
        "1b_Inactivo_90d_Mas",
        "2_Sobrestock_30_89d",
    ]
    df["categoria_rezago"] = np.select(conds, choices, default="3_Rotacion_Activa")

    out_csv = PROC_DIR / "articulos.csv"
    df.to_csv(out_csv, index=False)

    # Summary statistics for reporting
    cat_summary = (
        df.groupby("categoria_rezago", as_index=False)
        .agg(
            articulos=("clave_articulo", "count"),
            unidades_stock_2026=("existencia_actual", "sum"),
            unidades_vendidas_hist=("unidades_vendidas", "sum"),
            importe_historico_mxn=("importe_neto_total", "sum"),
        )
    )

    top_lines_rezago = (
        df[df["rezagado"] == 1]
        .groupby("linea", as_index=False)
        .agg(
            articulos_rezagados=("clave_articulo", "count"),
            unidades_rezagadas=("existencia_actual", "sum"),
        )
        .sort_values("articulos_rezagados", ascending=False)
        .head(15)
    )

    lines = [
        "===== RESUMEN STEP-04: TABLA DE ARTÍCULOS Y REGLA DE REZAGO =====",
        f"Fecha de corte (T_max)                       : {t_max.strftime('%Y-%m-%d')}",
        f"Ventana histórica de observación             : {total_days:,} días ({total_months:.2f} meses)",
        f"Total artículos en catálogo maestro          : {len(df):,}",
        f"Artículos con existencia actual > 0 (2026)   : {int(in_stock_mask.sum()):,}",
        f"Artículos sin existencia en 2026 (<= 0)      : {int((~in_stock_mask).sum()):,}",
        f"Mediana de cobertura (con ventas, stock>0)   : {median_cov:.2f} meses",
        f"Percentil 75 de cobertura (Q75, stock>0)     : {q75_cov:.2f} meses",
        "",
        "--- Conteo por Condición de Rezago (sobre 2,711 artículos con stock > 0) ---",
        f"Cumplen Condición 1 (dias_sin_venta >= 90)   : {int(df['condicion_1_inactividad_90d'].sum()):,} ({df['condicion_1_inactividad_90d'].sum()/in_stock_mask.sum()*100:.2f}%)",
        f"  * 1a. Sin venta en facturas (2021-2026)    : {int((df['categoria_rezago']=='1a_Sin_Venta_Historica').sum()):,}",
        f"  * 1b. Con ventas previas e inactivo >=90d  : {int((df['categoria_rezago']=='1b_Inactivo_90d_Mas').sum()):,}",
        f"Cumplen Condición 2 (dias>=30 y cob>=6m/Q75) : {int(df['condicion_2_sobrestock_30d'].sum()):,} ({df['condicion_2_sobrestock_30d'].sum()/in_stock_mask.sum()*100:.2f}%)",
        f"  * Exclusivos Condición 2 (30<=dias<90)     : {int((df['categoria_rezago']=='2_Sobrestock_30_89d').sum()):,}",
        f"TOTAL ARTÍCULOS REZAGADOS (rezagado == 1)    : {int(df['rezagado'].sum()):,} / {int(in_stock_mask.sum()):,} ({df['rezagado'].sum()/in_stock_mask.sum()*100:.2f}%)",
        f"TOTAL ARTÍCULOS ROTACIÓN ACTIVA (rezagado=0) : {int((df['categoria_rezago']=='3_Rotacion_Activa').sum()):,} / {int(in_stock_mask.sum()):,} ({(df['categoria_rezago']=='3_Rotacion_Activa').sum()/in_stock_mask.sum()*100:.2f}%)",
        "",
        "--- Desglose por Categoría Mutuamente Excluyente ---",
        cat_summary.to_string(index=False),
        "",
        "--- Top 15 Líneas con Mayor Número de Artículos Rezagados ---",
        top_lines_rezago.to_string(index=False),
    ]
    report_text = "\n".join(lines)
    print(report_text)
    (REP_DIR / "03_articulos_rezago_resumen.txt").write_text(
        report_text, encoding="utf-8"
    )


if __name__ == "__main__":
    main()
