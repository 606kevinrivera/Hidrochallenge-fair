# Evaluación FAIR de la telemetría de Hidrochallenge Colombia 2026

Material reproducible del artículo «Del canal de mensajería al repositorio: evaluación FAIR y propuesta de publicación de los datos de telemetría de la primera Competencia Hidrochallenge Colombia 2026» (Kevin Yulliser Rivera Samboni, Maestría en Computación, Universidad del Cauca).

## Contenido

| Ruta | Qué es |
| --- | --- |
| `scripts/profile_csv.py` | Perfil descriptivo de los dos CSV tal como se recibieron |
| `scripts/decode_bin_A.py` | Decodificación de `raw_telemetry.bin` (D1) y verificación contra `telemetry.csv` |
| `scripts/anomalies.py` | Revisión de calidad: fallas de sensor, duplicados, pérdidas, códigos |
| `scripts/figure2_rows.py` | Filas de la Figura 2 (altitud tras el despegue) |
| `scripts/verify_dictionary_B.py` | Contraste del diccionario del equipo B con su CSV y prueba de la unidad de roll |
| `scripts/puntajes.py` | Recalcula los puntajes de las planillas de evaluación |
| `scripts/build_packages.py` | Arma los paquetes publicados en Zenodo (CSV con columna de calidad, diccionario, README, datapackage.json, SHA256SUMS) |
| `scripts/figuras_articulo.py` | Figuras 1 y 2 del artículo |
| `scripts/fig3_antes_despues.py` | Figura 3 (métricas antes y después de publicar) |
| `evaluacion/instrumentoA_zenodo.csv` | Planilla del instrumento A aplicada a Zenodo |
| `evaluacion/fairsfair_v08_dslwpb.csv` | Planilla manual de las 17 métricas para la referencia externa DSLWP-B |
| `evaluacion/instrumentoA_whatsapp.csv` | Planilla del instrumento A (15 criterios de plataforma) aplicada a WhatsApp |
| `evaluacion/fairsfair_v08_estado_inicial.csv` | Planilla manual de las 17 métricas FAIRsFAIR v0.8 para D1 y D2 |
| `evaluacion/fairsfair_v08_publicados.csv` | Planilla manual de las 17 métricas para D1 y D2 después de publicar (incluye los ajustes hechos al contrastar con F-UJI) |
| `evaluacion/fuji_resultados.csv` | Resultado de F-UJI 4.0.1 por métrica para D1, D2 y DSLWP-B (6 de diciembre de 2026) |
| `evaluacion/fuji/` | Salidas completas de F-UJI en JSON, una por DOI |
| `evaluacion/dwbp_estado_inicial.csv` | Hallazgos de contenido frente a las buenas prácticas de datos en la Web |
| `evaluacion/lopezhoyos_roamartinez_2024_tabla5.csv` | Puntajes de referencia de 11 universidades (Tabla 5 de López-Hoyos y Roa-Martínez, 2024) |
| `out/sha256_originales.txt` | Huellas SHA-256 de los archivos originales (estado inicial) |
| `out/versiones.txt` | Versiones de Python, pandas, NumPy y de las métricas F-UJI |
| `out/*.txt` | Salidas de los scripts |

## Archivos originales (no incluidos)

Los datos pertenecen a los equipos y se publican en Zenodo, con su autorización, como registros propios con DOI. D1 (Rocket LMT): https://doi.org/10.5281/zenodo.24910795 · D2 (Sky Hunter): https://doi.org/10.5281/zenodo.24909998. Para reproducir, ubique los archivos recibidos en `raw/` con estos nombres:

| Conjunto | Nombre recibido | Nombre en `raw/` |
| --- | --- | --- |
| D1 (equipo A) | `telemetry.csv` | `A_telemetry.csv` |
| D1 (equipo A) | `raw_telemetry.bin` | `A_raw_telemetry.bin` |
| D1 (equipo A) | `events.csv` | `A_events.csv` |
| D2 (equipo B) | `telemetria_2026-10-08T19-35-05-048Z.csv` | `B_telemetria_2026-10-08T19-35-05-048Z.csv` |
| D2 (equipo B) | `unidades.xlsx` (diccionario entregado tras la consulta) | `B_unidades.xlsx` |

Verifique primero que las huellas coincidan: `cd raw && sha256sum -c ../out/sha256_originales.txt`.

## Ejecución

```bash
python3 -I scripts/profile_csv.py raw/A_telemetry.csv raw/B_telemetria_2026-10-08T19-35-05-048Z.csv
python3 -I scripts/decode_bin_A.py raw/A_raw_telemetry.bin raw/A_telemetry.csv
python3 -I scripts/anomalies.py raw/A_telemetry.csv raw/A_events.csv raw/B_telemetria_2026-10-08T19-35-05-048Z.csv
python3 -I scripts/figure2_rows.py raw/A_telemetry.csv raw/B_telemetria_2026-10-08T19-35-05-048Z.csv out/fig2_rows.json
python3 -I scripts/verify_dictionary_B.py raw/B_unidades.xlsx raw/B_telemetria_2026-10-08T19-35-05-048Z.csv
python3 -I scripts/puntajes.py evaluacion/ > out/puntajes.txt
```

`puntajes.py` no necesita los datos originales: solo lee las planillas de `evaluacion/`. Las filas de la Figura 2 (`out/fig2_rows.json`) no se incluyen porque contienen datos de los equipos; se regeneran con `figure2_rows.py`.

## Estructura inferida de `raw_telemetry.bin` (D1)

El equipo no documentó el formato. Se infirió: tramas de 28 bytes = `0xAA 0xBB` (sincronía) · tipo de sensor (uint8: 0 MPU, 1 GPS, 2 BMP, 4 RX_STATUS, 5 CMD_ACK, 6 GROUND_CMD_STATUS) · `tx_timestamp_ms` (uint32, little-endian) · cinco campos de 4 bytes (float32 o uint32 según el tipo) · 1 byte final. Las 110 891 tramas corresponden una a una con las filas de `telemetry.csv`.
