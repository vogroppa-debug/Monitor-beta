# Actualizar — Puntos de acceso al sistema financiero en Salta (BCRA)

Regenera dos archivos del tablero **financiero**:

| archivo | contenido |
|---|---|
| `BCRA_IF_Salta_puntos_acceso_10000_adultos.csv` | puntos de acceso cada 10.000 adultos por departamento y tipo (ATM, sucursales, TAS, agentes, TOTAL), mensual desde 2019, tal como los publica el BCRA |
| `BCRA_IF_Salta_puntos_acceso_provincia_mensual.csv` | **nuevo**: la tasa de Salta por tipo y mes, calculada |

Metodología y verificaciones: `Metodologia_BCRA_Puntos_Acceso_Salta.md`. Descripción de la
fuente: `BCRA_inclusion_financiera_Salta.md` (el código de ese documento se reescribió como
script, con la misma salida departamental).

## 1. Por qué hay un archivo provincial

El BCRA publica la tasa por departamento, pero no la de la provincia, y las tasas no se suman.
El tablero mostraba como «Salta» la suma de las tasas de todos los departamentos y de todos los
tipos de punto (incluido el TOTAL, que ya es la suma de los otros), y así llegaba a valores como
555 cada 10.000 adultos.

El script calcula la tasa provincial con el segundo archivo del BCRA, que trae la **cantidad** de
puntos por entidad: para cada departamento y mes, cantidad ÷ tasa × 10.000 = adultos del
departamento. Se usan sólo cajeros, sucursales y TAS, que dan los mismos adultos (el script lo
controla). Los agentes (ACSF) no sirven: un mismo agente que atiende a varias entidades aparece
una vez por cada una, y en ese archivo suman 417 en 2025-12 cuando la tasa implica 292. Con los
adultos, puntos de Salta de cada tipo = Σ tasa × adultos ÷ 10.000 y tasa de Salta = puntos ÷
adultos × 10.000. Un departamento sin cajeros, sucursales ni TAS quedaría fuera de la tasa
provincial; el archivo lo informa en `deptos_sin_puntos` (hoy siempre 0).

El archivo por entidad suele salir después que el de tasas. Para los meses que todavía no tiene,
la tasa provincial usa los adultos del último mes con cantidades; la columna `adultos_base` dice
de qué mes salen. Probado contra 2026-01 a 2026-06 (calculando como si las cantidades llegaran a
2025-12): la diferencia con el cálculo completo no pasa de 0,02 %.

Resultado (corrida del 9-12-2026, ambos archivos hasta 2026-06): Salta pasa de 6,2 puntos cada
10.000 adultos en 2019 a 11,2 en 2024 y 2025 (promedio anual del TOTAL); junio de 2026: 1.162
puntos sobre 1.155.533 adultos, 10,06.

El tablero (`financiero()` en `sitio-indicadores/adapters.py`) publica cajeros + sucursales + TAS,
**sin agentes**, porque en 2025-11 el BCRA cambió el conteo de agentes (Salta: de 564 a 257 en un
mes) y la serie con agentes dejó de ser comparable; queda así hasta aclararlo. Toma «Salta» de
este archivo (suma de esas tres tasas); si el archivo falta, no publica el valor provincial. Para
volver a incluir los agentes basta con cambiar `PDA_TIPOS_SIN_AGENTES` en `adapters.py`.

## 2. La fuente (la baja el script)

`https://www.bcra.gob.ar/archivos/Pdfs/PublicacionesEstadisticas/inclusion-financiera/`:

- `inclusion-financiera-puntos-acceso-10000-adultos-tipo-departamento.txt` (tasas, ~14 MB);
- `inclusion-financiera-puntos-acceso-entidad-tipo-departamento.txt` (cantidades, ~110 MB).

Caché en `datos-drive\fuentes\bcra_inclusion\`. Con `--refrescar` (así lo corre
`actualizar_todo.py`) vuelve a bajar el de tasas; **el de cantidades se baja sólo si el del
servidor es posterior a la copia en caché** (compara su `Last-Modified`, que consulta con un pedido
`HEAD`), así que una corrida sin novedades no baja los 110 MB. El servidor corta a veces: reintenta hasta 4 veces. Sin el archivo de tasas ni copia en
caché, sale con código 3 (**pendiente**).

## 3. Requisito

```
pip install pandas requests
```

## 4. Correr el script

```powershell
cd G:\Documents\CESS\Indicadores\datos-drive
python actualizar_bcra_puntos_acceso_salta.py --refrescar
```

La consola muestra la cobertura, los tipos de punto y el último dato provincial (puntos, adultos
implícitos y tasa). Termina con `Sin incidencias.` o con la lista `Incidencias:`.

## 5. Script completo

```python
# -*- coding: utf-8 -*-
"""Puntos de acceso al sistema financiero en Salta (BCRA, inclusion financiera): tasa cada
10.000 adultos por departamento y tipo de punto, y la tasa provincial calculada.

Salidas (carpeta del script):
    BCRA_IF_Salta_puntos_acceso_10000_adultos.csv       departamento x tipo x mes (BCRA)
    BCRA_IF_Salta_puntos_acceso_provincia_mensual.csv   Salta x tipo x mes (calculada)

    python actualizar_bcra_puntos_acceso_salta.py               # usa la cache
    python actualizar_bcra_puntos_acceso_salta.py --refrescar   # vuelve a bajar

Fuente: https://www.bcra.gob.ar/archivos/Pdfs/PublicacionesEstadisticas/inclusion-financiera/
  inclusion-financiera-puntos-acceso-10000-adultos-tipo-departamento.txt   (tasas, ~14 MB)
  inclusion-financiera-puntos-acceso-entidad-tipo-departamento.txt         (cantidades, ~110 MB)
Especificacion: BCRA_inclusion_financiera_Salta.md.

El BCRA no publica la tasa provincial y las tasas departamentales no se suman. Para Salta:
adultos de cada departamento = cantidad de puntos / tasa x 10.000, con cajeros, sucursales y TAS
(deben coincidir entre esos tipos; los agentes del archivo por entidad se cuentan una vez por
entidad y no sirven), puntos de cada tipo = tasa x adultos, y tasa provincial = suma de puntos /
suma de adultos x 10.000.
"""
import argparse
import io
import os
import sys
import time
from email.utils import parsedate_to_datetime

import pandas as pd
import requests

try:
    sys.stdout.reconfigure(encoding="utf-8")
except Exception:
    pass

HERE = os.path.dirname(os.path.abspath(__file__))
CACHE = os.path.join(HERE, "fuentes", "bcra_inclusion")
OUT_DEP = os.path.join(HERE, "BCRA_IF_Salta_puntos_acceso_10000_adultos.csv")
OUT_PROV = os.path.join(HERE, "BCRA_IF_Salta_puntos_acceso_provincia_mensual.csv")
BASE = "https://www.bcra.gob.ar/archivos/Pdfs/PublicacionesEstadisticas/inclusion-financiera/"
TASAS = "inclusion-financiera-puntos-acceso-10000-adultos-tipo-departamento.txt"
CANTIDADES = "inclusion-financiera-puntos-acceso-entidad-tipo-departamento.txt"
UA = {"User-Agent": "Mozilla/5.0 (compatible; actualizador-de-series/1.0)"}
PROVINCIA = "Salta"
TOTAL = "TOTAL"

# el encabezado de la fuente trae una columna menos que los datos (falta el codigo INDEC del
# departamento): se descarta y se nombran a mano
N_TASAS = ["cd_periodo", "tx_tipoPDA", "cd_departamento", "tx_provincia", "tx_departamento",
           "nu_pda_10m"]
N_CANT = ["cd_periodo", "tx_tipoPDA", "tx_grupo", "tx_entidad", "cd_departamento",
          "tx_provincia", "tx_departamento", "nu_pda"]
TIPOS_UNICOS = ["ATM / ATM", "Sucursales / Branches", "TAS / Self-service terminals"]
TOL_ADULTOS = 0.01   # 1 %: diferencia admitida entre los adultos implicitos de distintos tipos

INCIDENCIAS = []


def inc(msg):
    INCIDENCIAS.append(msg)
    print("  ! " + msg)


def bajar(nombre, refrescar):
    """Ruta en cache; baja si falta o si se pide. El BCRA a veces corta: reintenta."""
    os.makedirs(CACHE, exist_ok=True)
    ruta = os.path.join(CACHE, nombre)
    if os.path.exists(ruta) and not refrescar:
        return ruta
    for k in range(4):
        try:
            with requests.get(BASE + nombre, headers=UA, timeout=300, stream=True) as r:
                r.raise_for_status()
                largo = int(r.headers.get("Content-Length") or 0)
                print("  bajando %s (%.1f MB)" % (nombre, largo / 2**20))
                with open(ruta + ".part", "wb") as fh:
                    for chunk in r.iter_content(2**20):
                        fh.write(chunk)
            if largo and os.path.getsize(ruta + ".part") != largo:
                raise IOError("descarga incompleta")
            with open(ruta + ".part", "rb") as fh:
                if fh.read(1) != b'"':   # el txt empieza con un campo entre comillas
                    raise IOError("el BCRA no devolvio el txt esperado")
            os.replace(ruta + ".part", ruta)
            return ruta
        except (requests.RequestException, IOError) as e:
            print("  reintento %s (%s)" % (nombre, e))
            time.sleep(15 * (k + 1))
    if os.path.exists(ruta + ".part"):
        os.remove(ruta + ".part")
    if os.path.exists(ruta):
        inc("no pude bajar %s; uso el de cache" % nombre)
        return ruta
    return None


def cambio_remoto(nombre):
    """True si el archivo del servidor es posterior a la copia en cache. El BCRA no manda
    Content-Length (comprime al vuelo), pero si Last-Modified."""
    try:
        r = requests.head(BASE + nombre, headers=UA, timeout=60, allow_redirects=True)
        remoto = parsedate_to_datetime(r.headers["Last-Modified"]).timestamp()
    except (requests.RequestException, KeyError, TypeError, ValueError):
        return False   # sin red o sin fecha: se sigue con la cache
    return remoto > os.path.getmtime(os.path.join(CACHE, nombre))


def leer(ruta, nombres, col_num):
    """Todos los campos entre comillas, decimal con coma (configuracion latina), latin-1."""
    df = pd.read_csv(ruta, sep=",", quotechar='"', skipinitialspace=True, header=0,
                     names=nombres, encoding="latin-1", dtype=str)
    for c in nombres:
        df[c] = df[c].str.strip()
    df = df[df["tx_provincia"] == PROVINCIA].copy()
    crudo = df[col_num]
    if crudo.str.contains(r"\.", regex=True).any():
        inc("%s: aparecen puntos en %s (se esperaba decimal con coma)"
            % (os.path.basename(ruta), col_num))
    df[col_num] = pd.to_numeric(crudo.str.replace(",", ".", regex=False), errors="coerce")
    malos = crudo[df[col_num].isna() & crudo.notna()]
    if len(malos):
        inc("%s: %d valores no numericos en %s (%s)" % (os.path.basename(ruta), len(malos),
                                                        col_num, ", ".join(malos.unique()[:5])))
    df["anio"] = df["cd_periodo"].str[:4].astype(int)
    df["mes"] = df["cd_periodo"].str[4:6].astype(int)
    return df.reset_index(drop=True)


def provincial(tasas, cant):
    """Tasa de Salta por tipo y mes. Adultos de cada departamento-mes = cantidad / tasa x 10.000,
    con los tipos que el archivo por entidad cuenta una sola vez (cajeros, sucursales, TAS). Los
    agentes (ACSF) no sirven: un mismo agente que atiende a varias entidades aparece una vez por
    entidad, asi que su cantidad (y la del TOTAL) esta inflada. Puntos de Salta por tipo = suma de
    tasa x adultos de los departamentos; tasa de Salta = puntos / adultos x 10.000."""
    c = (cant.groupby(["cd_periodo", "cd_departamento", "tx_tipoPDA"], as_index=False)["nu_pda"]
         .sum())
    t = tasas[["cd_periodo", "cd_departamento", "tx_tipoPDA", "nu_pda_10m"]]
    ultimo_c = c["cd_periodo"].max()
    m = t[t["cd_periodo"] <= ultimo_c].merge(c, how="left",
                                            on=["cd_periodo", "cd_departamento", "tx_tipoPDA"])
    m["nu_pda"] = m["nu_pda"].fillna(0)
    con = m[m["tx_tipoPDA"].isin(TIPOS_UNICOS) & (m["nu_pda_10m"] > 0) & (m["nu_pda"] > 0)].copy()
    sin_cant = m[m["tx_tipoPDA"].isin(TIPOS_UNICOS) & (m["nu_pda_10m"] > 0) & (m["nu_pda"] == 0)]
    if len(sin_cant):
        inc("%d celdas con tasa > 0 y sin puntos en el archivo por entidad (p. ej. %s)"
            % (len(sin_cant), ", ".join(sin_cant[["cd_periodo", "cd_departamento", "tx_tipoPDA"]]
                                        .astype(str).agg(" ".join, axis=1).head(3))))
    con["adultos"] = con["nu_pda"] / con["nu_pda_10m"] * 10000

    # adultos por departamento-mes: deben coincidir entre tipos de punto
    g = con.groupby(["cd_periodo", "cd_departamento"])["adultos"]
    rango = (g.max() - g.min()) / g.median()
    malos = rango[rango > TOL_ADULTOS]
    if len(malos):
        inc("%d departamento-mes con adultos implicitos distintos entre cajeros, sucursales y TAS "
            "(> %.0f %%); peor: %s (%.1f %%)" % (len(malos), TOL_ADULTOS * 100,
                                                 " ".join(malos.idxmax()), malos.max() * 100))
    adultos = g.median().rename("adultos").reset_index()
    adultos["adultos_base"] = adultos["cd_periodo"]
    # meses que el archivo de tasas ya trae y el de cantidades todavia no: adultos del ultimo mes
    # con cantidades (la tasa provincial es un promedio ponderado por adultos y los pesos de los
    # departamentos casi no cambian de un mes a otro)
    nuevos = sorted(p for p in t["cd_periodo"].unique() if p > ultimo_c)
    if nuevos:
        base = adultos[adultos["cd_periodo"] == ultimo_c]
        adultos = pd.concat([adultos] + [base.assign(cd_periodo=p) for p in nuevos],
                            ignore_index=True)
        print("  %s a %s: sin cantidades del BCRA; la tasa provincial usa los adultos de %s"
              % (nuevos[0], nuevos[-1], ultimo_c))

    deptos = tasas.groupby("cd_periodo")["cd_departamento"].nunique().rename("departamentos")
    con_ad = adultos.groupby("cd_periodo")["cd_departamento"].nunique().rename("deptos_con_adultos")
    sin = (deptos - con_ad.reindex(deptos.index).fillna(0)).astype(int)
    if (sin > 0).any():
        inc("meses con departamentos sin cajeros, sucursales ni TAS (sin adultos implicitos; "
            "quedan fuera de la tasa provincial): %d meses, hasta %d departamentos"
            % ((sin > 0).sum(), sin.max()))

    pts = t.merge(adultos, on=["cd_periodo", "cd_departamento"], how="inner")
    pts["nu_pda"] = pts["nu_pda_10m"] * pts["adultos"] / 10000
    pts = pts.groupby(["cd_periodo", "tx_tipoPDA"], as_index=False)["nu_pda"].sum()
    ad = adultos.groupby("cd_periodo", as_index=False).agg(adultos=("adultos", "sum"),
                                                         adultos_base=("adultos_base", "max"))
    out = pts.merge(ad, on="cd_periodo", how="inner")
    out["nu_pda_10m"] = (out["nu_pda"] / out["adultos"] * 10000).round(4)
    out["adultos"] = out["adultos"].round(0).astype(int)
    out["nu_pda"] = out["nu_pda"].round(0).astype(int)
    out = out.merge(deptos.reset_index(), on="cd_periodo").merge(
        sin.rename("deptos_sin_puntos").reset_index(), on="cd_periodo")
    out["tx_provincia"] = PROVINCIA
    out["anio"] = out["cd_periodo"].str[:4].astype(int)
    out["mes"] = out["cd_periodo"].str[4:6].astype(int)
    orden = {k: i for i, k in enumerate(tasas["tx_tipoPDA"].drop_duplicates())}
    out["_o"] = out["tx_tipoPDA"].map(orden)
    out = out.sort_values(["cd_periodo", "_o"])
    return out[["cd_periodo", "anio", "mes", "tx_provincia", "tx_tipoPDA", "nu_pda", "adultos",
                "nu_pda_10m", "adultos_base", "departamentos", "deptos_sin_puntos"]]


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--refrescar", action="store_true", help="volver a bajar los txt")
    args = ap.parse_args()

    r_tasas = bajar(TASAS, args.refrescar)
    if r_tasas is None:
        print("No pude bajar %s y no hay copia en cache" % TASAS)
        sys.exit(3)   # actualizar_todo.py lo marca como pendiente
    tasas = leer(r_tasas, N_TASAS, "nu_pda_10m")

    # el archivo por entidad (~110 MB) se baja si falta o, con --refrescar, si el del servidor es
    # posterior: suele ir meses atras del de tasas y no conviene bajarlo en cada corrida
    ruta_c = os.path.join(CACHE, CANTIDADES)
    if not os.path.exists(ruta_c) or (args.refrescar and cambio_remoto(CANTIDADES)):
        bajar(CANTIDADES, True)
    cant = leer(ruta_c, N_CANT, "nu_pda") if os.path.exists(ruta_c) else None

    # salida departamental: tal como la publica el BCRA
    if tasas.duplicated(["cd_periodo", "tx_tipoPDA", "cd_departamento"]).any():
        inc("filas duplicadas en el archivo de tasas")
    meses = sorted(tasas["cd_periodo"].unique())
    esperados = pd.period_range(pd.Period(meses[0], "M"), pd.Period(meses[-1], "M"), freq="M")
    faltan = sorted(set(p.strftime("%Y%m") for p in esperados) - set(meses))
    if faltan:
        inc("faltan meses en el archivo de tasas: %s" % ", ".join(faltan))
    tasas.to_csv(OUT_DEP, index=False, encoding="utf-8-sig")
    print("Tasas: %s a %s, %d filas, %d departamentos, tipos: %s"
          % (meses[0], meses[-1], len(tasas), tasas["cd_departamento"].nunique(),
             ", ".join(tasas["tx_tipoPDA"].drop_duplicates())))

    if cant is None:
        inc("sin el archivo por entidad no se calcula la tasa provincial")
        return
    prov = provincial(tasas, cant)
    prov.to_csv(OUT_PROV, index=False, encoding="utf-8-sig")
    u = prov[(prov["cd_periodo"] == prov["cd_periodo"].max()) & (prov["tx_tipoPDA"] == TOTAL)]
    if len(u):
        u = u.iloc[0]
        print("Salta %s: %d puntos de acceso, %d adultos implicitos, %.2f cada 10.000 adultos"
              % (u["cd_periodo"], u["nu_pda"], u["adultos"], u["nu_pda_10m"]))


if __name__ == "__main__":
    main()
    if INCIDENCIAS:
        print("Incidencias:")
        for x in INCIDENCIAS:
            print(" - " + x)
    else:
        print("Sin incidencias.")
```
