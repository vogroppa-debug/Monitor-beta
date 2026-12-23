# Actualizar — Depósitos y préstamos por localidad de Salta (BCRA)

Regenera `BCRA_dep_pres_localidad_Salta.csv` (tablero **financiero**): disponibilidades,
préstamos y depósitos de las casas y sucursales bancarias de Salta, trimestral desde 2015, por
localidad, departamento y total provincial, por moneda y por sector, en miles de pesos.

Metodología y verificaciones: `Metodologia_BCRA_Dep_Pres_Localidad_Salta.md`. Descripción de la
fuente y del diccionario de columnas: `BCRA_dep_pres_localidad_Salta.md` (su script,
`bcra_dep_pres_localidad.py`, se perdió; éste lo reemplaza con la misma salida, desde 2015 en vez
de 2021 porque el sitio usa la serie larga).

## 1. La fuente (la baja el script)

BCRA, Cuadro XVII-3 «Disponibilidades, préstamos y depósitos por localidad»: un `.xls` por año en
`https://www.bcra.gob.ar/archivos/Pdfs/PublicacionesEstadisticas/Loc{AÑO}.xls`, hoja `Datos`
(~3 MB cada uno). El BCRA reemplaza el del año en curso al cerrar cada trimestre. Caché en
`datos-drive\fuentes\bcra_localidad\`.

- **Sin `--refrescar`** usa la caché y baja los años que falten.
- **Con `--refrescar`** (así lo corre `actualizar_todo.py`) vuelve a bajar **sólo los dos últimos
  años** (el del año en curso y el anterior, por si el BCRA revisó el cierre); los años cerrados
  quedan en caché.
- El servidor del BCRA es lento (a veces ~2 minutos por archivo) y corta conexiones: el script
  reintenta hasta 3 veces con 10 minutos de espera máxima por archivo. Un año que el BCRA todavía
  no publica (404) se saltea. Si falla un año sin copia en caché, sale con código 3
  (`actualizar_todo.py` lo marca como **pendiente**).

## 2. Requisito

```
pip install pandas xlrd
```

## 3. Correr el script

```powershell
cd G:\Documents\CESS\Indicadores\datos-drive
python actualizar_bcra_dep_pres_localidad_salta.py --refrescar
```

La consola muestra las filas de Salta de cada año, la cobertura y el último total provincial.
Controles: provincia = suma de departamentos en cada trimestre, sin duplicados, sin trimestres
faltantes. Los departamentos que no son de Salta (CONCARAN, de San Luis, colado en 2022) se
descartan y se informan. Termina con `Sin incidencias.` o con la lista `Incidencias:`.

## 4. Script completo

```python
# -*- coding: utf-8 -*-
"""Depositos, prestamos y disponibilidades por localidad de Salta (BCRA, Cuadro XVII-3),
trimestral desde 2015, por moneda y sector.

Salida (carpeta del script):
    BCRA_dep_pres_localidad_Salta.csv

    python actualizar_bcra_dep_pres_localidad_salta.py               # usa la cache
    python actualizar_bcra_dep_pres_localidad_salta.py --refrescar   # rebaja los 2 ultimos anios

Fuente: https://www.bcra.gob.ar/archivos/Pdfs/PublicacionesEstadisticas/Loc{ANIO}.xls, hoja
"Datos". El BCRA reemplaza el archivo del anio en curso al cerrar cada trimestre.
Especificacion: BCRA_dep_pres_localidad_Salta.md.
"""
import argparse
import datetime
import os
import sys
import time
import unicodedata
import urllib.error
import urllib.request

import pandas as pd
import xlrd

try:
    sys.stdout.reconfigure(encoding="utf-8")
except Exception:
    pass

HERE = os.path.dirname(os.path.abspath(__file__))
CACHE = os.path.join(HERE, "fuentes", "bcra_localidad")
OUT = os.path.join(HERE, "BCRA_dep_pres_localidad_Salta.csv")
URL = "https://www.bcra.gob.ar/archivos/Pdfs/PublicacionesEstadisticas/Loc{}.xls"
UA = {"User-Agent": "Mozilla/5.0 (compatible; actualizador-de-series/1.0)"}
DESDE = 2015
PROVINCIA = "SALTA"

VALORES = ["disponibilidades", "prestamos_sector_publico", "depositos_sector_publico",
           "prestamos_sector_privado", "depositos_sector_privado",
           "prestamos_residentes_exterior", "depositos_residentes_exterior"]
COLUMNAS = ["anio", "trimestre", "fecha", "provincia", "departamento", "localidad", "nivel",
            "moneda", "tipo_cambio_ref"] + VALORES
MONEDA = {0: "total", 1: "moneda_local", 2: "moneda_extranjera"}

# los 23 departamentos de Salta + el agrupador del BCRA (lista blanca: en Loc2022 el BCRA
# dejo CONCARAN, de San Luis, dentro del bloque de Salta)
DEPTOS = {"ANTA", "CACHI", "CAFAYATE", "CAPITAL", "CERRILLOS", "CHICOANA", "GENERAL GUEMES",
          "GENERAL JOSE DE SAN MARTIN", "GUACHIPAS", "IRUYA", "LA CALDERA", "LA CANDELARIA",
          "LA POMA", "LA VINA", "LOS ANDES", "METAN", "MOLINOS", "ORAN", "RIVADAVIA",
          "ROSARIO DE LA FRONTERA", "ROSARIO DE LERMA", "SAN CARLOS", "SANTA VICTORIA",
          "OTROS DEPTOS./LOCAL. NO PUBLICABLES"}

INCIDENCIAS = []


def inc(msg):
    INCIDENCIAS.append(msg)
    print("  ! " + msg)


def norm(s):
    s = unicodedata.normalize("NFKD", str(s)).encode("ascii", "ignore").decode()
    return " ".join(s.upper().split())


def leer_url(url, intentos=3):
    """El servidor del BCRA es lento (~2 min por archivo) y a veces corta: hasta 3 intentos."""
    for k in range(intentos):
        try:
            req = urllib.request.Request(url, headers=UA)
            with urllib.request.urlopen(req, timeout=600) as r:
                return r.read()
        except urllib.error.HTTPError:
            raise
        except Exception as e:
            if k == intentos - 1:
                raise
            print("  reintento %s (%s)" % (url.rsplit("/", 1)[-1], e))
            time.sleep(10)


def bajar(anio, refrescar):
    """Ruta del Loc{anio}.xls en cache (lo baja si falta o si se pide refrescar).
    None si el BCRA no lo publica (anio futuro) y no hay copia."""
    os.makedirs(CACHE, exist_ok=True)
    ruta = os.path.join(CACHE, "Loc%d.xls" % anio)
    if os.path.exists(ruta) and not refrescar:
        return ruta
    try:
        datos = leer_url(URL.format(anio))
    except Exception as e:
        if os.path.exists(ruta):
            inc("no pude bajar Loc%d.xls (%s); uso el de cache" % (anio, e))
            return ruta
        if isinstance(e, urllib.error.HTTPError) and e.code == 404:
            return None
        print("No pude bajar Loc%d.xls (%s) y no hay copia en cache" % (anio, e))
        sys.exit(3)   # actualizar_todo.py lo marca como pendiente
    if not datos.startswith(b"\xd0\xcf\x11\xe0"):   # firma OLE2 de un .xls
        if os.path.exists(ruta):
            inc("Loc%d.xls bajado no es un .xls; uso el de cache" % anio)
            return ruta
        return None
    parcial = ruta + ".part"
    with open(parcial, "wb") as fh:
        fh.write(datos)
    os.replace(parcial, ruta)
    print("  bajado Loc%d.xls (%d bytes)" % (anio, len(datos)))
    return ruta


def leer(ruta):
    """Filas del bloque de Salta con la geografia reconstruida."""
    sh = xlrd.open_workbook(ruta).sheet_by_name("Datos")
    filas, prov = [], None
    depto = loc = nivel = None
    descartadas = set()
    for i in range(sh.nrows):
        r = sh.row_values(i)
        if len(r) < 13 or not isinstance(r[3], float) or r[3] < 19000101:
            continue
        c0, c1, c2 = (str(x).strip() for x in r[:3])
        mon = int(r[4])
        if mon == 0 or c0 or c1 or c2:
            # la geografia se lee en la fila de moneda 0 (en archivos nuevos se repite en 1 y 2)
            if c0:
                prov, depto, loc, nivel = norm(c0), None, None, "provincia"
            elif c1:
                depto = c1
                loc, nivel = (c2, "localidad") if c2 else (None, "departamento")
            elif c2:
                loc, nivel = c2, "localidad"
        if prov != PROVINCIA:
            continue
        if depto is not None and norm(depto) not in DEPTOS:
            descartadas.add("%s / %s" % (depto, loc or "-"))
            continue
        fecha = int(r[3])
        fila = {"anio": fecha // 10000, "trimestre": (fecha // 100 % 100 - 1) // 3 + 1,
                "fecha": fecha, "provincia": PROVINCIA, "departamento": depto,
                "localidad": loc, "nivel": nivel, "moneda": MONEDA[mon],
                "tipo_cambio_ref": r[5]}
        for k, v in zip(VALORES, r[6:13]):
            fila[k] = float(v) if v not in ("", None) else 0.0
        filas.append(fila)
    for d in sorted(descartadas):
        inc("%s: descartado %s (no es un departamento de Salta)"
            % (os.path.basename(ruta), d))
    return filas


def controlar(df):
    """Provincia = suma de departamentos (subtotal del depto o, si no lo hay, sus localidades)."""
    tot = df[df.moneda == "total"]
    for (a, t), g in tot.groupby(["anio", "trimestre"]):
        prov = g[g.nivel == "provincia"]
        if len(prov) != 1:
            inc("%d-T%d: %d filas de total provincial" % (a, t, len(prov)))
            continue
        suma = 0.0
        for dep, gd in g[g.nivel != "provincia"].groupby("departamento"):
            sub = gd[gd.nivel == "departamento"]
            suma += (sub if len(sub) else gd)["depositos_sector_privado"].sum()
        p = prov["depositos_sector_privado"].iloc[0]
        if abs(p - suma) > max(1.0, abs(p) * 1e-6):
            inc("%d-T%d: depositos privados provincia %.0f != suma de departamentos %.0f"
                % (a, t, p, suma))


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--refrescar", action="store_true",
                    help="volver a bajar los archivos de los dos ultimos anios")
    args = ap.parse_args()

    hoy = datetime.date.today().year
    filas = []
    for anio in range(DESDE, hoy + 1):
        ruta = bajar(anio, args.refrescar and anio >= hoy - 1)
        if ruta is None:
            print("  Loc%d.xls no publicado" % anio)
            continue
        f = leer(ruta)
        print("  Loc%d.xls: %d filas de Salta" % (anio, len(f)))
        filas += f

    df = pd.DataFrame(filas, columns=COLUMNAS)
    # trimestres sin datos (el archivo del anio en curso trae los 4 con ceros)
    prov = df[(df.nivel == "provincia") & (df.moneda == "total")]
    vacios = prov[(prov[VALORES] == 0).all(axis=1)][["anio", "trimestre"]]
    df = df.merge(vacios, how="left", indicator=True)
    df = df[df._merge == "left_only"].drop(columns="_merge")

    df = df.sort_values(["anio", "trimestre", "departamento", "localidad", "moneda"],
                        na_position="last", kind="mergesort").reset_index(drop=True)
    dup = df.duplicated(["anio", "trimestre", "departamento", "localidad", "nivel", "moneda"])
    if dup.any():
        inc("%d filas duplicadas" % dup.sum())
    controlar(df)

    trims = df[["anio", "trimestre"]].drop_duplicates()
    esperados = [(a, t) for a in range(DESDE, hoy + 1) for t in range(1, 5)]
    ult = tuple(trims.iloc[-1])
    faltan = [x for x in esperados if x <= ult and x not in set(map(tuple, trims.values))]
    if faltan:
        inc("faltan trimestres: %s" % ", ".join("%d-T%d" % x for x in faltan))

    df.to_csv(OUT, index=False, encoding="utf-8-sig")
    loc = df[df.nivel == "localidad"]
    print("%d-T%d a %d-T%d: %d trimestres, %d filas, %d localidades, %d departamentos"
          % (trims.iloc[0, 0], trims.iloc[0, 1], ult[0], ult[1], len(trims), len(df),
             loc.drop_duplicates(["departamento", "localidad"]).shape[0],
             df.departamento.nunique()))
    u = df[(df.nivel == "provincia") & (df.moneda == "total")].iloc[-1]
    print("Ultimo trimestre, total provincia (miles de $): depositos privados %.0f, "
          "prestamos privados %.0f" % (u.depositos_sector_privado, u.prestamos_sector_privado))
    print("-> %s" % OUT)


if __name__ == "__main__":
    main()
    if INCIDENCIAS:
        print("Incidencias:")
        for x in INCIDENCIAS:
            print(" - " + x)
    else:
        print("Sin incidencias.")
```
