# Actualización — OEDE: empresas con empleo registrado en Salta, por rama

Regenera la serie anual de **empresas privadas con empleo asalariado registrado** en Salta para
**industria manufacturera (D)**, **comercio (G)** e **informática (72)**, desde 2015, a partir de la
planilla `provinciales_serie_empresas1_*.xlsx` del OEDE:
<https://www.argentina.gob.ar/trabajo/estadisticas/oede-estadisticas-provinciales>.

Al ejecutarlo busca el link vigente en la página, baja la planilla, imprime los controles y
**termina con un cartel con el último año con información** y sus valores.

> **Una empresa con personal en varias provincias se cuenta en cada una.** Las cifras sirven para
> seguir a Salta en el tiempo, no para sumar provincias.

Metodología, definiciones y verificaciones: `Metodologia_OEDE_Empresas_Salta.md`.

## Qué genera (en la carpeta del script, `datos-drive/`)

| Archivo | Contenido |
|---|---|
| `OEDE_Empresas_Salta_rama_anual.csv` | `anio, codigo, nivel, rama, rama_corta, empresas` — 3 ramas × años desde 2015 |
| `cache_oede/provinciales_serie_empresas1.xlsx` | Copia de la planilla descargada |

Después de correrlo, copiar el CSV a `datos/` del repositorio y correr `python build.py`.

## 1. Requisitos

```
pip install pandas openpyxl
```

La descarga usa `urllib` de la biblioteca estándar.

## 2. Correr el script

```
python actualizar_oede_empresas_salta.py --refrescar
```

`--refrescar` vuelve a bajar la planilla. Sin esa opción usa la copia de `cache_oede/` si existe
(útil para repetir la corrida sin red). Salida de la corrida del 18/12/2026:

```
Descargando https://www.argentina.gob.ar/sites/default/files/provinciales_serie_empresas1_2.xlsx
Hoja Salta: 70 ramas, años 1996–2024
  Control D = suma de divisiones: 2015: D=732, suma=726 (con s.d.); … 2024: D=706, suma=697 (con s.d.)
  Control G = suma de divisiones: OK en todos los años
Escrito OEDE_Empresas_Salta_rama_anual.csv: 30 filas

======================================================
 ÚLTIMO AÑO CON INFORMACIÓN: 2024
    D  Industria       706 empresas
    G  Comercio       3021 empresas
   72  Informática      65 empresas
======================================================
```

## 3. Verificar antes de dar por buena la actualización

- **Que aparezca un año nuevo** en el cartel. El OEDE publica la serie anual una vez por año; si el
  último año no cambió, no hay nada nuevo.
- **Control G:** debe decir «OK en todos los años».
- **Control D:** la suma de divisiones queda unas pocas empresas por debajo del total por las
  divisiones en secreto estadístico (`s.d.`). Una diferencia grande, o una suma *mayor* que D,
  indica un cambio de formato.
- **Celdas sin dato:** si aparece un `s.d.` en D, G o 72, queda vacío en el CSV y el gráfico corta
  la línea en ese año.
- **Años anteriores:** el OEDE puede revisarlos. Comparar el CSV nuevo con el anterior
  (`git diff datos/OEDE_Empresas_Salta_rama_anual.csv`) y anotar los cambios en la metodología.

## 4. Si algo falla

| Mensaje | Qué pasó | Qué hacer |
|---|---|---|
| «No encontré el link de provinciales_serie_empresas1» | Cambió el nombre del archivo o la página | Buscar el archivo en la página y ajustar la expresión de `link_planilla()` |
| «La planilla no tiene hoja «Salta»» | Cambió el nombre de la hoja | Ajustar `HOJA` |
| «Faltan en la hoja los códigos …» | Cambió el formato o la clasificación (por ejemplo, a CIIU rev.4) | Revisar la planilla a mano antes de tocar el script |

## Script completo

```python
# -*- coding: utf-8 -*-
"""OEDE: empresas privadas con empleo asalariado registrado en Salta, por rama -> CSV + cartel.

Fuente: Observatorio de Empleo y Dinámica Empresarial (OEDE), Ministerio de Capital Humano,
«Estadísticas provinciales»:
    https://www.argentina.gob.ar/trabajo/estadisticas/oede-estadisticas-provinciales
Archivo: provinciales_serie_empresas1_*.xlsx («Empresas del sector privado por rama de actividad -
Activas en cada año»), una hoja por provincia, ramas CIIU rev.3 por letra y a 2 dígitos.

Ramas que se toman (CIIU rev.3):
    D  — Industria manufacturera (sección)
    G  — Comercio al por mayor y al por menor (sección)
    72 — Actividades de informática (división)

Salida (en la carpeta del script): OEDE_Empresas_Salta_rama_anual.csv
    anio, codigo, nivel, rama, rama_corta, empresas      (desde 2015; «s.d.» -> vacío)

Uso:
    python actualizar_oede_empresas_salta.py              # usa la copia en cache_oede/ si existe
    python actualizar_oede_empresas_salta.py --refrescar  # vuelve a bajar la planilla
"""
import os
import re
import sys
import urllib.request

import pandas as pd

OUT = os.path.dirname(os.path.abspath(__file__))        # carpeta del script: datos-drive/
CACHE = os.path.join(OUT, "cache_oede")
PAGE = "https://www.argentina.gob.ar/trabajo/estadisticas/oede-estadisticas-provinciales"
BASE = "https://www.argentina.gob.ar"
UA = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) Chrome/124 Safari/537.36"}
HOJA = "Salta"
ANIO_DESDE = 2015
SALIDA = "OEDE_Empresas_Salta_rama_anual.csv"

# código -> (nivel, nombre corto). El nombre largo se toma de la planilla.
RAMAS = {
    "D": ("letra", "Industria"),
    "G": ("letra", "Comercio"),
    "72": ("2dig", "Informática"),
}
# Divisiones a 2 dígitos de cada sección, para el control de consistencia.
DIVISIONES = {"D": range(15, 38), "G": range(50, 53)}


def _get(url):
    return urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=300).read()


def link_planilla():
    """Busca en la página el link vigente (el nombre cambia con cada publicación: _2, _3...)."""
    html = _get(PAGE).decode("utf-8", "ignore")
    m = re.search(r'href="(/sites/default/files/provinciales_serie_empresas1[^"]*\.xlsx)"', html)
    if not m:
        sys.exit("No encontré el link de provinciales_serie_empresas1 en la página del OEDE: "
                 "revisar si cambió el nombre del archivo.")
    return BASE + m.group(1)


def descargar(refrescar=False):
    os.makedirs(CACHE, exist_ok=True)
    path = os.path.join(CACHE, "provinciales_serie_empresas1.xlsx")
    if refrescar or not os.path.exists(path):
        url = link_planilla()
        print(f"Descargando {url}")
        open(path, "wb").write(_get(url))
    else:
        print(f"Usando la copia en caché: {path}  (--refrescar para volver a bajarla)")
    return path


def _codigo(v):
    """Celda de código -> 'D', '72'... (los numéricos vienen como 72 o 72.0)."""
    if pd.isna(v):
        return None
    s = str(v).strip()
    s = s[:-2] if s.endswith(".0") else s
    return s if re.fullmatch(r"[A-Q]|\d{1,2}", s) else None


def _num(v):
    """'s.d.' / 's/d' (secreto estadístico) y vacíos -> None."""
    n = pd.to_numeric(v, errors="coerce")
    return None if pd.isna(n) else int(n)


def leer(path):
    hojas = pd.ExcelFile(path).sheet_names
    hoja = next((h for h in hojas if h.strip().lower() == HOJA.lower()), None)
    if hoja is None:
        sys.exit(f"La planilla no tiene hoja «{HOJA}». Hojas: {hojas}")
    d = pd.read_excel(path, sheet_name=hoja, header=None)

    # Fila de años: la que tiene más celdas con un año de 4 dígitos (hoy es la fila 4 de Excel).
    def anios_de(i):
        return {j: int(float(v)) for j, v in d.iloc[i].items()
                if re.fullmatch(r"(19|20)\d{2}(\.0)?", str(v).strip())}
    fila_anios = max(range(min(15, d.shape[0])), key=lambda i: len(anios_de(i)))
    cols = anios_de(fila_anios)

    filas = {}
    for i in range(fila_anios + 1, d.shape[0]):
        cod = _codigo(d.iat[i, 0])
        if cod and cod not in filas:
            filas[cod] = (re.sub(r"\s+", " ", str(d.iat[i, 1])).strip(),
                          {a: _num(d.iat[i, j]) for j, a in cols.items()})
    return filas, sorted(cols.values())


def controles(filas, anios):
    falta = [c for c in RAMAS if c not in filas]
    if falta:
        sys.exit(f"Faltan en la hoja los códigos {falta}: revisar el formato de la planilla.")
    sel = [a for a in anios if a >= ANIO_DESDE]
    if sel != list(range(sel[0], sel[-1] + 1)):
        print(f"  ATENCIÓN: años no consecutivos: {sel}")
    # La sección debería ser igual a la suma de sus divisiones (una empresa tiene una sola rama
    # principal). Con divisiones en secreto estadístico la suma queda por debajo: se informa.
    for letra, divs in DIVISIONES.items():
        dif = []
        for a in sel:
            partes = [filas[str(c)][1].get(a) for c in divs if str(c) in filas]
            tot = filas[letra][1].get(a)
            if tot is None or not partes:
                continue
            suma = sum(p for p in partes if p is not None)
            if suma != tot:
                dif.append(f"{a}: {letra}={tot}, suma={suma}"
                           + (" (con s.d.)" if any(p is None for p in partes) else ""))
        print(f"  Control {letra} = suma de divisiones: "
              + ("OK en todos los años" if not dif else "; ".join(dif)))
    sd = [(c, a) for c in RAMAS for a in sel if filas[c][1].get(a) is None]
    if sd:
        print("  Celdas sin dato (s.d., secreto estadístico): "
              + ", ".join(f"{c} {a}" for c, a in sd))


def main():
    path = descargar(refrescar="--refrescar" in sys.argv)
    filas, anios = leer(path)
    print(f"Hoja {HOJA}: {len(filas)} ramas, años {anios[0]}–{anios[-1]}")
    controles(filas, anios)

    recs = []
    for cod, (nivel, corto) in RAMAS.items():
        rama, serie = filas[cod]
        for a in anios:
            if a >= ANIO_DESDE:
                recs.append({"anio": a, "codigo": cod, "nivel": nivel, "rama": rama,
                             "rama_corta": corto, "empresas": serie.get(a)})
    df = pd.DataFrame(recs).sort_values(["anio", "codigo"], key=lambda s: s.map(
        lambda v: list(RAMAS).index(v) if v in RAMAS else v))
    df["empresas"] = df["empresas"].astype("Int64")
    df.to_csv(os.path.join(OUT, SALIDA), index=False, encoding="utf-8-sig")
    print(f"Escrito {SALIDA}: {len(df)} filas")

    ult = int(df.dropna(subset=["empresas"])["anio"].max())
    print("\n" + "=" * 54)
    print(f" ÚLTIMO AÑO CON INFORMACIÓN: {ult}")
    for r in df[df["anio"] == ult].itertuples():
        print(f"   {r.codigo:>2}  {r.rama_corta:<12} {r.empresas:>6} empresas")
    print("=" * 54)
    return df


if __name__ == "__main__":
    main()
```
