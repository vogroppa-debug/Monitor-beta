# Actualizar — Permisos de edificación en los municipios de Salta (INDEC)

Regenera `Salta_permisos_construccion_INDEC_municipio_mensual.csv` (mes × municipio) y
`Salta_permisos_construccion_INDEC_totales_mensual.csv` (mes: Salta frente al país).
Metodología y verificaciones: `Metodologia_Permisos_Construccion_INDEC.md`.
Descripción de la fuente, del archivo y lectura de la serie: `Salta_permisos_construccion_INDEC.md`
(su script, `build_salta_construccion.py`, se perdió; éste lo reemplaza con la misma salida).

## 1. La fuente (la baja el script)

INDEC → Economía → Construcción → Actividad de la construcción. El archivo es
`permisos_edificacion_246_municipios.xlsx`, en `https://www.indec.gob.ar/ftp/cuadros/economia/`.

El script toma el nombre de la página del tema (`https://www.indec.gob.ar/Nivel4/Tema/3/3/42`),
así que si el INDEC amplía la cobertura (246 → N municipios) sigue funcionando. Si la página no lo
nombra, usa el nombre conocido.

- Caché en `datos-drive\fuentes\indec_permisos\`.
- **Sin `--refrescar`** usa el xlsx en caché (si no hay, lo baja).
- **Con `--refrescar`** (así lo corre `actualizar_todo.py`) lo vuelve a bajar: pesa ~200 KB.
- Se baja a `.part` y se valida como xlsx antes de reemplazar la caché: el INDEC responde una página
  HTML con código 200 cuando el archivo no existe.
- Si la descarga falla y hay caché, usa la caché y lo anota como incidencia. Si no hay caché, sale
  con código 3: `actualizar_todo.py` lo marca como **pendiente**.

Con `--xlsx RUTA` usa un archivo bajado a mano y no baja nada.

## 2. Requisito

```
pip install openpyxl
```

## 3. Correr el script

```powershell
cd G:\Documents\CESS\Indicadores\datos-drive
python actualizar_permisos_construccion_indec.py --refrescar
```

La consola muestra la cobertura (meses y municipios), el acumulado de Salta y la serie anual.
Revisar:

- que el último mes avanzó (el INDEC publica a mediados de mes con dos meses de rezago);
- que siguen siendo **5 municipios**; si el INDEC suma otro de Salta, entra solo, pero hay que
  revisar el tablero;
- los `aviso:` de meses **idénticos al previo**: el INDEC repite el último dato cuando un municipio
  no informa a tiempo, así que es dato provisorio.

Termina con `Sin incidencias.` o con la lista `Incidencias:`.

Controles (datos a 2026-04, igual que el documento de especificación): 64 meses, 5 municipios,
4.178 permisos y 1.321.929 m². Corrida del 9-12-2026: datos a 2026-08, 68 meses, 4.383 permisos,
1.383.821 m².

## 4. Script completo

```python
# -*- coding: utf-8 -*-
"""Permisos de edificacion otorgados y superficie autorizada en los municipios de Salta que
releva el INDEC (archivo de 246 municipios), mensual desde 2021.

Salidas (carpeta del script):
    Salta_permisos_construccion_INDEC_municipio_mensual.csv   mes x municipio
    Salta_permisos_construccion_INDEC_totales_mensual.csv     mes: Salta vs pais

    python actualizar_permisos_construccion_indec.py               # usa el xlsx en cache
    python actualizar_permisos_construccion_indec.py --refrescar   # lo vuelve a bajar
    python actualizar_permisos_construccion_indec.py --xlsx RUTA   # un xlsx local

Fuente: INDEC, Actividad de la construccion. El nombre del archivo se toma de la pagina del
tema (cambia si el INDEC amplia la cobertura: 246 -> N municipios).
"""
import argparse
import csv
import os
import re
import sys
import urllib.request
import zipfile

import openpyxl

try:
    sys.stdout.reconfigure(encoding="utf-8")
except Exception:
    pass

HERE = os.path.dirname(os.path.abspath(__file__))
CACHE = os.path.join(HERE, "fuentes", "indec_permisos")
OUT_MUNI = os.path.join(HERE, "Salta_permisos_construccion_INDEC_municipio_mensual.csv")
OUT_TOT = os.path.join(HERE, "Salta_permisos_construccion_INDEC_totales_mensual.csv")

PAGINA = "https://www.indec.gob.ar/Nivel4/Tema/3/3/42"
BASE = "https://www.indec.gob.ar/ftp/cuadros/economia/"
CONOCIDO = "permisos_edificacion_246_municipios.xlsx"
UA = {"User-Agent": "Mozilla/5.0 (compatible; actualizador-de-series/1.0)"}
PROVINCIA = "Salta"
MUNICIPIOS_ESPERADOS = 5

MESES = {"ene": 1, "feb": 2, "mar": 3, "abr": 4, "may": 5, "jun": 6,
         "jul": 7, "ago": 8, "sep": 9, "set": 9, "oct": 10, "nov": 11, "dic": 12}

INCIDENCIAS = []


def inc(msg):
    INCIDENCIAS.append(msg)
    print("  ! " + msg)


def leer_url(url, timeout=120):
    req = urllib.request.Request(url, headers=UA)
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return r.read()


def nombre_archivo():
    """Nombre del xlsx publicado en la pagina del tema; si falla, el conocido."""
    try:
        html = leer_url(PAGINA, 60).decode("utf-8", "replace")
        nombres = sorted(set(re.findall(r"permisos_edificacion_\d+_municipios\.xlsx", html)))
        if nombres:
            if len(nombres) > 1:
                print("  varios archivos en la pagina: %s" % ", ".join(nombres))
            return max(nombres, key=lambda n: int(re.search(r"_(\d+)_", n).group(1)))
        print("  la pagina del INDEC no nombra el archivo; uso %s" % CONOCIDO)
    except Exception as e:
        print("  no pude leer la pagina del INDEC (%s); uso %s" % (e, CONOCIDO))
    return CONOCIDO


def bajar(refrescar):
    os.makedirs(CACHE, exist_ok=True)
    nombre = nombre_archivo()
    ruta = os.path.join(CACHE, nombre)
    if os.path.exists(ruta) and not refrescar:
        print("  cache:", ruta)
        return ruta
    try:
        datos = leer_url(BASE + nombre)
    except Exception as e:
        if os.path.exists(ruta):
            inc("no pude bajar %s (%s); uso el de cache" % (nombre, e))
            return ruta
        print("No pude bajar %s (%s) y no hay copia en cache" % (nombre, e))
        sys.exit(3)   # actualizar_todo.py lo marca como pendiente
    parcial = ruta + ".part"
    with open(parcial, "wb") as fh:
        fh.write(datos)
    if not zipfile.is_zipfile(parcial):   # el INDEC responde 200 con HTML si no existe
        os.remove(parcial)
        if os.path.exists(ruta):
            inc("el INDEC no devolvio un xlsx valido para %s; uso el de cache" % nombre)
            return ruta
        raise SystemExit("El INDEC no devolvio un xlsx valido para %s" % nombre)
    os.replace(parcial, ruta)
    print("  bajado %s (%d bytes)" % (nombre, len(datos)))
    return ruta


def texto(v):
    return "" if v is None else str(v).strip()


def leer(ruta):
    """{(provincia, municipio): {(anio, mes): {"permisos": x, "superficie": y}}}."""
    wb = openpyxl.load_workbook(ruta, read_only=True, data_only=True)
    filas = [list(r) for r in wb[wb.sheetnames[0]].iter_rows(values_only=True)]
    wb.close()

    # fila de variables: la unica donde "Permisos otorgados" aparece mas de una vez
    i_var = next(i for i, f in enumerate(filas[:20])
                 if sum(texto(v).lower().startswith("permisos otorgados") for v in f) > 1)
    i_jur, i_mun = i_var - 2, i_var - 1
    ancho = max(len(f) for f in filas[:i_var + 1])
    for f in filas:
        f.extend([None] * (ancho - len(f)))

    # jurisdiccion y municipio se extienden a la derecha (celdas combinadas)
    columnas = {}
    jur = mun = ""
    for j in range(2, ancho):
        if texto(filas[i_jur][j]):
            jur, mun = texto(filas[i_jur][j]), ""
        if texto(filas[i_mun][j]):
            mun = texto(filas[i_mun][j])
        var = texto(filas[i_var][j]).lower()
        if var.startswith("permisos"):
            columnas[j] = (jur, mun, "permisos")
        elif var.startswith("superficie"):
            columnas[j] = (jur, mun, "superficie")

    datos, anio = {}, None
    for f in filas[i_var + 2:]:
        if isinstance(f[0], (int, float)) or re.fullmatch(r"\d{4}", texto(f[0])):
            anio = int(f[0])
        m = MESES.get(texto(f[1]).lower()[:3].rstrip("."))
        if not m or anio is None:
            continue
        for j, (jur, mun, var) in columnas.items():
            v = f[j]
            if v is None or texto(v) in ("", "-"):
                continue
            try:
                v = float(v)
            except ValueError:
                inc("%d-%02d %s / %s: valor no numerico %r" % (anio, m, jur, mun, v))
                continue
            datos.setdefault((jur, mun), {}).setdefault((anio, m), {})[var] = v
    return datos


def f3(x):
    return "" if x is None else "%.3f" % x


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--refrescar", action="store_true", help="volver a bajar el xlsx")
    ap.add_argument("--xlsx", help="usar un xlsx local")
    args = ap.parse_args()

    ruta = args.xlsx or bajar(args.refrescar)
    print("Base:", ruta)
    datos = leer(ruta)

    pais = datos.get(("Total", ""))
    if not pais:
        raise SystemExit("No encuentro las columnas del total del pais")
    salta = {mun: serie for (jur, mun), serie in datos.items() if jur == PROVINCIA and mun}
    if len(salta) != MUNICIPIOS_ESPERADOS:
        inc("el INDEC releva %d municipios de Salta (eran %d): %s"
            % (len(salta), MUNICIPIOS_ESPERADOS, ", ".join(sorted(salta))))
    meses = sorted(pais)
    esperados = [(a, m) for a in range(meses[0][0], meses[-1][0] + 1) for m in range(1, 13)
                 if meses[0] <= (a, m) <= meses[-1]]
    if meses != esperados:
        inc("faltan meses en el total del pais: %s"
            % ", ".join("%d-%02d" % x for x in sorted(set(esperados) - set(meses))))

    # municipio x mes
    filas_m = []
    for (a, m) in meses:
        for mun in sorted(salta):
            d = salta[mun].get((a, m))
            if not d or "permisos" not in d or "superficie" not in d:
                inc("%d-%02d %s sin dato" % (a, m, mun))
                continue
            p, s = d["permisos"], d["superficie"]
            filas_m.append([a, m, "%d-%02d-01" % (a, m), PROVINCIA, mun, f3(p), f3(s),
                            repr(s / p) if p else ""])

    # avisos: el INDEC repite el ultimo dato cuando un municipio no informa a tiempo
    for mun in sorted(salta):
        serie = salta[mun]
        for (a, m) in meses[1:]:
            ant = (a, m - 1) if m > 1 else (a - 1, 12)
            act, prev = serie.get((a, m)), serie.get(ant)
            if act and prev and act.get("permisos") and act == prev:
                print("  aviso: %s %d-%02d repite el dato del mes previo (%d permisos, %d m2): "
                      "dato provisorio" % (mun, a, m, act["permisos"], act["superficie"]))

    # totales
    tot = {}
    for (a, m) in meses:
        ds = [salta[mun][(a, m)] for mun in salta if (a, m) in salta[mun]]
        tot[(a, m)] = (sum(d["permisos"] for d in ds), sum(d["superficie"] for d in ds), len(ds))
    filas_t = []
    for (a, m) in meses:
        ps, ss, n = tot[(a, m)]
        pp, sp = pais[(a, m)]["permisos"], pais[(a, m)]["superficie"]
        prev = tot.get((a - 1, m))
        var_p = round((ps / prev[0] - 1) * 100, 3) if prev and prev[0] else None
        var_s = round((ss / prev[1] - 1) * 100, 3) if prev and prev[1] else None
        filas_t.append([a, m, "%d-%02d-01" % (a, m), f3(ps), f3(ss), n, f3(pp), f3(sp),
                        f3(round(ss / sp * 100, 3)), f3(round(ps / pp * 100, 3)),
                        f3(var_p), f3(var_s)])
        if ss > sp or ps > pp:
            inc("%d-%02d: Salta supera al total del pais" % (a, m))

    with open(OUT_MUNI, "w", encoding="utf-8-sig", newline="") as fh:
        w = csv.writer(fh, lineterminator="\r\n")
        w.writerow(["anio", "n_mes", "mes", "provincia", "municipio", "permisos_otorgados",
                    "superficie_autorizada_m2", "superficie_por_permiso_m2"])
        w.writerows(filas_m)
    with open(OUT_TOT, "w", encoding="utf-8-sig", newline="") as fh:
        w = csv.writer(fh, lineterminator="\r\n")
        w.writerow(["anio", "n_mes", "mes", "permisos_salta", "superficie_salta_m2",
                    "municipios_con_dato", "permisos_pais", "superficie_pais_m2",
                    "share_superficie_pct", "share_permisos_pct", "permisos_salta_var_ia_pct",
                    "superficie_salta_m2_var_ia_pct"])
        w.writerows(filas_t)

    tp = sum(v[0] for v in tot.values())
    ts = sum(v[1] for v in tot.values())
    sp = sum(pais[k]["superficie"] for k in meses)
    print("%d-%02d a %d-%02d: %d meses, %d municipios" % (meses[0] + meses[-1] + (len(meses), len(salta))))
    print("Acumulado Salta: %d permisos, %d m2 (%.2f %% de la superficie del pais)" % (tp, ts, ts / sp * 100))
    print("Por anio (permisos / m2):")
    for a in sorted({k[0] for k in meses}):
        ks = [k for k in meses if k[0] == a]
        print("  %d  %6d  %10d  (%d meses)" % (a, sum(tot[k][0] for k in ks), sum(tot[k][1] for k in ks), len(ks)))
    print(len(filas_m), "filas ->", OUT_MUNI)
    print(len(filas_t), "filas ->", OUT_TOT)
    if INCIDENCIAS:
        print("Incidencias:")
        for x in INCIDENCIAS:
            print(" - " + x)
    else:
        print("Sin incidencias.")


if __name__ == "__main__":
    main()
```
