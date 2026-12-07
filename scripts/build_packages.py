"""Arma los paquetes FAIR de D1 (Rocket LMT) y D2 (Sky Hunter) para depositar en Zenodo.

Uso: python3 -I scripts/build_packages.py raw/ salida/

Cada paquete contiene:
- los archivos originales sin cambios (prefijo original_),
- un CSV procesado con tiempo desde el despegue y una columna de calidad,
- un diccionario de datos (CSV),
- un README.md con descripción, procedencia, problemas conocidos, licencia y cita,
- un datapackage.json (Frictionless Data Package),
- SHA256SUMS.txt.
No se modifica ningún valor medido: solo se agregan columnas.
"""
import hashlib
import json
import shutil
import sys
from pathlib import Path

import numpy as np
import pandas as pd

RAW = Path(sys.argv[1])
OUT = Path(sys.argv[2])
VERSION = "1.0"
LICENCIA = "CC BY 4.0"
CURADOR = "Kevin Yulliser Rivera Samboni (Universidad del Cauca)"


def sha256(p):
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for b in iter(lambda: f.read(1 << 20), b""):
            h.update(b)
    return h.hexdigest()


def tipo_frictionless(serie):
    if pd.api.types.is_integer_dtype(serie):
        return "integer"
    if pd.api.types.is_float_dtype(serie):
        return "number"
    return "string"


def escribir_comunes(carpeta, csv_proc, dicc, titulo, descripcion, autores, originales):
    # datapackage.json
    dic = dicc.set_index("variable")
    df = pd.read_csv(carpeta / csv_proc, nrows=2000, low_memory=False)
    campos = []
    for c in df.columns:
        f = {"name": c, "type": tipo_frictionless(df[c])}
        if c in dic.index:
            f["description"] = str(dic.loc[c, "descripcion"])
            u = str(dic.loc[c, "unidad"])
            if u and u != "nan":
                f["unit"] = u
        campos.append(f)
    recursos = [
        {"name": Path(csv_proc).stem.lower(), "path": csv_proc, "format": "csv", "mediatype": "text/csv",
         "encoding": "utf-8", "schema": {"fields": campos}},
        {"name": Path(dicc_nombre(carpeta)).stem.lower(), "path": dicc_nombre(carpeta), "format": "csv",
         "mediatype": "text/csv", "encoding": "utf-8"},
    ]
    for o in originales:
        recursos.append({"name": ("original-" + Path(o).stem).lower().replace("_", "-")[:60], "path": o,
                         "description": "Archivo original, tal como lo entregó el equipo (sin cambios)."})
    pkg = {
        "name": carpeta.name.lower().replace("_", "-"),
        "title": titulo,
        "description": descripcion,
        "version": VERSION,
        "licenses": [{"name": "CC-BY-4.0", "title": "Creative Commons Attribution 4.0",
                      "path": "https://creativecommons.org/licenses/by/4.0/"}],
        "contributors": [{"title": a, "role": "author"} for a in autores]
        + [{"title": CURADOR, "role": "curator"}],
        "keywords": ["telemetría", "cohete de agua", "Hidrochallenge Colombia 2026", "datos abiertos", "FAIR"],
        "resources": recursos,
    }
    (carpeta / "datapackage.json").write_text(json.dumps(pkg, ensure_ascii=False, indent=2), encoding="utf-8")
    # SHA256SUMS
    lineas = [f"{sha256(p)}  {p.name}" for p in sorted(carpeta.iterdir())
              if p.is_file() and p.name != "SHA256SUMS.txt"]
    (carpeta / "SHA256SUMS.txt").write_text("\n".join(lineas) + "\n", encoding="utf-8")


def dicc_nombre(carpeta):
    return [p.name for p in carpeta.iterdir() if p.name.startswith("diccionario_")][0]


def cita(autores_apa, titulo):
    return f"{autores_apa} (2026). *{titulo}* (Versión {VERSION}) [Conjunto de datos]. Zenodo. El DOI aparece en la página del registro."


# ---------------------------------------------------------------- D1
def paquete_d1():
    c = OUT / "D1_RocketLMT_Hidrochallenge2026_v1.0"
    if c.exists():
        shutil.rmtree(c)
    c.mkdir(parents=True)
    for src, dst in [("A_telemetry.csv", "original_telemetry.csv"),
                     ("A_raw_telemetry.bin", "original_raw_telemetry.bin"),
                     ("A_events.csv", "original_events.csv")]:
        shutil.copy2(RAW / src, c / dst)

    A = pd.read_csv(RAW / "A_telemetry.csv", low_memory=False)
    A["_t"] = pd.to_datetime(A["pc_time_iso"])
    mpu = A[A.sensor_type == "MPU"]
    mag = np.sqrt(mpu.ax_g ** 2 + mpu.ay_g ** 2 + mpu.az_g ** 2)
    cand = mpu[(mpu._t >= pd.Timestamp("2026-10-08T17:47:45")) & (mag > 3)]
    t0 = int(cand["tx_timestamp_ms"].iloc[0])

    bmp = A.sensor_type == "BMP"
    t_falla = int(A.loc[bmp & (A.pressure_hpa.round(2) == 758.69), "tx_timestamp_ms"].min())

    flags = [[] for _ in range(len(A))]

    def marcar(mask, code):
        for i in np.flatnonzero(mask.to_numpy()):
            flags[i].append(code)

    marcar(bmp & (A.tx_timestamp_ms >= t_falla), "BARO_CONGELADO")
    marcar((A.sensor_type == "GPS") & (A.gps_fix.fillna(0) == 0), "GPS_SIN_FIX")
    ejes = A[["ax_g", "ay_g", "az_g"]].abs()
    marcar((A.sensor_type == "MPU") & (ejes >= 15.99).any(axis=1), "ACC_SATURADA")
    marcar(A.drop(columns=["_t"]).duplicated(keep="first"), "DUPLICADO")
    prev = A.groupby("sensor_type")["tx_timestamp_ms"].shift(1)
    marcar(A.tx_timestamp_ms < prev, "TIEMPO_DESORDENADO")

    P = A.drop(columns=["_t"]).copy()
    P.insert(3, "t_desde_despegue_s", ((A.tx_timestamp_ms - t0) / 1000).round(3))
    P["calidad"] = ["|".join(f) if f else "OK" for f in flags]
    P.to_csv(c / "telemetria_D1.csv", index=False, encoding="utf-8")
    resumen = pd.Series([x for f in flags for x in f]).value_counts().to_dict()

    d = [
        ("pc_time_iso", "Hora del computador de la estación terrena al recibir la trama (ISO 8601, sin zona horaria; probablemente hora de Colombia, UTC−5, no confirmado por el equipo)", "", "string", "Estación terrena", "Archivo original"),
        ("sensor_type", "Tipo de trama: MPU (acelerómetro), BMP (barómetro), GPS, RX_STATUS (estado del receptor), CMD_ACK (confirmación de comando), GROUND_CMD_STATUS (estado de comandos de tierra)", "", "string", "", "Archivo original"),
        ("tx_timestamp_ms", "Tiempo del reloj a bordo al enviar la trama", "ms", "integer", "Microcontrolador a bordo", "Nombre de columna"),
        ("t_desde_despegue_s", f"Tiempo desde el despegue, calculado con el reloj a bordo (despegue = primera lectura con |a| > 3 g, tx_timestamp_ms = {t0})", "s", "number", "", "Columna agregada en la curaduría"),
        ("ax_g", "Aceleración eje X", "g", "number", "MPU6050 (rango ±16 g)", "Nombre de columna; equipo (tentativa)"),
        ("ay_g", "Aceleración eje Y", "g", "number", "MPU6050 (rango ±16 g)", "Nombre de columna; equipo (tentativa)"),
        ("az_g", "Aceleración eje Z", "g", "number", "MPU6050 (rango ±16 g)", "Nombre de columna; equipo (tentativa)"),
        ("altitude_m", "Altura barométrica relativa al punto de lanzamiento", "m", "number", "BMP280", "Nombre de columna; equipo (tentativa)"),
        ("temperature_c", "Temperatura", "°C", "number", "BMP280", "Nombre de columna; equipo (tentativa)"),
        ("pressure_hpa", "Presión atmosférica", "hPa", "number", "BMP280", "Nombre de columna; equipo (tentativa)"),
        ("latitude_deg", "Latitud (todas en 0: el GPS no obtuvo posición)", "° (WGS84)", "number", "u-blox NEO-6M", "Nombre de columna; no confirmada por el equipo"),
        ("longitude_deg", "Longitud (todas en 0: el GPS no obtuvo posición)", "° (WGS84)", "number", "u-blox NEO-6M", "Nombre de columna; no confirmada por el equipo"),
        ("gps_fix", "Estado del fix GPS (0 = sin fix)", "", "integer", "u-blox NEO-6M", "Inferida"),
        ("satellites", "Número de satélites", "", "integer", "u-blox NEO-6M", "Inferida"),
        ("parachute_command", "Comando de paracaídas confirmado por el cohete", "", "integer", "", "Inferida"),
        ("rx_espnow_frames", "Tramas ESP-NOW recibidas por la estación (acumulado)", "", "integer", "Receptor de tierra", "Inferida del nombre"),
        ("rx_sensor_packs", "Paquetes de sensores recibidos (acumulado)", "", "integer", "Receptor de tierra", "Inferida del nombre"),
        ("rx_bad_length", "Tramas descartadas por longitud inválida (acumulado)", "", "integer", "Receptor de tierra", "Inferida del nombre"),
        ("rx_queue_drops", "Tramas descartadas por cola llena (acumulado)", "", "integer", "Receptor de tierra", "Inferida del nombre"),
        ("rx_last_age_ms", "Antigüedad del último paquete recibido", "ms", "integer", "Receptor de tierra", "Nombre de columna"),
        ("rx_last_len", "Longitud del último paquete recibido", "bytes", "integer", "Receptor de tierra", "Inferida"),
        ("calidad", "Marcas de calidad separadas por |: OK, BARO_CONGELADO (barómetro congelado tras la falla), GPS_SIN_FIX, ACC_SATURADA (algún eje en ±16 g), DUPLICADO (fila idéntica a una anterior), TIEMPO_DESORDENADO (tiempo menor que la trama anterior del mismo sensor)", "", "string", "", "Columna agregada en la curaduría"),
    ]
    dicc = pd.DataFrame(d, columns=["variable", "descripcion", "unidad", "tipo", "sensor", "fuente_de_la_unidad"])
    dicc.to_csv(c / "diccionario_D1.csv", index=False, encoding="utf-8")

    autores = ["Andrés Felipe Mateus Montenegro", "Miguel Ángel Medina Alarcón", "Laura Sofia Quintero Fernández",
               "Luis Fernando Ordoñez Gómez", "Mariana Arturo Pabon"]
    apa = ("Mateus Montenegro, A. F., Medina Alarcón, M. Á., Quintero Fernández, L. S., "
           "Ordoñez Gómez, L. F., & Arturo Pabon, M.")
    titulo = "Telemetría de vuelo del equipo Rocket LMT en Hidrochallenge Colombia 2026"
    desc = ("Telemetría de un cohete de agua registrada durante la Competencia Hidrochallenge Colombia 2026 "
            "(Universidad del Cauca, 8 de octubre de 2026): aceleración, presión, temperatura, altura barométrica y "
            "estado del GPS y del enlace, con un registro de eventos del vuelo.")
    n_baro = resumen.get("BARO_CONGELADO", 0)
    readme = f"""# {titulo}

Versión {VERSION} · Licencia {LICENCIA} · Formato: CSV (UTF-8)

## Descripción
{desc}

Los datos se publican con autorización escrita del equipo, cuyos integrantes figuran como autores.
La curaduría (documentación, marcas de calidad y depósito) la hizo {CURADOR} como parte de un
artículo de la Maestría en Computación sobre la publicación FAIR de datos de competencias estudiantiles.

## Autores
{chr(10).join('- ' + a for a in autores)}

## Archivos
| Archivo | Contenido |
| --- | --- |
| `telemetria_D1.csv` | Telemetría procesada: columnas originales + `t_desde_despegue_s` + `calidad`. Ningún valor medido fue modificado. |
| `diccionario_D1.csv` | Variable, descripción, unidad, tipo, sensor y de dónde sale la unidad. |
| `original_telemetry.csv` | Telemetría tal como la entregó el equipo (una fila por lectura de sensor). |
| `original_raw_telemetry.bin` | Registro binario del receptor: tramas de 28 bytes; el CSV es su decodificación exacta. |
| `original_events.csv` | Eventos del vuelo registrados por el dashboard del equipo. |
| `datapackage.json` | Metadatos legibles por máquina (Frictionless Data Package). |
| `SHA256SUMS.txt` | Huellas SHA-256 para verificar los archivos. |

## Cómo se generaron
- Hardware informado por el equipo: acelerómetro MPU6050, barómetro BMP280 y GPS u-blox NEO-6M; enlace ESP-NOW con la estación terrena.
- Fecha del vuelo: 2026-10-08. Despegue registrado en `original_events.csv` a las 17:47:48 (hora del computador de la estación).
- `pc_time_iso` es la hora del computador de la estación, sin zona horaria (probablemente UTC−5, no confirmado). Para análisis del vuelo use `t_desde_despegue_s`.

## Problemas conocidos (marcados en la columna `calidad`)
- **Barómetro congelado:** unos 2,5 s después del apogeo (37,3 m) la presión queda fija en 758,69 hPa y la altura sube a valores falsos de hasta 738,5 m ({n_baro} filas `BARO_CONGELADO`). La falla coincide con un golpe que satura los tres ejes del acelerómetro.
- **GPS sin posición:** latitud y longitud valen 0 en todas las filas de GPS ({resumen.get('GPS_SIN_FIX', 0)} filas `GPS_SIN_FIX`).
- **Acelerómetro saturado** en {resumen.get('ACC_SATURADA', 0)} lecturas (`ACC_SATURADA`, rango ±16 g).
- **Filas duplicadas:** {resumen.get('DUPLICADO', 0)} (`DUPLICADO`). **Tiempos fuera de orden:** {resumen.get('TIEMPO_DESORDENADO', 0)} (`TIEMPO_DESORDENADO`).
- Las unidades vienen de los nombres de columna y de una respuesta tentativa del equipo; no se pudieron confirmar con el código del firmware antes de publicar. Si el equipo las confirma o corrige, se publicará una nueva versión.

## Cita recomendada
{cita(apa, titulo)}

## Contacto
Curaduría de los datos: {CURADOR}.
"""
    (c / "README.md").write_text(readme, encoding="utf-8")
    escribir_comunes(c, "telemetria_D1.csv", dicc, titulo, desc, autores,
                     ["original_telemetry.csv", "original_raw_telemetry.bin", "original_events.csv"])
    return c, resumen, t0


# ---------------------------------------------------------------- D2
def paquete_d2():
    c = OUT / "D2_SkyHunter_Hidrochallenge2026_v1.0"
    if c.exists():
        shutil.rmtree(c)
    c.mkdir(parents=True)
    shutil.copy2(RAW / "B_telemetria_2026-10-08T19-35-05-048Z.csv",
                 c / "original_telemetria_2026-10-08T19-35-05-048Z.csv")
    shutil.copy2(RAW / "B_unidades.xlsx", c / "original_unidades.xlsx")

    B = pd.read_csv(RAW / "B_telemetria_2026-10-08T19-35-05-048Z.csv", low_memory=False)
    E = B[B.origen == "E"]
    lift = float((E.loc[E.tVueloMs >= 0, "tMs"] - E.loc[E.tVueloMs >= 0, "tVueloMs"]).median())

    P = B.copy()
    P.insert(4, "t_desde_despegue_s", ((B.tMs - lift) / 1000).round(3))
    # paquetes perdidos antes de cada fila E (según el número de secuencia)
    perd = pd.Series(0, index=B.index)
    es = B[B.origen == "E"].sort_values("seq")
    gaps = es.seq.diff().fillna(1).astype(int) - 1
    perd.loc[es.index] = gaps.clip(lower=0)
    P["paquetes_perdidos_antes"] = perd.astype(int)

    eseq = set(E.seq)
    flags = []
    for i, r in B.iterrows():
        f = []
        if r.origen == "L" and r.seq in eseq:
            f.append("COPIA_LORA")
        if perd.loc[i] > 0:
            f.append("HUECO_PREVIO")
        if r.gpsFix == 0:
            f.append("GPS_SIN_FIX")
        flags.append("|".join(f) if f else "OK")
    P["calidad"] = flags
    P.to_csv(c / "telemetria_D2.csv", index=False, encoding="utf-8")
    resumen = pd.Series([x for f in flags for x in f.split("|") if x != "OK"]).value_counts().to_dict()

    x = pd.read_excel(RAW / "B_unidades.xlsx", header=None).iloc[1:52, :5]
    x.columns = ["grupo", "variable", "descripcion", "unidad", "nota"]
    x["fuente_de_la_unidad"] = "Diccionario del equipo (deducida del nombre y los rangos)"
    x.loc[x.variable == "roll", ["unidad", "nota", "fuente_de_la_unidad"]] = [
        "°", "El equipo la marcó como rad (probable); su derivada coincide con gyroY en °/s (correlación 0,98), por lo que se corrigió a grados",
        "Corregida en la curaduría"]
    x.loc[x.variable == "gyroY", "fuente_de_la_unidad"] = "Confirmada por el equipo"
    x.loc[x.variable == "gpsVel", ["unidad", "nota"]] = ["m/s (probable, sin confirmar)", "El equipo cree que es m/s; no se pudo confirmar con el firmware antes de publicar"]
    x.loc[x.variable == "estado", "nota"] = ("0 = espera en la rampa, 1 = propulsión, 2 = ascenso sin propulsión, "
                                             "3 = descenso, 4 = en tierra (interpretación inferida de los datos y confirmada por el equipo)")
    extra = pd.DataFrame([
        ["Curaduría", "t_desde_despegue_s", f"Tiempo desde el despegue (tMs − {lift:.0f} ms)", "s", "", "Columna agregada en la curaduría"],
        ["Curaduría", "paquetes_perdidos_antes", "Paquetes del enlace principal que faltan antes de esta fila, según seq", "paquetes", "", "Columna agregada en la curaduría"],
        ["Curaduría", "calidad", "Marcas separadas por |: OK, COPIA_LORA (fila L que repite un paquete ya recibido por el enlace principal), HUECO_PREVIO (faltan paquetes antes de esta fila), GPS_SIN_FIX", "", "", "Columna agregada en la curaduría"],
    ], columns=["grupo", "variable", "descripcion", "unidad", "nota", "fuente_de_la_unidad"])
    dicc = pd.concat([x, extra], ignore_index=True)
    dicc.to_csv(c / "diccionario_D2.csv", index=False, encoding="utf-8")

    autores = ["Leonard David Ayola Guzman", "Liam Santiago Marroquín Contreras", "Valentina Manrique Quemba",
               "Santiago Restrepo Rojas", "Sara Del Pilar Gutierrez Mendez"]
    apa = ("Ayola Guzman, L. D., Marroquín Contreras, L. S., Manrique Quemba, V., Restrepo Rojas, S., "
           "& Gutierrez Mendez, S. D. P.")
    titulo = "Telemetría de vuelo del equipo Sky Hunter en Hidrochallenge Colombia 2026"
    desc = ("Telemetría de un cohete de agua registrada durante la Competencia Hidrochallenge Colombia 2026 "
            "(Universidad del Cauca, 8 de octubre de 2026): 51 variables de aceleración, giro, orientación, altura, "
            "velocidad, atmósfera, GPS y enlace, recibidas por ESP-NOW (origen E) y LoRa (origen L).")
    n_hueco = int(perd.sum())
    readme = f"""# {titulo}

Versión {VERSION} · Licencia {LICENCIA} · Formato: CSV (UTF-8)

## Descripción
{desc}

Los datos se publican con autorización escrita del equipo, cuyos integrantes figuran como autores.
La curaduría (documentación, marcas de calidad y depósito) la hizo {CURADOR} como parte de un
artículo de la Maestría en Computación sobre la publicación FAIR de datos de competencias estudiantiles.

## Autores
{chr(10).join('- ' + a for a in autores)}

## Archivos
| Archivo | Contenido |
| --- | --- |
| `telemetria_D2.csv` | Telemetría procesada: columnas originales + `t_desde_despegue_s` + `paquetes_perdidos_antes` + `calidad`. Ningún valor medido fue modificado. |
| `diccionario_D2.csv` | Variable, descripción, unidad, nota y de dónde sale la unidad. |
| `original_telemetria_2026-10-08T19-35-05-048Z.csv` | Telemetría tal como la entregó el equipo. |
| `original_unidades.xlsx` | Diccionario de variables entregado por el equipo después del evento. |
| `datapackage.json` | Metadatos legibles por máquina (Frictionless Data Package). |
| `SHA256SUMS.txt` | Huellas SHA-256 para verificar los archivos. |

## Cómo se generaron
- Hardware informado por el equipo: ESP32, IMU BMI160, sensores AHT20 y BMP280, GPS NEO-6M; enlaces ESP-NOW y LoRa RA-01.
- `tMs` es el tiempo desde el encendido y `tVueloMs` el tiempo de vuelo (−1 antes del despegue). La fecha y hora (UTC) solo aparecen en el nombre del archivo original.
- Frecuencia variable: unos 40 Hz en el ascenso y 2 Hz en tierra.

## Problemas conocidos (marcados en las columnas agregadas)
- **Pérdida de paquetes:** faltan 449 de 1.679 paquetes del enlace principal (26,7 %), con huecos de hasta 12,8 s ({n_hueco} paquetes contados en `paquetes_perdidos_antes`; {resumen.get('HUECO_PREVIO', 0)} filas `HUECO_PREVIO`).
- **Filas repetidas:** las {resumen.get('COPIA_LORA', 0)} filas de origen L repiten paquetes ya recibidos por el enlace principal (`COPIA_LORA`).
- **Paracaídas:** según el equipo, el apogeo no se detectó a tiempo y el paracaídas se abrió de forma manual; `servoActivado` no distingue la activación manual de la automática.
- **Unidades:** se dedujeron del nombre y los rangos de los datos. `roll` se corrigió a grados; la unidad de `gpsVel` no se pudo confirmar con el equipo (probablemente m/s).

## Cita recomendada
{cita(apa, titulo)}

## Contacto
Curaduría de los datos: {CURADOR}.
"""
    (c / "README.md").write_text(readme, encoding="utf-8")
    escribir_comunes(c, "telemetria_D2.csv", dicc, titulo, desc, autores,
                     ["original_telemetria_2026-10-08T19-35-05-048Z.csv", "original_unidades.xlsx"])
    return c, resumen, lift


if __name__ == "__main__":
    OUT.mkdir(parents=True, exist_ok=True)
    c1, r1, t0 = paquete_d1()
    print("D1:", c1.name, r1, "t0 =", t0)
    c2, r2, lift = paquete_d2()
    print("D2:", c2.name, r2, "lift =", lift)
