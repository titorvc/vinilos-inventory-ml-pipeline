"""
Dashboard Operativo de Ventas e Inventario Lento.
Vinilos Vidrio y Aluminio SA de CV.
"""

from datetime import datetime
import hmac
import html
import math
import os
import re
import urllib.parse
from pathlib import Path
import numpy as np
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st

BASE_DIR = Path(__file__).resolve().parent
DATA_DIR = BASE_DIR / "data" / "processed"
FIGURES_DIR = BASE_DIR / "reports" / "figures"

st.set_page_config(
    page_title="Vinilos | Guía de Ventas e Inventario",
    layout="wide",
    initial_sidebar_state="collapsed",
)

EDITORIAL_CSS = """<style>
@import url('https://fonts.googleapis.com/css2?family=Instrument+Serif:ital@0;1&family=Plus+Jakarta+Sans:wght@400;500;600;700&display=swap');

:root {
    --bg: #F8F9FB;
    --surface: #FFFFFF;
    --surface-soft: #F1F5F9;
    --border: #E2E8F0;
    --border-strong: #CBD5E1;
    --text-primary: #0F172A;
    --text-secondary: #475569;
    --text-muted: #64748B;
    --brand: #1D4ED8;
    --brand-hover: #1E40AF;
    --brand-soft: #EFF6FF;
    --wa-green: #16A34A;
    --wa-green-hover: #15803D;
    --emerald-bg: #ECFDF5;
    --emerald-txt: #047857;
    --amber-bg: #FFFBEB;
    --amber-txt: #B45309;
}

html, body, .stApp {
    font-family: 'Plus Jakarta Sans', -apple-system, BlinkMacSystemFont, sans-serif;
    font-size: 16px;
    color: var(--text-primary);
    -webkit-font-smoothing: antialiased;
}

.stApp {
    background-color: var(--bg);
}

.block-container {
    padding-top: 2rem;
    padding-bottom: 3.2rem;
    max-width: 1360px;
}

/* Barra lateral limpia */
section[data-testid="stSidebar"] {
    background-color: #FFFFFF;
    border-right: 1px solid var(--border);
}

section[data-testid="stSidebar"] .stMarkdown h3 {
    font-family: 'Instrument Serif', Georgia, serif;
    font-size: 1.85rem;
    font-weight: 400;
    color: var(--text-primary);
    margin-bottom: 0.7rem;
}

/* Encabezado editorial */
.editorial-header {
    padding: 0.4rem 0 1.5rem 0;
    border-bottom: 1px solid var(--border);
    margin-bottom: 1.6rem;
}

.editorial-kicker {
    font-size: 0.8rem;
    font-weight: 700;
    text-transform: uppercase;
    letter-spacing: 0.14em;
    color: var(--brand);
    margin: 0 0 0.4rem 0;
}

.editorial-title {
    font-family: 'Instrument Serif', Georgia, serif;
    font-size: 3.35rem;
    font-weight: 400;
    line-height: 1.05;
    letter-spacing: -0.02em;
    color: var(--text-primary);
    margin: 0;
}

.editorial-subtitle {
    font-size: 1.08rem;
    color: var(--text-secondary);
    margin: 0.65rem 0 0 0;
    max-width: 820px;
    line-height: 1.55;
}

/* Guia rapida de 3 pasos */
.steps-grid {
    display: grid;
    grid-template-columns: repeat(3, minmax(0, 1fr));
    gap: 1rem;
    margin: 0 0 1.75rem 0;
}

@media (max-width: 820px) {
    .steps-grid {
        grid-template-columns: 1fr;
    }
}

.step-card {
    background: var(--surface);
    border: 1px solid var(--border);
    border-radius: 14px;
    padding: 1rem 1.2rem;
    display: flex;
    align-items: flex-start;
    gap: 0.9rem;
}

.step-num {
    flex-shrink: 0;
    width: 34px;
    height: 34px;
    border-radius: 10px;
    background: var(--brand-soft);
    color: var(--brand);
    font-weight: 700;
    font-size: 0.92rem;
    display: flex;
    align-items: center;
    justify-content: center;
}

.step-title {
    font-size: 0.96rem;
    font-weight: 700;
    color: var(--text-primary);
    margin: 0 0 0.15rem 0;
}

.step-desc {
    font-size: 0.86rem;
    color: var(--text-secondary);
    margin: 0;
    line-height: 1.4;
}

.section-heading {
    font-family: 'Instrument Serif', Georgia, serif;
    font-size: 2.15rem;
    font-weight: 400;
    color: var(--text-primary);
    letter-spacing: -0.01em;
    margin: 0.3rem 0 0.25rem 0;
}

.section-desc {
    font-size: 1.0rem;
    color: var(--text-secondary);
    margin: 0 0 1.35rem 0;
    line-height: 1.55;
}

/* Tarjetas de cliente accionables */
.client-card {
    background: var(--surface);
    border: 1px solid var(--border);
    border-radius: 16px;
    padding: 1.35rem 1.45rem 1.15rem 1.45rem;
    box-shadow: 0 2px 10px rgba(15, 23, 42, 0.04);
    margin-bottom: 0.55rem;
    min-height: 205px;
    display: flex;
    flex-direction: column;
    justify-content: space-between;
    transition: border-color 0.15s ease;
}

.client-card:hover {
    border-color: var(--border-strong);
}

.client-card-top {
    display: flex;
    justify-content: space-between;
    align-items: flex-start;
    gap: 0.75rem;
    margin-bottom: 0.65rem;
}

.client-name {
    font-size: 1.15rem;
    font-weight: 700;
    color: var(--text-primary);
    line-height: 1.25;
}

.client-line {
    font-size: 0.84rem;
    font-weight: 500;
    color: var(--text-muted);
    margin-top: 0.15rem;
}

.badge {
    display: inline-block;
    padding: 0.28rem 0.7rem;
    border-radius: 999px;
    font-size: 0.78rem;
    font-weight: 700;
    white-space: nowrap;
}

.badge-high {
    background: var(--emerald-bg);
    color: var(--emerald-txt);
}

.badge-mid {
    background: var(--brand-soft);
    color: var(--brand);
}

.badge-low {
    background: var(--amber-bg);
    color: var(--amber-txt);
}

.product-box {
    background: var(--bg);
    border: 1px solid var(--border);
    border-radius: 10px;
    padding: 0.8rem 0.95rem;
    margin: 0.65rem 0 0.75rem 0;
}

.product-label {
    font-size: 0.72rem;
    font-weight: 700;
    text-transform: uppercase;
    letter-spacing: 0.08em;
    color: var(--text-muted);
    margin-bottom: 0.25rem;
}

.product-name {
    font-size: 0.96rem;
    font-weight: 600;
    color: var(--text-primary);
    line-height: 1.35;
}

.product-meta {
    display: flex;
    flex-wrap: wrap;
    gap: 1.1rem;
    font-size: 0.85rem;
    color: var(--text-secondary);
    margin-top: 0.45rem;
}

.product-meta strong {
    color: var(--text-primary);
}

/* Tarjetas KPI */
.kpi-card {
    background-color: var(--surface);
    border: 1px solid var(--border);
    border-top: 3px solid var(--brand);
    border-radius: 14px;
    padding: 1.35rem 1.45rem;
    margin-bottom: 1rem;
    box-shadow: 0 2px 8px rgba(15, 23, 42, 0.03);
}

.kpi-label {
    font-size: 0.78rem;
    font-weight: 700;
    text-transform: uppercase;
    letter-spacing: 0.08em;
    color: var(--text-secondary);
    margin-bottom: 0.5rem;
}

.kpi-value {
    font-family: 'Instrument Serif', Georgia, serif;
    font-size: clamp(2.05rem, 2.4vw, 2.75rem);
    font-weight: 400;
    color: var(--text-primary);
    line-height: 1.05;
}

.kpi-value-compact {
    font-family: 'Plus Jakarta Sans', -apple-system, BlinkMacSystemFont, sans-serif;
    font-size: 1.3rem;
    font-weight: 700;
    color: var(--text-primary);
    line-height: 1.25;
}

.kpi-sub {
    font-size: 0.86rem;
    color: var(--text-muted);
    margin-top: 0.45rem;
}

/* Pestanas grandes y claras (compatible Streamlit 1.50-1.67+) */
.stTabs [role="tablist"],
.stTabs [data-baseweb="tab-list"] {
    gap: 1.8rem;
    background: transparent;
    border-bottom: 1px solid var(--border);
    padding: 0;
    margin-bottom: 1.65rem;
}

.stTabs [data-testid="stTab"],
.stTabs [role="tab"],
.stTabs [data-baseweb="tab"] {
    background: transparent;
    border: none;
    border-bottom: 3px solid transparent;
    border-radius: 0;
    padding: 0.85rem 0.2rem;
    color: var(--text-secondary);
    font-size: 1.05rem;
    font-weight: 500;
}

.stTabs [data-testid="stTab"]:hover,
.stTabs [role="tab"]:hover,
.stTabs [data-baseweb="tab"]:hover {
    color: var(--brand);
}

.stTabs [aria-selected="true"] {
    background: transparent !important;
    color: var(--brand) !important;
    border-bottom: 3px solid var(--brand) !important;
    font-weight: 700;
}

.stTabs [data-baseweb="tab-highlight"],
.stTabs [data-testid="stTabBorder"] {
    display: none !important;
}

/* Botones amigables */
.stButton button[kind="primary"],
.stFormSubmitButton button[kind="primary"],
.stFormSubmitButton button[kind="primaryFormSubmit"],
.stFormSubmitButton button[data-testid="stBaseButton-primaryFormSubmit"] {
    background-color: var(--brand);
    color: #FFFFFF;
    border: 1px solid var(--brand);
    border-radius: 12px;
    font-weight: 600;
    font-size: 0.98rem;
    padding: 0.7rem 1.35rem;
    min-height: 46px;
}

.stButton button[kind="primary"]:hover,
.stFormSubmitButton button[kind="primary"]:hover,
.stFormSubmitButton button[kind="primaryFormSubmit"]:hover,
.stFormSubmitButton button[data-testid="stBaseButton-primaryFormSubmit"]:hover {
    background-color: var(--brand-hover);
    border-color: var(--brand-hover);
    color: #FFFFFF;
}

.stDownloadButton button {
    border-radius: 12px !important;
    border: 1px solid var(--border-strong) !important;
    background-color: var(--surface) !important;
    color: var(--text-primary) !important;
    font-weight: 600 !important;
    font-size: 0.95rem !important;
    min-height: 46px !important;
}

.stDownloadButton button:hover {
    border-color: var(--brand) !important;
    color: var(--brand) !important;
    background-color: var(--brand-soft) !important;
}

/* Boton de WhatsApp en verde claro y reconocible */
.stLinkButton a {
    border-radius: 12px !important;
    border: 1px solid var(--wa-green) !important;
    background-color: var(--wa-green) !important;
    color: #FFFFFF !important;
    font-weight: 600 !important;
    font-size: 0.95rem !important;
    min-height: 44px !important;
    box-shadow: 0 2px 6px rgba(22, 163, 74, 0.18) !important;
}

.stLinkButton a:hover {
    border-color: var(--wa-green-hover) !important;
    background-color: var(--wa-green-hover) !important;
    color: #FFFFFF !important;
}

/* Caja de acceso */
.login-shell {
    max-width: 480px;
    margin: 5rem auto 1.6rem auto;
    text-align: left;
}

.login-title {
    font-family: 'Instrument Serif', Georgia, serif;
    font-size: 2.9rem;
    font-weight: 400;
    color: var(--text-primary);
    margin: 0.3rem 0 0.5rem 0;
    line-height: 1.08;
}

.info-strip {
    background-color: var(--brand-soft);
    border: 1px solid #BFDBFE;
    border-left: 4px solid var(--brand);
    border-radius: 12px;
    padding: 1.05rem 1.25rem;
    margin: 0.85rem 0 1.35rem 0;
    font-size: 0.98rem;
    color: #1E3A8A;
    line-height: 1.55;
}

.info-strip strong {
    color: #1E3A8A;
}

textarea, input {
    font-size: 0.98rem !important;
}
</style>
"""


def _load_from_bigquery(
    table_map: dict[str, str],
) -> dict[str, pd.DataFrame] | None:
    """Lee tablas anonimizadas desde BigQuery cuando USE_BIGQUERY=1."""
    try:
        from google.cloud import bigquery  # type: ignore[import-untyped]
    except ImportError:
        return None

    project_id = os.environ.get("GCP_PROJECT_ID", "vinilos-analytics-2026")
    dataset = os.environ.get("BQ_DATASET", "vinilos_analytics")
    try:
        client = bigquery.Client(project=project_id)
        data: dict[str, pd.DataFrame] = {}
        for key, table in table_map.items():
            query = f"SELECT * FROM `{project_id}.{dataset}.{table}`"
            df = client.query(query).to_dataframe()
            if "cliente_id" in df.columns and "cliente" not in df.columns:
                df["cliente"] = df["cliente_id"]
            data[key] = df
        return data
    except Exception:
        return None


@st.cache_data(show_spinner=False)
def load_datasets() -> dict[str, pd.DataFrame]:
    """Carga los archivos procesados del sistema (BigQuery si USE_BIGQUERY=1, con fallback CSV)."""
    if os.environ.get("USE_BIGQUERY", "0") == "1":
        bq_data = _load_from_bigquery(
            {
                "articulos": "articulos",
                "ranking": "ranking_cliente_articulo",
                "top_oportunidades": "top_oportunidades_rezago",
                "validacion_bodega": "validacion_bodega_resumen",
            }
        )
        if bq_data is not None:
            return bq_data

    files = {
        "articulos": DATA_DIR / "articulos.csv",
        "ranking": DATA_DIR / "ranking_cliente_articulo.csv",
        "top_oportunidades": DATA_DIR / "top_oportunidades_rezago.csv",
        "validacion_bodega": DATA_DIR / "validacion_bodega_resumen.csv",
    }
    data = {}
    for key, path in files.items():
        data[key] = pd.read_csv(path) if path.exists() else pd.DataFrame()
    return data


@st.cache_data(show_spinner=False)
def get_sidebar_options(articulos: pd.DataFrame) -> tuple[list[str], dict[str, str]]:
    """Precalcula listas ordenadas de filtros del sidebar una sola vez."""
    if articulos.empty:
        return [], {}
    lineas = sorted(articulos["linea"].dropna().unique().tolist())
    cats_raw = sorted(
        articulos.loc[articulos["rezagado"] == 1, "categoria_rezago"].dropna().unique().tolist()
    )
    return lineas, {format_estado_inventario(c): c for c in cats_raw}


@st.cache_data(show_spinner=False)
def get_cat_map(articulos: pd.DataFrame) -> dict[str, str]:
    """Mapeo cacheado clave_articulo -> categoria_rezago."""
    if articulos.empty:
        return {}
    return (
        articulos.drop_duplicates("clave_articulo")
        .set_index("clave_articulo")["categoria_rezago"]
        .to_dict()
    )


@st.cache_data(show_spinner=False)
def df_to_csv_bytes(df: pd.DataFrame) -> bytes:
    """Serializa DataFrames a CSV UTF-8 con cache para no recalcular en cada rerun."""
    return df.to_csv(index=False).encode("utf-8")


PLOTLY_CONFIG = {"displayModeBar": False, "responsive": True}


def get_secret(key: str) -> str:
    """Lee configuracion desde st.secrets, variables de entorno o .env local."""
    try:
        if key in st.secrets:
            val = str(st.secrets[key]).strip()
            if val:
                return val
    except Exception:
        pass

    env_val = os.environ.get(key, "").strip()
    if env_val:
        return env_val

    env_file = BASE_DIR / ".env"
    if env_file.exists():
        for raw_line in env_file.read_text(encoding="utf-8").splitlines():
            line = raw_line.strip()
            if not line or line.startswith("#"):
                continue
            if line.startswith("export "):
                line = line[len("export "):].strip()
            if "=" not in line:
                continue
            k, v = line.split("=", 1)
            if k.strip() != key:
                continue
            val = v.strip()
            if len(val) >= 2 and val[0] == val[-1] and val[0] in {"'", '"'}:
                val = val[1:-1]
            else:
                val = val.split(" #", 1)[0].strip()
            return val
    return ""


def apply_privacy(df: pd.DataFrame, anonymize: bool) -> pd.DataFrame:
    """Oculta nombres reales de clientes cuando el modo demo esta activo."""
    if df.empty or not anonymize:
        return df
    out = df.copy()
    if "cliente" in out.columns and "cliente_id" in out.columns:
        out["cliente"] = out["cliente_id"]
    if "guion_whatsapp" in out.columns and "cliente_id" in out.columns and "cliente" in df.columns:
        masked_msgs = []
        for msg, real_name, cid in zip(out["guion_whatsapp"], df["cliente"], df["cliente_id"]):
            msg_str = str(msg)
            rn_str = str(real_name).strip()
            cid_str = str(cid)
            if rn_str:
                msg_str = re.sub(re.escape(rn_str), lambda _: cid_str, msg_str, flags=re.IGNORECASE)
            masked_msgs.append(msg_str)
        out["guion_whatsapp"] = masked_msgs
    return out


def render_kpi(label: str, value: str, sub: str = "", compact: bool = False) -> None:
    val_class = "kpi-value-compact" if compact else "kpi-value"
    label_esc = html.escape(str(label))
    value_esc = html.escape(str(value))
    sub_html = f'<div class="kpi-sub">{html.escape(str(sub))}</div>' if sub else ""
    st.markdown(
        f"""
        <div class="kpi-card">
            <div class="kpi-label">{label_esc}</div>
            <div class="{val_class}">{value_esc}</div>
            {sub_html}
        </div>
        """,
        unsafe_allow_html=True,
    )


def render_section_header(title: str, description: str) -> None:
    st.markdown(
        f"""
        <div class="section-heading">{title}</div>
        <div class="section-desc">{description}</div>
        """,
        unsafe_allow_html=True,
    )


def style_plotly(fig: go.Figure, height: int = 430) -> go.Figure:
    """Aplica estilo editorial claro con contraste nitido a las graficas Plotly."""
    fig.update_layout(
        height=height,
        paper_bgcolor="#FFFFFF",
        plot_bgcolor="#F8F9FB",
        font=dict(family="Plus Jakarta Sans, sans-serif", color="#1E293B", size=13),
        margin=dict(l=16, r=16, t=30, b=18),
        legend=dict(
            bgcolor="#FFFFFF",
            bordercolor="#E2E8F0",
            borderwidth=1,
            font=dict(size=12, color="#334155"),
        ),
    )
    fig.update_xaxes(gridcolor="#E2E8F0", zerolinecolor="#CBD5E1", linecolor="#CBD5E1")
    fig.update_yaxes(gridcolor="#E2E8F0", zerolinecolor="#CBD5E1", linecolor="#CBD5E1")
    return fig


def format_estado_inventario(cat: str) -> str:
    """Traduce codigos tecnicos de rezago a lenguaje claro de bodega."""
    mapping = {
        "1a_Sin_Venta_Historica": "Sin ventas registradas",
        "1b_Inactivo_90d_Mas": "Más de 90 días sin venta",
        "2_Sobrestock_30_89d": "Exceso de inventario",
        "3_Rotacion_Activa": "Movimiento normal",
        "0_Sin_Existencia_2026": "Sin existencias",
    }
    return mapping.get(cat, str(cat).replace("_", " "))


def format_tiempo_sin_venta(dias: float) -> str:
    """Convierte dias sin venta en una referencia facil de leer."""
    d = int(round(float(dias)))
    if d >= 2000:
        return "Sin ventas recientes"
    if d >= 365:
        anios = d // 365
        return f"Más de {anios} año" if anios == 1 else f"Más de {anios} años"
    if d >= 60:
        meses = d // 30
        return f"{meses} meses sin venta"
    return f"{d} días sin venta"


def format_stock(val: float, u_med: str = "") -> str:
    """Formatea existencias evitando redondear fracciones positivas (<0.5) a 0."""
    if pd.isna(val):
        num_txt = "0"
    else:
        fval = float(val)
        if 0 < abs(fval) < 1 or (abs(fval) < 10 and not fval.is_integer()):
            num_txt = f"{fval:,.2f}".rstrip("0").rstrip(".")
        else:
            num_txt = f"{fval:,.0f}"
    unit = "" if pd.isna(u_med) else str(u_med).strip()
    return f"{num_txt} {unit}".strip()


def build_quick_whatsapp_msg(row: pd.Series) -> str:
    """Construye un mensaje cordial listo para enviar por WhatsApp."""
    stock_txt = format_stock(row["existencia_actual"], row["u_med"])
    return (
        f"Hola {row['cliente']}, te saludamos de Vinilos Vidrio y Aluminio. "
        f"Como sueles trabajar la línea {row['linea']}, te compartimos que tenemos "
        f"disponibilidad inmediata de {row['articulo']} (clave {row['clave_articulo']}, "
        f"{stock_txt} en bodega). ¿Te gustaría que te enviemos cotización o apartemos tu pedido?"
    )


def require_authentication() -> bool:
    """Solicita contrasena cuando APP_PASSWORD esta configurada."""
    expected_pw = get_secret("APP_PASSWORD")
    if not expected_pw:
        return True

    if st.session_state.get("authenticated", False):
        return True

    st.markdown(
        """
        <div class="login-shell">
            <div class="editorial-kicker">Vinilos Vidrio y Aluminio</div>
            <div class="login-title">Acceso para el equipo de ventas</div>
            <div class="section-desc">
                Ingresa la contraseña interna para ver clientes recomendados, inventario disponible y enviar mensajes por WhatsApp.
            </div>
        </div>
        """,
        unsafe_allow_html=True,
    )

    _, mid, _ = st.columns([1, 1.15, 1])
    with mid:
        with st.form("login_form", clear_on_submit=False):
            pwd = st.text_input(
                "Contraseña",
                type="password",
                placeholder="Escribe la contraseña de acceso",
            )
            submitted = st.form_submit_button("Entrar", width="stretch", type="primary")
            if submitted:
                if hmac.compare_digest(pwd.strip(), expected_pw):
                    st.session_state["authenticated"] = True
                    st.rerun()
                else:
                    st.error("Contraseña incorrecta. Verifica con administración.")
    return False


# ---------------------------------------------------------------------------
# Pestana 1: A quien vender hoy (flujo directo en tarjetas + tabla completa)
# ---------------------------------------------------------------------------
def render_tab_vender_hoy(rank_filt: pd.DataFrame, top_filt: pd.DataFrame) -> None:
    st.markdown(
        """
        <div class="steps-grid">
            <div class="step-card">
                <div class="step-num">1</div>
                <div>
                    <div class="step-title">Revisa los clientes sugeridos</div>
                    <div class="step-desc">Ya están ordenados de mayor a menor probabilidad de compra.</div>
                </div>
            </div>
            <div class="step-card">
                <div class="step-num">2</div>
                <div>
                    <div class="step-title">Confirma el producto en bodega</div>
                    <div class="step-desc">Cada tarjeta muestra la clave y existencias disponibles hoy.</div>
                </div>
            </div>
            <div class="step-card">
                <div class="step-num">3</div>
                <div>
                    <div class="step-title">Envía el mensaje por WhatsApp</div>
                    <div class="step-desc">Presiona el botón verde y el mensaje se abrirá listo para enviar.</div>
                </div>
            </div>
        </div>
        """,
        unsafe_allow_html=True,
    )

    # Buscador amigable directo en la vista principal
    s_col1, s_col2, s_col3 = st.columns([2.1, 1.1, 0.9], gap="medium")
    with s_col1:
        busqueda = st.text_input(
            "Buscar cliente, línea o producto",
            placeholder="Ejemplo: GRAPHICS, MACTAC, VINIL, PLANCHA...",
        )
    with s_col2:
        vista = st.selectbox(
            "Mostrar",
            options=["Mejores oportunidades", "Catálogo completo (hasta 5 por cliente)"],
            index=0,
        )
    with s_col3:
        max_cards = st.selectbox(
            "Tarjetas en pantalla",
            options=[6, 12, 18],
            index=0,
        )

    df_src = top_filt.copy() if vista.startswith("Mejores") else rank_filt.copy()
    if busqueda.strip() and not df_src.empty:
        q = busqueda.strip().lower()
        df_src = df_src[
            df_src["cliente"].astype(str).str.lower().str.contains(q, na=False, regex=False)
            | df_src["linea"].astype(str).str.lower().str.contains(q, na=False, regex=False)
            | df_src["articulo"].astype(str).str.lower().str.contains(q, na=False, regex=False)
            | df_src["clave_articulo"].astype(str).str.lower().str.contains(q, na=False, regex=False)
        ]

    if df_src.empty:
        st.info("No se encontraron clientes con ese criterio. Prueba borrar el texto de búsqueda o abrir los filtros en el menú izquierdo.")
        return

    # Tarjetas de clientes listos para contactar (1 mejor oportunidad por cliente unico)
    all_clients_df = (
        df_src.sort_values(["score_prioridad", "prob_compra_90d"], ascending=[False, False])
        .drop_duplicates(subset=["cliente_id"])
    )

    if "contactados_map" not in st.session_state:
        st.session_state["contactados_map"] = {}
    contactados_map: dict[str, dict] = st.session_state["contactados_map"]

    is_contacted = all_clients_df["cliente_id"].astype(str).isin(contactados_map.keys())
    pendientes_df = all_clients_df[~is_contacted]
    contactados_df = all_clients_df[is_contacted]

    render_section_header(
        "Clientes recomendados para contactar hoy",
        "Recorre todas las tarjetas disponibles o marca cada cliente como contactado para que aparezcan nuevas recomendaciones al instante.",
    )

    n_pend = len(pendientes_df)
    n_cont = len(contactados_df)
    bandeja = st.radio(
        "Bandeja de seguimiento",
        options=["pendientes", "contactados"],
        format_func=lambda k: (
            f"Pendientes por contactar ({n_pend:,})"
            if k == "pendientes"
            else f"Contactados hoy ({n_cont:,})"
        ),
        horizontal=True,
        label_visibility="collapsed",
        key="bandeja_ventas",
    )

    active_df = pendientes_df if bandeja == "pendientes" else contactados_df
    page_size = int(max_cards)
    page_key = f"cards_page_{bandeja}"

    if active_df.empty:
        if bandeja == "pendientes":
            st.success(
                "¡Excelente! Ya marcaste como contactados a todos los clientes de esta vista. "
                "Puedes revisar tu historial en «Contactados hoy» o ampliar los filtros."
            )
        else:
            st.info(
                "Todavía no has marcado clientes como contactados en esta sesión. "
                "Presiona «✓ Marcar contactado» en cualquier tarjeta para llevar tu seguimiento y ver nuevas recomendaciones."
            )
    else:
        total_items = len(active_df)
        total_pages = max(1, math.ceil(total_items / page_size))
        cur_page = max(1, min(int(st.session_state.get(page_key, 1)), total_pages))
        st.session_state[page_key] = cur_page

        start_idx = (cur_page - 1) * page_size
        end_idx = min(start_idx + page_size, total_items)
        cards_df = active_df.iloc[start_idx:end_idx]

        # Controles de paginacion para recorrer todas las tarjetas sin sobrecargar la pagina
        p_prev, p_info, p_next = st.columns([0.85, 2.3, 0.85], gap="small")
        with p_prev:
            if st.button(
                "← Anterior",
                key=f"prev_{bandeja}",
                disabled=(cur_page <= 1),
                width="stretch",
            ):
                st.session_state[page_key] = cur_page - 1
                st.rerun()
        with p_info:
            st.markdown(
                f"<div style='text-align:center; padding-top:0.55rem; color:#475569; font-size:0.92rem;'>"
                f"Mostrando <strong>{start_idx + 1}–{end_idx}</strong> de <strong>{total_items:,}</strong> clientes "
                f"· Página <strong>{cur_page}</strong> de <strong>{total_pages}</strong>"
                f"</div>",
                unsafe_allow_html=True,
            )
        with p_next:
            if st.button(
                "Siguiente →",
                key=f"next_{bandeja}",
                disabled=(cur_page >= total_pages),
                width="stretch",
            ):
                st.session_state[page_key] = cur_page + 1
                st.rerun()

        cols = st.columns(2, gap="medium")
        for idx, (_, row) in enumerate(cards_df.iterrows()):
            cid = str(row["cliente_id"])
            prob = float(row["prob_compra_90d"])
            if bandeja == "contactados":
                hora_txt = contactados_map.get(cid, {}).get("hora", "")
                badge_cls = "badge-high"
                badge_txt = f"Contactado · {hora_txt}" if hora_txt else "Contactado"
            elif prob >= 0.75:
                badge_cls, badge_txt = "badge-high", f"Muy probable ({prob:.0%})"
            elif prob >= 0.50:
                badge_cls, badge_txt = "badge-mid", f"Buena oportunidad ({prob:.0%})"
            else:
                badge_cls, badge_txt = "badge-low", f"Probabilidad media ({prob:.0%})"

            stock_txt = format_stock(row["existencia_actual"], row["u_med"])
            tiempo_txt = format_tiempo_sin_venta(row["dias_sin_venta"])
            wa_msg = build_quick_whatsapp_msg(row)
            wa_url = f"https://wa.me/?text={urllib.parse.quote(wa_msg)}"

            with cols[idx % 2]:
                st.markdown(
                    f"""
                    <div class="client-card">
                        <div class="client-card-top">
                            <div>
                                <div class="client-name">{html.escape(str(row['cliente']))}</div>
                                <div class="client-line">Línea habitual: {html.escape(str(row['linea']))}</div>
                            </div>
                            <span class="badge {badge_cls}">{html.escape(badge_txt)}</span>
                        </div>
                        <div class="product-box">
                            <div class="product-label">Producto sugerido para ofrecer</div>
                            <div class="product-name">{html.escape(str(row['articulo']))}</div>
                            <div class="product-meta">
                                <span><strong>Clave:</strong> {html.escape(str(row['clave_articulo']))}</span>
                                <span><strong>En bodega:</strong> {html.escape(stock_txt)}</span>
                                <span><strong>Estado:</strong> {html.escape(tiempo_txt)}</span>
                            </div>
                        </div>
                    </div>
                    """,
                    unsafe_allow_html=True,
                )
                act_wa, act_mark = st.columns([1.3, 1.0], gap="small")
                with act_wa:
                    st.link_button("Enviar por WhatsApp", wa_url, width="stretch")
                with act_mark:
                    if bandeja == "pendientes":
                        if st.button("✓ Marcar contactado", key=f"mark_{cid}", width="stretch"):
                            st.session_state["contactados_map"][cid] = {
                                "hora": datetime.now().strftime("%H:%M"),
                                "clave_articulo": str(row["clave_articulo"]),
                            }
                            st.rerun()
                    else:
                        if st.button("↩ Devolver a pendientes", key=f"unmark_{cid}", width="stretch"):
                            st.session_state["contactados_map"].pop(cid, None)
                            st.rerun()
                st.markdown("<div style='height: 0.6rem;'></div>", unsafe_allow_html=True)

        if bandeja == "contactados" and not contactados_df.empty:
            exp_cont = contactados_df[
                ["cliente", "linea", "clave_articulo", "articulo", "existencia_actual", "u_med", "prob_compra_90d"]
            ].copy()
            exp_cont["hora_contacto"] = contactados_df["cliente_id"].astype(str).map(
                lambda c: contactados_map.get(c, {}).get("hora", "")
            )
            exp_cont["prob_compra_90d"] = (exp_cont["prob_compra_90d"] * 100).round(1)
            st.download_button(
                label=f"Descargar seguimiento de contactados ({n_cont:,}) (CSV)",
                data=df_to_csv_bytes(exp_cont),
                file_name="contactados_hoy_vinilos.csv",
                mime="text/csv",
            )

    st.divider()

    # Resumen numerico y tabla completa descargable
    k1, k2, k3, k4 = st.columns(4)
    with k1:
        render_kpi("Clientes sugeridos", f"{df_src['cliente_id'].nunique():,}", "Con compras previas en estas líneas")
    with k2:
        render_kpi("Oportunidades totales", f"{len(df_src):,}", "Pares cliente y producto")
    with k3:
        render_kpi("Probabilidad promedio", f"{df_src['prob_compra_90d'].mean():.0%}", "Estimación a próximos 90 días")
    with k4:
        render_kpi("Productos distintos", f"{df_src['clave_articulo'].nunique():,}", "Claves disponibles en bodega")

    hdr_l, hdr_r = st.columns([2.5, 1.0])
    with hdr_l:
        st.markdown("#### Listado completo para exportar o filtrar")
    with hdr_r:
        export_df = df_src[
            [
                "cliente",
                "linea",
                "clave_articulo",
                "articulo",
                "existencia_actual",
                "u_med",
                "dias_sin_venta",
                "prob_compra_90d",
                "monto_cliente_total",
            ]
        ].copy()
        export_df["prob_compra_90d"] = (export_df["prob_compra_90d"] * 100).round(1)
        st.download_button(
            label="Descargar lista (CSV)",
            data=df_to_csv_bytes(export_df),
            file_name="oportunidades_ventas_vinilos.csv",
            mime="text/csv",
            width="stretch",
        )

    table_view = (
        df_src.sort_values(["score_prioridad", "prob_compra_90d"], ascending=[False, False])
        .assign(
            prob_pct=lambda d: d["prob_compra_90d"] * 100.0,
            tiempo_detenido=lambda d: d["dias_sin_venta"].map(format_tiempo_sin_venta),
        )[
            [
                "cliente",
                "linea",
                "clave_articulo",
                "articulo",
                "existencia_actual",
                "u_med",
                "tiempo_detenido",
                "prob_pct",
                "monto_cliente_total",
            ]
        ]
        .rename(
            columns={
                "cliente": "Cliente",
                "linea": "Línea",
                "clave_articulo": "Clave",
                "articulo": "Producto recomendado",
                "existencia_actual": "En bodega",
                "u_med": "Unidad",
                "tiempo_detenido": "Tiempo sin venta",
                "prob_pct": "Probabilidad de compra",
                "monto_cliente_total": "Compras históricas (MXN)",
            }
        )
    )

    st.dataframe(
        table_view,
        width="stretch",
        hide_index=True,
        height=420,
        column_config={
            "En bodega": st.column_config.NumberColumn(format="%.1f"),
            "Probabilidad de compra": st.column_config.ProgressColumn(
                format="%.0f%%", min_value=0.0, max_value=100.0
            ),
            "Compras históricas (MXN)": st.column_config.NumberColumn(format="$%,.0f"),
        },
    )


# ---------------------------------------------------------------------------
# Pestana 2: Inventario en bodega
# ---------------------------------------------------------------------------
def render_tab_inventario(art_filt: pd.DataFrame, validacion_bodega: pd.DataFrame) -> None:
    render_section_header(
        "Estado del inventario en bodega",
        "Consulta qué artículos llevan más tiempo detenidos y en qué líneas se concentra el inventario lento.",
    )

    if art_filt.empty:
        st.info("No hay artículos que coincidan con los filtros seleccionados.")
        return

    activos = art_filt[art_filt["existencia_actual"] > 0].copy()
    rez_activos = activos[activos["rezagado"] == 1].copy()
    pct_rezago = (len(rez_activos) / len(activos) * 100.0) if len(activos) > 0 else 0.0

    rez_activos["valor_estimado"] = (
        rez_activos["existencia_actual"].fillna(0)
        * rez_activos["precio_unitario_prom"].fillna(0)
    )

    tot_bodega = int(validacion_bodega["stock_items"].sum()) if not validacion_bodega.empty else 549
    tot_match = int(validacion_bodega["rezagados"].sum()) if not validacion_bodega.empty else 503
    conc_pct = (tot_match / tot_bodega * 100.0) if tot_bodega > 0 else 91.62

    k1, k2, k3 = st.columns(3)
    with k1:
        render_kpi("Artículos en bodega", f"{len(activos):,}", "Con existencia física actual")
    with k2:
        render_kpi("Movimiento lento", f"{len(rez_activos):,}", f"{pct_rezago:.1f}% del inventario activo")
    with k3:
        render_kpi("Coincidencia con bodega", f"{conc_pct:.1f}%", f"{tot_match} de {tot_bodega} revisados (auditoría global)")

    col_l, col_r = st.columns([1.0, 1.35], gap="medium")
    with col_l:
        st.markdown("#### Composición del stock actual")
        if activos.empty:
            st.info("No hay artículos con existencia física en esta selección.")
        else:
            cat_df = (
                activos.groupby("categoria_rezago", as_index=False)
                .agg(skus=("clave_articulo", "count"), unidades=("existencia_actual", "sum"))
                .sort_values("skus", ascending=False)
            )
            cat_df["estado"] = cat_df["categoria_rezago"].map(format_estado_inventario)
            palette = ["#1D4ED8", "#D97706", "#059669", "#64748B"]
            fig_cat = px.pie(
                cat_df,
                names="estado",
                values="skus",
                hole=0.58,
                color_discrete_sequence=palette,
                hover_data={"unidades": ":,.0f"},
            )
            fig_cat.update_traces(
                textposition="inside",
                textinfo="percent",
                textfont=dict(color="#FFFFFF", size=13),
                marker=dict(line=dict(color="#FFFFFF", width=2.5)),
            )
            fig_cat = style_plotly(fig_cat, height=430)
            fig_cat.update_layout(
                legend=dict(orientation="h", yanchor="top", y=-0.06, xanchor="center", x=0.5)
            )
            st.plotly_chart(fig_cat, width="stretch", config=PLOTLY_CONFIG)

    with col_r:
        hl, hr = st.columns([1.0, 1.15])
        with hl:
            st.markdown("#### 15 líneas con más inventario lento")
        with hr:
            metrica = st.radio(
                "Ordenar por",
                options=["Productos", "Valor (MXN)", "Unidades"],
                horizontal=True,
                label_visibility="collapsed",
            )

        if rez_activos.empty:
            st.info("No hay artículos de movimiento lento en esta selección.")
        else:
            line_agg = (
                rez_activos.groupby("linea", as_index=False)
                .agg(
                    skus=("clave_articulo", "count"),
                    unidades=("existencia_actual", "sum"),
                    valor_est=("valor_estimado", "sum"),
                )
            )
            col_map = {
                "Productos": ("skus", "Artículos lentos", "#1D4ED8"),
                "Valor (MXN)": ("valor_est", "Valor estimado (MXN)", "#D97706"),
                "Unidades": ("unidades", "Unidades en bodega", "#059669"),
            }
            m_col, m_label, color_hex = col_map[metrica]
            top_lines = line_agg.nlargest(15, m_col).sort_values(m_col, ascending=True)
            fig_lines = px.bar(
                top_lines,
                x=m_col,
                y="linea",
                orientation="h",
                color_discrete_sequence=[color_hex],
                hover_data={"skus": ":,", "unidades": ":,.0f", "valor_est": ":$,.0f"},
                labels={m_col: m_label, "linea": ""},
            )
            fig_lines.update_traces(marker_line_width=0)
            st.plotly_chart(style_plotly(fig_lines, height=430), width="stretch", config=PLOTLY_CONFIG)

    st.markdown("#### Buscador de inventario lento")
    query = st.text_input(
        "Buscar por clave o nombre de producto",
        placeholder="Ejemplo: MACTAC, VINIL, PLANCHA, 0104-100",
        key="search_inv",
    )
    t_df = rez_activos.copy()
    if query.strip():
        q = query.strip().lower()
        t_df = t_df[
            t_df["clave_articulo"].astype(str).str.lower().str.contains(q, na=False, regex=False)
            | t_df["articulo"].astype(str).str.lower().str.contains(q, na=False, regex=False)
        ]

    t_df["estado"] = t_df["categoria_rezago"].map(format_estado_inventario)
    t_df["tiempo_txt"] = t_df["dias_sin_venta"].map(format_tiempo_sin_venta)

    inv_view = (
        t_df.sort_values(["dias_sin_venta", "existencia_actual"], ascending=[False, False])[
            [
                "clave_articulo",
                "articulo",
                "linea",
                "existencia_actual",
                "u_med",
                "tiempo_txt",
                "precio_unitario_prom",
                "estado",
            ]
        ]
        .rename(
            columns={
                "clave_articulo": "Clave",
                "articulo": "Producto",
                "linea": "Línea",
                "existencia_actual": "En bodega",
                "u_med": "Unidad",
                "tiempo_txt": "Tiempo sin venta",
                "precio_unitario_prom": "Precio prom. (MXN)",
                "estado": "Situación",
            }
        )
    )
    st.dataframe(
        inv_view,
        width="stretch",
        hide_index=True,
        height=380,
        column_config={
            "En bodega": st.column_config.NumberColumn(format="%.1f"),
            "Precio prom. (MXN)": st.column_config.NumberColumn(format="$%,.2f"),
        },
    )
    st.caption(f"Mostrando {len(inv_view):,} productos de movimiento lento.")


def main() -> None:
    st.markdown(EDITORIAL_CSS, unsafe_allow_html=True)
    if not require_authentication():
        return

    datasets = load_datasets()
    articulos = datasets["articulos"]
    ranking = datasets["ranking"]
    top_oportunidades = datasets["top_oportunidades"]

    # Sidebar amigable y opcional (colapsada por defecto para no abrumar al entrar)
    with st.sidebar:
        st.markdown("### Filtros rápidos")
        nivel_seguridad = st.radio(
            "Nivel de seguridad en las recomendaciones",
            options=[
                "Recomendados (50%+)",
                "Solo muy seguros (70%+)",
                "Ver todos",
            ],
            index=0,
        )
        min_prob = {
            "Solo muy seguros (70%+)": 0.70,
            "Recomendados (50%+)": 0.50,
            "Ver todos": 0.0,
        }[nivel_seguridad]

        lineas_disponibles, cat_label_to_raw = get_sidebar_options(articulos)
        lineas_sel = st.multiselect(
            "Filtrar por línea de producto",
            options=lineas_disponibles,
            default=[],
            placeholder="Todas las líneas",
        )

        estados_sel_labels = st.multiselect(
            "Estado del inventario",
            options=list(cat_label_to_raw.keys()),
            default=[],
            placeholder="Todos los estados",
        )
        categorias_sel = [cat_label_to_raw[lbl] for lbl in estados_sel_labels]

        st.divider()
        with st.expander("Opciones para presentación"):
            default_anon = str(st.query_params.get("privacy", "")).lower() in {"1", "true", "yes"}
            anonymize = st.toggle(
                "Ocultar nombres de clientes",
                value=default_anon,
                help="Cambia los nombres reales por claves C-0001..C-1360 para reportes o capturas.",
            )

        if get_secret("APP_PASSWORD") and st.session_state.get("authenticated", False):
            if st.button("Cerrar sesión", width="stretch"):
                st.session_state["authenticated"] = False
                st.rerun()

        st.caption("Vinilos Vidrio y Aluminio SA de CV")
        st.caption("Corte de datos: 9 de octubre de 2026")

    # Encabezado editorial principal
    st.markdown(
        """
        <div class="editorial-header">
            <p class="editorial-kicker">Vinilos Vidrio y Aluminio · Gestión Comercial</p>
            <h1 class="editorial-title">Guía de Ventas para Inventario Lento</h1>
            <p class="editorial-subtitle">
                Encuentra en segundos a qué clientes conviene escribirles hoy, qué producto disponible en bodega ofrecerles y abre el mensaje directo en WhatsApp.
            </p>
        </div>
        """,
        unsafe_allow_html=True,
    )

    tab_options = [
        "A quién vender hoy",
        "Inventario en bodega",
    ]
    active_tab = st.segmented_control(
        "Sección",
        options=tab_options,
        default=tab_options[0],
        selection_mode="single",
        label_visibility="collapsed",
        width="stretch",
        key="active_section_nav",
    )
    if not active_tab:
        active_tab = tab_options[0]

    # Renderizado perezoso (lazy): solo procesa y pinta la seccion activa
    if active_tab == tab_options[0]:
        rank_filt = apply_privacy(ranking, anonymize)
        top_filt = apply_privacy(top_oportunidades, anonymize)
        if lineas_sel:
            rank_filt = rank_filt[rank_filt["linea"].isin(lineas_sel)]
            top_filt = top_filt[top_filt["linea"].isin(lineas_sel)]
        if categorias_sel:
            rank_filt = rank_filt[rank_filt["categoria_rezago"].isin(categorias_sel)]
            top_filt = top_filt[top_filt["categoria_rezago"].isin(categorias_sel)]
        if not rank_filt.empty:
            rank_filt = rank_filt[rank_filt["prob_compra_90d"] >= min_prob]
        if not top_filt.empty:
            top_filt = top_filt[top_filt["prob_compra_90d"] >= min_prob]
        render_tab_vender_hoy(rank_filt, top_filt)
    else:
        art_filt = articulos
        if lineas_sel:
            art_filt = art_filt[art_filt["linea"].isin(lineas_sel)]
        if categorias_sel:
            art_filt = art_filt[art_filt["categoria_rezago"].isin(categorias_sel)]
        render_tab_inventario(art_filt, datasets["validacion_bodega"])


if __name__ == "__main__":
    main()
