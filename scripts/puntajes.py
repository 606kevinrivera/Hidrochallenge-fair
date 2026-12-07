"""Recalcula los puntajes de las planillas de evaluación (antes y después de publicar).

Uso: python3 -I scripts/puntajes.py evaluacion/ > out/puntajes.txt

- Instrumento A (plataforma): P_k = suma(v_i) / n_k * 100, excluyendo del
  denominador los criterios marcados NA (no aplica) o NE (no evaluable).
- Instrumento B (FAIRsFAIR v0.8, manual): métricas cumplidas (1) sobre 17.
  También se informa el máximo de puntos que usa F-UJI (26), que pondera las
  métricas de forma distinta; por eso su resultado no se mezcla con el manual.
- Instrumento C (buenas prácticas de datos en la Web): conteo Sí/Parcial/No.
- Después de publicar: Zenodo con el instrumento A, D1 y D2 con el instrumento B
  y la referencia externa DSLWP-B. Resumen de F-UJI 4.0.1 desde los JSON en
  evaluacion/fuji/ (evaluación del 6 de diciembre de 2026).
- Referencia: Tabla 5 de López-Hoyos y Roa-Martínez (2024), con la misma regla.
  En esa tabla I3 y R4 no se evaluaron, por eso n_I = n_R = 3. El texto del
  artículo indica R = 2,5 para todas; la tabla indica 3. Se informan ambos casos.
"""
import sys
from pathlib import Path

import pandas as pd

base = Path(sys.argv[1] if len(sys.argv) > 1 else "evaluacion")

print("== Instrumento A: WhatsApp como plataforma")
a = pd.read_csv(base / "instrumentoA_whatsapp.csv", dtype={"valor": str})
a = a[~a["valor"].isin(["NA", "NE"])].copy()
a["valor"] = a["valor"].astype(float)
for k, g in a.groupby("principio", sort=False):
    print(f"  {k}: {g['valor'].sum():g} / {len(g)} = {g['valor'].sum() / len(g) * 100:.1f} %")
print(f"  Total: {a['valor'].sum():g} / {len(a)} puntos = {a['valor'].sum() / len(a) * 100:.1f} %")
parc = a[a["valor"] == 0.5]["codigo"].tolist()
print(f"  Criterios cumplidos parcialmente: {parc}; cumplidos totalmente: {a[a['valor'] == 1]['codigo'].tolist()}")

print("\n== Referencia: repositorios de 11 universidades (López-Hoyos y Roa-Martínez, 2024)")
r = pd.read_csv(base / "lopezhoyos_roamartinez_2024_tabla5.csv")
pcts = []
for k in "FAIR":
    p = r[k] / r[f"n_{k}"] * 100
    pcts.append(p)
    print(f"  {k}: {p.min():.1f} % a {p.max():.1f} %")
allp = pd.concat(pcts)
print(f"  Rango por principio: {allp.min():.1f} % a {allp.max():.1f} %")
print(f"  Si R = 2,5 (texto del artículo): R = {2.5 / 3 * 100:.1f} %; el rango no cambia")

print("\n== Instrumento B: FAIRsFAIR v0.8, calificación manual")
b = pd.read_csv(base / "fairsfair_v08_estado_inicial.csv")
print(f"  Métricas: {len(b)}; puntos máximos en F-UJI: {b['puntaje_fuji_max'].sum()}")
for ds in ["D1", "D2"]:
    by = b.groupby("principio", sort=False)[ds].agg(["sum", "count"])
    det = ", ".join(f"{k} {int(s)}/{int(c)}" for k, (s, c) in by.iterrows())
    print(f"  {ds}: {b[ds].sum()} / {len(b)} = {b[ds].sum() / len(b) * 100:.1f} %  ({det})")
    print(f"      cumple: {b[b[ds] == 1]['metrica'].tolist()}")

print("\n== Instrumento C: buenas prácticas de datos en la Web")
c = pd.read_csv(base / "dwbp_estado_inicial.csv")
for ds in ["D1", "D2"]:
    print(f"  {ds}: " + ", ".join(f"{v} {n}" for v, n in c[ds].value_counts().items()) + f" (de {len(c)})")

print("\n== Instrumento A: Zenodo como plataforma (después)")
z = pd.read_csv(base / "instrumentoA_zenodo.csv", dtype={"valor": str})
z = z[~z["valor"].isin(["NA", "NE"])].copy()
z["valor"] = z["valor"].astype(float)
for k, g in z.groupby("principio", sort=False):
    print(f"  {k}: {g['valor'].sum():g} / {len(g)} = {g['valor'].sum() / len(g) * 100:.1f} %")
print(f"  Total: {z['valor'].sum():g} / {len(z)} puntos = {z['valor'].sum() / len(z) * 100:.1f} %")

print("\n== Instrumento B: FAIRsFAIR v0.8, calificación manual después de publicar")
p = pd.read_csv(base / "fairsfair_v08_publicados.csv")
for ds in ["D1", "D2"]:
    by = p.groupby("principio", sort=False)[ds].agg(["sum", "count"])
    det = ", ".join(f"{k} {int(s)}/{int(c)}" for k, (s, c) in by.iterrows())
    print(f"  {ds}: {p[ds].sum()} / {len(p)}  ({det})")
    print(f"      no cumple: {p[p[ds] == 0]['metrica'].tolist()}")
d = pd.read_csv(base / "fairsfair_v08_dslwpb.csv")
by = d.groupby("principio", sort=False)["valor"].agg(["sum", "count"])
det = ", ".join(f"{k} {int(s)}/{int(c)}" for k, (s, c) in by.iterrows())
print(f"  DSLWP-B: {d['valor'].sum()} / {len(d)}  ({det})")
print(f"      no cumple: {d[d['valor'] == 0]['metrica'].tolist()}")

print("\n== F-UJI 4.0.1 (métricas v0.8)")
import json
for nombre, archivo in [("D1", "fuji_D1_zenodo.24910795.json"), ("D2", "fuji_D2_zenodo.24909998.json"),
                        ("DSLWP-B", "fuji_DSLWPB_zenodo.3571330.json")]:
    j = json.loads((base / "fuji" / archivo).read_text(encoding="utf-8"))
    s = j["summary"]
    det = ", ".join(f"{k} {s['score_percent'][k]:g} %" for k in "FAIR")
    fallas = [r["metric_identifier"] for r in j["results"] if r["test_status"] != "pass"]
    print(f"  {nombre}: {s['score_earned']['FAIR']} / {s['score_total']['FAIR']} puntos = {s['score_percent']['FAIR']:g} %  ({det})")
    print(f"      fecha {j['start_timestamp']}; métricas aprobadas {s['status_passed']['FAIR']} / {s['status_total']['FAIR']}; no aprobadas: {fallas}")
