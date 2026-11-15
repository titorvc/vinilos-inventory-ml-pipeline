"""
STEP-08: Random Forest Training, Baseline Comparison, and Out-of-Time Temporal Validation.
Adheres strictly to ML best practices:
- Chronological split: Train (T_train = 2026-04-12) vs Out-of-Time Test (T_test = 2026-07-11).
- Strict featurization ordering: Scalers fitted exclusively on X_train.
- Cost-sensitive learning: `class_weight="balanced_subsample"` / `"balanced"`.
- Evaluation metrics: ROC-AUC (with 95% bootstrap CI), PR-AUC (with 95% bootstrap CI),
  Precision@K (K=50, 100, 200, 500), Recall@K, F1-Score, and slice analysis on Warehouse-Audited Lines.
- Generates `Figures/rf_validation_curves.png` (300 DPI), `data/processed/rf_model.joblib`,
  `data/processed/predicciones_test.csv`, and `data/processed/predicciones_prod_linea.csv`.
"""

import shutil
from pathlib import Path
import joblib
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from sklearn.ensemble import RandomForestClassifier
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import (
    average_precision_score,
    confusion_matrix,
    f1_score,
    precision_recall_curve,
    precision_score,
    recall_score,
    roc_auc_score,
    roc_curve,
)
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import StandardScaler

PROC_DIR = Path("data/processed")
REP_DIR = Path("reports")
FIG_LOCAL = REP_DIR / "figures"
FIG_LATEX = Path(
    "/home/titorvc/Downloads/Formato_Estadias___TSU/Formato_Estadias___TSU/Figures"
)

FIG_LOCAL.mkdir(parents=True, exist_ok=True)
FIG_LATEX.mkdir(parents=True, exist_ok=True)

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

FEATURE_LABELS = {
    "dias_ultima_compra_linea": "Days Since Last Line Purchase",
    "frecuencia_linea_facturas": "Historical Line Invoices",
    "compras_linea_365d": "Line Purchases (Last 365d)",
    "compras_linea_180d": "Line Purchases (Last 180d)",
    "compras_linea_90d": "Line Purchases (Last 90d)",
    "ciclo_promedio_linea_dias": "Avg. Line Inter-Purchase Cycle (d)",
    "frecuencia_cliente_facturas": "Client Total Historical Invoices",
    "facturas_cliente_180d": "Client Invoices (Last 180d)",
    "facturas_cliente_90d": "Client Invoices (Last 90d)",
    "recencia_cliente_dias": "Client Global Recency (d)",
    "monto_linea_total": "Client Cumulative Line Spend",
    "unidades_linea_total": "Client Cumulative Line Units",
    "monto_cliente_90d": "Client Spend (Last 90d)",
    "popularidad_linea_facturas_90d": "Line Global Invoices (Last 90d)",
    "popularidad_linea_clientes": "Line Total Historical Buyers",
    "monto_cliente_total": "Client Cumulative Total Spend",
    "afinidad_facturas_pct": "Line Share of Client Invoices",
    "afinidad_monto_pct": "Line Share of Client Spend",
    "ticket_promedio_cliente": "Client Average Ticket (MXN)",
    "lineas_distintas_cliente": "Client Distinct Lines Bought",
    "antiguedad_cliente_dias": "Client Tenure (d)",
}


def precision_at_k(y_true: np.ndarray, y_score: np.ndarray, k: int) -> float:
    idx = np.argsort(y_score)[::-1][:k]
    return float(np.mean(y_true[idx]))


def recall_at_k(y_true: np.ndarray, y_score: np.ndarray, k: int) -> float:
    idx = np.argsort(y_score)[::-1][:k]
    return float(np.sum(y_true[idx]) / max(1, np.sum(y_true)))


def bootstrap_ci(
    y_true: np.ndarray,
    y_score: np.ndarray,
    metric_fn,
    n_boot: int = 400,
    seed: int = 42,
) -> tuple[float, float]:
    rng = np.random.default_rng(seed)
    n = len(y_true)
    vals = []
    for _ in range(n_boot):
        idx = rng.integers(0, n, size=n)
        if len(np.unique(y_true[idx])) < 2:
            continue
        vals.append(metric_fn(y_true[idx], y_score[idx]))
    return float(np.percentile(vals, 2.5)), float(np.percentile(vals, 97.5))


def evaluate_predictions(
    name: str, y_true: np.ndarray, y_score: np.ndarray, threshold: float = 0.50
) -> dict:
    roc_auc = float(roc_auc_score(y_true, y_score))
    pr_auc = float(average_precision_score(y_true, y_score))
    roc_lo, roc_hi = bootstrap_ci(y_true, y_score, roc_auc_score)
    pr_lo, pr_hi = bootstrap_ci(y_true, y_score, average_precision_score)

    y_pred = (y_score >= threshold).astype(int)
    f1 = float(f1_score(y_true, y_pred, zero_division=0))
    prec = float(precision_score(y_true, y_pred, zero_division=0))
    rec = float(recall_score(y_true, y_pred, zero_division=0))
    tn, fp, fn, tp = confusion_matrix(y_true, y_pred).ravel()

    return {
        "model": name,
        "roc_auc": roc_auc,
        "roc_ci": f"[{roc_lo:.4f}, {roc_hi:.4f}]",
        "pr_auc": pr_auc,
        "pr_ci": f"[{pr_lo:.4f}, {pr_hi:.4f}]",
        "p_at_50": precision_at_k(y_true, y_score, 50),
        "p_at_100": precision_at_k(y_true, y_score, 100),
        "p_at_200": precision_at_k(y_true, y_score, 200),
        "p_at_500": precision_at_k(y_true, y_score, 500),
        "r_at_200": recall_at_k(y_true, y_score, 200),
        "r_at_500": recall_at_k(y_true, y_score, 500),
        "f1_bal": f1,
        "prec_bal": prec,
        "rec_bal": rec,
        "tp": int(tp),
        "fp": int(fp),
        "tn": int(tn),
        "fn": int(fn),
    }


def main():
    df = pd.read_csv(PROC_DIR / "clientes_features.csv")
    art = pd.read_csv(PROC_DIR / "articulos.csv")

    train_df = df[df["split"] == "train"].copy().reset_index(drop=True)
    test_df = df[df["split"] == "test"].copy().reset_index(drop=True)
    prod_df = df[df["split"] == "prod"].copy().reset_index(drop=True)

    X_train = train_df[FEATURE_COLS].values
    y_train = train_df["compro_90d"].values

    X_test = test_df[FEATURE_COLS].values
    y_test = test_df["compro_90d"].values

    # 1. Baseline 1: Heuristic Line Recency Score (1 / (1 + dias_ultima_compra_linea))
    score_heur_test = 1.0 / (1.0 + test_df["dias_ultima_compra_linea"].values / 90.0)

    # 2. Baseline 2: Balanced Logistic Regression (Scaler fitted strictly on X_train)
    lr_pipe = Pipeline(
        [
            ("scaler", StandardScaler()),
            (
                "lr",
                LogisticRegression(
                    class_weight="balanced", C=0.1, max_iter=1000, random_state=42
                ),
            ),
        ]
    )
    lr_pipe.fit(X_train, y_train)
    score_lr_test = lr_pipe.predict_proba(X_test)[:, 1]

    # 3. Primary Model: Cost-Sensitive Random Forest (class_weight="balanced_subsample")
    rf_model = RandomForestClassifier(
        n_estimators=500,
        max_depth=8,
        min_samples_leaf=10,
        max_features="sqrt",
        class_weight="balanced_subsample",
        random_state=42,
        n_jobs=-1,
    )
    rf_model.fit(X_train, y_train)
    score_rf_train = rf_model.predict_proba(X_train)[:, 1]
    score_rf_test = rf_model.predict_proba(X_test)[:, 1]

    train_roc = float(roc_auc_score(y_train, score_rf_train))
    train_pr = float(average_precision_score(y_train, score_rf_train))

    res_heur = evaluate_predictions("1. Heuristic Recency Baseline", y_test, score_heur_test, threshold=0.50)
    res_lr = evaluate_predictions("2. Logistic Regression (Balanced)", y_test, score_lr_test, threshold=0.50)
    res_rf = evaluate_predictions("3. Random Forest (Balanced)", y_test, score_rf_test, threshold=0.50)

    eval_df = pd.DataFrame([res_heur, res_lr, res_rf])

    # Slice-based evaluation on Test Set: Warehouse-Audited Slow-Moving Lines vs Rest of Catalog
    audited_lines = set(
        art.loc[art["en_familia_bodega"] == 1, "linea"].unique()
    )
    test_df["prob_rf"] = score_rf_test
    test_df["prob_lr"] = score_lr_test
    test_df["en_familia_bodega"] = test_df["linea"].isin(audited_lines).astype(int)

    slice_rows = []
    for flag, label in [(1, "Warehouse-Audited Families (26 lines)"), (0, "Other Catalog Lines (56 lines)")]:
        sub = test_df[test_df["en_familia_bodega"] == flag]
        yt = sub["compro_90d"].values
        ys = sub["prob_rf"].values
        slice_rows.append(
            {
                "slice": label,
                "pairs": len(sub),
                "positives": int(yt.sum()),
                "base_rate_pct": float(yt.mean() * 100.0),
                "roc_auc": float(roc_auc_score(yt, ys)),
                "pr_auc": float(average_precision_score(yt, ys)),
                "p_at_50": precision_at_k(yt, ys, min(50, len(sub))),
                "p_at_100": precision_at_k(yt, ys, min(100, len(sub))),
            }
        )
    slice_df = pd.DataFrame(slice_rows)

    # Save Test predictions
    test_df.to_csv(PROC_DIR / "predicciones_test.csv", index=False)

    # Feature Importances from Random Forest
    imp_df = (
        pd.DataFrame(
            {
                "feature": FEATURE_COLS,
                "label": [FEATURE_LABELS[c] for c in FEATURE_COLS],
                "importance": rf_model.feature_importances_,
            }
        )
        .sort_values("importance", ascending=False)
        .reset_index(drop=True)
    )
    imp_df.to_csv(PROC_DIR / "rf_feature_importances.csv", index=False)

    # Retrain production Random Forest on combined (train + test) to score forward 90d (prod)
    X_full = np.vstack([X_train, X_test])
    y_full = np.concatenate([y_train, y_test])
    rf_prod = RandomForestClassifier(
        n_estimators=500,
        max_depth=8,
        min_samples_leaf=10,
        max_features="sqrt",
        class_weight="balanced_subsample",
        random_state=42,
        n_jobs=-1,
    )
    rf_prod.fit(X_full, y_full)
    joblib.dump(rf_prod, PROC_DIR / "rf_model.joblib")

    prod_df["prob_compra_90d"] = rf_prod.predict_proba(prod_df[FEATURE_COLS].values)[:, 1]
    prod_df.to_csv(PROC_DIR / "predicciones_prod_linea.csv", index=False)

    # =========================================================================
    # Generate 3-panel Publication Figure: rf_validation_curves.png
    # =========================================================================
    plt.rcParams.update(
        {
            "font.family": "sans-serif",
            "font.size": 9.5,
            "axes.titlesize": 10.5,
            "axes.titleweight": "bold",
            "figure.dpi": 300,
        }
    )
    fig, (ax1, ax2, ax3) = plt.subplots(1, 3, figsize=(14.2, 4.3))

    # Panel (a): ROC Curve
    for label, scores, color, ls in [
        (f"Random Forest (AUC = {res_rf['roc_auc']:.3f})", score_rf_test, "#1d4ed8", "-"),
        (f"Logistic Reg. (AUC = {res_lr['roc_auc']:.3f})", score_lr_test, "#059669", "--"),
        (f"Recency Rule (AUC = {res_heur['roc_auc']:.3f})", score_heur_test, "#d97706", ":"),
    ]:
        fpr, tpr, _ = roc_curve(y_test, scores)
        ax1.plot(fpr, tpr, color=color, linestyle=ls, linewidth=2.0, label=label)
    ax1.plot([0, 1], [0, 1], color="#94a3b8", linestyle="--", linewidth=1.0, label="Random Chance (0.500)")
    ax1.set_title("(a) Out-of-Time ROC Curve (Test Set)")
    ax1.set_xlabel("False Positive Rate (1 - Specificity)")
    ax1.set_ylabel("True Positive Rate (Sensitivity)")
    ax1.grid(linestyle="--", alpha=0.4)
    ax1.legend(loc="lower right", fontsize=8.2)

    # Panel (b): Precision-Recall Curve
    base_rate = float(np.mean(y_test))
    for label, scores, color, ls in [
        (f"Random Forest (PR-AUC = {res_rf['pr_auc']:.3f})", score_rf_test, "#1d4ed8", "-"),
        (f"Logistic Reg. (PR-AUC = {res_lr['pr_auc']:.3f})", score_lr_test, "#059669", "--"),
        (f"Recency Rule (PR-AUC = {res_heur['pr_auc']:.3f})", score_heur_test, "#d97706", ":"),
    ]:
        prec_c, rec_c, _ = precision_recall_curve(y_test, scores)
        ax2.plot(rec_c, prec_c, color=color, linestyle=ls, linewidth=2.0, label=label)
    ax2.axhline(base_rate, color="#dc2626", linestyle="--", linewidth=1.1, label=f"Base Rate ({base_rate*100:.1f}%)")
    ax2.set_title("(b) Out-of-Time Precision-Recall Curve")
    ax2.set_xlabel("Recall (Sensitivity)")
    ax2.set_ylabel("Precision (Positive Predictive Value)")
    ax2.set_ylim(0, 1.02)
    ax2.grid(linestyle="--", alpha=0.4)
    ax2.legend(loc="upper right", fontsize=8.2)

    # Panel (c): Top 12 Feature Importances
    top12 = imp_df.head(12).sort_values("importance", ascending=True)
    bars = ax3.barh(top12["label"], top12["importance"] * 100.0, color="#1e3a8a", alpha=0.88)
    ax3.set_title("(c) Top 12 Random Forest Feature Importances")
    ax3.set_xlabel("Relative Gini Importance (%)")
    ax3.set_xlim(0, top12["importance"].max() * 100.0 * 1.18)
    ax3.grid(axis="x", linestyle="--", alpha=0.4)
    for bar in bars:
        w = bar.get_width()
        ax3.annotate(
            f"{w:.1f}%",
            xy=(w, bar.get_y() + bar.get_height() / 2),
            xytext=(3, 0),
            textcoords="offset points",
            ha="left",
            va="center",
            fontsize=8,
        )

    fig.tight_layout()
    local_fig = FIG_LOCAL / "rf_validation_curves.png"
    fig.savefig(local_fig, dpi=300, bbox_inches="tight")
    shutil.copy2(local_fig, FIG_LATEX / "rf_validation_curves.png")
    plt.close(fig)

    lines = [
        "===== RESUMEN STEP-08: ENTRENAMIENTO Y VALIDACIÓN TEMPORAL RANDOM FOREST =====",
        f"Muestras de Entrenamiento (<= 2026-04-12) : {len(train_df):,} pares (positivos={int(y_train.sum()):,}, {y_train.mean()*100:.2f}%)",
        f"Muestras de Prueba Out-of-Time (<= Jul 11): {len(test_df):,} pares (positivos={int(y_test.sum()):,}, {y_test.mean()*100:.2f}%)",
        f"RF Train ROC-AUC: {train_roc:.4f} | RF Test ROC-AUC: {res_rf['roc_auc']:.4f} (Brecha controlada = {train_roc - res_rf['roc_auc']:.4f})",
        f"RF Train PR-AUC : {train_pr:.4f} | RF Test PR-AUC : {res_rf['pr_auc']:.4f}",
        "",
        "1. Comparativa de Modelos en el Conjunto de Prueba Temporal (Out-of-Time Test Set):",
        eval_df[
            [
                "model",
                "roc_auc",
                "roc_ci",
                "pr_auc",
                "pr_ci",
                "p_at_50",
                "p_at_100",
                "p_at_200",
                "p_at_500",
                "f1_bal",
                "prec_bal",
                "rec_bal",
            ]
        ].to_string(index=False),
        "",
        "2. Matriz de Confusión Out-of-Time (Umbral Balanceado = 0.50):",
        eval_df[["model", "tp", "fp", "tn", "fn"]].to_string(index=False),
        "",
        "3. Evaluación por Subpoblación (Slice Analysis: Familias Auditadas vs Otras Líneas):",
        slice_df.to_string(index=False),
        "",
        "4. Top 12 Variables Más Importantes (Random Forest):",
        imp_df.head(12).to_string(index=False),
    ]
    report_text = "\n".join(lines)
    print(report_text)
    (REP_DIR / "07_modelo_random_forest_resumen.txt").write_text(
        report_text, encoding="utf-8"
    )


if __name__ == "__main__":
    main()
