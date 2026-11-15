from pathlib import Path
import pandas as pd

pd.set_option("display.width", 200, "display.max_columns", 20, "display.max_colwidth", 25)
RAW = Path("data/raw")

for f in sorted(RAW.glob("*.xlsx")):
    # header=None: leemos TODO tal cual, sin asumir dónde están los encabezados
    df = pd.read_excel(f, header=None, engine="calamine")
    df = df.dropna(how="all").dropna(axis=1, how="all")   # quita filas/columnas vacías
    print(f"\n===== {f.name} | filas={len(df)} cols={df.shape[1]} =====")
    print(df.head(15).to_string())
