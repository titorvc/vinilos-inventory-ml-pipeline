"""
STEP-09: Scoring y ranking cliente-articulo rezagado.
Cruza las probabilidades de compra por linea (Random Forest en split prod)
con el inventario rezagado activo para priorizar oportunidades comerciales.
"""

import logging
from pathlib import Path
import numpy as np
import pandas as pd

logging.basicConfig(level=logging.INFO, format="%(asctime)s [%(levelname)s] %(message)s")

BASE_DIR = Path(__file__).resolve().parent.parent
DATA_DIR = BASE_DIR / "data" / "processed"


def main() -> None:
    pred_path = DATA_DIR / "predicciones_prod_linea.csv"
    art_path = DATA_DIR / "articulos.csv"

    logging.info("Cargando predicciones prod y catalogo de articulos...")
    preds = pd.read_csv(pred_path)
    arts = pd.read_csv(art_path)

    # Filtrar articulos rezagados con existencia fisica > 0
    rez = arts[(arts["rezagado"] == 1) & (arts["existencia_actual"] > 0)].copy()
    logging.info(f"Articulos rezagados activos: {len(rez):,} de {len(arts):,} totales.")

    # Seleccionar columnas relevantes de predicciones y articulos
    pred_cols = [
        "cliente_id", "cliente", "linea", "prob_compra_90d",
        "recencia_cliente_dias", "frecuencia_cliente_facturas",
        "monto_cliente_total", "afinidad_monto_pct"
    ]
    preds_sub = preds[pred_cols].copy()

    art_cols = [
        "clave_articulo", "articulo", "linea", "u_med",
        "existencia_actual", "dias_sin_venta", "meses_cobertura",
        "precio_unitario_prom", "categoria_rezago"
    ]
    rez_sub = rez[art_cols].copy()

    # Cruce cliente-linea x articulo rezagado
    pares = preds_sub.merge(rez_sub, on="linea", how="inner")
    logging.info(f"Total de pares (cliente, articulo rezagado) generados: {len(pares):,}")

    # Calcular factor de urgencia de rezago (normalizado 0..1 usando log1p de dias_sin_venta)
    dias_norm = np.log1p(pares["dias_sin_venta"].clip(lower=0))
    max_dias_norm = dias_norm.max() if dias_norm.max() > 0 else 1.0
    pares["urgencia_rezago"] = dias_norm / max_dias_norm

    # Score compuesto: 75% probabilidad de compra RF + 25% urgencia de rezago
    pares["score_prioridad"] = (
        0.75 * pares["prob_compra_90d"] + 0.25 * pares["urgencia_rezago"]
    ).round(6)

    # Ordenar por cliente y score descendente, asignar rango por cliente
    pares = pares.sort_values(
        ["cliente_id", "score_prioridad", "prob_compra_90d", "existencia_actual"],
        ascending=[True, False, False, False],
    ).reset_index(drop=True)
    pares["rank_cliente"] = pares.groupby("cliente_id").cumcount() + 1

    # Guardar ranking completo (Top 5 por cliente para mantener tamano manejable)
    top5_cliente = pares[pares["rank_cliente"] <= 5].copy()
    out_ranking = DATA_DIR / "ranking_cliente_articulo.csv"
    top5_cliente.to_csv(out_ranking, index=False)

    # Top oportunidades globales (prob_compra_90d >= 0.50, Top 1 por cliente o Top 200)
    top_global = (
        top5_cliente[top5_cliente["prob_compra_90d"] >= 0.50]
        .sort_values("score_prioridad", ascending=False)
        .head(300)
        .reset_index(drop=True)
    )
    out_top = DATA_DIR / "top_oportunidades_rezago.csv"
    top_global.to_csv(out_top, index=False)

    logging.info(f"Guardado {out_ranking.name}: {len(top5_cliente):,} filas ({top5_cliente['cliente_id'].nunique():,} clientes).")
    logging.info(f"Guardado {out_top.name}: {len(top_global):,} oportunidades con prob >= 0.50.")
    logging.info(f"Articulos rezagados cubiertos en Top-5/cliente: {top5_cliente['clave_articulo'].nunique():,}")
    logging.info(f"Probabilidad promedio en Top-5/cliente: {top5_cliente['prob_compra_90d'].mean():.4f}")
    logging.info(f"Score promedio en Top-300 global: {top_global['score_prioridad'].mean():.4f}")


if __name__ == "__main__":
    main()
