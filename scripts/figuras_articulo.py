"""Figuras del artículo final. Colores: azul #257de0 y naranja #f47230 (validados para daltonismo).

Uso: python3 -I scripts/figuras_articulo.py raw/ figuras/
Genera fig1_ruta.png y fig2_altitud.png. La figura 3 (antes y después) la genera fig3_antes_despues.py.
"""
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch
import numpy as np
import pandas as pd

RAW = Path(sys.argv[1])
OUT = Path(sys.argv[2])
OUT.mkdir(parents=True, exist_ok=True)
plt.rcParams.update({"font.family": "Liberation Serif", "font.size": 11, "axes.spines.top": False,
                     "axes.spines.right": False, "savefig.dpi": 300})


def fig1():
    fig, ax = plt.subplots(figsize=(7.0, 3.3))
    ax.set_xlim(0, 100); ax.set_ylim(0, 48); ax.axis("off")
    W, H = 27, 11
    cajas = {
        1: (4, 31, "1. Criterios", "instrumentos A, B y C"),
        2: (36.5, 31, "2. Recolección", "inventario, SHA-256,\nconsulta a los equipos"),
        3: (69, 31, "3. Línea base", "D1, D2 y WhatsApp\ntal como llegaron"),
        4: (69, 9, "4. FAIRificación", "paquetes de datos y\ndepósito en Zenodo"),
        5: (36.5, 9, "5. Reevaluación", "manual y con F-UJI;\nreferencia DSLWP-B"),
        6: (4, 9, "6. Guía", "lineamientos para\nla 2.ª edición"),
    }
    for k, (x, y, t, s) in cajas.items():
        fc, ec = {3: ("#fde3d4", "#f47230"), 5: ("#cce3fd", "#257de0")}.get(k, ("white", "black"))
        ax.add_patch(FancyBboxPatch((x, y), W, H, boxstyle="round,pad=0.4,rounding_size=1.2",
                                    fc=fc, ec=ec, lw=1.4 if k in (3, 5) else 0.9))
        ax.text(x + W / 2, y + H - 3.2, t, ha="center", va="center", fontsize=11, fontweight="bold")
        ax.text(x + W / 2, y + 3.6, s, ha="center", va="center", fontsize=9)
    flecha = dict(arrowstyle="-|>", lw=0.9, color="black", mutation_scale=10)
    ax.annotate("", xy=(36.0, 36.5), xytext=(31.5, 36.5), arrowprops=flecha)
    ax.annotate("", xy=(68.5, 36.5), xytext=(64.0, 36.5), arrowprops=flecha)
    ax.annotate("", xy=(82.5, 20.6), xytext=(82.5, 30.4), arrowprops=flecha)
    ax.annotate("", xy=(64.0, 14.5), xytext=(68.5, 14.5), arrowprops=flecha)
    ax.annotate("", xy=(31.5, 14.5), xytext=(36.0, 14.5), arrowprops=flecha)
    ax.annotate("", xy=(55, 20.8), xytext=(72, 30.2),
                arrowprops=dict(arrowstyle="<|-|>", lw=0.8, ls="--", color="#555555", mutation_scale=9))
    ax.text(52.5, 26.0, "antes frente a después", fontsize=8.5, color="#333333", ha="right")
    fig.savefig(OUT / "fig1_ruta.png", bbox_inches="tight")
    plt.close(fig)


def fig2():
    A = pd.read_csv(RAW / "A_telemetry.csv", low_memory=False)
    B = pd.read_csv(RAW / "B_telemetria_2026-10-08T19-35-05-048Z.csv", low_memory=False)
    A["t"] = pd.to_datetime(A["pc_time_iso"])
    mpu = A[A.sensor_type == "MPU"]
    mag = np.sqrt(mpu.ax_g ** 2 + mpu.ay_g ** 2 + mpu.az_g ** 2)
    t0 = mpu[(mpu.t >= pd.Timestamp("2026-10-08T17:47:45")) & (mag > 3)]["tx_timestamp_ms"].iloc[0]
    bmp = A[A.sensor_type == "BMP"].drop_duplicates().copy()
    bmp["ts"] = (bmp.tx_timestamp_ms - t0) / 1000
    bmp = bmp.sort_values("ts")
    bmp["ok"] = bmp.pressure_hpa.round(3) != 758.690
    fail = bmp[~bmp.ok].ts.min()
    a = bmp[bmp.ok & bmp.ts.between(-2, fail)]
    E = B[B.origen == "E"].copy()
    lift = (E.loc[E.tVueloMs >= 0, "tMs"] - E.loc[E.tVueloMs >= 0, "tVueloMs"]).median()
    E["ts"] = (E.tMs - lift) / 1000
    b = E[E.ts.between(-2, 15)].sort_values("ts")

    fig, ax = plt.subplots(figsize=(7.0, 3.4))
    ax.plot(a.ts, a.altitude_m, color="#257de0", lw=2.0, label="D1 (Rocket LMT): altura barométrica")
    ax.plot(b.ts, b.altFus, color="#f47230", lw=2.0, ls=(0, (5, 2)), label="D2 (Sky Hunter): altura fusionada")
    ax.axvline(fail, color="black", lw=0.8, ls="--")
    ax.text(fail + 0.25, 41, f"Falla del barómetro de D1 ({fail:.1f} s):".replace(".", ",") + "\npresión fija en 758,69 hPa; las 2321\nlecturas siguientes marcan hasta 738,5 m",
            fontsize=8.5, va="top")
    ia = a.altitude_m.idxmax(); ib = b.altFus.idxmax()
    ax.annotate(f"{a.altitude_m.max():.1f} m".replace(".", ","), (a.loc[ia, "ts"], a.altitude_m.max()), xytext=(0, 6),
                textcoords="offset points", ha="center", fontsize=8.5)
    ax.annotate(f"{b.altFus.max():.1f} m".replace(".", ","), (b.loc[ib, "ts"], b.altFus.max()), xytext=(-12, 6),
                textcoords="offset points", ha="center", fontsize=8.5, color="#333333")
    ax.set_xlim(-2, 15); ax.set_ylim(-5, 45)
    ax.set_xlabel("Tiempo desde el despegue (s)"); ax.set_ylabel("Altura (m)")
    ax.legend(frameon=False, fontsize=9, loc="center right")
    fig.savefig(OUT / "fig2_altitud.png", bbox_inches="tight")
    plt.close(fig)
    return fail


if __name__ == "__main__":
    fig1()
    print("falla D1 en", round(fig2(), 2), "s")
