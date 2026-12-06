"""Revisión de contenido (calidad y coherencia) de D1 (equipo A) y D2 (equipo B)."""
import sys
import numpy as np
import pandas as pd

pd.set_option("display.width", 220)
pd.set_option("display.max_columns", 60)

A = pd.read_csv(sys.argv[1], low_memory=False)
EV = pd.read_csv(sys.argv[2])
B = pd.read_csv(sys.argv[3], low_memory=False)
A["t"] = pd.to_datetime(A["pc_time_iso"])

print("===== D1 (equipo A)")
print(EV.to_string(index=False))
mpu = A[A.sensor_type == "MPU"].copy()
for c in ["ax_g", "ay_g", "az_g"]:
    sat = (mpu[c].abs() >= 15.99).sum()
    print(f"{c}: muestras con |a|>=16 g (saturación): {sat}")
bmp = A[A.sensor_type == "BMP"].copy()
print("altitude_m describe:\n", bmp["altitude_m"].describe())
big = bmp[bmp["altitude_m"] > 60]
print("BMP filas con altitud > 60 m:", len(big))
print(big[["pc_time_iso", "tx_timestamp_ms", "altitude_m", "pressure_hpa", "temperature_c"]].head(20).to_string(index=False))
# altitud vs presion: chequeo de coherencia con fórmula barométrica relativa a la presión inicial
p0 = bmp["pressure_hpa"].iloc[:200].median()
bmp["alt_from_p"] = 44330.0 * (1 - (bmp["pressure_hpa"] / p0) ** (1 / 5.255))
print("p0 (mediana 200 primeras):", p0)
print("max alt_from_p:", bmp["alt_from_p"].max(), " p min:", bmp["pressure_hpa"].min())
# ventana de vuelo según events
lo = pd.Timestamp("2026-10-08T17:47:40")
hi = pd.Timestamp("2026-10-08T17:48:30")
w = bmp[(bmp.t >= lo) & (bmp.t <= hi)]
print("vuelo: altitude_m max en ventana:", w["altitude_m"].max(), "en", w.loc[w["altitude_m"].idxmax(), "pc_time_iso"])
print("vuelo: alt_from_p max en ventana:", w["alt_from_p"].max())
# saltos en tx_timestamp
for st in ["MPU", "BMP"]:
    g = A[A.sensor_type == st]
    d = g["tx_timestamp_ms"].diff()
    neg = g[d < 0]
    print(f"{st}: retrocesos de tx_timestamp: {len(neg)}; magnitudes:", d[d < 0].describe().to_dict())
    gaps = d[d > 5 * d.median()]
    print(f"{st}: huecos > 5x periodo: {len(gaps)}; mayor hueco ms:", gaps.max())
dups = A[A.duplicated(keep=False)]
print("duplicados exactos (filas):", A.duplicated().sum(), "por tipo:", A[A.duplicated()]["sensor_type"].value_counts().to_dict())
gps = A[A.sensor_type == "GPS"]
print("GPS: valores únicos lat/lon/fix/sat:", gps[["latitude_deg", "longitude_deg", "gps_fix", "satellites"]].drop_duplicates().to_dict("records"))
print("parachute_command no nulos:", A["parachute_command"].notna().sum())
print("Tipos especiales:\n", A[A.sensor_type.isin(["CMD_ACK", "GROUND_CMD_STATUS"])][["pc_time_iso", "sensor_type", "tx_timestamp_ms"]].to_string(index=False))
# tasa efectiva MPU durante el vuelo por pc_time
mw = mpu[(mpu.t >= lo) & (mpu.t <= hi)]
print("MPU muestras en ventana de 50 s:", len(mw), "-> Hz", len(mw) / 50)
# tiempo hasta FIN DE REGISTRO tras liftoff
print("duración registro total (s):", (A.t.max() - A.t.min()).total_seconds())

print("\n===== D2 (equipo B)")
print("origen x estado:\n", pd.crosstab(B["origen"], B["estado"]))
E = B[B.origen == "E"].set_index("seq")
L = B[B.origen == "L"].set_index("seq")
common = L.index.intersection(E.index)
print("seq de L presentes también en E:", len(common), "de", len(L))
if len(common):
    cols = [c for c in B.columns if c not in ("origen", "rssi", "rssiLoRa")]
    cols = [c for c in cols if c != "seq"]
    diff = (E.loc[common, cols].round(4) != L.loc[common, cols].round(4)).sum()
    print("columnas que difieren entre E y L para mismo seq:", diff[diff > 0].to_dict())
Es = B[B.origen == "E"]
d = Es["seq"].diff()
print("E: seq saltos (paquetes perdidos estimados):", int((d[d > 1] - 1).sum()), "de", int(Es["seq"].max() - Es["seq"].min() + 1))
dt = Es["tMs"].diff()
print("E: periodo tMs mediana:", dt.median(), " p95:", dt.quantile(.95), " max:", dt.max())
print("estado vs tVueloMs (min,max) por estado:\n", B.groupby("estado")["tVueloMs"].agg(["min", "max", "count"]))
print("estado: primeras filas de cada cambio:")
ch = Es[Es["estado"].diff() != 0][["seq", "tMs", "tVueloMs", "estado", "altFus", "accTotal", "velVert", "servoActivado"]]
print(ch.to_string(index=False))
print("altFus max:", B["altFus"].max(), " altBaro max:", B["altBaro"].max(), " maxAlt final:", B["maxAlt"].iloc[-1])
print("tApogeo / tQuemado finales:", B["tApogeo"].iloc[-1], B["tQuemado"].iloc[-1])
print("gpsFix=1 filas:", (B.gpsFix == 1).sum(), "; gpsSat valores:", B.gpsSat.value_counts().to_dict())
print("servoActivado=1 primera fila:")
print(B[B.servoActivado == 1].head(1)[["seq", "tMs", "tVueloMs", "estado", "altFus"]].to_string(index=False))
print("duración tMs (s):", (B.tMs.max() - B.tMs.min()) / 1000)
print("accTotal max:", B.accTotal.max(), " gyro max abs:", B[["gyroX", "gyroY", "gyroZ"]].abs().max().to_dict())
print("roll fuera de [-180,180]:", ((B.roll < -180) | (B.roll > 180)).sum())
q = np.sqrt(B.qw**2 + B.qx**2 + B.qy**2 + B.qz**2)
print("norma cuaternión: min", q.min(), "max", q.max())
