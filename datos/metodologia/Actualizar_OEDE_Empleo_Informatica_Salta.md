# Actualización — OEDE: empleo registrado en informática en Salta

Regenera la serie trimestral de **asalariados registrados del sector privado en informática**
(CIIU rev.3, división 72) en Salta, desde 2015, a partir de la planilla
`provinciales_serie_empleo_trimestral_2dig_*.xlsx` del OEDE:
<https://www.argentina.gob.ar/trabajo/estadisticas/oede-estadisticas-provinciales>.

Al ejecutarlo busca el link vigente en la página, baja la planilla, imprime los controles y
**termina con un cartel con el último trimestre con información**.

Metodología, definiciones y verificaciones: `Metodologia_OEDE_Empleo_Informatica_Salta.md`.

## Qué genera (en la carpeta del script, `datos-drive/`)

| Archivo | Contenido |
|---|---|
| `OEDE_Empleo_Informatica_Salta_trimestral.csv` | `anio, trimestre, periodo, codigo, rama, empleo` — un trimestre por fila desde 2015 |
| `cache_oede/provinciales_serie_empleo_trimestral_2dig.xlsx` | Copia de la planilla descargada |

Después de correrlo, copiar el CSV a `datos/` del repositorio y correr `python build.py`.

## 1. Requisitos

```
pip install pandas openpyxl
```

La descarga usa `urllib` de la biblioteca estándar.

## 2. Correr el script

```
python actualizar_oede_empleo_informatica_salta.py --refrescar
```

`--refrescar` vuelve a bajar la planilla. Sin esa opción usa la copia de `cache_oede/` si existe.
Salida de la corrida del 18/12/2026:

```
Descargando https://www.argentina.gob.ar/sites/default/files/provinciales_serie_empleo_trimestral_2dig_8.xlsx
Hoja Salta: 70 ramas, trimestres 1T1996 – 2T2026
  Control trimestres consecutivos: OK
  Control 72 <= sección K: OK
Escrito OEDE_Empleo_Informatica_Salta_trimestral.csv: 46 filas

==========================================================
 ÚLTIMO TRIMESTRE CON INFORMACIÓN: 2° trimestre de 2026
   72  Actividades de informática: 446 puestos
==========================================================
```

(La advertencia de `openpyxl` sobre el «Print area» de La Rioja es de la planilla y no afecta.)

## 3. Verificar antes de dar por buena la actualización

- **Que aparezca un trimestre nuevo** en el cartel. El OEDE actualiza esta planilla cada trimestre.
- **Controles:** los dos deben decir «OK».
- **Trimestres sin dato:** si el script lista `s.d.`, ese trimestre queda vacío en el CSV y el año
  no tiene promedio anual en el sitio.
- **Trimestres anteriores:** el OEDE puede revisarlos. Comparar con
  `git diff datos/OEDE_Empleo_Informatica_Salta_trimestral.csv`.
- **En el sitio:** la fila «Empleo registrado en informática» de la Tabla de indicadores muestra
  el último **año completo**; un año nuevo aparece recién con su 4.º trimestre.

## 4. Si algo falla

| Mensaje | Qué pasó | Qué hacer |
|---|---|---|
| «No encontré el link de provinciales_serie_empleo_trimestral_2dig» | Cambió el nombre del archivo o la página | Buscar el archivo en la página y ajustar la expresión de `link_planilla()` |
| «La planilla no tiene hoja «Salta»» | Cambió el nombre de la hoja | Ajustar `HOJA` |
| «Falta la división 72» | Cambió el formato o la clasificación (por ejemplo, a CIIU rev.4) | Revisar la planilla a mano antes de tocar el script |
| Control de trimestres con «ATENCIÓN» | Cambió el texto de los encabezados | Ajustar `RE_TRIM` |

## Script completo

```python
# -*- coding: utf-8 -*-
"""OEDE: empleo asalariado registrado privado en informática (CIIU rev.3, división 72), Salta.

Fuente: Observatorio de Empleo y Dinámica Empresarial (OEDE), Ministerio de Capital Humano,
«Estadísticas provinciales»:
    https://www.argentina.gob.ar/trabajo/estadisticas/oede-estadisticas-provinciales
Archivo: provinciales_serie_empleo_trimestral_2dig_*.xlsx («Empleo. Asalariados registrados del
sector privado por rama de actividad - Trimestres corridos»), una hoja por provincia, ramas CIIU
rev.3 por letra y a 2 dígitos, un trimestre por columna.

Salida (en la carpeta del script): OEDE_Empleo_Informatica_Salta_trimestral.csv
    anio, trimestre, periodo, codigo, rama, empleo      (desde 2015; «s.d.» -> vacío)

Uso:
    python actualizar_oede_empleo_informatica_salta.py              # usa la copia en caché si existe
    python actualizar_oede_empleo_informatica_salta.py --refrescar  # vuelve a bajar la planilla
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
CODIGO = "72"                                            # Actividades de informática
SECCION = "K"                                            # sección que la contiene (control)
ANIO_DESDE = 2015
SALIDA = "OEDE_Empleo_Informatica_Salta_trimestral.csv"
# «1º Trim 1996», «2° Trim 2026»: el ordinal viene con º o con °, según la columna.
RE_TRIM = re.compile(r"^\s*([1-4])\s*\D{0,2}\s*Trim\D*(\d{4})\s*$", re.I)


def _get(url):
    return urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=300).read()


def link_planilla():
    """Busca en la página el link vigente (el sufijo cambia con cada publicación: _8, _9...)."""
    html = _get(PAGE).decode("utf-8", "ignore")
    m = re.search(r'href="(/sites/default/files/provinciales_serie_empleo_trimestral_2dig[^"]*\.xlsx)"',
                  html)
    if not m:
        sys.exit("No encontré el link de provinciales_serie_empleo_trimestral_2dig en la página del "
                 "OEDE: revisar si cambió el nombre del archivo.")
    return BASE + m.group(1)


def descargar(refrescar=False):
    os.makedirs(CACHE, exist_ok=True)
    path = os.path.join(CACHE, "provinciales_serie_empleo_trimestral_2dig.xlsx")
    if refrescar or not os.path.exists(path):
        url = link_planilla()
        print(f"Descargando {url}")
        open(path, "wb").write(_get(url))
    else:
        print(f"Usando la copia en caché: {path}  (--refrescar para volver a bajarla)")
    return path


def _codigo(v):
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

    # Fila de trimestres: la que tiene más celdas «nº Trim AAAA» (hoy es la fila 4 de Excel).
    def trims_de(i):
        out = {}
        for j, v in d.iloc[i].items():
            m = RE_TRIM.match(str(v))
            if m:
                out[j] = (int(m.group(2)), int(m.group(1)))
        return out
    fila = max(range(min(15, d.shape[0])), key=lambda i: len(trims_de(i)))
    cols = trims_de(fila)

    filas = {}
    for i in range(fila + 1, d.shape[0]):
        cod = _codigo(d.iat[i, 0])
        if cod and cod not in filas:
            filas[cod] = (re.sub(r"\s+", " ", str(d.iat[i, 1])).strip(),
                          {t: _num(d.iat[i, j]) for j, t in cols.items()})
    return filas, sorted(cols.values())


def main():
    path = descargar(refrescar="--refrescar" in sys.argv)
    filas, trims = leer(path)
    print(f"Hoja {HOJA}: {len(filas)} ramas, trimestres {trims[0][1]}T{trims[0][0]} – "
          f"{trims[-1][1]}T{trims[-1][0]}")
    if CODIGO not in filas:
        sys.exit(f"Falta la división {CODIGO} en la hoja: revisar el formato de la planilla.")
    rama, serie = filas[CODIGO]

    sel = [t for t in trims if t[0] >= ANIO_DESDE]
    # Controles: trimestres consecutivos, sin huecos; la división no supera a su sección.
    esperado = [(a, q) for a in range(sel[0][0], sel[-1][0] + 1) for q in range(1, 5)]
    esperado = [t for t in esperado if sel[0] <= t <= sel[-1]]
    print("  Control trimestres consecutivos: " + ("OK" if sel == esperado else f"ATENCIÓN {sel}"))
    if SECCION in filas:
        mal = [t for t in sel if serie.get(t) is not None and filas[SECCION][1].get(t) is not None
               and serie[t] > filas[SECCION][1][t]]
        print(f"  Control {CODIGO} <= sección {SECCION}: " + ("OK" if not mal else f"ATENCIÓN en {mal}"))
    sd = [t for t in sel if serie.get(t) is None]
    if sd:
        print("  Trimestres sin dato (s.d., secreto estadístico): "
              + ", ".join(f"{q}T{a}" for a, q in sd))

    df = pd.DataFrame([{"anio": a, "trimestre": q, "periodo": f"{a}-T{q}", "codigo": CODIGO,
                        "rama": rama, "empleo": serie.get((a, q))} for a, q in sel])
    df["empleo"] = df["empleo"].astype("Int64")
    df.to_csv(os.path.join(OUT, SALIDA), index=False, encoding="utf-8-sig")
    print(f"Escrito {SALIDA}: {len(df)} filas")

    ult = df.dropna(subset=["empleo"]).iloc[-1]
    print("\n" + "=" * 58)
    print(f" ÚLTIMO TRIMESTRE CON INFORMACIÓN: {ult.trimestre}° trimestre de {ult.anio}")
    print(f"   {CODIGO}  {rama}: {ult.empleo} puestos")
    print("=" * 58)
    return df


if __name__ == "__main__":
    main()
```
