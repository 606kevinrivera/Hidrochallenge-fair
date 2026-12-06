"""Contrasta el diccionario entregado por el equipo B (unidades.xlsx) con su CSV y prueba la unidad de roll."""
import sys
import numpy as np
import openpyxl
import pandas as pd

wb = openpyxl.load_workbook(sys.argv[1], data_only=True)
ws = wb.active
dic = [r for r in ws.iter_rows(min_row=2, values_only=True) if r[1]]
names = [r[1] for r in dic]
B = pd.read_csv(sys.argv[2])
print("variables en diccionario:", len(names), "| columnas CSV:", B.shape[1])
print("faltan en diccionario:", [c for c in B.columns if c not in names])
print("sobran en diccionario:", [v for v in names if v not in B.columns])
print("unidades marcadas como probables:", [(r[1], r[3]) for r in dic if r[3] and "probable" in str(r[3])])

E = B[B.origen == "E"]
fl = E[E.estado.isin([1, 2, 3])]
dt = fl["tMs"].diff() / 1000
droll = fl["roll"].diff() / dt
m = (dt > 0) & (dt < 0.1)
for ax in ["gyroX", "gyroY", "gyroZ"]:
    c = np.corrcoef(droll[m], fl[ax][m])[0, 1]
    k = np.sum(droll[m] * fl[ax][m]) / np.sum(fl[ax][m] ** 2)
    print(f"d(roll)/dt vs {ax}: correlación {c:.3f}, pendiente {k:.3f}")
print("Si la pendiente con gyro (°/s) es ~1, roll está en grados (ángulo acumulado); si fuera ~0,0175, en radianes.")
