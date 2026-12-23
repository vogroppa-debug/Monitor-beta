# Actualización — Agricultura por departamento (Salta)

Regenera `CESS_Agricultura.xlsx` (superficie sembrada y cosechada, producción y rendimiento por
cultivo, departamento y campaña) desde las estimaciones agrícolas del MAGyP:
<https://datos.magyp.gob.ar/dataset/estimaciones-agricolas>.

Parte de la planilla que está en `datos/` del sitio (se respetan sus hojas y su primera campaña): las campañas que la fuente trae se reemplazan y
las posteriores a la última publicada (cargadas antes a mano) se conservan. Si la fuente dejara de
traer una campaña que la planilla tiene, no escribe nada.

## Requisitos

```
pip install openpyxl
```

## Cómo se corre

```bash
python actualizar_agricultura_salta.py --refrescar
```

Después, copiar `CESS_Agricultura.xlsx` a `datos/` y correr `python build.py`
(`actualizar_todo.py` hace las dos cosas).

---

## Script completo

```python
# -*- coding: utf-8 -*-
"""Estimaciones agrícolas de Salta por departamento y campaña (MAGyP).

Fuente: datos abiertos del Ministerio de Economía / MAGyP, dataset «Estimaciones agrícolas»:
    https://datos.magyp.gob.ar/dataset/estimaciones-agricolas

Salida (en la carpeta del script): CESS_Agricultura.xlsx, con una hoja por cultivo y las mismas
columnas que lee el sitio. Se parte de la planilla que ya está en datos/ del sitio:
  - las campañas que la fuente trae se reemplazan por las de la fuente;
  - las campañas más nuevas que la última de la fuente (cargadas antes a mano) se conservan.

Uso:
    python actualizar_agricultura_salta.py              # usa la copia en caché si existe
    python actualizar_agricultura_salta.py --refrescar  # vuelve a bajar el CSV
"""
import csv
import io
import json
import os
import sys
import urllib.request

import openpyxl

OUT = os.path.dirname(os.path.abspath(__file__))
CACHE = os.path.join(OUT, "fuentes", "agricultura")
API = "https://datos.magyp.gob.ar/api/3/action/package_show?id=estimaciones-agricolas"
UA = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) Chrome/124 Safari/537.36"}
SALIDA = "CESS_Agricultura.xlsx"
PROVINCIA_ID = "66"
# hoja -> (nombre del cultivo en la fuente, nombre que se escribe en la planilla)
HOJAS = {
    "Avena": ("avena", "avena"), "Cebada": ("cebada total", "cebada"),
    "Centeno": ("centeno", "centeno"), "Girasol": ("girasol", "girasol"),
    "Maíz": ("maíz", "maíz"), "Maní": ("maní", "maní"), "Mijo": ("mijo", "mijo"),
    "Poroto": ("poroto total", "poroto"), "Trigo": ("trigo total", "trigo"),
    "Soja": ("soja total", "soja"), "Sorgo": ("sorgo", "sorgo"),
    "Garbanzo": ("garbanzo", "garbanzo"), "Cártamo": ("cártamo", "cártamo"),
    "Soja 1a": ("soja 1ra", "soja 1ra"), "Soja 2a": ("soja 2da", "soja 2da"),
}
NUMERICAS = ["superficie_sembrada_ha", "superficie_cosechada_ha", "produccion_tm",
             "rendimiento_kgxha"]


def _carpeta_sitio(desde):
    """Carpeta del sitio (la que tiene build.py), sin rutas fijas: la variable CESS_SITIO (la
    fija actualizar_todo.py); si no, la primera carpeta hacia arriba de `desde` con build.py y
    catalog.py; si no, una carpeta hermana sitio-indicadores o Monitor-beta."""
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


def _get(url):
    return urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=300).read()


def link_csv():
    """La URL del CSV cambia con cada publicación (…-AAAA-MM.csv): se toma del catálogo."""
    recursos = json.loads(_get(API))["result"]["resources"]
    urls = sorted(r["url"] for r in recursos
                  if r["url"].rsplit("/", 1)[-1].startswith("estimaciones-agricolas-")
                  and r["url"].endswith(".csv"))
    if not urls:
        sys.exit("No encontré el CSV de estimaciones agrícolas en el catálogo del MAGyP.")
    return max(urls, key=lambda u: u.rsplit("/", 1)[-1])


def descargar(refrescar):
    os.makedirs(CACHE, exist_ok=True)
    path = os.path.join(CACHE, "estimaciones-agricolas.csv")
    if refrescar or not os.path.exists(path):
        url = link_csv()
        print("Descargando %s" % url)
        datos = _get(url)
        with open(path + ".parcial", "wb") as f:
            f.write(datos)
        os.replace(path + ".parcial", path)
    crudo = open(path, "rb").read()
    try:
        return crudo.decode("utf-8-sig")
    except UnicodeDecodeError:
        return crudo.decode("latin-1")


def numero(v):
    if v in (None, ""):
        return None
    x = float(v)
    return int(x) if x.is_integer() else x


def main():
    texto = descargar("--refrescar" in sys.argv[1:])
    fuente = [r for r in csv.DictReader(io.StringIO(texto))
              if r["provincia_id"] == PROVINCIA_ID]
    if not fuente:
        sys.exit("El CSV no trae filas de Salta: revisar el formato de la fuente.")
    ultima = max(int(r["anio"]) for r in fuente)

    anterior = os.path.join(_carpeta_sitio(OUT), "datos", SALIDA)
    if not os.path.exists(anterior):
        sys.exit("No encuentro %s: hace falta como base." % anterior)
    # data_only: la planilla puede traer fórmulas importadas; se conservan sus valores, como lee el sitio.
    wb = openpyxl.load_workbook(anterior, data_only=True)
    conservadas = 0
    for hoja, (origen, destino) in HOJAS.items():
        if hoja not in wb.sheetnames:
            print("  %-8s la planilla no tiene la hoja: no se agrega" % hoja)
            continue
        ws = wb[hoja]
        previas = [list(f) for f in ws.iter_rows(min_row=2, values_only=True) if f and f[0] is not None]
        if not previas:
            continue
        # Se respeta el alcance de la planilla: no se agregan campañas anteriores a la primera.
        desde = min(int(f[1]) for f in previas)
        nuevas = [[destino, int(r["anio"]), r["campania"], r["provincia"], int(r["provincia_id"]),
                   r["departamento"], int(r["departamento_id"])] + [numero(r[c]) for c in NUMERICAS]
                  for r in fuente if r["cultivo"] == origen and int(r["anio"]) >= desde]
        extra = [f for f in previas if int(f[1]) > ultima]
        conservadas += len(extra)
        filas = sorted(nuevas + extra, key=lambda f: (int(f[1]), str(f[5])))
        antes = {int(f[1]) for f in previas}
        perdidas = antes - {int(f[1]) for f in filas}
        if perdidas:
            sys.exit("Hoja %s: la fuente ya no trae las campañas %s; no se escribe nada."
                     % (hoja, sorted(perdidas)))
        if ws.max_row > 1:
            ws.delete_rows(2, ws.max_row - 1)
        for f in filas:
            ws.append(f)
        print("  %-8s %4d filas (antes %d)" % (hoja, len(filas), len(previas)))

    wb.save(os.path.join(OUT, SALIDA))
    print("Última campaña de la fuente: %d/%d" % (ultima, ultima + 1))
    if conservadas:
        print("Conservadas %d filas de campañas posteriores, que la fuente todavía no trae." % conservadas)


if __name__ == "__main__":
    main()
```
