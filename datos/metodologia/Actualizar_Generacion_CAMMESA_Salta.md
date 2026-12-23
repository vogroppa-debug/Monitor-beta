# Actualizar — Generación eléctrica de las centrales de Salta (CAMMESA)

Regenera los tres archivos de los tableros **energia-electrica** y **energia-renovable**:

| archivo | contenido |
|---|---|
| `Salta_generacion_CAMMESA_central_mensual.csv` | MWh por mes, central, agente y tecnología, desde 2019 |
| `Salta_generacion_CAMMESA_fuente_mensual.csv` | MWh por mes en formato ancho (fuente y tecnología), total y % renovable |
| `Salta_generacion_CAMMESA_potencia_instalada.csv` | MW por máquina en el último mes |

Metodología y verificaciones: `Metodologia_Generacion_CAMMESA_Salta.md`. Descripción de la fuente,
de las centrales y lectura de la serie: `Salta_generacion_electrica_CAMMESA.md` (su script,
`build_salta_generacion.py`, se perdió; éste lo reemplaza con la misma salida).

Reemplaza a `actualizar_generacion_salta.py`, que bajaba otro Excel de CAMMESA, desactivaba la
verificación del certificado y escribía un archivo que el sitio no usa. Ese script y su runbook
(`Actualizar_generacion_salta_syntax.md`) quedaron en `datos-drive\fuentes\obsoletos\`.

## 1. La fuente (la baja el script)

Dos `BASE_INFORME_MENSUAL_AAAA-MM.zip` del Informe de Síntesis Mensual: la de **2022-12** (cubre
2019-2022, fija) y la **última publicada** (2023 en adelante). ~36 y ~41 MB. Caché en
`datos-drive\fuentes\cammesa_generacion\`.

- **Sin `--refrescar`** usa las bases en caché.
- **Con `--refrescar`** (así lo corre `actualizar_todo.py`) busca la última base publicada; si es
  más nueva que la de caché, la baja y borra la anterior.
- CAMMESA corta conexiones de forma intermitente: el script reintenta (hasta 5 veces la consulta,
  4 la descarga) con la verificación del certificado activa. Si no logra la base nueva, sigue con
  la de caché y lo anota como incidencia; sin ninguna base sale con código 3
  (`actualizar_todo.py` lo marca como **pendiente**).

Lee los Excel dentro del ZIP con las funciones de `build_salta_electricidad.py` (tiene que estar
en la misma carpeta).

## 2. Requisito

```
pip install pandas openpyxl requests
```

## 3. Correr el script

```powershell
cd G:\Documents\CESS\Indicadores\datos-drive
python actualizar_generacion_cammesa_salta.py --refrescar
```

CAMMESA publica la base de un mes después del día 20 del mes siguiente. La consola muestra:

- el rango de cada base y el empalme (meses y filas de Salta);
- la cifra de control 2023-01 a 2026-06, que debe dar **13.584.429,0 MWh**;
- la potencia instalada del último mes, separada en MEM y autogeneradores (hoy sólo `TABATV01`, El Tabacal), y las máquinas que generan sin potencia en ninguna hoja (hoy ninguna);
- la serie anual en GWh y % renovable.

Termina con `Sin incidencias.` o con la lista `Incidencias:`.

Corrida del 15-12-2026: bases 2022-12 y 2026-10, 2019-01 a 2026-10 (94 meses), 1.495,12 MW (1.455,12 del MEM y 40 de autogeneración).

## 4. Script completo

```python
# -*- coding: utf-8 -*-
"""Generacion electrica de las centrales de Salta (CAMMESA, base del Informe de Sintesis
Mensual): mensual desde 2019 por central, agente y tecnologia, y potencia instalada.

Salidas (carpeta del script):
    Salta_generacion_CAMMESA_central_mensual.csv     mes x central x agente x tecnologia
    Salta_generacion_CAMMESA_fuente_mensual.csv      mes, ancho por fuente y tecnologia
    Salta_generacion_CAMMESA_potencia_instalada.csv  potencia por maquina del ultimo mes
                                                      (MEM y autogeneradores, columna regimen)

    python actualizar_generacion_cammesa_salta.py               # usa la cache
    python actualizar_generacion_cammesa_salta.py --refrescar   # busca la base mas nueva

Fuente: BASE_INFORME_MENSUAL_AAAA-MM.zip. Se empalman dos bases: la de 2022-12
(2019-01 a 2022-12) y la ultima publicada (2023-01 en adelante); si un mes esta en las dos,
manda la mas nueva. Especificacion: Salta_generacion_electrica_CAMMESA.md.
Reemplaza a actualizar_generacion_salta.py (movido a fuentes/obsoletos/).
"""
import argparse
import datetime
import io
import os
import re
import sys
import time
import zipfile

import pandas as pd
import requests

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
# funciones de lectura compartidas con la base de demanda
from build_salta_electricidad import (PAGINA, ZIP_URL, _fix_mojibake, _hoja_cruda,  # noqa: E402
                                      _miembro, _norm, _tabla)

try:
    sys.stdout.reconfigure(encoding="utf-8")
except Exception:
    pass

CACHE = os.path.join(HERE, "fuentes", "cammesa_generacion")
OUT_CEN = os.path.join(HERE, "Salta_generacion_CAMMESA_central_mensual.csv")
OUT_FUE = os.path.join(HERE, "Salta_generacion_CAMMESA_fuente_mensual.csv")
OUT_POT = os.path.join(HERE, "Salta_generacion_CAMMESA_potencia_instalada.csv")
UA = {"User-Agent": "Mozilla/5.0 (compatible; actualizador-de-series/1.0)"}
BASE_FIJA = "2022-12"     # cubre 2019-01 a 2022-12
PROVINCIA = "SALTA"
# Maquinas que generan y no figuran en ninguna hoja de potencia. Tabacal (TABATV01) estuvo aca
# hasta 2026-12: no esta en la hoja principal, pero si en la de autogeneradores, que ahora se lee.
SIN_POTENCIA_CONOCIDAS = set()
# Regimen de la potencia: la hoja principal es la potencia del MEM; la de autogeneradores es
# potencia instalada "que no es firme para el mercado" (nota de CAMMESA en la propia hoja).
REGIMEN_MEM = "MEM"
REGIMEN_AUTOGEN = "Autogenerador (no firme)"

INCIDENCIAS = []


def inc(msg):
    INCIDENCIAS.append(msg)
    print("  ! " + msg)


# --------------------------------------------------------------------------- descarga
def pedir(url, intentos=5, headers=None):
    """GET con reintentos: CAMMESA corta conexiones de forma intermitente."""
    for k in range(intentos):
        try:
            return requests.get(url, headers={**UA, **(headers or {})}, timeout=120)
        except requests.RequestException as e:
            if k == intentos - 1:
                raise
            print("  reintento (%s)" % e.__class__.__name__)
            time.sleep(10 * (k + 1))


def ultimo_periodo():
    """Ultima base publicada: la pagina del informe o, si no responde, probando por URL."""
    try:
        html = pedir(PAGINA).text
        per = re.findall(r"base_informe_mensual_(\d{4}-\d{2})", html, re.I)
        if per:
            return max(per)
    except requests.RequestException as e:
        print("  la pagina de CAMMESA no responde (%s); pruebo por URL" % e.__class__.__name__)
    hoy = datetime.date.today()
    y, m = hoy.year, hoy.month
    for _ in range(8):
        m -= 1
        if m == 0:
            y, m = y - 1, 12
        p = "%d-%02d" % (y, m)
        try:
            r = pedir(ZIP_URL.format(periodo=p), headers={"Range": "bytes=0-0"})
            if r.status_code in (200, 206):
                return p
        except requests.RequestException:
            continue
    return None


def ruta_zip(periodo):
    return os.path.join(CACHE, "BASE_INFORME_MENSUAL_%s.zip" % periodo)


def en_cache():
    if not os.path.isdir(CACHE):
        return []
    return sorted(re.search(r"(\d{4}-\d{2})", f).group(1) for f in os.listdir(CACHE)
                  if re.fullmatch(r"BASE_INFORME_MENSUAL_\d{4}-\d{2}\.zip", f))


def bajar(periodo):
    """Baja la base a la cache (a .part, valida el zip y renombra). False si no pudo."""
    os.makedirs(CACHE, exist_ok=True)
    destino = ruta_zip(periodo)
    for k in range(4):
        try:
            with requests.get(ZIP_URL.format(periodo=periodo), headers=UA, timeout=120,
                              stream=True) as r:
                r.raise_for_status()
                largo = int(r.headers.get("Content-Length") or 0)
                print("  bajando BASE_INFORME_MENSUAL_%s.zip (%.1f MB)" % (periodo, largo / 2**20))
                with open(destino + ".part", "wb") as fh:
                    for chunk in r.iter_content(2**20):
                        fh.write(chunk)
            if largo and os.path.getsize(destino + ".part") != largo:
                raise IOError("descarga incompleta")
            if not zipfile.is_zipfile(destino + ".part"):
                raise IOError("no es un zip")
            os.replace(destino + ".part", destino)
            return True
        except (requests.RequestException, IOError) as e:
            print("  reintento %s (%s)" % (periodo, e))
            time.sleep(15 * (k + 1))
    if os.path.exists(destino + ".part"):
        os.remove(destino + ".part")
    return False


def bases(refrescar):
    """Periodos de las dos bases a empalmar, con sus zip en cache."""
    cache = en_cache()
    ultimo = None
    if refrescar or len([p for p in cache if p > BASE_FIJA]) == 0:
        ultimo = ultimo_periodo()
        if ultimo is None:
            inc("no pude determinar la ultima base publicada por CAMMESA")
    previas = [p for p in cache if p > BASE_FIJA]
    if ultimo is None:
        ultimo = previas[-1] if previas else None
    if ultimo and not os.path.exists(ruta_zip(ultimo)):
        if not bajar(ultimo):
            inc("no pude bajar la base %s" % ultimo)
            ultimo = previas[-1] if previas else None
    if BASE_FIJA not in cache and not bajar(BASE_FIJA):
        inc("no pude bajar la base %s (2019-2022)" % BASE_FIJA)
    usar = [p for p in (BASE_FIJA, ultimo) if p and os.path.exists(ruta_zip(p))]
    if not usar or ultimo is None:
        print("No hay bases de CAMMESA en cache ni pude bajarlas")
        sys.exit(3)   # actualizar_todo.py lo marca como pendiente
    # las bases viejas de la epoca nueva quedan de mas: se borran (pesan ~40 MB cada una)
    for p in previas:
        if p != ultimo:
            os.remove(ruta_zip(p))
            print("  borrada de la cache la base vieja %s" % p)
    return usar


# --------------------------------------------------------------------------- lectura
TEXTO_GEN = ["maquina", "central", "agente", "agente_descripcion", "region", "provincia",
             "tipo_maquina", "fuente_generacion", "tecnologia"]


def leer_generacion(zf, periodo):
    raw = _hoja_cruda(zf, "generacion local mensual")
    df = _tabla(raw, ["AÑO", "MES", "MAQUINA", "CENTRAL", "PROVINCIA", "GENERACION NETA"])
    falta = [c for c in TEXTO_GEN + ["anio", "mes", "generacion_neta"] if c not in df.columns]
    if falta:
        raise SystemExit("Base %s: faltan columnas en generacion: %s" % (periodo, falta))
    df = df[TEXTO_GEN + ["anio", "mes", "generacion_neta"]].copy()
    for c in TEXTO_GEN:
        df[c] = df[c].map(_fix_mojibake).astype("string").str.strip()
    df["generacion_neta"] = pd.to_numeric(df["generacion_neta"], errors="coerce")
    df["mes"] = pd.to_datetime(df["mes"], errors="coerce")
    df = df[df["mes"].notna()]
    df["anio"] = df["mes"].dt.year
    df = df[df["provincia"].str.upper() == PROVINCIA].copy()
    df["periodo_base"] = periodo
    return df


def leer_potencia(zf, periodo):
    """Potencia del ultimo mes: hoja principal (MEM) + hoja de autogeneradores, si existe."""
    xls = pd.ExcelFile(io.BytesIO(zf.read(_miembro(zf, "potencia instalada"))))
    partes = [_potencia_hoja(pd.read_excel(xls, sheet_name=0, header=None), periodo, REGIMEN_MEM)]
    auto = [h for h in xls.sheet_names if "autogenerador" in _norm(h)]
    if auto:
        partes.append(_potencia_hoja(pd.read_excel(xls, sheet_name=auto[0], header=None),
                                     periodo, REGIMEN_AUTOGEN))
    else:
        inc("Base %s: no esta la hoja de potencia de autogeneradores" % periodo)
    df = pd.concat(partes, ignore_index=True)
    doble = sorted(set(partes[0]["maquina"]) & set(df.loc[df["regimen"] == REGIMEN_AUTOGEN,
                                                            "maquina"]))
    if doble:
        inc("maquinas en las dos hojas de potencia (se toma la del MEM): %s" % ", ".join(doble))
        df = df[~((df["regimen"] == REGIMEN_AUTOGEN) & df["maquina"].isin(doble))]
    return df


def _potencia_hoja(raw, periodo, regimen):
    df = _tabla(raw, ["AÑO", "MES", "MAQUINA", "CENTRAL", "PROVINCIA", "TIPO MAQUINA"])
    pot = next((c for c in df.columns if c.startswith("potencia_instalada")), None)
    fec = next((c for c in df.columns if c.startswith("fecha_habilit")), None)
    if pot is None:
        raise SystemExit("Base %s: no encuentro la columna de potencia instalada" % periodo)
    df = df.rename(columns={pot: "potencia_instalada_mw"})
    df["fecha_habilitacion"] = (pd.to_datetime(df[fec], errors="coerce").dt.strftime("%Y-%m-%d")
                                if fec else None)
    for c in TEXTO_GEN:
        df[c] = df[c].map(_fix_mojibake).astype("string").str.strip()
    df["potencia_instalada_mw"] = pd.to_numeric(df["potencia_instalada_mw"], errors="coerce")
    df["mes"] = pd.to_datetime(df["mes"], errors="coerce")
    df = df[df["mes"].notna() & df["maquina"].notna()]
    df = df[df["provincia"].str.upper() == PROVINCIA].copy()
    df["anio"] = df["mes"].dt.year
    df["regimen"] = regimen
    df["periodo_base"] = periodo
    return df


CLAVE = ["anio", "mes", "central", "agente", "agente_descripcion", "region", "provincia",
         "tipo_maquina", "fuente_generacion", "tecnologia"]


def central_mensual(gen):
    """Suma sobre maquinas y sobre MERCADO (desde 2025-11 CAMMESA abre cada maquina por mercado)."""
    g = (gen.groupby(CLAVE + ["periodo_base"], as_index=False, dropna=False)
         .agg(n_maquinas=("maquina", "nunique"), generacion_neta_mwh=("generacion_neta", "sum")))
    g = g.sort_values(["mes", "central", "agente", "tipo_maquina", "tecnologia"], kind="mergesort")
    return g[CLAVE + ["n_maquinas", "generacion_neta_mwh", "periodo_base"]].reset_index(drop=True)


def columna(prefijo, valor):
    v = _norm(valor).replace("<", " menor ").replace(">", " mayor ")
    return prefijo + re.sub(r"[^a-z0-9]+", "_", v).strip("_")


def fuente_mensual(cen, ultimo):
    por_fuente = cen.pivot_table(index=["anio", "mes"], columns="fuente_generacion",
                                 values="generacion_neta_mwh", aggfunc="sum", fill_value=0)
    por_fuente = por_fuente[sorted(por_fuente.columns, key=_norm)]
    por_fuente.columns = [columna("", c) for c in por_fuente.columns]
    por_tec = cen.pivot_table(index=["anio", "mes"], columns="tecnologia",
                              values="generacion_neta_mwh", aggfunc="sum", fill_value=0)
    # orden por codigo de tecnologia (HI<50 antes que HI>50), como el archivo historico
    por_tec = por_tec[sorted(por_tec.columns)]
    por_tec.columns = [columna("tec_", c) for c in por_tec.columns]
    df = pd.concat([por_fuente, por_tec], axis=1)
    df["generacion_total_mwh"] = por_fuente.sum(axis=1)
    renov = sum(df[c] for c in ("renovable", "hidraulica") if c in df)
    df["share_renovable_pct"] = renov / df["generacion_total_mwh"] * 100
    df["periodo_base"] = ultimo
    return df.reset_index().sort_values("mes").reset_index(drop=True)


def escribir(df, ruta):
    d = df.copy()
    d["mes"] = d["mes"].dt.strftime("%Y-%m-%d")
    d.to_csv(ruta, index=False, encoding="utf-8-sig", float_format="%.3f")


# --------------------------------------------------------------------------- main
def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--refrescar", action="store_true", help="buscar la base mas nueva")
    args = ap.parse_args()

    usar = bases(args.refrescar)
    print("Bases:", ", ".join(usar))
    ultimo = usar[-1]

    partes = []
    for p in usar:
        with zipfile.ZipFile(ruta_zip(p)) as zf:
            g = leer_generacion(zf, p)
            if p == ultimo:
                pot = leer_potencia(zf, p)
        print("  base %s: %s a %s, %d filas de Salta"
              % (p, g["mes"].min().strftime("%Y-%m"), g["mes"].max().strftime("%Y-%m"), len(g)))
        partes.append(g)
    # empalme: si un mes esta en las dos bases, manda la mas nueva
    nuevo = partes[-1]
    viejos = [g[~g["mes"].isin(nuevo["mes"].unique())] for g in partes[:-1]]
    gen = pd.concat(viejos + [nuevo], ignore_index=True)

    meses = pd.Series(sorted(gen["mes"].unique()))
    esperados = pd.date_range(meses.min(), meses.max(), freq="MS")
    faltan = sorted(set(esperados) - set(meses))
    if faltan:
        inc("faltan meses: %s" % ", ".join(m.strftime("%Y-%m") for m in faltan))
    nulos = gen["generacion_neta"].isna().sum()
    if nulos:
        inc("%d filas con generacion no numerica" % nulos)

    cen = central_mensual(gen)
    fue = fuente_mensual(cen, ultimo)
    dif = abs(cen["generacion_neta_mwh"].sum() - fue["generacion_total_mwh"].sum())
    if dif > 0.01:
        inc("control central vs fuente: diferencia de %.3f MWh" % dif)

    sin = sorted(set(gen.loc[gen["mes"] == gen["mes"].max(), "maquina"]) - set(pot["maquina"]))
    nuevas_sin = [m for m in sin if m not in SIN_POTENCIA_CONOCIDAS]
    if nuevas_sin:
        inc("maquinas que generan sin potencia instalada declarada: %s" % ", ".join(nuevas_sin))
    pot = pot.sort_values("maquina")[["anio", "mes", "maquina", "central", "agente",
                                      "agente_descripcion", "region", "provincia",
                                      "tipo_maquina", "fuente_generacion", "tecnologia",
                                      "potencia_instalada_mw", "fecha_habilitacion",
                                      "regimen", "periodo_base"]]

    escribir(cen, OUT_CEN)
    escribir(fue, OUT_FUE)
    escribir(pot, OUT_POT)

    print("Generacion: %s a %s, %d meses, %d filas central_mensual, %d centrales"
          % (meses.min().strftime("%Y-%m"), meses.max().strftime("%Y-%m"), len(meses), len(cen),
             cen["central"].nunique()))
    ctrl = cen[(cen["mes"] >= "2023-01-01") & (cen["mes"] <= "2026-06-01")]
    print("Control 2023-01 a 2026-06: %.1f MWh (documento: 13.584.429,0)"
          % ctrl["generacion_neta_mwh"].sum())
    print("Potencia instalada %s: %.2f MW en %d maquinas; sin potencia: %s"
          % (ultimo, pot["potencia_instalada_mw"].sum(), len(pot), ", ".join(sin) or "ninguna"))
    for reg, g in pot.groupby("regimen"):
        print("  %s: %.2f MW en %d maquinas (%s)"
              % (reg, g["potencia_instalada_mw"].sum(), len(g),
                 ", ".join(g["maquina"]) if reg == REGIMEN_AUTOGEN else "..."))
    a = fue.groupby("anio")[["generacion_total_mwh", "renovable", "hidraulica"]].sum()
    for anio, r in a.iterrows():
        print("  %d: %8.0f GWh, %4.1f %% renovable"
              % (anio, r["generacion_total_mwh"] / 1000,
                 (r["renovable"] + r["hidraulica"]) / r["generacion_total_mwh"] * 100))


if __name__ == "__main__":
    main()
    if INCIDENCIAS:
        print("Incidencias:")
        for x in INCIDENCIAS:
            print(" - " + x)
    else:
        print("Sin incidencias.")
```
