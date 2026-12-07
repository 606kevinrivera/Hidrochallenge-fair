"""Figura 3: métricas FAIRsFAIR cumplidas por principio (calificación manual).

Uso: python3 -I scripts/fig3_antes_despues.py datos.json salida.png
datos.json debe traer "fig3_series": {"nombre": [F, A, I, R], ...}
"""
import json
import sys

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

d = json.load(open(sys.argv[1], encoding="utf-8"))
series = d["fig3_series"]
maximos = [5, 4, 3, 5]
plt.rcParams.update({"font.family": "Liberation Serif", "font.size": 11, "axes.spines.top": False,
                     "axes.spines.right": False, "savefig.dpi": 300})
fig, ax = plt.subplots(figsize=(7.0, 3.5))
x = np.arange(4)
colores = ["#f47230", "#257de0", "#9e9e9e"]  # antes (naranja), después (azul), referencia (gris)
w = 0.26
for i, (nombre, vals) in enumerate(series.items()):
    b = ax.bar(x + (i - 1) * w, vals, w, label=nombre, color=colores[i % 3], edgecolor="white", linewidth=1.0)
    for r, v in zip(b, vals):
        ax.text(r.get_x() + r.get_width() / 2, v + 0.08, str(v), ha="center", va="bottom", fontsize=9)
for j, m in enumerate(maximos):
    ax.hlines(m, j - 0.42, j + 0.42, colors="black", linestyles=":", linewidth=0.8)
ax.set_xticks(x, [f"F (de {maximos[0]})", f"A (de {maximos[1]})", f"I (de {maximos[2]})", f"R (de {maximos[3]})"])
ax.set_ylabel("Métricas cumplidas")
ax.set_ylim(0, 5.8)
ax.legend(frameon=False, fontsize=9, ncol=3, loc="upper center", bbox_to_anchor=(0.5, 1.12))
fig.savefig(sys.argv[2], bbox_inches="tight")
print("ok")
