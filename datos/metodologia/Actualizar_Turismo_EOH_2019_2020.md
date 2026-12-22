# Actualización — Encuesta de Ocupación Hotelera 2019-2020 (Ciudad de Salta y Cafayate)

Suma a `datos/Salta_turismo_EOH_mensual.csv` los meses de 2019 y 2020 de las dos localidades de
Salta que releva la EOH. El archivo original se armó con los cuadros anuales del INDEC desde
diciembre de 2021 (`EOH_cuadros_dic21.zip` en adelante); estos dos años se agregaron el
22-12-2026 para que el índice sintético tenga dato real en su año base, 2019.

## Fuentes

| Dato | Archivo | Origen |
|---|---|---|
| Oferta 2019 (establecimientos, habitaciones, plazas) | `EOH_dic19ofyde_establecimientos.xls` | Cuadros del INDEC, subidos a Drive (Datasets/Territorio) desde <https://www.indec.gob.ar/indec/web/Nivel4-Tema-3-13-56> |
| Oferta 2020 | `eoh_dic20_oyd_cuadros.xls` dentro de `EOH_cuadros_dic20.zip` | <https://www.indec.gob.ar/ftp/cuadros/economia/EOH_cuadros_dic20.zip> |
| Pernoctaciones por residencia | `datos/EOH_pernoctes_por_localidad_segun_residencia_datosgobar.csv` | datos.gob.ar, dataset «Encuesta de ocupación hotelera y parahotelera (EOH)» (subido a Drive) |
| Viajeros por residencia | `datos/EOH_viajeros_por_localidad_segun_residencia_datosgobar.csv` | ídem |

Los `.xls` se pasan a `.xlsx` con LibreOffice (`soffice --headless --convert-to xlsx`). En los
cuadros cada mes ocupa dos columnas: el valor y, al lado, la marca de nota (por ejemplo «(10)»:
coeficiente de variación mayor al 20 %). Por eso se leen por la posición del encabezado del mes;
si se descartan las celdas vacías, las marcas se corren y parecen valores.

## Controles (el script corta si alguno falla)

1. Las series de datos.gob.ar coinciden con el archivo del repositorio en 2021-2025 (pernoctaciones,
   viajeros y pernoctaciones de residentes, ±1). Resultado: coincidencia exacta.
2. En cada mes de 2019-2020, plazas ocupadas de los cuadros = pernoctaciones de datos.gob.ar, y
   viajeros de los cuadros = viajeros de datos.gob.ar (±1). Resultado: coincidencia exacta.

## Decisiones

- Abril y mayo de 2020 no hubo encuesta (hoteles cerrados por la pandemia). datos.gob.ar publica
  0; los cuadros, «-». Quedan conteos en 0 y la oferta vacía, así que no hay tasa de ocupación.
- De junio a diciembre de 2020 el INDEC no publica residentes / no residentes («no corresponde
  presentar»). Quedan vacíos —no cero— y el adaptador `turismo()` no emite esos segmentos en los
  trimestres y en el año que contienen esos meses.
- `no_residentes_estimado` va en False: los valores son los publicados.

## Resultado

| Localidad | Año | Pernoctaciones | Viajeros |
|---|---|---|---|
| Ciudad de Salta | 2019 | 1.485.316 | 736.826 |
| Ciudad de Salta | 2020 | 300.032 | 142.980 |
| Cafayate | 2019 | 212.248 | 130.874 |
| Cafayate | 2020 | 70.374 | 37.087 |

## Script

Uso, desde la raíz del repositorio, con el archivo sin las filas 2019-2020 (si ya las tiene, corta):

```
python3 eoh_2019_2020.py oyd19.xlsx eoh_dic20_oyd_cuadros.xlsx \
    datos/EOH_pernoctes_por_localidad_segun_residencia_datosgobar.csv \
    datos/EOH_viajeros_por_localidad_segun_residencia_datosgobar.csv \
    datos/Salta_turismo_EOH_mensual.csv
```

```python
"""EOH 2019-2020 de Salta (Ciudad de Salta y Cafayate) para Salta_turismo_EOH_mensual.csv.

Uso: python3 eoh_2019_2020.py OYD19.xlsx OYD20.xlsx PERNOCTES.csv VIAJEROS.csv EOH_MENSUAL.csv
  OYD19/OYD20: cuadros de oferta y demanda del INDEC (eoh_dic19 / eoh_dic20), pasados a .xlsx
  PERNOCTES/VIAJEROS: series por localidad según residencia de datos.gob.ar
  EOH_MENSUAL: datos/Salta_turismo_EOH_mensual.csv (se reescribe con las filas 2019-2020)
"""
import sys
import openpyxl
import pandas as pd

OYD = {2019: sys.argv[1], 2020: sys.argv[2]}
ARCHIVO = {2019: "EOH_dic19ofyde_establecimientos.xls", 2020: "EOH_cuadros_dic20.zip"}
PERN, VIAJ, DEST = sys.argv[3], sys.argv[4], sys.argv[5]
LOCS = {"Salta": "Ciudad de Salta", "Cafayate": "Cafayate"}       # hoja / serie -> localidad
MESES = ["Enero", "Febrero", "Marzo", "Abril", "Mayo", "Junio", "Julio", "Agosto",
         "Septiembre", "Octubre", "Noviembre", "Diciembre"]
SECC = {"Establecimientos": "establecimientos",
        "Habitaciones o unidades disponibles": "habitaciones_disponibles",
        "Habitaciones o unidades ocupadas": "habitaciones_ocupadas",
        "Plazas disponibles": "plazas_disponibles",
        "Plazas ocupadas": "plazas_ocupadas",
        "Viajeros": "viajeros"}


def num(v):
    return float(v) if isinstance(v, (int, float)) else None     # '-', '///' -> sin dato


def oferta(path, hoja):
    """{columna: [12 valores]} de las filas «Total», leídas por la posición de cada mes."""
    ws = openpyxl.load_workbook(path, read_only=True, data_only=True)[hoja]
    filas = [list(r) for r in ws.iter_rows(values_only=True)]
    cab = next(r for r in filas if "Enero" in r)
    cols = [cab.index(m) for m in MESES]
    out, secc = {}, None
    for r in filas:
        t = str(r[0] or "").strip()
        if t:
            secc = next((v for k, v in SECC.items() if t.startswith(k)), None)
        elif secc and str(r[1] or "").strip() == "Total" and secc not in out:
            out[secc] = [num(r[c]) for c in cols]
    assert set(out) == set(SECC.values()), (path, hoja, set(SECC.values()) - set(out))
    return out


def serie(path, col, origen):
    d = pd.read_csv(path, encoding="utf-8-sig")
    d = d[d["localidad"].isin(LOCS)].copy()
    d["anio"] = d["indice_tiempo"].str[:4].astype(int)
    d["n_mes"] = d["indice_tiempo"].str[5:7].astype(int)
    # unstack (no pivot_table) para conservar los vacíos: en jun-dic 2020 el INDEC no publica la
    # apertura por residencia («no corresponde presentar»), y eso no es un cero.
    return d.set_index(["localidad", "anio", "n_mes", origen])[col].unstack(origen)


pe = serie(PERN, "pernoctes", "origen_pernoctes")
vi = serie(VIAJ, "viajeros", "origen_viajeros")

# Control 1: la serie de datos.gob.ar es la misma que ya está en el repositorio (2021-2025).
rep = pd.read_csv(DEST, encoding="utf-8-sig")
r = rep[(rep["ambito"] == "localidad") & (rep["localidad"].isin(LOCS.values()))]
for row in r.itertuples(index=False):
    k = ({v: k for k, v in LOCS.items()}[row.localidad], row.anio, row.n_mes)
    if k not in pe.index:
        continue
    for a, b in ((row.pernoctaciones, pe.loc[k, "Total"]), (row.viajeros, vi.loc[k, "Total"]),
                 (row.pernoctaciones_residentes, pe.loc[k, "Residentes"])):
        assert abs(a - b) <= 1, ("datos.gob.ar vs repositorio", k, a, b)

nuevas = []
for anio in (2019, 2020):
    for hoja, loc in LOCS.items():
        of = oferta(OYD[anio], hoja)
        for i in range(12):
            m = i + 1
            k = (hoja, anio, m)
            p, v = pe.loc[k], vi.loc[k]
            # Control 2: plazas ocupadas = pernoctaciones y viajeros iguales (cuadros vs datos.gob.ar).
            for a, b, que in ((of["plazas_ocupadas"][i], p["Total"], "plazas ocupadas"),
                              (of["viajeros"][i], v["Total"], "viajeros")):
                assert (a is None and b == 0) or (a is not None and abs(a - b) <= 1), (k, que, a, b)
            hd, ho = of["habitaciones_disponibles"][i], of["habitaciones_ocupadas"][i]
            pd_, po = of["plazas_disponibles"][i], of["plazas_ocupadas"][i]

            def div(x, y, n):
                return round(x / y, n) if x is not None and y else None
            nuevas.append({
                "anio": anio, "n_mes": m, "mes": "%d-%02d-01" % (anio, m), "n_trim": (m - 1) // 3 + 1,
                "trimestre": "%dT%d" % (anio, (m - 1) // 3 + 1), "ambito": "localidad",
                "provincia": "Salta", "localidad": loc,
                "establecimientos": of["establecimientos"][i],
                "habitaciones_disponibles": hd, "habitaciones_ocupadas": ho,
                "plazas_disponibles": pd_, "plazas_ocupadas": po,
                "ocupacion_habitaciones_pct": div(100 * ho if ho is not None else None, hd, 3),
                "ocupacion_plazas_pct": div(100 * po if po is not None else None, pd_, 3),
                "viajeros": v["Total"], "estadia_promedio": div(p["Total"], v["Total"], 3),
                "pernoctaciones": p["Total"],
                "pernoctaciones_residentes": p["Residentes"],
                "pernoctaciones_no_residentes": p["No residentes"],
                "viajeros_residentes": v["Residentes"], "viajeros_no_residentes": v["No residentes"],
                "estadia_residentes": div(p["Residentes"], v["Residentes"], 3),
                "estadia_no_residentes": div(p["No residentes"], v["No residentes"], 3),
                "no_residentes_estimado": False, "provisorio": False,
                "archivo_base": ARCHIVO[anio] + " + datos.gob.ar",
            })

nv = pd.DataFrame(nuevas, columns=rep.columns)
# Se antepone texto con el mismo formato del archivo (decimales en 3 cifras, vacío = sin dato),
# sin reescribir las filas existentes. Si ya hay filas 2019-2020 de estas localidades, corta.
assert not ((rep["anio"].isin((2019, 2020))) & (rep["localidad"].isin(LOCS.values()))).any(), \
    "el archivo ya tiene 2019-2020: restaurarlo antes de correr el script"


def fmt(v):
    if v is None or (isinstance(v, float) and pd.isna(v)):
        return ""
    if isinstance(v, bool):
        return str(v)
    if isinstance(v, float):
        return "%.3f" % v
    return str(v)


with open(DEST, encoding="utf-8-sig") as fh:
    lineas = fh.read().splitlines()
nuevas_txt = [",".join(fmt(r[c]) for c in rep.columns) for r in nuevas]
with open(DEST, "w", encoding="utf-8-sig", newline="\n") as fh:
    fh.write("\n".join([lineas[0]] + nuevas_txt + lineas[1:]) + "\n")
print("filas 2019-2020:", len(nv))
print(nv.groupby(["localidad", "anio"])[["pernoctaciones", "viajeros"]].sum())
```
