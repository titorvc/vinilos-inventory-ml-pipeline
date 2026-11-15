"""
STEP-06: Exploratory Data Analysis (EDA) and Publication-Quality Figure Generation.
Generates 3 high-resolution figures (300 DPI) for the LaTeX report in:
- `/home/titorvc/Downloads/Formato_Estadias___TSU/Formato_Estadias___TSU/Figures/`
- `reports/figures/`
and writes quantitative EDA insights to `reports/05_eda_resumen.txt`.
"""

import shutil
from pathlib import Path
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

PROC_DIR = Path("data/processed")
REP_DIR = Path("reports")
FIG_LOCAL = REP_DIR / "figures"
FIG_LATEX = Path(
    "/home/titorvc/Downloads/Formato_Estadias___TSU/Formato_Estadias___TSU/Figures"
)

FIG_LOCAL.mkdir(parents=True, exist_ok=True)
FIG_LATEX.mkdir(parents=True, exist_ok=True)

plt.rcParams.update(
    {
        "font.family": "sans-serif",
        "font.size": 10,
        "axes.titlesize": 11,
        "axes.titleweight": "bold",
        "axes.labelsize": 10,
        "xtick.labelsize": 9,
        "ytick.labelsize": 9,
        "legend.fontsize": 9,
        "figure.dpi": 300,
    }
)


def save_both(fig: plt.Figure, filename: str) -> None:
    local_path = FIG_LOCAL / filename
    latex_path = FIG_LATEX / filename
    fig.savefig(local_path, dpi=300, bbox_inches="tight")
    shutil.copy2(local_path, latex_path)
    plt.close(fig)


def main():
    vta = pd.read_csv(PROC_DIR / "ventas_limpias.csv")
    inv = pd.read_csv(PROC_DIR / "inventarios_2021_2026.csv")
    art = pd.read_csv(PROC_DIR / "articulos.csv")
    val = pd.read_csv(PROC_DIR / "validacion_bodega_resumen.csv")

    vta["fecha"] = pd.to_datetime(vta["fecha"])
    vta["anio"] = vta["fecha"].dt.year
    vta["anio_mes"] = vta["fecha"].dt.to_period("M").dt.to_timestamp()

    # =========================================================================
    # FIGURE 1: Longitudinal Sales & Inventory Evolution (2021–2026)
    # =========================================================================
    monthly = (
        vta.groupby("anio_mes", as_index=False)
        .agg(
            importe_mxn=("importe_neto", "sum"),
            facturas=("folio", "nunique"),
        )
        .sort_values("anio_mes")
    )
    monthly["importe_millones"] = monthly["importe_mxn"] / 1e6
    monthly["ma3_millones"] = monthly["importe_millones"].rolling(3, min_periods=1).mean()

    inv_yearly = (
        inv.groupby("anio", as_index=False)
        .agg(
            items=("clave_articulo", "count"),
            unidades=("existencia", "sum"),
        )
        .sort_values("anio")
    )

    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(12, 4.4))

    ax1.bar(
        monthly["anio_mes"],
        monthly["importe_millones"],
        width=22,
        color="#93c5fd",
        alpha=0.75,
        label="Monthly Net Sales",
    )
    ax1.plot(
        monthly["anio_mes"],
        monthly["ma3_millones"],
        color="#1d4ed8",
        linewidth=2.0,
        label="3-Month Moving Avg.",
    )
    ax1.set_title("(a) Monthly Invoiced Net Revenue (2021–Oct 2026)")
    ax1.set_xlabel("Transaction Month")
    ax1.set_ylabel("Net Revenue (Millions MXN)")
    ax1.grid(axis="y", linestyle="--", alpha=0.4)
    ax1.legend(loc="upper left")

    color_bars = "#334155"
    color_line = "#dc2626"
    ax2.bar(
        inv_yearly["anio"].astype(str),
        inv_yearly["unidades"] / 1e3,
        color=color_bars,
        alpha=0.82,
        width=0.55,
        label="Physical Stock (Thousands Units)",
    )
    ax2.set_title("(b) Annual Inventory Stock & Active SKUs (2021–2026)")
    ax2.set_xlabel("Inventory Snapshot Year")
    ax2.set_ylabel("Total Physical Stock (Thousands of Units)", color=color_bars)
    ax2.grid(axis="y", linestyle="--", alpha=0.4)

    ax2_t = ax2.twinx()
    ax2_t.plot(
        inv_yearly["anio"].astype(str),
        inv_yearly["items"],
        color=color_line,
        marker="o",
        linewidth=2.2,
        label="Stocked SKUs Count",
    )
    ax2_t.set_ylabel("Number of Stocked Items (SKUs)", color=color_line)
    ax2_t.tick_params(axis="y", labelcolor=color_line)

    fig.tight_layout()
    save_both(fig, "eda_sales_trend.png")

    # =========================================================================
    # FIGURE 2: Pareto Asymmetry & Top Slow-Moving Product Lines
    # =========================================================================
    stocked = art[art["existencia_actual"] > 0].copy()
    cat_order = [
        "1a_Sin_Venta_Historica",
        "1b_Inactivo_90d_Mas",
        "2_Sobrestock_30_89d",
        "3_Rotacion_Activa",
    ]
    cat_labels = [
        "Cat. 1a: Zero Sales\n(Dead Stock)",
        "Cat. 1b: Inactive\n(>= 90 Days)",
        "Cat. 2: Overstock\n(30–89d, >=6m Cov.)",
        "Cat. 3: Active\nRotation",
    ]
    cat_df = (
        stocked.groupby("categoria_rezago")
        .agg(
            items=("clave_articulo", "count"),
            units=("existencia_actual", "sum"),
            rev=("importe_neto_total", "sum"),
        )
        .reindex(cat_order)
    )
    cat_df["items_pct"] = cat_df["items"] / cat_df["items"].sum() * 100.0
    cat_df["units_pct"] = cat_df["units"] / cat_df["units"].sum() * 100.0
    cat_df["rev_pct"] = cat_df["rev"] / cat_df["rev"].sum() * 100.0

    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(12.2, 4.6))
    x = np.arange(len(cat_order))
    w = 0.26
    b1 = ax1.bar(x - w, cat_df["items_pct"], width=w, color="#dc2626", label="% of Stocked SKUs (N=2,711)")
    b2 = ax1.bar(x, cat_df["units_pct"], width=w, color="#f59e0b", label="% of 2026 Physical Units")
    b3 = ax1.bar(x + w, cat_df["rev_pct"], width=w, color="#16a34a", label="% of Historical Revenue")

    ax1.set_xticks(x)
    ax1.set_xticklabels(cat_labels)
    ax1.set_ylabel("Percentage Share (%)")
    ax1.set_ylim(0, 80)
    ax1.set_title("(a) Pareto Inversion: SKUs vs. Physical Stock vs. Revenue")
    ax1.grid(axis="y", linestyle="--", alpha=0.4)
    ax1.legend(loc="upper left")

    for bars in [b1, b2, b3]:
        for bar in bars:
            h = bar.get_height()
            ax1.annotate(
                f"{h:.1f}%",
                xy=(bar.get_x() + bar.get_width() / 2, h),
                xytext=(0, 2),
                textcoords="offset points",
                ha="center",
                va="bottom",
                fontsize=7.5,
            )

    top_lines = (
        stocked[stocked["rezagado"] == 1]
        .groupby("linea", as_index=False)["clave_articulo"]
        .count()
        .rename(columns={"clave_articulo": "rezagados"})
        .sort_values("rezagados", ascending=True)
        .tail(12)
    )
    bars_l = ax2.barh(
        top_lines["linea"].str.slice(0, 28),
        top_lines["rezagados"],
        color="#1e3a8a",
        alpha=0.85,
    )
    ax2.set_title("(b) Top 12 Product Lines by Slow-Moving SKUs")
    ax2.set_xlabel("Number of Slow-Moving Items (rezagado = 1)")
    ax2.set_xlim(0, top_lines["rezagados"].max() * 1.15)
    ax2.grid(axis="x", linestyle="--", alpha=0.4)
    for bar in bars_l:
        w_val = bar.get_width()
        ax2.annotate(
            f"{int(w_val)}",
            xy=(w_val, bar.get_y() + bar.get_height() / 2),
            xytext=(4, 0),
            textcoords="offset points",
            ha="left",
            va="center",
            fontsize=8,
        )

    fig.tight_layout()
    save_both(fig, "eda_slow_moving_pareto.png")

    # =========================================================================
    # FIGURE 3: Warehouse Audit Concordance Across 9 Product Families
    # =========================================================================
    val_sorted = val.sort_values("concordancia_pct", ascending=True).copy()
    p_1a = val_sorted["sin_venta_1a"] / val_sorted["stock_items"] * 100.0
    p_1b = val_sorted["inactivo_1b"] / val_sorted["stock_items"] * 100.0
    p_2 = val_sorted["sobrestock_2"] / val_sorted["stock_items"] * 100.0
    p_act = val_sorted["activos"] / val_sorted["stock_items"] * 100.0

    fig, ax = plt.subplots(figsize=(9.5, 4.4))
    y_pos = np.arange(len(val_sorted))
    labels_y = [
        f"{row['familia_bodega'][:30]} (n={row['stock_items']})"
        for _, row in val_sorted.iterrows()
    ]

    ax.barh(y_pos, p_1a, color="#991b1b", label="Cat. 1a: Zero Sales (Dead Stock)")
    ax.barh(y_pos, p_1b, left=p_1a, color="#ea580c", label="Cat. 1b: Inactive >= 90 Days")
    ax.barh(y_pos, p_2, left=p_1a + p_1b, color="#facc15", label="Cat. 2: Overstock (30–89d, >=6m)")
    ax.barh(
        y_pos,
        p_act,
        left=p_1a + p_1b + p_2,
        color="#cbd5e1",
        label="Cat. 3: Active Rotation (rezagado = 0)",
    )

    ax.set_yticks(y_pos)
    ax.set_yticklabels(labels_y)
    ax.set_xlabel("Proportion of Stocked Family SKUs (%)")
    ax.set_xlim(0, 112)
    ax.set_title("Slow-Moving Rule Concordance Across the 9 Warehouse-Audited Product Families")
    ax.axvline(91.62, color="#1e293b", linestyle="--", linewidth=1.2, label="Overall Concordance (91.62%)")
    ax.legend(loc="lower left", ncol=2, framealpha=0.92)

    for idx, (_, row) in enumerate(val_sorted.iterrows()):
        pct = row["concordancia_pct"]
        ax.annotate(
            f"{pct:.1f}% ({row['rezagados']}/{row['stock_items']})",
            xy=(100.5, idx),
            va="center",
            ha="left",
            fontsize=8.5,
            fontweight="bold",
        )

    fig.tight_layout()
    save_both(fig, "eda_warehouse_validation.png")

    # Compute annual sales breakdown and customer concentration for report
    yearly_sales = (
        vta.groupby("anio", as_index=False)
        .agg(
            facturas=("folio", "nunique"),
            lineas=("articulo", "count"),
            clientes=("cliente", "nunique"),
            unidades=("unidades", "sum"),
            importe_neto=("importe_neto", "sum"),
        )
        .sort_values("anio")
    )

    named_vta = vta[vta["cliente"] != "VENTA PUBLICO"]
    client_rev = (
        named_vta.groupby("cliente", as_index=False)["importe_neto"]
        .sum()
        .sort_values("importe_neto", ascending=False)
    )
    top10_pct_clients = max(1, int(len(client_rev) * 0.10))
    top10_rev_share = (
        client_rev.head(top10_pct_clients)["importe_neto"].sum()
        / client_rev["importe_neto"].sum()
        * 100.0
    )

    lines = [
        "===== RESUMEN STEP-06: ANÁLISIS EXPLORATORIO DE DATOS (EDA) =====",
        "1. Evolución Anual de Ventas Facturadas (2021 - Oct 2026):",
        yearly_sales.to_string(index=False),
        "",
        "2. Concentración de Clientes (excluyendo VENTA PUBLICO):",
        f"  Clientes identificados con nombre/razón social : {len(client_rev):,}",
        f"  Ingreso total clientes identificados           : ${client_rev['importe_neto'].sum():,.2f} MXN (86.61% del total)",
        f"  Ingreso VENTA PUBLICO (mostrador en facturas)  : ${vta.loc[vta['cliente']=='VENTA PUBLICO', 'importe_neto'].sum():,.2f} MXN (13.39% del total)",
        f"  Top 10% de clientes ({top10_pct_clients} clientes) concentra : {top10_rev_share:.2f}% del ingreso B2B",
        "",
        "3. Figuras generadas (300 DPI):",
        f"  - {FIG_LATEX / 'eda_sales_trend.png'}",
        f"  - {FIG_LATEX / 'eda_slow_moving_pareto.png'}",
        f"  - {FIG_LATEX / 'eda_warehouse_validation.png'}",
    ]
    report_text = "\n".join(lines)
    print(report_text)
    (REP_DIR / "05_eda_resumen.txt").write_text(report_text, encoding="utf-8")


if __name__ == "__main__":
    main()
