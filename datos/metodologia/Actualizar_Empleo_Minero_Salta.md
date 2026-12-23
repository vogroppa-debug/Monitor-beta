# Actualización — Empleo minero registrado (Salta)

Genera `Empleo_Minero_Salta_mensual.csv` (puestos por mes, rubro y género, desde 2007) desde el CSV
del Ministerio de Economía: <https://www.mecon.gob.ar/dataset/Empleo-rubro-genero-prov.csv>.

**Correrlo desde una computadora local.** El servidor corta las conexiones que llegan desde la nube:
no funciona con una App Script de Google ni con GitHub Actions.

Usa sólo la biblioteca estándar de Python.

## Cómo se corre

```bash
python actualizar_empleo_minero_salta.py --refrescar
```

Compara con la serie de `datos/` del sitio: si la descarga trae menos filas, no escribe nada; si
cambiaron valores ya publicados, los informa. Después, copiar el CSV a `datos/` y correr
`python build.py` (`actualizar_todo.py` hace las dos cosas).

**Si la descarga falla:** bajar el archivo con el navegador, guardarlo en `fuentes/empleo_minero/`
con su nombre original y correr sin `--refrescar`.

**La fuente revisa hacia atrás.** El 23-12-2026 la serie pasó de febrero a agosto de 2026 y cambiaron
577 de 2.784 valores: puestos que pasaron a litio desde «Minerales no clasificados previamente» y
metalíferos, y totales hasta 1,8 % mayores en los últimos meses. La meta 2030 de `catalog.py` parte
del promedio de 2024: si ese promedio vuelve a cambiar, recalcularla (promedio × 1,05^6).

La serie inicial (hasta febrero de 2026) salió de la hoja «Empleo» de `CESS_Mineria.xlsx`, que el
sitio ya no lee. De esa planilla se siguen usando los impuestos pagados, que se cargan a mano.

---

## Script completo

```python
# -*- coding: utf-8 -*-
"""Empleo minero registrado en Salta, por mes, rubro y género (Ministerio de Economía).

Fuente: https://www.mecon.gob.ar/dataset/Empleo-rubro-genero-prov.csv
    año_mes, provincia_zona, genero, rubro, Cantidad     (todas las provincias, desde 2007)

El servidor corta las conexiones que no vienen de una red común de Argentina (una App Script de
Google o un servidor en la nube no lo pueden bajar): hay que correrlo desde una computadora local.

Salida (en la carpeta del script): Empleo_Minero_Salta_mensual.csv
    mes, provincia, genero, rubro, puestos

Antes de escribir compara con la serie que ya tiene el sitio: si la descarga trae menos datos, corta
sin escribir; si cambiaron valores publicados, lo informa.

Uso:
    python actualizar_empleo_minero_salta.py              # usa la copia guardada si existe
    python actualizar_empleo_minero_salta.py --refrescar  # vuelve a bajar el CSV
Si la descarga falla, bajar el archivo con el navegador, guardarlo en fuentes/empleo_minero/ con su
nombre original y correr sin --refrescar.
"""
import csv
import io
import os
import sys
import time
import urllib.request

OUT = os.path.dirname(os.path.abspath(__file__))
URL = "https://www.mecon.gob.ar/dataset/Empleo-rubro-genero-prov.csv"
COPIA = os.path.join(OUT, "fuentes", "empleo_minero", "Empleo-rubro-genero-prov.csv")
UA = {"User-Agent": "Mozilla/5.0"}
SALIDA = "Empleo_Minero_Salta_mensual.csv"
CAMPOS_FUENTE = ["año_mes", "provincia_zona", "genero", "rubro", "Cantidad"]
CAMPOS = ["mes", "provincia", "genero", "rubro", "puestos"]
PROVINCIA = "Salta"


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


def numero(v):
    """La fuente trae medios puestos en algunos meses (06 y 10 de 2009, 12 de 2012): no se redondean."""
    x = float(v)
    return int(x) if x.is_integer() else x


def descargar(refrescar):
    if refrescar or not os.path.exists(COPIA):
        print("Descargando %s" % URL)
        for intento in range(3):
            try:
                req = urllib.request.Request(URL, headers=UA)
                datos = urllib.request.urlopen(req, timeout=120).read()
                break
            except Exception as e:
                if intento == 2:
                    sys.exit("No se pudo bajar (%s). Bajarlo con el navegador, guardarlo como %s y "
                             "correr sin --refrescar." % (e, COPIA))
                time.sleep(5)
        os.makedirs(os.path.dirname(COPIA), exist_ok=True)
        with open(COPIA + ".parcial", "wb") as f:
            f.write(datos)
        os.replace(COPIA + ".parcial", COPIA)
    return open(COPIA, "rb").read().decode("utf-8-sig")


def main():
    lector = csv.DictReader(io.StringIO(descargar("--refrescar" in sys.argv[1:]), newline=""))
    if lector.fieldnames != CAMPOS_FUENTE:
        sys.exit("Cambiaron las columnas de la fuente: %s" % lector.fieldnames)
    nueva = {}
    for r in lector:
        if (r["provincia_zona"] or "").strip() != PROVINCIA or not (r["Cantidad"] or "").strip():
            continue
        clave = (r["año_mes"][:10], PROVINCIA, r["genero"].strip(), r["rubro"].strip())
        if clave in nueva:
            sys.exit("La fuente repite una fila: %s" % (clave,))
        nueva[clave] = numero(r["Cantidad"])
    if not nueva:
        sys.exit("La fuente no trae filas de Salta.")

    previa = {}
    ruta = os.path.join(_carpeta_sitio(OUT), "datos", SALIDA)
    if os.path.exists(ruta):
        with io.open(ruta, encoding="utf-8-sig", newline="") as f:
            previa = {tuple(r[c] for c in CAMPOS[:4]): numero(r["puestos"]) for r in csv.DictReader(f)}
    perdidas = sorted(set(previa) - set(nueva))
    if perdidas:
        sys.exit("La descarga no trae %d filas que el sitio ya tiene (ej. %s): no se escribe nada."
                 % (len(perdidas), perdidas[:3]))
    cambiadas = sorted(k for k in previa if previa[k] != nueva[k])

    with io.open(os.path.join(OUT, SALIDA), "w", encoding="utf-8-sig", newline="") as f:
        w = csv.writer(f, lineterminator="\n")
        w.writerow(CAMPOS)
        w.writerows(k + (nueva[k],) for k in sorted(nueva))
    meses = sorted({k[0] for k in nueva})
    print("%s: %d filas, de %s a %s" % (SALIDA, len(nueva), meses[0][:7], meses[-1][:7]))
    print("Contra el sitio: %d filas nuevas, %d con valor revisado" % (len(set(nueva) - set(previa)), len(cambiadas)))
    for k in cambiadas[:10]:
        print("  %s / %s / %s: %s -> %s" % (k[0][:7], k[2], k[3], previa[k], nueva[k]))


if __name__ == "__main__":
    main()
```
