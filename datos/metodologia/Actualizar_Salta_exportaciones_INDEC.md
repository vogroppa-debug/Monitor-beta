# Actualizar — Exportaciones de Salta por rubro y destino (INDEC COMEX)

Regenera `Salta_exportaciones_INDEC_rubro_destino_desde_2021.csv`.
Metodología y verificaciones: `Metodologia_Salta_exportaciones_INDEC_rubro_destino.md`.

## 1. La base anual del INDEC (la baja el script)

El `.xlsb` con la apertura por provincia de origen viaja **dentro del paquete anual** del INDEC,
que tiene URL directa (el formulario de <https://comex.indec.gob.ar/#/database> resuelve a esto):

```
https://comex.indec.gob.ar/files/zips/exports_{AÑO}_Y.zip
```

**No sirve pedir el del año en curso.** El INDEC publica un paquete «anual» del año corriente
mucho antes de cerrar el año, y ese paquete no trae la base por provincia. Lo que había el
8-12-2026:

| paquete | tamaño | trae |
|---|---|---|
| `exports_2026_Y.zip` | 0,76 MB | sólo tablas por NCM y país (`expona26`, `expopa26`, `etotna26`…) |
| `exports_2025_Y.zip` | 12,0 MB | además `Datos_origen_2002_2025.xlsb` y `etotna25.csv` |

Por eso el script recorre los años **de mayor a menor** y se queda con el primer paquete que:

1. existe (un 404 o un error de red pasan al año anterior);
2. trae un `Datos_origen_*.xlsb`;
3. tiene **el último año completo**: la base es anual acumulada y todas las filas de ese año
   traen `CMES = 12`. Si no, lo descarta y prueba el anterior.

Los paquetes quedan en `datos-drive\fuentes\indec_comex\` (caché), y de cada uno se extraen sólo
el `.xlsb` y `etotna{aa}.csv`, por su nombre, a una subcarpeta con el año (`fuentes\indec_comex\2025\`).

- **Sin `--refrescar`** usa lo que haya en caché; un año que no está en caché lo intenta bajar.
- **Con `--refrescar`** (así lo corre `actualizar_todo.py`) pide **un byte** de cada paquete en
  caché para saber su tamaño, y vuelve a bajar sólo el que cambió. El servidor no responde a
  pedidos `HEAD`, por eso el byte.

Una descarga cortada no queda como caché: se baja a `.part` y se renombra al terminar.

Si se quiere usar una base bajada a mano, se le pasa la ruta del `.xlsb` como argumento y no baja
nada; el cotejo con `etotna` se hace si el `.csv` está en la misma carpeta.

## 2. Requisito

```
pip install pyxlsb
```

## 3. Correr el script

El script es `actualizar_salta_exportaciones_indec.py`, en `datos-drive/`:

```powershell
cd G:\Documents\CESS\Indicadores\datos-drive
python actualizar_salta_exportaciones_indec.py --refrescar
```

Elige solo las hojas: el archivo parte la serie en hojas por tramo de años (`datos origen_2002-2011`,
`2012-2022`, `2023-2025`) y el script lee las que llegan a 2021 o después, así que una hoja nueva
entra sin tocar el código. Si no consigue ninguna base (sin red y sin caché) termina con código 3:
`actualizar_todo.py` lo marca como **pendiente** y sigue con los demás.

Termina con `Sin incidencias.` o con la lista `Incidencias:`. Una corrida con la base 2025 dura
unos 15 segundos (más la descarga, si la hay).

```python
# -*- coding: utf-8 -*-
"""Exportaciones de Salta por rubro y pais de destino (INDEC COMEX, base anual por provincia
de origen) -> Salta_exportaciones_INDEC_rubro_destino_desde_2021.csv.

Baja solo el paquete anual del INDEC (exports_AAAA_Y.zip) a fuentes/indec_comex/. Prueba los
anios de mayor a menor y se queda con el primero que trae la base por provincia de origen
(Datos_origen_*.xlsb) con el ultimo anio completo: el paquete del anio en curso no la trae.

    python actualizar_salta_exportaciones_indec.py               # usa lo que haya en cache
    python actualizar_salta_exportaciones_indec.py --refrescar   # consulta al INDEC si hay algo nuevo
    python actualizar_salta_exportaciones_indec.py RUTA_AL_XLSB  # sin descarga

Coteja el FOB de todas las provincias del ultimo anio contra el total de etotna{aa}.csv, que
viene en el mismo paquete. Sale con codigo 3 si no consigue ningun paquete con base provincial
(p. ej. sin red y sin cache): es un pendiente, no un error del script.
"""
import argparse
import csv
import datetime
import glob
import os
import re
import sys
import urllib.error
import urllib.request
import zipfile

from pyxlsb import open_workbook

try:
    sys.stdout.reconfigure(encoding="utf-8")
except Exception:
    pass

HERE = os.path.dirname(os.path.abspath(__file__))
FUENTES = os.path.join(HERE, "fuentes", "indec_comex")
OUT = os.path.join(HERE, "Salta_exportaciones_INDEC_rubro_destino_desde_2021.csv")
DESDE = 2021

URL = "https://comex.indec.gob.ar/files/zips/exports_%d_Y.zip"
UA = {"User-Agent": "Mozilla/5.0 (compatible; actualizador-de-series/1.0)"}
TOLERANCIA = 0.005   # diferencia relativa admitida contra etotna (0,5 %)

GRAN_RUBRO = {"1": "Productos primarios",
              "2": "Manufacturas de origen agropecuario (MOA)",
              "3": "Manufacturas de origen industrial (MOI)",
              "4": "Combustibles y energía"}

INCIDENCIAS = []


def inc(msg):
    INCIDENCIAS.append(msg)
    print("  ! " + msg)


# ------------------------------------------------------------------ descarga

def tamano_remoto(url):
    """Tamano del archivo en el servidor. El INDEC no responde HEAD: se pide 1 byte."""
    req = urllib.request.Request(url, headers=dict(UA, Range="bytes=0-0"))
    with urllib.request.urlopen(req, timeout=60) as r:
        rango = r.headers.get("Content-Range", "")
        m = re.search(r"/(\d+)\s*$", rango)
        if m:
            return int(m.group(1))
        largo = r.headers.get("Content-Length")
        return int(largo) if largo and r.status == 200 else None


def bajar_paquete(anio, refrescar):
    """Ruta del zip del anio en cache, bajandolo si hace falta. None si no hay paquete."""
    url = URL % anio
    ruta = os.path.join(FUENTES, "exports_%d_Y.zip" % anio)
    if os.path.exists(ruta):
        if not refrescar:
            return ruta
        try:
            remoto = tamano_remoto(url)
        except Exception as e:
            print("  %d: no pude consultar al INDEC (%s); uso el de cache" % (anio, e))
            return ruta
        if remoto == os.path.getsize(ruta):
            print("  %d: sin cambios en el INDEC (%d bytes)" % (anio, remoto))
            return ruta
        print("  %d: cambio en el INDEC (%s -> %s bytes), lo bajo de nuevo"
              % (anio, os.path.getsize(ruta), remoto))
    os.makedirs(FUENTES, exist_ok=True)
    parcial = ruta + ".part"
    try:
        req = urllib.request.Request(url, headers=UA)
        with urllib.request.urlopen(req, timeout=300) as r, open(parcial, "wb") as fh:
            while True:
                bloque = r.read(1 << 20)
                if not bloque:
                    break
                fh.write(bloque)
    except urllib.error.HTTPError as e:
        if os.path.exists(parcial):
            os.remove(parcial)
        if e.code == 404:
            print("  %d: el INDEC no publica paquete anual" % anio)
        else:
            print("  %d: error HTTP %s al bajar %s" % (anio, e.code, url))
        return ruta if os.path.exists(ruta) else None
    except Exception as e:
        if os.path.exists(parcial):
            os.remove(parcial)
        print("  %d: no pude bajar %s (%s)" % (anio, url, e))
        return ruta if os.path.exists(ruta) else None
    if not zipfile.is_zipfile(parcial):
        os.remove(parcial)
        print("  %d: lo que devolvio el INDEC no es un zip" % anio)
        return ruta if os.path.exists(ruta) else None
    os.replace(parcial, ruta)
    print("  %d: bajado %s (%d bytes)" % (anio, os.path.basename(ruta), os.path.getsize(ruta)))
    return ruta


def extraer(zip_path, patron, anio):
    """Extrae solo el miembro cuyo nombre base cumple `patron` a fuentes/indec_comex/{anio}/."""
    with zipfile.ZipFile(zip_path) as z:
        for info in z.infolist():
            base = os.path.basename(info.filename.replace("\\", "/"))
            if not re.match(patron, base, re.I):
                continue
            destino = os.path.join(FUENTES, str(anio), base)
            if (not os.path.exists(destino) or os.path.getsize(destino) != info.file_size
                    or os.path.getmtime(destino) < os.path.getmtime(zip_path)):
                os.makedirs(os.path.dirname(destino), exist_ok=True)
                with z.open(info) as src, open(destino + ".part", "wb") as dst:
                    while True:
                        bloque = src.read(1 << 20)
                        if not bloque:
                            break
                        dst.write(bloque)
                os.replace(destino + ".part", destino)
            return destino
    return None


def total_etotna(path):
    """(anio, Total FOB(USD)) de etotna{aa}.csv: ';', latin-1, configuracion latina."""
    with open(path, encoding="latin-1", newline="") as fh:
        filas = list(csv.reader(fh, delimiter=";"))
    cab, dato = filas[0], filas[1]
    i_fob = next(i for i, c in enumerate(cab) if "FOB" in c.upper())
    i_anio = next((i for i, c in enumerate(cab) if c.strip().lower() in ("año", "ano")), None)
    valor = dato[i_fob].strip().replace(".", "").replace(",", ".")
    anio = int(dato[i_anio]) if i_anio is not None else None
    return anio, float(valor)


# ------------------------------------------------------------------ lectura

def hojas_desde(wb, desde):
    """Hojas 'datos origen_AAAA-AAAA' cuyo tramo llega a `desde` o despues."""
    hojas = []
    for nombre in wb.sheets:
        m = re.match(r"datos origen_(\d{4})-(\d{4})$", nombre.strip())
        if m and int(m.group(2)) >= desde:
            hojas.append(nombre)
    if not hojas:
        raise SystemExit("El .xlsb no trae hojas 'datos origen_AAAA-AAAA' desde %d. Hojas: %s"
                         % (desde, ", ".join(wb.sheets)))
    return hojas


def leer(path):
    """Filas de Salta, FOB de todas las provincias por anio, meses por anio y no numericos."""
    filas, fob_pais, meses, malos = [], {}, {}, 0
    with open_workbook(path) as wb:
        hojas = hojas_desde(wb, DESDE)
        print("Hojas:", ", ".join(hojas))
        for hoja in hojas:
            with wb.get_sheet(hoja) as sh:
                for i, row in enumerate(sh.rows()):
                    if i == 0:
                        continue
                    v = [c.v for c in row]
                    if len(v) < 10:
                        continue
                    anio, mes, pcia, dpcia, crub, drub, cpais, dpais, fob, kg = v[:10]
                    anio_i = int(str(anio).strip())
                    if anio_i < DESDE:
                        continue
                    try:
                        fob_f, kg_f = float(fob), float(kg)
                    except (TypeError, ValueError):
                        malos += 1
                        continue
                    fob_pais[anio_i] = fob_pais.get(anio_i, 0.0) + fob_f
                    meses.setdefault(anio_i, set()).add(str(mes).strip())
                    if str(pcia).strip().upper() != "SA":
                        continue
                    cod = str(crub).strip()
                    filas.append({
                        "provincia": "Salta", "anio": anio_i,
                        "gran_rubro": GRAN_RUBRO.get(cod[:1], ""),
                        "rubro_cod": cod, "rubro": str(drub).strip(),
                        "confidencial": "1" if cod.endswith("9899") else "0",
                        "pais_cod": str(cpais).strip(), "pais_destino": str(dpais).strip(),
                        "fob_usd": fob_f, "peso_neto_kg": kg_f,
                    })
    return filas, fob_pais, meses, malos


def anio_completo(meses, anio):
    """Base anual acumulada: el anio esta completo si todas sus filas traen CMES 12."""
    return {m.lstrip("0") for m in meses.get(anio, ())} == {"12"}


# ------------------------------------------------------------------ principal

def candidatos(refrescar):
    """(xlsb, etotna) de cada paquete con base provincial, del anio mas alto al mas bajo."""
    for anio in range(datetime.date.today().year, DESDE - 1, -1):
        zip_path = bajar_paquete(anio, refrescar)
        if not zip_path:
            continue
        xlsb = extraer(zip_path, r"Datos_origen_.*\.xlsb$", anio)
        if not xlsb:
            print("  %d: el paquete no trae la base por provincia (Datos_origen_*.xlsb)" % anio)
            continue
        yield xlsb, extraer(zip_path, r"etotna\d{2}\.csv$", anio)


def procesar(xlsb, etotna):
    """Lee la base; None si el ultimo anio esta incompleto (hay que probar otro paquete)."""
    print("Base:", xlsb)
    filas, fob_pais, meses, malos = leer(xlsb)
    if not fob_pais:
        raise SystemExit("La base no trae filas desde %d" % DESDE)
    ultimo = max(fob_pais)
    if not anio_completo(meses, ultimo):
        print("  %d incompleto (CMES: %s): no es la base anual definitiva"
              % (ultimo, ", ".join(sorted(meses[ultimo]))))
        return None
    for a in sorted(meses):
        if a != ultimo and not anio_completo(meses, a):
            inc("%d trae CMES distinto de 12 (%s): base no anual" % (a, ", ".join(sorted(meses[a]))))
    if malos:
        inc("%d filas con FOB o peso no numerico (descartadas)" % malos)
    sin_gran = sorted({f["rubro_cod"] for f in filas if not f["gran_rubro"]})
    if sin_gran:
        inc("rubros sin gran_rubro: %s" % ", ".join(sin_gran))

    if etotna:
        anio_e, total = total_etotna(etotna)
        if anio_e is not None and anio_e != ultimo:
            inc("%s es de %d pero la base termina en %d" % (os.path.basename(etotna), anio_e, ultimo))
        else:
            dif = fob_pais[ultimo] - total
            print("Cotejo %d contra %s: base %.2f USD, etotna %.2f USD, diferencia %.2f USD (%.4f %%)"
                  % (ultimo, os.path.basename(etotna), fob_pais[ultimo], total, dif,
                     100.0 * dif / total if total else 0.0))
            if not total or abs(dif) / total > TOLERANCIA:
                inc("el FOB de todas las provincias difiere de etotna en mas de %.1f %%"
                    % (100 * TOLERANCIA))
    else:
        print("Cotejo contra etotna omitido: no esta junto a la base")

    print("Salta, FOB y % confidencial por anio:")
    for a in sorted({f["anio"] for f in filas}):
        tot = sum(f["fob_usd"] for f in filas if f["anio"] == a)
        conf = sum(f["fob_usd"] for f in filas if f["anio"] == a and f["confidencial"] == "1")
        print("  %d  %16.2f USD  %5.1f %%" % (a, tot, 100.0 * conf / tot if tot else 0.0))
    return filas


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("xlsb", nargs="?", help="ruta a un Datos_origen_*.xlsb (evita la descarga)")
    ap.add_argument("--refrescar", action="store_true",
                    help="consultar al INDEC si los paquetes en cache cambiaron")
    args = ap.parse_args()

    if args.xlsb:
        cerca = glob.glob(os.path.join(os.path.dirname(os.path.abspath(args.xlsb)), "etotna*.csv"))
        filas = procesar(args.xlsb, max(cerca) if cerca else None)
        if filas is None:
            raise SystemExit("La base indicada no trae el ultimo anio completo")
    else:
        print("Paquetes anuales del INDEC en", FUENTES)
        filas = None
        for xlsb, etotna in candidatos(args.refrescar):
            filas = procesar(xlsb, etotna)
            if filas is not None:
                break
        if filas is None:
            print("No consegui ningun paquete con la base por provincia y el ultimo anio completo.")
            print("Ver seccion 1 de Actualizar_Salta_exportaciones_INDEC.md")
            sys.exit(3)

    filas.sort(key=lambda f: (f["anio"], f["rubro_cod"], f["pais_cod"]))
    campos = ["provincia", "anio", "gran_rubro", "rubro_cod", "rubro", "confidencial",
              "pais_cod", "pais_destino", "fob_usd", "peso_neto_kg"]
    with open(OUT, "w", encoding="utf-8-sig", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=campos)
        w.writeheader()
        w.writerows(filas)
    print(len(filas), "filas ->", OUT)

    if INCIDENCIAS:
        print("Incidencias:")
        for m in INCIDENCIAS:
            print(" - " + m)
    else:
        print("Sin incidencias.")


if __name__ == "__main__":
    main()
```

## 4. Verificar antes de dar por buena la actualización

Los cuatro primeros chequeos los hace el script, y si alguno falla lo informa como incidencia:

- **Control cruzado obligatorio:** suma el FOB de **todas** las provincias del `.xlsb` para el
  último año y lo compara contra el `Total FOB(USD)` que declara `etotna{aa}.csv` (`;`, Latin-1,
  configuración latina: `87111196818,26`). Tolerancia: 0,5 %. En 2025 la diferencia fue de
  0,98 USD sobre 87.111 M.
- Que `CMES` valga `12` en todas las filas. En el último año, si no, el paquete se descarta; en
  los anteriores es incidencia (se habría bajado la modalidad mensual).
- Que ningún `rubro_cod` quede sin `gran_rubro` (código con primer dígito distinto de 1–4).
- Que las celdas FOB/KG lleguen todas como número (en la base provincial no debería aparecer el
  marcador `s` de secreto estadístico). Las que no, se cuentan y se descartan.

A mano queda uno:

- El script imprime el **% confidencial** por año: actualizarlo en la metodología. Viene
  creciendo (33,5 % en 2021 → 43,4 % en 2025) y condiciona cualquier lectura por producto.
