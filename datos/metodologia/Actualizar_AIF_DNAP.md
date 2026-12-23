# Actualizar — Cuenta Ahorro-Inversión-Financiamiento anual (DNAP)

Regenera `Salta_AIF_DNAP_anual.csv`: cuenta AIF de la Administración Pública No Financiera de
Salta, las otras cinco provincias del NOA y el Consolidado de provincias, desde 2015, en millones
de pesos corrientes (tablero **gobierno**). Una fila por jurisdicción, concepto y año:

| columna | contenido |
|---|---|
| `provincia` | Consolidado, Salta, Jujuy, Tucumán, Catamarca, La Rioja, Santiago del Estero |
| `concepto` | rótulo sin prefijo de sangría |
| `concepto_original` | rótulo de la fuente (espacios normalizados) |
| `nivel` | 1 = rubro (I. … X.), 2 = «. », 3 = «- » |
| `anio`, `millones_pesos` | año y valor |

Metodología y verificaciones: `Metodologia_AIF_DNAP.md`. El script original se perdió; éste
reproduce el archivo byte a byte.

## 1. La fuente (la baja el script)

`serie_aif-apnf-AAAA.xlsx`, enlazada en la página de ejecuciones presupuestarias provinciales de
la Secretaría de Hacienda. El script lee la página y elige la serie de **año más alto**, así que
cuando la DNAP publique la de 2026 la toma sola. Pesa ~0,5 MB. Caché en
`datos-drive\fuentes\dnap_aif\`.

- **Sin `--refrescar`** usa la serie en caché (si no hay, la baja).
- **Con `--refrescar`** (así lo corre `actualizar_todo.py`) relee la página y baja la serie más
  nueva. Si falla y hay caché, la usa y lo anota como incidencia; sin caché sale con código 3
  (`actualizar_todo.py` lo marca como **pendiente**).

## 2. Requisito

```
pip install openpyxl pandas
```

## 3. Correr el script

```powershell
cd G:\Documents\CESS\Indicadores\datos-drive
python actualizar_aif_dnap.py --refrescar
```

Controla 43 conceptos por jurisdicción y las identidades VI = I + IV, VII = II + V y
VIII = VI − VII. Termina con `Sin incidencias.` o con la lista `Incidencias:`.

Corrida del 9-12-2026: `serie_aif-apnf-2025.xlsx`, 3.311 filas, 2015-2025; resultado financiero
de Salta 2025: 66.395 millones de pesos.

## 4. Script completo

```python
# -*- coding: utf-8 -*-
"""Cuenta Ahorro-Inversion-Financiamiento anual de la Administracion Publica No Financiera
(DNAP / Coordinacion Fiscal Provincial): Salta, provincias del NOA y Consolidado, desde 2015.

Salida (carpeta del script):
    Salta_AIF_DNAP_anual.csv   provincia x concepto x anio, millones de pesos corrientes

    python actualizar_aif_dnap.py               # usa la cache
    python actualizar_aif_dnap.py --refrescar   # relee la pagina y baja la serie mas nueva

Fuente: serie_aif-apnf-AAAA.xlsx, enlazada en la pagina de ejecuciones presupuestarias
provinciales. Una hoja por jurisdiccion; conceptos en filas, anios en columnas.
"""
import argparse
import os
import re
import sys
import urllib.request
import zipfile

import openpyxl
import pandas as pd

try:
    sys.stdout.reconfigure(encoding="utf-8")
except Exception:
    pass

HERE = os.path.dirname(os.path.abspath(__file__))
CACHE = os.path.join(HERE, "fuentes", "dnap_aif")
OUT = os.path.join(HERE, "Salta_AIF_DNAP_anual.csv")
PAGINA = ("https://www.argentina.gob.ar/economia/sechacienda/coordinacion-fiscal-provincial/"
          "ejecucion-presupuestaria-provincial/ejecuciones")
ARCHIVOS = "https://www.argentina.gob.ar/sites/default/files/"
PATRON = r"serie_aif-apnf-(\d{4})\.xlsx"
UA = {"User-Agent": "Mozilla/5.0 (compatible; actualizador-de-series/1.0)"}
DESDE = 2015
# orden de salida (el del archivo historico); clave = nombre de hoja normalizado
PROVINCIAS = ["Consolidado", "Salta", "Jujuy", "Tucumán", "Catamarca", "La Rioja",
              "Santiago del Estero"]
CONCEPTOS_ESPERADOS = 43

INCIDENCIAS = []


def inc(msg):
    INCIDENCIAS.append(msg)
    print("  ! " + msg)


def leer_url(url, timeout=120):
    req = urllib.request.Request(url, headers=UA)
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return r.read()


def en_cache():
    if not os.path.isdir(CACHE):
        return None
    xs = [f for f in os.listdir(CACHE) if re.fullmatch(PATRON, f)]
    return os.path.join(CACHE, max(xs)) if xs else None


def bajar(refrescar):
    """Ruta de la serie mas reciente. Con --refrescar (o sin cache) lee la pagina."""
    os.makedirs(CACHE, exist_ok=True)
    previo = en_cache()
    if previo and not refrescar:
        print("  cache:", previo)
        return previo
    try:
        html = leer_url(PAGINA).decode("utf-8", "replace")
        nombres = set(m.group(0) for m in re.finditer(PATRON, html))
        if not nombres:
            raise ValueError("la pagina no enlaza ninguna serie_aif-apnf-AAAA.xlsx")
        nombre = max(nombres, key=lambda n: int(re.search(PATRON, n).group(1)))
        ruta = os.path.join(CACHE, nombre)
        if previo and os.path.basename(previo) == nombre and not refrescar:
            return previo
        datos = leer_url(ARCHIVOS + nombre)
    except Exception as e:
        if previo:
            inc("no pude bajar la serie de la DNAP (%s); uso %s" % (e, os.path.basename(previo)))
            return previo
        print("No pude bajar la serie de la DNAP (%s) y no hay copia en cache" % e)
        sys.exit(3)   # actualizar_todo.py lo marca como pendiente
    parcial = ruta + ".part"
    with open(parcial, "wb") as fh:
        fh.write(datos)
    if not zipfile.is_zipfile(parcial):
        os.remove(parcial)
        if previo:
            inc("%s no es un xlsx valido; uso %s" % (nombre, os.path.basename(previo)))
            return previo
        print("%s no es un xlsx valido y no hay copia en cache" % nombre)
        sys.exit(3)
    os.replace(parcial, ruta)
    print("  bajado %s (%d bytes)" % (nombre, len(datos)))
    return ruta


def espacios(s):
    return " ".join(str(s).split())


def nivel_y_concepto(original):
    """'I. INGRESOS...' -> 1; '. Tributarios' -> 2; '- Personal' -> 3 (sangria de la fuente)."""
    if original.startswith(". "):
        return 2, original[2:].strip()
    if original.startswith("- "):
        return 3, original[2:].strip()
    return 1, original


def hoja(ws, prov):
    filas = list(ws.iter_rows(values_only=True))
    i_enc = next((i for i, f in enumerate(filas[:30])
                  if f and espacios(f[0] or "").upper() == "CONCEPTO"), None)
    if i_enc is None:
        inc("%s: no encuentro la fila CONCEPTO" % prov)
        return []
    anios = {j: int(v) for j, v in enumerate(filas[i_enc]) if isinstance(v, (int, float))}
    unidad = " ".join(espacios(f[0]) for f in filas[:i_enc] if f and f[0])
    if "MILLONES DE PESOS" not in unidad.upper():
        inc("%s: el encabezado no dice 'millones de pesos'" % prov)
    out, pos = [], 0
    for f in filas[i_enc + 1:]:
        if not f or f[0] is None or not espacios(f[0]):
            continue
        original = espacios(f[0])
        if original.upper().startswith(("FUENTE", "NOTA", "(*)")):
            break
        nivel, concepto = nivel_y_concepto(original)
        pos += 1
        for j, anio in anios.items():
            if anio < DESDE:
                continue
            v = f[j] if j < len(f) else None
            if v is None or v == "":
                inc("%s, %s %d: celda vacia" % (prov, concepto, anio))
                continue
            if not isinstance(v, (int, float)):
                inc("%s, %s %d: valor no numerico %r" % (prov, concepto, anio, v))
                continue
            out.append({"provincia": prov, "concepto": concepto, "concepto_original": original,
                        "nivel": nivel, "anio": anio, "millones_pesos": float(v), "_pos": pos})
    return out


def controlar(df):
    for prov, g in df.groupby("provincia"):
        n = g["_pos"].nunique()
        if n != CONCEPTOS_ESPERADOS:
            inc("%s: %d conceptos (se esperaban %d)" % (prov, n, CONCEPTOS_ESPERADOS))
        v = g[g.nivel == 1].pivot_table(index="concepto", columns="anio",
                                        values="millones_pesos", aggfunc="first")
        def fila(prefijo):
            k = [c for c in v.index if c.startswith(prefijo)]
            return v.loc[k[0]] if k else None
        i, ii, iv, vv = fila("I. "), fila("II. "), fila("IV. "), fila("V. ")
        vi, vii, viii = fila("VI. "), fila("VII. "), fila("VIII. ")
        for nombre, a, b in (("VI = I + IV", vi, None if i is None or iv is None else i + iv),
                             ("VII = II + V", vii, None if ii is None or vv is None else ii + vv),
                             ("VIII = VI - VII", viii, None if vi is None or vii is None else vi - vii)):
            if a is None or b is None:
                inc("%s: no puedo controlar %s" % (prov, nombre))
                continue
            dif = (a - b).abs()
            mal = dif[dif > (1e-6 * a.abs()).clip(lower=0.5)]
            if len(mal):
                inc("%s: %s no cierra en %s" % (prov, nombre,
                                                 ", ".join("%d (%.1f)" % (k, d) for k, d in mal.items())))


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--refrescar", action="store_true",
                    help="releer la pagina y bajar la serie mas nueva")
    args = ap.parse_args()

    ruta = bajar(args.refrescar)
    print("Base:", ruta)
    wb = openpyxl.load_workbook(ruta, read_only=True, data_only=True)
    hojas = {espacios(n): n for n in wb.sheetnames}
    filas = []
    for prov in PROVINCIAS:
        if prov not in hojas:
            inc("no hay hoja para %s (hojas: %s)" % (prov, ", ".join(hojas)))
            continue
        filas += hoja(wb[hojas[prov]], prov)
    wb.close()

    # orden: provincia (PROVINCIAS), concepto en el orden de la fuente, anio. Hay rotulos
    # repetidos en bloques distintos (Rentas de la Propiedad en ingresos y en gastos): la
    # posicion en la hoja (_pos) los distingue
    df = pd.DataFrame(filas)
    if df.duplicated(["provincia", "_pos", "anio"]).any():
        inc("filas duplicadas (provincia, concepto, anio)")
    controlar(df)

    df.drop(columns="_pos").to_csv(OUT, index=False, encoding="utf-8-sig")
    anios = sorted(df["anio"].unique())
    print("%d filas: %d jurisdicciones, %d-%d" % (len(df), df["provincia"].nunique(),
                                                  anios[0], anios[-1]))
    s = df[(df.provincia == "Salta") & (df.anio == anios[-1])].set_index("concepto")["millones_pesos"]
    k = [c for c in s.index if c.startswith("VIII.")]
    if k:
        print("Salta %d: resultado financiero %.0f millones de pesos" % (anios[-1], s[k[0]]))
    print("->", OUT)


if __name__ == "__main__":
    main()
    if INCIDENCIAS:
        print("Incidencias:")
        for x in INCIDENCIAS:
            print(" - " + x)
    else:
        print("Sin incidencias.")
```
