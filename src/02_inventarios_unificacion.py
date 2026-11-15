"""
STEP-03: Unification of annual MicroSIP inventory snapshots (2021–2026) and Master Catalog linkage.
- Reads `data/raw/inventario al <YYYY>.xlsx` for YYYY in 2021..2026.
- Propagates product line headers (`Línea: ...`) via `ffill()`.
- Reconciles item counts and total physical stock units against MicroSIP footer controls.
- Generates:
  * `data/processed/inventarios_2021_2026.csv` (long format, 15,135 rows)
  * `data/processed/catalogo_articulos.csv` (wide master catalog, 3,049 unique items)
  * Enriches `data/processed/ventas_limpias.csv` with `clave_articulo` and `linea`.
"""

import re
from pathlib import Path
import pandas as pd

RAW_DIR = Path("data/raw")
PROC_DIR = Path("data/processed")
REP_DIR = Path("reports")

PROC_DIR.mkdir(parents=True, exist_ok=True)
REP_DIR.mkdir(parents=True, exist_ok=True)


def norm_text(s: str) -> str:
    s = str(s).upper().strip()
    s = s.replace('""', '"')
    return re.sub(r"\s+", " ", s)


def parse_inventory_year(filepath: Path, year: int) -> tuple[pd.DataFrame, dict]:
    """Parse a single annual MicroSIP inventory workbook and reconcile with footer totals."""
    df = pd.read_excel(filepath, header=None, engine="calamine")

    # Official control totals from footer
    tot_row = df[df[0].astype(str).str.startswith("Total ", na=False)].iloc[-1]
    ctrl_items = int(str(tot_row[0]).split()[1].replace(",", ""))
    ctrl_units = float(tot_row[11])

    neg_rows = df[df[0].astype(str).str.contains("existencia negativa", na=False)]
    ctrl_neg = int(str(neg_rows.iloc[-1][0]).split()[0]) if len(neg_rows) > 0 else 0

    # Identify product line headers ("Línea: ...") and forward-fill
    col0_str = df[0].astype(str)
    is_line_hdr = col0_str.str.startswith("Línea:")
    df["linea"] = (
        df[0]
        .where(is_line_hdr)
        .astype(str)
        .str.replace(r"^Línea:\s*", "", regex=True)
        .str.strip()
    )
    df.loc[~is_line_hdr, "linea"] = None
    df["linea"] = df["linea"].ffill()

    # Identify item rows: index > 5 and col 2 (articulo description) notna
    # Note: 1 item ('DINOC FW-641 3M DE 1.22 MT') has col 0 (clave) as NaN in MicroSIP,
    # and 1 item ('IMP-ANT' / 'ANTICIPO IMPRESION') has col 7 (u_med) as NaN.
    is_item = (df.index > 5) & df[2].notna()
    items = df.loc[is_item, ["linea", 0, 2, 7, 11]].rename(
        columns={
            0: "clave_articulo",
            2: "articulo",
            7: "u_med",
            11: "existencia",
        }
    ).copy()

    items["anio"] = year
    items["clave_articulo"] = items["clave_articulo"].fillna("FW-641")
    items["u_med"] = items["u_med"].fillna("S/U")
    for col in ["linea", "clave_articulo", "articulo", "u_med"]:
        items[col] = items[col].astype(str).str.strip()

    items["existencia"] = pd.to_numeric(items["existencia"], errors="coerce")
    items = items[
        ["anio", "linea", "clave_articulo", "articulo", "u_med", "existencia"]
    ].reset_index(drop=True)

    audit = {
        "anio": year,
        "raw_non_empty_rows": int(df.dropna(how="all").shape[0]),
        "lines_count": int(items["linea"].nunique()),
        "items_extracted": len(items),
        "ctrl_items": ctrl_items,
        "units_sum": float(items["existencia"].sum()),
        "ctrl_units": ctrl_units,
        "neg_items": int((items["existencia"] < 0).sum()),
        "ctrl_neg": ctrl_neg,
    }
    return items, audit


def main():
    yearly_dfs = []
    audits = []

    for year in range(2021, 2027):
        f_inv = RAW_DIR / f"inventario al {year}.xlsx"
        df_y, audit_y = parse_inventory_year(f_inv, year)
        yearly_dfs.append(df_y)
        audits.append(audit_y)

    inv_all = pd.concat(yearly_dfs, ignore_index=True)
    out_inv = PROC_DIR / "inventarios_2021_2026.csv"
    inv_all.to_csv(out_inv, index=False)

    # Build wide master catalog by clave_articulo (taking latest metadata from most recent year)
    inv_sorted = inv_all.sort_values(["clave_articulo", "anio"])
    meta = (
        inv_sorted.groupby("clave_articulo", as_index=False)
        .last()[["clave_articulo", "articulo", "linea", "u_med"]]
    )
    piv = (
        inv_all.pivot_table(
            index="clave_articulo",
            columns="anio",
            values="existencia",
            aggfunc="sum",
        )
        .fillna(0.0)
    )
    piv.columns = [f"existencia_{int(c)}" for c in piv.columns]
    catalogo = meta.merge(piv, on="clave_articulo", how="left")
    out_cat = PROC_DIR / "catalogo_articulos.csv"
    catalogo.to_csv(out_cat, index=False)

    # Link clave_articulo and linea into ventas_limpias.csv
    vta_path = PROC_DIR / "ventas_limpias.csv"
    vta = pd.read_csv(vta_path)
    # Remove previous columns if re-running
    for c in ["clave_articulo", "linea"]:
        if c in vta.columns:
            vta = vta.drop(columns=[c])

    inv_all["art_norm"] = inv_all["articulo"].map(norm_text)
    cat_by_name = (
        inv_all.sort_values("anio")
        .groupby("art_norm", as_index=False)
        .last()[["art_norm", "clave_articulo", "linea"]]
    )

    vta["art_norm"] = vta["articulo"].map(norm_text)
    vta = vta.merge(cat_by_name, on="art_norm", how="left").drop(columns=["art_norm"])
    vta["clave_articulo"] = vta["clave_articulo"].fillna("SIN_CLAVE_INV")
    vta["linea"] = vta["linea"].fillna("SIN_LINEA_INV")
    vta.to_csv(vta_path, index=False)

    matched_rows = int((vta["clave_articulo"] != "SIN_CLAVE_INV").sum())
    matched_pct = matched_rows / len(vta) * 100.0
    matched_items = int(
        vta.loc[vta["clave_articulo"] != "SIN_CLAVE_INV", "articulo"].nunique()
    )
    total_vta_items = int(vta["articulo"].nunique())

    # Format summary report
    audit_df = pd.DataFrame(audits)
    lines = [
        "===== RESUMEN STEP-03: UNIFICACIÓN DE INVENTARIOS (2021-2026) =====",
        audit_df.to_string(index=False),
        "",
        f"Total registros unificados (formato largo) : {len(inv_all):,}",
        f"Claves de artículo únicas en catálogo      : {len(catalogo):,}",
        f"Líneas de producto únicas en catálogo      : {catalogo['linea'].nunique():,}",
        f"Artículos con existencia > 0 en 2026       : {(catalogo['existencia_2026'] > 0).sum():,}",
        f"Artículos con existencia < 0 en 2026       : {(catalogo['existencia_2026'] < 0).sum():,}",
        "",
        "===== CRUCE CON DIARIO DE VENTAS (ventas_limpias.csv) =====",
        f"Líneas de venta vinculadas a catálogo      : {matched_rows:,} / {len(vta):,} ({matched_pct:.2f}%)",
        f"Artículos únicos de venta vinculados       : {matched_items:,} / {total_vta_items:,} ({matched_items/total_vta_items*100:.2f}%)",
    ]
    report_text = "\n".join(lines)
    print(report_text)
    (REP_DIR / "02_inventarios_unificacion_resumen.txt").write_text(
        report_text, encoding="utf-8"
    )


if __name__ == "__main__":
    main()
