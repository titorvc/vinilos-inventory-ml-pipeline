"""
STEP-10: Generacion de guiones personalizados de venta para WhatsApp con LLM.
Consume top_oportunidades_rezago.csv y genera mensajes comerciales breves
mediante Gemini API (si GEMINI_API_KEY esta disponible) o plantilla contextual.
"""

import json
import logging
import os
import urllib.error
import urllib.request
from pathlib import Path
import pandas as pd

logging.basicConfig(level=logging.INFO, format="%(asctime)s [%(levelname)s] %(message)s")

BASE_DIR = Path(__file__).resolve().parent.parent
DATA_DIR = BASE_DIR / "data" / "processed"


def load_env_key() -> str:
    key = os.environ.get("GEMINI_API_KEY", "").strip()
    if key:
        return key
    env_file = BASE_DIR / ".env"
    if env_file.exists():
        for line in env_file.read_text(encoding="utf-8").splitlines():
            if line.strip().startswith("GEMINI_API_KEY="):
                return line.split("=", 1)[1].strip().strip('"').strip("'")
    return ""


def call_gemini_api(prompt: str, api_key: str, model: str = "gemini-2.5-flash") -> str:
    url = (
        f"https://generativelanguage.googleapis.com/v1beta/models/"
        f"{model}:generateContent?key={api_key}"
    )
    payload = {
        "contents": [{"parts": [{"text": prompt}]}],
        "generationConfig": {"temperature": 0.6, "maxOutputTokens": 220},
    }
    req = urllib.request.Request(
        url,
        data=json.dumps(payload).encode("utf-8"),
        headers={"Content-Type": "application/json"},
        method="POST",
    )
    with urllib.request.urlopen(req, timeout=20) as resp:
        data = json.loads(resp.read().decode("utf-8"))
    return data["candidates"][0]["content"]["parts"][0]["text"].strip()


def build_prompt(row: pd.Series) -> str:
    return (
        "Eres asesor comercial de Vinilos Vidrio y Aluminio SA de CV. "
        "Redacta un mensaje breve de WhatsApp (maximo 4 lineas, tono cordial y directo, sin emojis excesivos) "
        "para ofrecer un articulo con disponibilidad inmediata en bodega:\n"
        f"- Cliente: {row['cliente']}\n"
        f"- Linea habitual: {row['linea']}\n"
        f"- Articulo: {row['articulo']} (Clave: {row['clave_articulo']})\n"
        f"- Stock disponible: {int(row['existencia_actual'])} {row['u_med']}\n"
        "Incluye un llamado a la accion para cotizar o apartar pedido."
    )


def fallback_template(row: pd.Series) -> str:
    stock = int(row["existencia_actual"])
    return (
        f"Hola {row['cliente']}, te saludamos de Vinilos Vidrio y Aluminio. "
        f"Como sueles trabajar la linea {row['linea']}, te compartimos que tenemos "
        f"disponibilidad inmediata de {row['articulo']} (clave {row['clave_articulo']}, "
        f"{stock} {row['u_med']} en bodega). ¿Te gustaria que te enviemos cotizacion o apartemos tu pedido?"
    )


def main(max_clientes: int = 50) -> None:
    top_path = DATA_DIR / "top_oportunidades_rezago.csv"
    df = pd.read_csv(top_path)

    # Seleccionar la mejor oportunidad por cliente unico
    lote = df.drop_duplicates(subset=["cliente_id"]).head(max_clientes).copy()
    api_key = load_env_key()
    use_api = bool(api_key)
    logging.info(
        f"Generando guiones para {len(lote)} clientes. Modo: "
        f"{'Gemini API (gemini-2.5-flash)' if use_api else 'Plantilla contextual (sin GEMINI_API_KEY)'}."
    )

    guiones = []
    metodos = []
    for _, row in lote.iterrows():
        if use_api:
            try:
                msg = call_gemini_api(build_prompt(row), api_key)
                guiones.append(msg)
                metodos.append("gemini_api")
                continue
            except (urllib.error.URLError, KeyError, TimeoutError) as exc:
                logging.warning(f"Fallo API para {row['cliente_id']}: {exc}. Usando plantilla.")
        guiones.append(fallback_template(row))
        metodos.append("plantilla_fallback")

    lote["guion_whatsapp"] = guiones
    lote["metodo_generacion"] = metodos

    out_path = DATA_DIR / "guiones_whatsapp.csv"
    cols_out = [
        "cliente_id", "cliente", "linea", "clave_articulo", "articulo",
        "u_med", "existencia_actual", "prob_compra_90d", "score_prioridad",
        "metodo_generacion", "guion_whatsapp",
    ]
    lote[cols_out].to_csv(out_path, index=False)
    logging.info(f"Guardado {out_path.name}: {len(lote)} guiones generados.")
    logging.info(f"Conteo por metodo: {lote['metodo_generacion'].value_counts().to_dict()}")


if __name__ == "__main__":
    main()
