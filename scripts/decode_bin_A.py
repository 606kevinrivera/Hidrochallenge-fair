"""Decodifica raw_telemetry.bin (equipo A) infiriendo su estructura y la contrasta con telemetry.csv.

Estructura inferida (no documentada por el equipo): tramas de 28 bytes =
  0xAA 0xBB (sincronía) | tipo (uint8) | tx_timestamp_ms (uint32 LE) | 5 campos de 4 bytes (LE)
"""
import struct
import sys
import collections
import numpy as np
import pandas as pd

bin_path, csv_path = sys.argv[1], sys.argv[2]
b = open(bin_path, "rb").read()
FRAME = 28
n = len(b) // FRAME
print("bytes", len(b), "tramas de 28 B", n, "resto", len(b) % FRAME)
bad_sync = 0
types = collections.Counter()
rows = []
for i in range(n):
    fr = b[i * FRAME:(i + 1) * FRAME]
    if fr[0:2] != b"\xaa\xbb":
        bad_sync += 1
        continue
    t = fr[2]
    ts = struct.unpack("<I", fr[3:7])[0]
    f = struct.unpack("<5f", fr[7:27])
    u = struct.unpack("<5I", fr[7:27])
    types[t] += 1
    rows.append((t, ts, *f, *u, fr[27]))
print("tramas sin sincronía:", bad_sync)
print("tipos:", dict(types))
cols = ["type", "ts"] + [f"f{k}" for k in range(5)] + [f"u{k}" for k in range(5)] + ["last"]
D = pd.DataFrame(rows, columns=cols)
for t, g in D.groupby("type"):
    print(f"\n-- tipo {t}: {len(g)} tramas; primeras 2:")
    print(g.head(2).to_string(index=False))

A = pd.read_csv(csv_path, low_memory=False)
print("\nfilas CSV:", len(A), " tramas BIN:", len(D))
same_ts = (A["tx_timestamp_ms"].values == D["ts"].values).mean() if len(A) == len(D) else None
print("coincidencia de tx_timestamp fila a fila:", same_ts)
mpu_csv = A[A.sensor_type == "MPU"][["ax_g", "ay_g", "az_g"]].to_numpy()
mpu_bin = D[D.type == 0][["f0", "f1", "f2"]].to_numpy()
if mpu_csv.shape == mpu_bin.shape:
    print("MPU ax,ay,az idénticos CSV vs BIN:", np.allclose(mpu_csv, mpu_bin, equal_nan=True))
bmp_csv = A[A.sensor_type == "BMP"][["altitude_m", "temperature_c", "pressure_hpa"]].to_numpy()
bmp_bin = D[D.type == 2][["f0", "f1", "f2"]].to_numpy()
if bmp_csv.shape == bmp_bin.shape:
    print("BMP alt,temp,pres idénticos CSV vs BIN (tol 1e-4):", np.allclose(bmp_csv, bmp_bin, atol=1e-4, equal_nan=True))
map_csv = A["sensor_type"].values
print("tipo BIN vs sensor_type CSV:\n", pd.crosstab(D["type"].values, map_csv))
