"""Prepara las filas de la Figura 2: altitud frente a tiempo desde el despegue (D1 y D2)."""
import json
import sys
import numpy as np
import pandas as pd

A = pd.read_csv(sys.argv[1], low_memory=False)
B = pd.read_csv(sys.argv[2], low_memory=False)
A["t"] = pd.to_datetime(A["pc_time_iso"])

mpu = A[A.sensor_type == "MPU"].copy()
mpu["mag"] = np.sqrt(mpu.ax_g**2 + mpu.ay_g**2 + mpu.az_g**2)
cand = mpu[(mpu.t >= pd.Timestamp("2026-10-08T17:47:45")) & (mpu.mag > 3)]
t0 = cand["tx_timestamp_ms"].iloc[0]
print("D1 despegue (tx ms):", t0, "pc:", cand["pc_time_iso"].iloc[0], "|a|:", round(cand["mag"].iloc[0], 2))

bmp = A[A.sensor_type == "BMP"].drop_duplicates().copy()
bmp["ts"] = (bmp["tx_timestamp_ms"] - t0) / 1000
bmp = bmp.sort_values("ts")
bmp["valid"] = ~(bmp["pressure_hpa"].round(3) == 758.690)
fail = bmp[~bmp.valid]["ts"].min()
apo = bmp[bmp.valid & (bmp.ts.between(0, 10))]
apo_row = apo.loc[apo.altitude_m.idxmax()]
print("D1 falla en t =", round(fail, 2), "s; apogeo", round(apo_row.altitude_m, 2), "m en t =", round(apo_row.ts, 2))
w = bmp[bmp.valid & bmp.ts.between(-2, fail)]
# 10 Hz: una de cada 2 muestras de 20 Hz
w = w.iloc[::2]
rowsA = [{"s": "D1", "t": round(r.ts, 2), "alt": round(r.altitude_m, 1)} for r in w.itertuples()]
# asegurar el apogeo exacto en las filas
rowsA.append({"s": "D1", "t": round(apo_row.ts, 2), "alt": round(apo_row.altitude_m, 1)})
rowsA = sorted({(r["t"], r["alt"]): r for r in rowsA}.values(), key=lambda r: r["t"])
inv = bmp[~bmp.valid]
print("D1 inválidas:", len(inv), "alt max:", inv.altitude_m.max())

E = B[B.origen == "E"].copy()
lift = (E.loc[E.tVueloMs >= 0, "tMs"] - E.loc[E.tVueloMs >= 0, "tVueloMs"]).median()
E["ts"] = (E["tMs"] - lift) / 1000
wb = E[E.ts.between(-2, 30)]
rowsB = [{"s": "D2", "t": round(r.ts, 2), "alt": round(r.altFus, 1)} for r in wb.itertuples()]
ab = wb.loc[wb.altFus.idxmax()]
print("D2 despegue tMs:", lift, "apogeo", ab.altFus, "en t =", round(ab.ts, 2), "filas:", len(rowsB))
print("D1 filas:", len(rowsA))
falla = [{"t": round(fail, 2), "n": int(len(inv)), "altmax": round(float(inv.altitude_m.max()), 1), "p": round(float(inv.pressure_hpa.iloc[0]), 2)}]
out = {"rows": rowsA + rowsB, "falla": falla}
s = json.dumps(out, separators=(",", ":"))
open(sys.argv[3], "w").write(s)
print("bytes JSON:", len(s))
