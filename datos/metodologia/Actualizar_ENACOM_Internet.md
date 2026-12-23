# Actualizar — Accesos a internet fija (ENACOM)

Regenera los cuatro archivos del tablero de conectividad:

| archivo | contenido |
|---|---|
| `ENACOM_internet_accesos_tecnologia_provincias.csv` | accesos por tecnología, 24 provincias + Total país, desde 2015 |
| `ENACOM_internet_penetracion_provincias.csv` | accesos cada 100 hogares y cada 100 habitantes |
| `ENACOM_internet_velocidad_media_provincias.csv` | velocidad media de bajada (Mbps) |
| `ENACOM_internet_departamentos_Salta.csv` | accesos por departamento de Salta y tecnología, penetración sobre hogares del Censo 2022 |

Metodología y verificaciones: `Metodologia_ENACOM_Internet.md`. Los scripts originales se
perdieron; éste reproduce los cuatro archivos byte a byte.

## 1. La fuente (la baja el script)

Siete CSV de `https://indicadores.enacom.gob.ar/Files/DatosAbiertos/`: los tres provinciales, sus
tres equivalentes nacionales (para la fila «Total país») y el de localidades. Pesan menos de 1 MB
en total. Caché en `datos-drive\fuentes\enacom\`.

- **Sin `--refrescar`** usa la caché (baja lo que falte).
- **Con `--refrescar`** (así lo corre `actualizar_todo.py`) baja los siete de nuevo.
- Si una descarga falla y hay caché, la usa y lo anota como incidencia; sin caché sale con
  código 3 (`actualizar_todo.py` lo marca como **pendiente**).

## 2. El archivo departamental se acumula

ENACOM publica por localidad **sólo el último trimestre**. El script suma las localidades por
departamento, identifica el trimestre (el total provincial de Salta igual a esa suma) y lo
**agrega** al archivo departamental, conservando los anteriores. Si el trimestre ya estaba, lo
reemplaza por la versión vigente.

Por eso conviene correrlo **cada trimestre**: un trimestre que ENACOM reemplace antes de la
corrida se pierde. El archivo previo se lee de `datos-drive`; en la primera corrida, de la copia
del sitio (`datos\` del sitio, que el script busca solo: variable `CESS_SITIO` o la carpeta con `build.py` hacia arriba), de donde salen también los nombres de departamento y los
hogares del Censo 2022.

## 3. Correr el script

```powershell
cd G:\Documents\CESS\Indicadores\datos-drive
python actualizar_enacom_internet.py --refrescar
```

La consola muestra el trimestre que agregó al departamental, la cobertura de los provinciales y
el último dato de Salta. Termina con `Sin incidencias.` o con la lista `Incidencias:`.

Corrida del 9-12-2026: datos a 2026-T2 (Salta: 319.688 accesos, 73,79 cada 100 hogares,
176,16 Mbps).

## 4. Script completo

```python
# -*- coding: utf-8 -*-
"""Accesos a internet fija (ENACOM): provincias desde 2015 y departamentos de Salta.

Salidas (carpeta del script):
    ENACOM_internet_accesos_tecnologia_provincias.csv   accesos por tecnologia
    ENACOM_internet_penetracion_provincias.csv          accesos cada 100 hogares / habitantes
    ENACOM_internet_velocidad_media_provincias.csv      velocidad media de bajada (Mbps)
    ENACOM_internet_departamentos_Salta.csv             accesos por departamento de Salta

    python actualizar_enacom_internet.py               # usa la cache
    python actualizar_enacom_internet.py --refrescar   # vuelve a bajar los CSV

Fuente: https://indicadores.enacom.gob.ar/Files/DatosAbiertos/ (mismos archivos que lista
datos.gob.ar). Los tres provinciales traen la serie completa; las filas "Total pais" salen de los
archivos nacionales. El de localidades trae solo el ultimo trimestre: el archivo departamental
AGREGA ese trimestre y conserva los anteriores (nunca los borra).
"""
import argparse
import os
import sys
import unicodedata
import urllib.request

import pandas as pd

try:
    sys.stdout.reconfigure(encoding="utf-8")
except Exception:
    pass

HERE = os.path.dirname(os.path.abspath(__file__))


def _carpeta_sitio(desde):
    """Carpeta del sitio (la que tiene build.py), sin rutas fijas: la variable CESS_SITIO (la
    fija actualizar_todo.py); si no, la primera carpeta hacia arriba de `desde` con build.py y
    catalog.py (Monitor-beta/datos/metodologia -> Monitor-beta/); si no, una carpeta hermana
    sitio-indicadores o Monitor-beta (el esquema viejo datos-drive/ + sitio-indicadores/)."""
    if os.environ.get("CESS_SITIO"):
        return os.path.abspath(os.environ["CESS_SITIO"])

    def es_sitio(d):
        return os.path.isfile(os.path.join(d, "build.py")) and os.path.isfile(os.path.join(d, "catalog.py"))
    d = os.path.abspath(desde)
    while True:
        if es_sitio(d):
            return d
        if os.path.dirname(d) == d:
            break
        d = os.path.dirname(d)
    for nombre in ("sitio-indicadores", "Monitor-beta"):
        d = os.path.join(os.path.dirname(os.path.abspath(desde)), nombre)
        if es_sitio(d):
            return d
    return os.path.join(os.path.dirname(os.path.abspath(desde)), "sitio-indicadores")
CACHE = os.path.join(HERE, "fuentes", "enacom")
BASE = "https://indicadores.enacom.gob.ar/Files/DatosAbiertos/"
UA = {"User-Agent": "Mozilla/5.0 (compatible; actualizador-de-series/1.0)"}
DESDE = 2015
TOTAL = "Total país"

FUENTES = {
    "tec_prov": "internet_accesos_tecnologias_provincias.csv",
    "tec_pais": "internet_accesos_tecnologias.csv",
    "pen_prov": "internet_accesos_penetracion_provincias.csv",
    "pen_pais": "internet_accesos_penetracion.csv",
    "vel_prov": "internet_velocidad_media_descarga_provincias.csv",
    "vel_pais": "internet_velocidad_media_descarga.csv",
    "tec_loc": "internet_accesos_tecnologias_localidades.csv",
}
OUT_TEC = os.path.join(HERE, "ENACOM_internet_accesos_tecnologia_provincias.csv")
OUT_PEN = os.path.join(HERE, "ENACOM_internet_penetracion_provincias.csv")
OUT_VEL = os.path.join(HERE, "ENACOM_internet_velocidad_media_provincias.csv")
OUT_DEP = os.path.join(HERE, "ENACOM_internet_departamentos_Salta.csv")
SITIO_DEP = os.path.join(_carpeta_sitio(HERE), "datos", "ENACOM_internet_departamentos_Salta.csv")

# tecnologia en el archivo de localidades -> columna del archivo departamental
TECNOLOGIAS = {"ADSL": "ADSL", "CABLEMODEM": "Cablemódem", "FIBRA OPTICA": "Fibra óptica",
               "WIRELESS": "Wireless", "SATELITAL": "Satelital", "CELULAR": "Celular",
               "DIAL UP": "Dial up", "OTROS": "Otros"}
COLS_DEP = (["anio", "trimestre", "depto_cod", "departamento"] + list(TECNOLOGIAS.values())
            + ["total", "hogares_censo2022", "accesos_cada_100_hogares", "pct_fibra_optica"])
NO_IDENTIFICADO = ("66000", "Departamento no identificado")

INCIDENCIAS = []


def inc(msg):
    INCIDENCIAS.append(msg)
    print("  ! " + msg)


def norm(s):
    s = unicodedata.normalize("NFKD", str(s)).encode("ascii", "ignore").decode()
    return " ".join(s.upper().split())


def bajar(nombre, refrescar):
    os.makedirs(CACHE, exist_ok=True)
    ruta = os.path.join(CACHE, nombre)
    if os.path.exists(ruta) and not refrescar:
        return ruta
    try:
        req = urllib.request.Request(BASE + nombre, headers=UA)
        with urllib.request.urlopen(req, timeout=120) as r:
            datos = r.read()
        if datos.lstrip()[:1] == b"<":   # pagina de error en lugar de CSV
            raise ValueError("el servidor devolvio HTML")
    except Exception as e:
        if os.path.exists(ruta):
            inc("no pude bajar %s (%s); uso el de cache" % (nombre, e))
            return ruta
        print("No pude bajar %s (%s) y no hay copia en cache" % (nombre, e))
        sys.exit(3)   # actualizar_todo.py lo marca como pendiente
    parcial = ruta + ".part"
    with open(parcial, "wb") as fh:
        fh.write(datos)
    os.replace(parcial, ruta)
    return ruta


def leer(clave, refrescar):
    df = pd.read_csv(bajar(FUENTES[clave], refrescar), encoding="utf-8-sig", dtype=str)
    df.columns = [c.strip() for c in df.columns]
    return df


def numeros(df, cols, nombre):
    """Convierte a numero (la fuente viene en configuracion inglesa) y audita los que no parsean."""
    for c in cols:
        v = pd.to_numeric(df[c].str.strip(), errors="coerce")
        malos = df.loc[v.isna() & df[c].notna(), c]
        if len(malos):
            inc("%s, columna %s: %d valores no numericos (%s)"
                % (nombre, c, len(malos), ", ".join(malos.unique()[:5])))
        df[c] = v
    return df


def provincial(prov, pais, cols, nombre, renombrar=None):
    """Serie por provincia desde DESDE + filas Total pais al final (como el archivo historico)."""
    prov = numeros(prov.copy(), ["anio", "trimestre"] + cols, nombre)
    pais = numeros(pais.copy(), ["anio", "trimestre"] + cols, nombre + " (pais)")
    prov["provincia"] = prov["provincia"].str.strip().replace({"Capital Federal": "CABA"})
    pais["provincia"] = TOTAL
    prov = prov[prov.anio >= DESDE].sort_values(["anio", "trimestre"], kind="mergesort")
    pais = pais[pais.anio >= DESDE].sort_values(["anio", "trimestre"], kind="mergesort")
    df = pd.concat([prov, pais], ignore_index=True)[["anio", "trimestre", "provincia"] + cols]
    df[["anio", "trimestre"]] = df[["anio", "trimestre"]].astype(int)

    # controles
    n = prov.groupby(["anio", "trimestre"]).size()
    if (n != 24).any():
        inc("%s: trimestres sin las 24 provincias: %s" % (nombre, ", ".join(
            "%d-T%d (%d)" % (a, t, k) for (a, t), k in n[n != 24].items())))
    tp, tq = set(map(tuple, prov[["anio", "trimestre"]].values)), set(map(tuple, pais[["anio", "trimestre"]].values))
    if tp != tq:
        inc("%s: trimestres distintos entre provincias y pais" % nombre)
    if df.duplicated(["anio", "trimestre", "provincia"]).any():
        inc("%s: filas duplicadas" % nombre)
    df = df.rename(columns={"anio": "año", **(renombrar or {})})
    return df


def saltos(df, col, nombre):
    """Saltos de orden de magnitud entre trimestres consecutivos de una provincia."""
    import math
    for p, g in df.groupby("provincia"):
        v = g[col].tolist()
        for a, b, (y, t) in zip(v, v[1:], g[["año", "trimestre"]].values[1:]):
            if a and b and a > 0 and b > 0 and abs(math.log10(b / a)) >= 1:
                inc("%s, %s %d-T%d: %s pasa de %s a %s (salto de orden de magnitud)"
                    % (nombre, p, y, t, col, a, b))


def departamental(loc, tec_prov):
    """Agrega el trimestre del archivo de localidades al archivo departamental de Salta."""
    loc = loc[loc["provincia"].str.strip().str.upper() == "SALTA"].copy()
    loc = numeros(loc, ["accesos"], "localidades")
    loc["tec"] = loc["tecnologia"].map(norm)
    raras = sorted(set(loc["tec"]) - set(TECNOLOGIAS))
    if raras:
        inc("tecnologias nuevas en localidades (van a Otros): %s" % ", ".join(raras))
    loc["col"] = loc["tec"].map(TECNOLOGIAS).fillna("Otros")

    # departamento: codigo INDEC (5 primeros digitos del link); las filas sin link ("Otros",
    # casi todo satelital) se asignan por el nombre del partido
    link = loc["link_indec"].str.strip().str.zfill(8)
    loc["depto_cod"] = link.str[:5].where(link.str[:2] == "66")
    por_nombre = (loc.dropna(subset=["depto_cod"]).groupby(loc["partido"].map(norm))["depto_cod"]
                  .agg(lambda s: s.mode().iloc[0]).to_dict())
    sin = loc["depto_cod"].isna()
    loc.loc[sin, "depto_cod"] = loc.loc[sin, "partido"].map(norm).map(por_nombre)
    loc["depto_cod"] = loc["depto_cod"].fillna(NO_IDENTIFICADO[0])

    # trimestre: el del total provincial de Salta que coincide con la suma de localidades
    suma = int(loc["accesos"].sum())
    salta = tec_prov[tec_prov["provincia"] == "Salta"]
    hit = salta[salta["total"] == suma]
    if hit.empty:
        inc("la suma de localidades de Salta (%d) no coincide con ningun total provincial; "
            "no se agrega trimestre al archivo departamental" % suma)
        return None
    anio, trim = int(hit.iloc[-1]["año"]), int(hit.iloc[-1]["trimestre"])

    # serie previa y padron (nombres, hogares del Censo 2022): la copia de datos-drive o, en la
    # primera corrida, la que lee el sitio
    origen = OUT_DEP if os.path.exists(OUT_DEP) else SITIO_DEP
    if not os.path.exists(origen):
        inc("no encuentro el archivo departamental previo (ni en datos-drive ni en el sitio): "
            "sin el no hay padron de hogares; no se agrega trimestre")
        return None
    previo = pd.read_csv(origen, encoding="utf-8-sig", dtype={"depto_cod": str})
    padron = previo.drop_duplicates("depto_cod", keep="last").set_index("depto_cod")
    piv = loc.pivot_table(index="depto_cod", columns="col", values="accesos", aggfunc="sum",
                          fill_value=0)
    for c in TECNOLOGIAS.values():
        if c not in piv:
            piv[c] = 0
    piv = piv[list(TECNOLOGIAS.values())].astype(int)
    piv["total"] = piv.sum(axis=1)
    nuevos = sorted(set(piv.index) - set(padron.index))
    if nuevos:
        inc("departamentos sin nombre ni hogares en el padron: %s" % ", ".join(nuevos))
    nuevo = piv.reset_index()
    nuevo.insert(0, "anio", anio)
    nuevo.insert(1, "trimestre", trim)
    nuevo["departamento"] = nuevo["depto_cod"].map(padron["departamento"]).fillna(
        nuevo["depto_cod"].where(nuevo["depto_cod"] != NO_IDENTIFICADO[0], NO_IDENTIFICADO[1]))
    nuevo["hogares_censo2022"] = nuevo["depto_cod"].map(padron["hogares_censo2022"])
    nuevo["accesos_cada_100_hogares"] = (100 * nuevo["total"] / nuevo["hogares_censo2022"]).round(2)
    nuevo["pct_fibra_optica"] = (100 * nuevo["Fibra óptica"] / nuevo["total"]).round(1)
    nuevo = nuevo[COLS_DEP].sort_values("depto_cod")

    if ((previo.anio == anio) & (previo.trimestre == trim)).any():
        print("  departamental: %d-T%d ya estaba; se reemplaza con la version actual" % (anio, trim))
    resto = previo[~((previo.anio == anio) & (previo.trimestre == trim))]
    if len(resto) and (resto.anio * 10 + resto.trimestre).max() > anio * 10 + trim:
        inc("el archivo departamental tiene trimestres posteriores a %d-T%d" % (anio, trim))
    df = pd.concat([resto, nuevo], ignore_index=True).sort_values(
        ["anio", "trimestre", "depto_cod"], kind="mergesort")
    print("  departamental: %d-T%d, %d departamentos, %d accesos (= total provincial)"
          % (anio, trim, len(nuevo), suma))
    return df


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--refrescar", action="store_true", help="volver a bajar los CSV")
    args = ap.parse_args()
    r = args.refrescar

    tec_cols = ["adsl", "cablemodem", "fibra_optica", "wireless", "otros", "total"]
    tec = provincial(leer("tec_prov", r), leer("tec_pais", r), tec_cols, "accesos por tecnologia")
    pen = provincial(leer("pen_prov", r), leer("pen_pais", r),
                     ["accesos_cada_100_hogares", "accesos_cada_100_habitantes"], "penetracion")
    vel = provincial(leer("vel_prov", r), leer("vel_pais", r), ["Mbps"], "velocidad media",
                     renombrar={"Mbps": "mbps_(media_de_bajada)"})
    for c in tec_cols:
        tec[c] = tec[c].astype("Int64")

    # control: Total pais de accesos = suma de provincias
    p = tec[tec.provincia != TOTAL].groupby(["año", "trimestre"])["total"].sum()
    t = tec[tec.provincia == TOTAL].set_index(["año", "trimestre"])["total"]
    dif = (p - t).abs()
    if (dif > 0).any():
        inc("accesos: Total pais distinto de la suma de provincias en %d trimestres (max %d)"
            % ((dif > 0).sum(), dif.max()))
    saltos(tec, "total", "accesos")
    saltos(pen, "accesos_cada_100_hogares", "penetracion")
    saltos(vel, "mbps_(media_de_bajada)", "velocidad")
    pct = pen[(pen["accesos_cada_100_hogares"] <= 0) | (pen["accesos_cada_100_habitantes"] > 100)]
    if len(pct):
        inc("penetracion: %d valores fuera de rango" % len(pct))

    dep = departamental(leer("tec_loc", r), tec)

    tec.to_csv(OUT_TEC, index=False, encoding="utf-8-sig")
    pen.to_csv(OUT_PEN, index=False, encoding="utf-8-sig")
    vel.to_csv(OUT_VEL, index=False, encoding="utf-8-sig")
    if dep is not None:
        dep.to_csv(OUT_DEP, index=False, encoding="utf-8-sig")
    ult = tec.iloc[-1]
    s = tec[(tec.provincia == "Salta")].iloc[-1]
    print("Provincias: %d-T%d a %d-T%d, %d filas por archivo"
          % (tec.iloc[0]["año"], tec.iloc[0]["trimestre"], ult["año"], ult["trimestre"], len(tec)))
    print("Salta %d-T%d: %d accesos; %.2f cada 100 hogares; %.2f Mbps"
          % (s["año"], s["trimestre"], s["total"],
             pen[pen.provincia == "Salta"].iloc[-1]["accesos_cada_100_hogares"],
             vel[vel.provincia == "Salta"].iloc[-1]["mbps_(media_de_bajada)"]))


if __name__ == "__main__":
    main()
    if INCIDENCIAS:
        print("Incidencias:")
        for x in INCIDENCIAS:
            print(" - " + x)
    else:
        print("Sin incidencias.")
```
