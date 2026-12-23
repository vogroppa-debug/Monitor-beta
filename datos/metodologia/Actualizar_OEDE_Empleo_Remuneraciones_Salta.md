# Actualización — OEDE: Empleo y Remuneraciones por departamento (Salta)

Script reproducible en Python que arma DataFrames de **empleo registrado** y **remuneración
media** por **departamento de Salta** (serie mensual), a partir de los CSV departamentales del
OEDE (Observatorio de Empleo y Dinámica Empresarial, Ministerio de Trabajo / Capital Humano):
<https://www.argentina.gob.ar/trabajo/estadisticas/oede-estadisticas-provinciales>.

Al ejecutarlo descarga la última versión, reprocesa y **muestra al final un cartel con el último
mes con información**.

## Qué genera (en la carpeta de trabajo)
- **Empleo**: `OEDE_Empleo_Salta_departamento_mensual.csv` (Periodo × departamento) y
  `OEDE_Empleo_Salta_departamento_anual.csv` (**año × departamento**, promedio de meses).
- **Remuneraciones**: `OEDE_Remuneraciones_Salta_departamento_mensual.csv` y
  `OEDE_Remuneraciones_Salta_departamento_anual.csv` (**año × departamento**, promedio).
- **Detalle**: `OEDE_Salta_detalle_apertura_mensual.csv` (tidy con las aperturas por **sector**
  y por **tamaño de firma**: departamento, apertura, categoria, periodo, empleo, salario).

## Fuente y método
- Dos CSV a nivel **departamento**, mensuales (`Periodo`=YYYYMM), `;`-delimitados, latin-1:
  `departamento_series_empleo_y_salarios_mensual_sector_0.csv` (por sector) y `…_tam_0.csv`
  (por tamaño de firma). Columnas: `…; Departamento; Sector|Tamaño; Periodo; Empleo; Salario`.
- **Total por departamento** (para la tabla año × departamento):
  - **Empleo** = suma del empleo de las aperturas del archivo de **sector**.
  - **Remuneración media** = media ponderada por empleo = Σ(empleo·salario)/Σ(empleo)
    (= masa salarial / empleo total del departamento).
  - **Anual** = **promedio de los meses** del año (el año en curso queda parcial).
- **Cartel**: se detecta el `Periodo` máximo con datos y se imprime en español.

## Notas / caveats
- **Remuneración = media nominal** en $ (sin deflactar). Se puede deflactar por IPC (NOA) a pedido.
- El año en curso es **parcial** → su promedio anual usa los meses disponibles.
- `s.d.` = dato confidencial (celdas chicas) → NaN. Por eso el total reconstruido por suma de
  aperturas puede diferir ~1% entre el archivo de sector y el de tamaño (enmascaramiento
  distinto); se usa el de **sector** como total y se reporta la diferencia máxima como control.
- El archivo de sector trae **grandes sectores** (Agricultura, Comercio, Construcción,
  Electricidad/gas/agua, Minas, Industria, Servicios), no 2 dígitos CIIU.
- Salta aparece con **18 departamentos** (los muy chicos no figuran).

> **Requisitos:** `pip install pandas`  (descarga con `urllib` estándar).

---

## Script completo

```python
# -*- coding: utf-8 -*-
"""OEDE: empleo y remuneración media por departamento de Salta (serie mensual) -> CSV + cartel."""
import os, io, csv, urllib.request
import pandas as pd

OUT = os.path.dirname(os.path.abspath(__file__))   # carpeta del script: datos-drive/
CACHE = "cache_oede"
B = "https://www.argentina.gob.ar/sites/default/files/"
URLS = {'sector': B + "departamento_series_empleo_y_salarios_mensual_sector_0.csv",
        'tam':    B + "departamento_series_empleo_y_salarios_mensual_tam_0.csv"}
UA = {'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) Chrome/124 Safari/537.36'}
PROV = "salta"
MESES = ['enero', 'febrero', 'marzo', 'abril', 'mayo', 'junio', 'julio', 'agosto',
         'septiembre', 'octubre', 'noviembre', 'diciembre']

def download(tag, url):
    os.makedirs(CACHE, exist_ok=True)
    p = os.path.join(CACHE, tag + ".csv")
    if not os.path.exists(p):
        raw = urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=180).read()
        open(p, 'wb').write(raw)
    return p

def num(x):
    if x is None: return None
    s = str(x).strip()
    if s == '' or s.lower() in ('s.d.', 'sd', 's/d', 'nan'): return None
    s = s.replace('.', '').replace(',', '.')
    try: return float(s)
    except: return None

def load(tag):
    """Lee el CSV, normaliza encabezados (con espacios) y filtra Salta -> tidy largo."""
    txt = open(download(tag, URLS[tag]), encoding='latin-1').read()
    rows = list(csv.reader(io.StringIO(txt), delimiter=';'))
    hdr = [h.strip() for h in rows[0]]
    idx = {h: i for i, h in enumerate(hdr)}
    cat_col = 'Sector' if tag == 'sector' else 'Tamaño'
    recs = []
    for r in rows[1:]:
        if len(r) < len(hdr) or r[idx['Provincia']].strip().lower() != PROV:
            continue
        recs.append({'departamento': r[idx['Departamento']].strip().title(),
                     'apertura': tag, 'categoria': r[idx[cat_col]].strip(),
                     'periodo': r[idx['Periodo']].strip(),
                     'empleo': num(r[idx['Empleo']]), 'salario': num(r[idx['Salario']])})
    df = pd.DataFrame(recs)
    df['anio'] = df['periodo'].str[:4].astype(int)
    df['mes'] = df['periodo'].str[4:6].astype(int)
    return df

def depto_total(df):
    """Total por departamento×periodo: empleo=Σ; salario=Σ(empleo·salario)/Σempleo(con salario)."""
    g = df.dropna(subset=['empleo']).copy()
    g['masa'] = g['empleo'] * g['salario']
    agg = g.groupby(['departamento', 'periodo', 'anio', 'mes']).agg(
        empleo=('empleo', 'sum'), masa=('masa', 'sum'),
        emp_con_sal=('empleo', lambda s: s[g.loc[s.index, 'salario'].notna()].sum())).reset_index()
    agg['salario'] = agg['masa'] / agg['emp_con_sal'].where(agg['emp_con_sal'] > 0)
    return agg[['departamento', 'periodo', 'anio', 'mes', 'empleo', 'salario']]

def main():
    sec = load('sector'); tam = load('tam')
    os.makedirs(OUT, exist_ok=True)
    pd.concat([sec, tam], ignore_index=True)[
        ['departamento', 'apertura', 'categoria', 'periodo', 'anio', 'mes', 'empleo', 'salario']
    ].to_csv(os.path.join(OUT, "OEDE_Salta_detalle_apertura_mensual.csv"), index=False, encoding="utf-8-sig")

    tot = depto_total(sec)
    tot_tam = depto_total(tam)
    m = tot.merge(tot_tam, on=['departamento', 'periodo'], suffixes=('_sec', '_tam'))
    print(f"Control empleo (sector vs tamaño): máx dif = {(m['empleo_sec']-m['empleo_tam']).abs().max():.0f}")

    emp_mens = tot.pivot(index='periodo', columns='departamento', values='empleo').sort_index()
    emp_anual = tot.groupby(['anio', 'departamento'])['empleo'].mean().unstack('departamento').sort_index()
    rem_mens = tot.pivot(index='periodo', columns='departamento', values='salario').sort_index()
    rem_anual = tot.groupby(['anio', 'departamento'])['salario'].mean().unstack('departamento').sort_index()

    emp_mens.round(0).to_csv(os.path.join(OUT, "OEDE_Empleo_Salta_departamento_mensual.csv"), encoding="utf-8-sig")
    emp_anual.round(0).to_csv(os.path.join(OUT, "OEDE_Empleo_Salta_departamento_anual.csv"), encoding="utf-8-sig")
    rem_mens.round(0).to_csv(os.path.join(OUT, "OEDE_Remuneraciones_Salta_departamento_mensual.csv"), encoding="utf-8-sig")
    rem_anual.round(0).to_csv(os.path.join(OUT, "OEDE_Remuneraciones_Salta_departamento_anual.csv"), encoding="utf-8-sig")

    print(f"departamentos: {emp_anual.shape[1]} | años: {list(emp_anual.index)}")

    ult = max(tot['periodo']); y, mm = int(ult[:4]), int(ult[4:6])
    print("\n" + "=" * 54)
    print(f"  ÚLTIMO MES CON INFORMACIÓN: {MESES[mm-1]} {y}")
    print(f"  (nota: {y} es parcial; el promedio anual usa ene-{MESES[mm-1]})")
    print("=" * 54)
    return dict(empleo_mensual=emp_mens, empleo_anual=emp_anual,
                remuneraciones_mensual=rem_mens, remuneraciones_anual=rem_anual)

if __name__ == "__main__":
    main()
```

## Salidas

| Archivo | Contenido |
|---|---|
| `OEDE_Empleo_Salta_departamento_anual.csv` | Empleo registrado: **año × departamento** (promedio de meses). |
| `OEDE_Empleo_Salta_departamento_mensual.csv` | Empleo: mes × departamento. |
| `OEDE_Remuneraciones_Salta_departamento_anual.csv` | Remuneración media ($): año × departamento. |
| `OEDE_Remuneraciones_Salta_departamento_mensual.csv` | Remuneración media: mes × departamento. |
| `OEDE_Salta_detalle_apertura_mensual.csv` | Detalle por sector y por tamaño de firma (tidy). |
