"""Perfil descriptivo de los CSV de telemetría tal como se recibieron (sin modificarlos)."""
import sys
import pandas as pd
import numpy as np

pd.set_option("display.width", 220)
pd.set_option("display.max_columns", 80)
pd.set_option("display.max_rows", 200)


def profile(path, label):
    print(f"\n==================== {label}: {path}")
    df = pd.read_csv(path, low_memory=False)
    print("filas:", len(df), "columnas:", df.shape[1])
    print("columnas:", list(df.columns))
    summ = pd.DataFrame({
        "dtype": df.dtypes.astype(str),
        "no_nulos": df.notna().sum(),
        "pct_nulos": (df.isna().mean() * 100).round(1),
        "n_unicos": df.nunique(),
    })
    num = df.select_dtypes("number")
    summ["min"] = num.min()
    summ["max"] = num.max()
    print(summ)
    return df


A = profile(sys.argv[1], "Equipo A telemetry.csv")
print("\nsensor_type counts:\n", A["sensor_type"].value_counts(dropna=False))
for st, g in A.groupby("sensor_type"):
    cols = [c for c in A.columns if g[c].notna().any()]
    print(f"\n-- {st}: {len(g)} filas; columnas con datos: {cols}")
    ts = g["tx_timestamp_ms"].dropna().astype(float)
    d = ts.diff().dropna()
    if len(d):
        print("   dt tx_timestamp_ms: mediana", d.median(), "p5", d.quantile(.05), "p95", d.quantile(.95),
              "neg", (d < 0).sum(), "dup", (d == 0).sum())
t = pd.to_datetime(A["pc_time_iso"])
print("\npc_time rango:", t.min(), "->", t.max(), "duración s:", (t.max() - t.min()).total_seconds())
print("pc_time no monótono:", (t.diff().dt.total_seconds() < 0).sum())
print("tx_timestamp no monótono global:", (A["tx_timestamp_ms"].diff() < 0).sum())
print("filas duplicadas exactas:", A.duplicated().sum())

B = profile(sys.argv[2], "Equipo B telemetria.csv")
print("\norigen counts:\n", B["origen"].value_counts(dropna=False))
print("estado counts:\n", B["estado"].value_counts(dropna=False).sort_index())
d = B["tMs"].diff()
print("dt tMs: mediana", d.median(), "p5", d.quantile(.05), "p95", d.quantile(.95), "neg", (d < 0).sum())
ds = B["seq"].diff()
print("seq saltos !=1:", (ds != 1).sum() - 1, "valores de salto:", ds[ds != 1].value_counts().head(10).to_dict())
print("filas duplicadas exactas:", B.duplicated().sum())
print("seq duplicados:", B["seq"].duplicated().sum())
