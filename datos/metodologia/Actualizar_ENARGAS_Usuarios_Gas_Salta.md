# Actualización — ENARGAS: usuarios de gas natural por redes en Salta

Regenera la serie trimestral de **usuarios de gas natural por redes** en Salta, total y por tipo
de usuario, desde 2000, a partir del archivo `GED.xlsx` («Gas Entregado») de los Datos operativos
del ENARGAS: <https://www.enargas.gob.ar/secciones/transporte-y-distribucion/datos-operativos.php>.

El dato trimestral es el del **último mes del trimestre** (los usuarios son un stock). Al
ejecutarlo baja el archivo, lee la base de la tabla dinámica, imprime los controles y **termina
con un cartel con el último trimestre cerrado**.

Metodología, definiciones y verificaciones: `Metodologia_ENARGAS_Usuarios_Gas_Salta.md`.

## Qué genera (en la carpeta del script, `datos-drive/`)

| Archivo | Contenido |
|---|---|
| `ENARGAS_Usuarios_Gas_Salta_trimestral.csv` | `anio, trimestre, periodo, mes_cierre, tipo_usuario, usuarios` — 7 filas (6 tipos + Total) por trimestre desde 2000 |
| `cache_enargas/GED.xlsx` | Copia del archivo descargado (unos 5 MB) |

Después de correrlo, copiar el CSV a `datos/` del repositorio y correr `python build.py`.

## 1. Requisitos

```
pip install pandas
```

La descarga usa `urllib` y la lectura del `.xlsx`, `zipfile` y `xml.etree`, de la biblioteca
estándar (no hace falta `openpyxl`).

## 2. Correr el script

```
python actualizar_enargas_usuarios_gas_salta.py --refrescar
```

`--refrescar` vuelve a bajar el archivo. Sin esa opción usa la copia de `cache_enargas/` si existe.
Salida de la corrida del 19/12/2026:

```
Descargando https://www.enargas.gob.ar/secciones/transporte-y-distribucion/datos-estadisticos/GED/GED.xlsx
  Base: xl/pivotCache/pivotCacheDefinition1.xml (Periodo, Provincia, Distribuidor, TipoDeCliente, Variable, Cantidad)
Salta: usuarios mensuales 01/1993 – 10/2026; distribuidora(s): Noroeste
  Control meses consecutivos: OK
  Control tipos de usuario: OK
  Control total = suma de tipos: OK
Escrito ENARGAS_Usuarios_Gas_Salta_trimestral.csv: 749 filas (107 trimestres)

==========================================================
 ÚLTIMO TRIMESTRE CERRADO: 3° trimestre de 2026 (mes 09)
   Usuarios de gas natural por redes en Salta: 197.307
   (El archivo llega a 10/2026: ese trimestre todavía no cerró.)
==========================================================
```

## 3. Verificar antes de dar por buena la actualización

- **Que aparezca un trimestre nuevo** en el cartel. ENARGAS actualiza el archivo cada mes, pero
  el trimestre entra recién con su último mes (marzo, junio, septiembre o diciembre).
- **Controles:** los tres deben decir «OK». Un «tipo nuevo» o una distribuidora distinta de
  Noroeste indica un cambio en la fuente: revisar antes de publicar.
- **Meses anteriores:** ENARGAS puede corregirlos. Comparar con
  `git diff datos/ENARGAS_Usuarios_Gas_Salta_trimestral.csv`.
- **En el sitio:** la fila de la Tabla de indicadores muestra el dato de diciembre del último año
  cerrado; un año nuevo aparece recién con el dato de diciembre.

## 4. Si algo falla

| Mensaje | Qué pasó | Qué hacer |
|---|---|---|
| «No encontré en GED.xlsx la base con Provincia, TipoDeCliente y NroClientes» | ENARGAS cambió la estructura del archivo o de la tabla dinámica | Abrir el archivo en Excel, revisar los campos de la tabla «06 - … por Tipo de Servicio y Provincia» y ajustar `leer()` |
| «No hay registros de usuarios para «Salta»» | Cambió el nombre de la provincia en la base | Ajustar `PROVINCIA` |
| Error al descargar | Cambió la URL | Buscar «Gas Entregado» en la página de Datos operativos y ajustar `URL_FIJA` |

## Script completo

```python
# -*- coding: utf-8 -*-
"""ENARGAS: usuarios de gas natural por redes en Salta, por tipo de usuario -> CSV trimestral.

Fuente: Ente Nacional Regulador del Gas (ENARGAS), «Datos operativos» de las licenciatarias de
distribución:
    https://www.enargas.gob.ar/secciones/transporte-y-distribucion/datos-operativos.php
Archivo: GED.xlsx («Gas Entregado»). Los cuadros 1.04 a 1.11 son tablas dinámicas; la base completa
(mes, provincia, distribuidora, tipo de usuario, variable NroClientes / Volumen) está en la caché de
la tabla dinámica, que se lee directamente del .xlsx (pandas no la ve).

Usuarios = «Número de usuarios - En condiciones de ser facturados» (variable NroClientes). Es un
stock: el dato trimestral es el del ÚLTIMO MES del trimestre (marzo, junio, septiembre, diciembre).

Salida (en la carpeta del script): ENARGAS_Usuarios_Gas_Salta_trimestral.csv
    anio, trimestre, periodo, mes_cierre, tipo_usuario, usuarios    (desde 2000; fila «Total»)

Uso:
    python actualizar_enargas_usuarios_gas_salta.py              # usa la copia en caché si existe
    python actualizar_enargas_usuarios_gas_salta.py --refrescar  # vuelve a bajar el archivo
"""
import os
import re
import sys
import urllib.request
import zipfile
from collections import defaultdict
from xml.etree import ElementTree as ET

import pandas as pd

OUT = os.path.dirname(os.path.abspath(__file__))        # carpeta del script: datos-drive/
CACHE = os.path.join(OUT, "cache_enargas")
PAGE = "https://www.enargas.gob.ar/secciones/transporte-y-distribucion/datos-operativos.php"
BASE = "https://www.enargas.gob.ar"
URL_FIJA = BASE + "/secciones/transporte-y-distribucion/datos-estadisticos/GED/GED.xlsx"
UA = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) Chrome/124 Safari/537.36"}
PROVINCIA = "Salta"
ANIO_DESDE = 2000
SALIDA = "ENARGAS_Usuarios_Gas_Salta_trimestral.csv"
NS = {"m": "http://schemas.openxmlformats.org/spreadsheetml/2006/main"}
# Nombre en la fuente -> nombre en el CSV (orden = orden de salida).
TIPOS = {
    "DOMICILIARIOS": "Domiciliarios",
    "COMERCIALES": "Comerciales",
    "INDUSTRIALES": "Industriales",
    "ENTES OFICIALES": "Entes oficiales",
    "GNC": "GNC",
    "CENTRALES ELECTRICAS": "Centrales eléctricas",
    "SDB": "Subdistribuidoras",
}


def _get(url):
    return urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=300).read()


def link_archivo():
    """Link vigente de GED.xlsx en la página de Datos operativos (si no está, la URL conocida)."""
    try:
        html = _get(PAGE).decode("utf-8", "ignore")
        m = re.search(r'href="([^"]*/GED/[^"]*\.xlsx)"', html)
        if m:
            return m.group(1) if m.group(1).startswith("http") else BASE + m.group(1)
        print("  (No encontré el link de GED.xlsx en la página; uso la URL conocida.)")
    except Exception as e:                                   # noqa: BLE001
        print(f"  (No pude leer la página de Datos operativos: {e}; uso la URL conocida.)")
    return URL_FIJA


def descargar(refrescar=False):
    os.makedirs(CACHE, exist_ok=True)
    path = os.path.join(CACHE, "GED.xlsx")
    if refrescar or not os.path.exists(path):
        url = link_archivo()
        print(f"Descargando {url}")
        open(path, "wb").write(_get(url))
    else:
        print(f"Usando la copia en caché: {path}  (--refrescar para volver a bajarlo)")
    return path


def _campos(defn):
    """[(nombre, valores compartidos o None)] de una definición de caché de tabla dinámica."""
    out = []
    for cf in defn.find("m:cacheFields", NS):
        si = cf.find("m:sharedItems", NS)
        items = [c.get("v") for c in si] if si is not None and len(si) else None
        out.append((cf.get("name"), items))
    return out


def leer(path):
    """Usuarios mensuales de la provincia por tipo: {(anio, mes): {tipo_fuente: usuarios}}."""
    z = zipfile.ZipFile(path)
    defs = sorted(n for n in z.namelist() if re.fullmatch(r"xl/pivotCache/pivotCacheDefinition\d+\.xml", n))
    for nd in defs:
        campos = _campos(ET.fromstring(z.read(nd)))
        nombres = [c[0] for c in campos]
        var = dict(campos).get("Variable") or []
        if "Provincia" in nombres and "TipoDeCliente" in nombres and "NroClientes" in var:
            break
    else:
        sys.exit("No encontré en GED.xlsx la base con Provincia, TipoDeCliente y NroClientes: "
                 "revisar si cambió el formato del archivo.")
    print(f"  Base: {nd} ({', '.join(nombres[:6])})")
    nr = nd.replace("pivotCacheDefinition", "pivotCacheRecords")

    datos = defaultdict(lambda: defaultdict(float))
    distrib = set()
    for _, r in ET.iterparse(z.open(nr), events=("end",)):
        if not r.tag.endswith("}r"):
            continue
        v = {}
        for i, c in enumerate(r):
            items = campos[i][1]
            v[nombres[i]] = items[int(c.get("v"))] if c.tag.endswith("}x") else c.get("v")
        r.clear()
        if v["Provincia"] == PROVINCIA and v["Variable"] == "NroClientes":
            per = v["Periodo"]
            datos[(int(per[:4]), int(per[5:7]))][v["TipoDeCliente"]] += float(v["Cantidad"])
            distrib.add(v["Distribuidor"])
    if not datos:
        sys.exit(f"No hay registros de usuarios para «{PROVINCIA}».")
    return datos, distrib


def main():
    path = descargar(refrescar="--refrescar" in sys.argv)
    datos, distrib = leer(path)
    meses = sorted(datos)
    print(f"{PROVINCIA}: usuarios mensuales {meses[0][1]:02d}/{meses[0][0]} – "
          f"{meses[-1][1]:02d}/{meses[-1][0]}; distribuidora(s): {', '.join(sorted(distrib))}")

    # Controles
    esperado = pd.period_range(f"{meses[0][0]}-{meses[0][1]:02d}", f"{meses[-1][0]}-{meses[-1][1]:02d}", freq="M")
    faltan = [p for p in esperado if (p.year, p.month) not in datos]
    print("  Control meses consecutivos: " + ("OK" if not faltan else f"ATENCIÓN, faltan {faltan[:6]}"))
    nuevos = {t for m in datos.values() for t in m} - set(TIPOS)
    print("  Control tipos de usuario: " + ("OK" if not nuevos else f"ATENCIÓN, tipos nuevos {nuevos}"))
    if distrib != {"Noroeste"}:
        print(f"  ATENCIÓN: distribuidoras distintas de Noroeste (Gasnor): {distrib}")

    # Trimestral = último mes del trimestre; sólo trimestres cerrados.
    filas = []
    for (anio, mes), por_tipo in sorted(datos.items()):
        if anio < ANIO_DESDE or mes % 3:
            continue
        q = mes // 3
        base = {"anio": anio, "trimestre": q, "periodo": f"{anio}-T{q}", "mes_cierre": mes}
        for t_src, t in TIPOS.items():
            if t_src in por_tipo:
                filas.append({**base, "tipo_usuario": t, "usuarios": round(por_tipo[t_src])})
        filas.append({**base, "tipo_usuario": "Total", "usuarios": round(sum(por_tipo.values()))})
    df = pd.DataFrame(filas)
    suma = df[df.tipo_usuario != "Total"].groupby("periodo")["usuarios"].sum()
    tot = df[df.tipo_usuario == "Total"].set_index("periodo")["usuarios"]
    print("  Control total = suma de tipos: " + ("OK" if (suma == tot).all() else "ATENCIÓN"))
    df.to_csv(os.path.join(OUT, SALIDA), index=False, encoding="utf-8-sig")
    print(f"Escrito {SALIDA}: {len(df)} filas ({df.periodo.nunique()} trimestres)")

    ult = df[df.tipo_usuario == "Total"].iloc[-1]
    print("\n" + "=" * 58)
    print(f" ÚLTIMO TRIMESTRE CERRADO: {ult.trimestre}° trimestre de {ult.anio} "
          f"(mes {ult.mes_cierre:02d})")
    print(f"   Usuarios de gas natural por redes en {PROVINCIA}: {ult.usuarios:,}".replace(",", "."))
    if meses[-1][1] % 3:
        print(f"   (El archivo llega a {meses[-1][1]:02d}/{meses[-1][0]}: ese trimestre todavía no cerró.)")
    print("=" * 58)
    return df


if __name__ == "__main__":
    main()
```
