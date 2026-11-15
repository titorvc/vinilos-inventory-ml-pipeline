"""
STEP-02: Flattening and cleaning of MicroSIP sales exports.
- Primary transactional dataset: VENTAS ENERO 2021 A OCT 2026 DIARIO VENTAS.xlsx
  (Hierarchical block format: Document header -> Item lines; includes 'Cancelado' flags)
- Secondary aggregated POS dataset: VENTAS ENERO 2021 A OCT 2026 DIARIO PUNTO DE VENTAS.xlsx
  (Hierarchical block format: Item summary -> Customer breakdown; includes 'Continuación ...' breaks)
"""

from pathlib import Path
import pandas as pd

RAW_DIR = Path("data/raw")
PROC_DIR = Path("data/processed")
REP_DIR = Path("reports")

PROC_DIR.mkdir(parents=True, exist_ok=True)
REP_DIR.mkdir(parents=True, exist_ok=True)


def clean_diario_ventas(filepath: Path) -> tuple[pd.DataFrame, dict]:
    """Flatten hierarchical MicroSIP Sales Journal (Diario de Ventas) and filter cancelled invoices."""
    df = pd.read_excel(filepath, header=None, engine="calamine")

    # Extract official footer control totals before cleaning
    footer_row = df[df[0].astype(str).str.startswith("Total", na=False)].iloc[-1]
    footer_doc_net = float(footer_row[11])
    footer_doc_tax = float(footer_row[13])
    footer_doc_tot = float(footer_row[15])

    # 1. Identify document header rows (rows after index 5 where col 0 is a date/timestamp)
    col0_str = df[0].astype(str)
    is_doc_hdr = (
        df[0].notna()
        & (df.index > 5)
        & (~col0_str.str.startswith("Total"))
        & (df[0] != "Cancelado")
    )

    # 2. Detect cancelled documents: in MicroSIP exports, a cancelled invoice has
    #    'Cancelado' in column 0 on the row immediately following the document header (idx + 1)
    next_row_cancel = df[0].shift(-1) == "Cancelado"

    # 3. Create document-level columns on header rows and forward-fill (ffill) to item rows
    df["fecha"] = df[0].where(is_doc_hdr)
    df["folio"] = df[1].where(is_doc_hdr)
    df["cliente"] = df[3].where(is_doc_hdr)
    df["doc_cancelado"] = next_row_cancel.where(is_doc_hdr)

    df[["fecha", "folio", "cliente", "doc_cancelado"]] = df[
        ["fecha", "folio", "cliente", "doc_cancelado"]
    ].ffill()

    # 4. Identify item detail rows:
    #    - After index 5
    #    - Column 0 is NaN (not a doc header, not 'Cancelado', not 'Total...')
    #    - Column 3 is notna and not 'Artículo' (item subheader)
    is_item_subhdr = (df[3] == "Artículo") & (df[10] == "Unidades")
    is_item_row = (df.index > 5) & df[0].isna() & df[3].notna() & (~is_item_subhdr)

    items_all = df.loc[is_item_row].copy()

    # Rename and cast item columns
    items_all = items_all.rename(
        columns={
            3: "articulo",
            10: "unidades",
            11: "u_med",
            13: "precio_unitario",
            15: "descuento_pct",
            17: "importe_neto",
        }
    )[
        [
            "fecha",
            "folio",
            "cliente",
            "doc_cancelado",
            "articulo",
            "unidades",
            "u_med",
            "precio_unitario",
            "descuento_pct",
            "importe_neto",
        ]
    ]

    items_all["fecha"] = pd.to_datetime(items_all["fecha"])
    for col in ["folio", "cliente", "articulo", "u_med"]:
        items_all[col] = items_all[col].astype(str).str.strip()

    for col in ["unidades", "precio_unitario", "descuento_pct", "importe_neto"]:
        items_all[col] = pd.to_numeric(items_all[col], errors="coerce")

    # Separate active vs cancelled line items
    active_items = items_all[~items_all["doc_cancelado"].astype(bool)].drop(
        columns=["doc_cancelado"]
    ).reset_index(drop=True)
    cancelled_items = items_all[items_all["doc_cancelado"].astype(bool)]

    # Compute document-level net sum on active documents
    active_doc_net_sum = pd.to_numeric(
        df.loc[is_doc_hdr & (~next_row_cancel), 11], errors="coerce"
    ).sum()

    stats = {
        "raw_rows": len(df),
        "non_empty_rows": int(df.dropna(how="all").shape[0]),
        "total_docs": int(is_doc_hdr.sum()),
        "cancelled_docs": int((is_doc_hdr & next_row_cancel).sum()),
        "active_docs": int((is_doc_hdr & (~next_row_cancel)).sum()),
        "total_item_rows": len(items_all),
        "cancelled_item_rows": len(cancelled_items),
        "active_item_rows": len(active_items),
        "unique_clients": int(active_items["cliente"].nunique()),
        "unique_items": int(active_items["articulo"].nunique()),
        "date_min": str(active_items["fecha"].min().date()),
        "date_max": str(active_items["fecha"].max().date()),
        "footer_net_sum": footer_doc_net,
        "footer_tax_sum": footer_doc_tax,
        "footer_tot_sum": footer_doc_tot,
        "active_doc_net_sum": float(active_doc_net_sum),
        "active_item_net_sum": float(active_items["importe_neto"].sum()),
        "cancelled_item_net_sum": float(cancelled_items["importe_neto"].sum()),
        "venta_publico_rows": int((active_items["cliente"] == "VENTA PUBLICO").sum()),
        "venta_publico_net": float(
            active_items.loc[active_items["cliente"] == "VENTA PUBLICO", "importe_neto"].sum()
        ),
    }
    return active_items, stats


def clean_punto_de_ventas(filepath: Path) -> tuple[pd.DataFrame, dict]:
    """Flatten hierarchical MicroSIP POS summary (Ventas por artículo - Mostrador)."""
    df = pd.read_excel(filepath, header=None, engine="calamine")

    footer_row = df[df[0].astype(str).str.startswith("Total", na=False)].iloc[-1]
    footer_units = float(footer_row[9])
    footer_net = float(footer_row[12])

    # Item header rows have col 0 notna (after row 6), excluding 'Total...' and 'Continuación ...'
    col0_str = df[0].astype(str)
    is_item_hdr = (
        df[0].notna()
        & (df.index > 6)
        & (~col0_str.str.startswith("Total"))
        & (df[6] != "Continuación ...")
    )

    df["articulo"] = df[0].where(is_item_hdr).ffill()
    df["u_med"] = df[6].where(is_item_hdr).ffill()

    # Client detail rows have col 0 NaN, col 1 notna and != 'Cliente'
    is_client_row = (df.index > 6) & df[0].isna() & df[1].notna() & (df[1] != "Cliente")

    pv_clean = df.loc[is_client_row, ["articulo", "u_med", 1, 9, 12]].rename(
        columns={1: "cliente", 9: "unidades", 12: "importe_neto"}
    ).copy()

    for col in ["articulo", "u_med", "cliente"]:
        pv_clean[col] = pv_clean[col].astype(str).str.strip()
    for col in ["unidades", "importe_neto"]:
        pv_clean[col] = pd.to_numeric(pv_clean[col], errors="coerce")

    pv_clean = pv_clean.reset_index(drop=True)

    stats = {
        "pv_raw_rows": int(df.dropna(how="all").shape[0]),
        "pv_client_item_rows": len(pv_clean),
        "pv_unique_items": int(pv_clean["articulo"].nunique()),
        "pv_unique_clients": int(pv_clean["cliente"].nunique()),
        "pv_units_sum": float(pv_clean["unidades"].sum()),
        "pv_footer_units": footer_units,
        "pv_net_sum": float(pv_clean["importe_neto"].sum()),
        "pv_footer_net": footer_net,
    }
    return pv_clean, stats


def main():
    f_vta = RAW_DIR / "VENTAS ENERO 2021 A OCT 2026 DIARIO VENTAS.xlsx"
    f_pv = RAW_DIR / "VENTAS ENERO 2021 A OCT 2026 DIARIO PUNTO DE VENTAS.xlsx"

    ventas_df, vta_stats = clean_diario_ventas(f_vta)
    pv_df, pv_stats = clean_punto_de_ventas(f_pv)

    out_vta = PROC_DIR / "ventas_limpias.csv"
    out_pv = PROC_DIR / "ventas_mostrador_acumulado.csv"

    ventas_df.to_csv(out_vta, index=False)
    pv_df.to_csv(out_pv, index=False)

    lines = [
        "===== RESUMEN STEP-02: APLANADO Y LIMPIEZA DE VENTAS =====",
        f"Archivo primario: {f_vta.name}",
        f"  Filas no vacías leídas         : {vta_stats['non_empty_rows']:,}",
        f"  Documentos totales detectados  : {vta_stats['total_docs']:,}",
        f"  Documentos cancelados          : {vta_stats['cancelled_docs']:,}",
        f"  Documentos activos válidos     : {vta_stats['active_docs']:,}",
        f"  Líneas de artículo totales     : {vta_stats['total_item_rows']:,}",
        f"  Líneas de artículo canceladas  : {vta_stats['cancelled_item_rows']:,}",
        f"  Líneas de artículo activas     : {vta_stats['active_item_rows']:,}",
        f"  Clientes únicos (activos)      : {vta_stats['unique_clients']:,}",
        f"  Artículos únicos (activos)     : {vta_stats['unique_items']:,}",
        f"  Rango de fechas                : {vta_stats['date_min']} a {vta_stats['date_max']}",
        f"  Importe neto control MicroSIP  : ${vta_stats['footer_net_sum']:,.2f} MXN",
        f"  Importe neto docs activos      : ${vta_stats['active_doc_net_sum']:,.2f} MXN",
        f"  Importe neto suma de líneas    : ${vta_stats['active_item_net_sum']:,.2f} MXN",
        f"  Importe neto docs cancelados   : ${vta_stats['cancelled_item_net_sum']:,.2f} MXN",
        f"  Líneas VENTA PUBLICO           : {vta_stats['venta_publico_rows']:,} (${vta_stats['venta_publico_net']:,.2f} MXN)",
        "",
        f"Archivo secundario (Mostrador acumulado): {f_pv.name}",
        f"  Filas no vacías leídas         : {pv_stats['pv_raw_rows']:,}",
        f"  Pares (artículo, cliente)      : {pv_stats['pv_client_item_rows']:,}",
        f"  Artículos únicos mostrador     : {pv_stats['pv_unique_items']:,}",
        f"  Clientes únicos mostrador      : {pv_stats['pv_unique_clients']:,}",
        f"  Unidades suma vs control       : {pv_stats['pv_units_sum']:,.4f} vs {pv_stats['pv_footer_units']:,.4f}",
        f"  Importe neto suma vs control   : ${pv_stats['pv_net_sum']:,.2f} vs ${pv_stats['pv_footer_net']:,.2f} MXN",
        "",
        "Primeras 5 filas de data/processed/ventas_limpias.csv:",
        ventas_df.head(5).to_string(),
    ]
    report_text = "\n".join(lines)
    print(report_text)
    (REP_DIR / "01_ventas_limpieza_resumen.txt").write_text(report_text, encoding="utf-8")


if __name__ == "__main__":
    main()
