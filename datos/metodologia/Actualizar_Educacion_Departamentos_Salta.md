# Actualización — Educación por Departamento (Provincia de Salta)

Script reproducible en Python que reconstruye los indicadores educativos **por departamento
de Salta** (2011–2024) a partir de la **base abierta** del Relevamiento Anual, evitando el
tablero oficial <https://data.educacion.gob.ar/datos-por-departamento> (que es un informe
Power BI embebido, no descargable como base).

Genera un **`DataFrame` tidy (largo)** y exporta:
- `educacion_departamentos_salta_tidy.csv` — conteos por `anio × departamento × sector × ámbito × nivel × métrica`.
- `Educacion_Departamentos_Salta_2011-2024.xlsx` — Índice + «Datos (tidy)» + «Indicadores» (con %).

---

## Fuente y método

- **Dataset:** «Base de Datos por Escuela» (Secretaría de Educación), un paquete por año en
  datos.gob.ar. Trae bases **agregadas a `provincia × Departamento × sector × ambito`**.
- **Descarga:** el recurso del catálogo es un enlace SharePoint; se baja transformándolo a la
  forma `.../_layouts/15/download.aspx?share=<ID>` (anónima). Se cachea localmente.
- **Indicadores y columnas** (validado con el «Diccionario de variables» del propio paquete):

  | Indicador | Base | Columnas |
  |---|---|---|
  | matrícula | Matrícula (usuaria 2) | `_1.._12, _1314` (+ inicial: lactantes..s5) |
  | repitentes | Matrícula | `r_1.._12,…` |
  | sobreedad | Matrícula | `s_1.._12,…` (Alumnos con Sobreedad) |
  | cargos | Cargos (usuaria 4) | columnas de nivel sin `hs` |
  | horas | Cargos | columnas de nivel con `hs` |
  | egresados | Trayectoria (usuaria 3) | `primaria_egresados`, `secundaria_egresados` |
  | extranjeros | Población (usuaria 6) | Bolivia + otros de América + Europa + Asia, por nivel |

- **Corte grado→nivel** (Salta, Ley 7546): **primaria = años 1-7**, **secundaria = 8-12 (+1314)**.
  Editable en `PRIM_GRADES` / `SEC_GRADES`.
- **Porcentajes** (repitencia, sobreedad, extranjeros) = conteo / matrícula, calculados en la
  hoja «Indicadores» (los conteos tidy son aditivos; los % no se suman).

**Notas:** «Enmascarado» y «Sin datos» son categorías de anonimización de la fuente (matrícula
reasignada de celdas chicas); se conservan tal cual. La reconstrucción puede diferir levemente
del tablero por metodología (educación común vs total, redondeos).

> **Requisitos:** `pip install pandas openpyxl`  (usa `urllib` estándar para descargar).

**Actualizar cada año:** cuando salga el paquete del nuevo año en datos.gob.ar, agregarlo a
`YEARS` y ejecutar.

---

## Script completo

```python
# -*- coding: utf-8 -*-
"""Educación por departamento (Salta) desde el Relevamiento Anual abierto -> tidy + Excel."""
import os, re, io, csv, json, unicodedata, urllib.request
import pandas as pd
from openpyxl import Workbook
from openpyxl.styles import Font, PatternFill, Alignment, Border, Side
from openpyxl.utils import get_column_letter

YEARS = list(range(2011, 2025))
OUT   = os.path.dirname(os.path.abspath(__file__))   # carpeta del script: datos-drive/
CACHE = "cache_edu"
PROV  = "salta"

# corte grado->nivel — Salta (Ley 7546): primaria 7 años, secundaria 5
PRIM_GRADES = [str(i) for i in range(1, 8)]
SEC_GRADES  = [str(i) for i in range(8, 13)] + ['1314']
INICIAL_MAT = ['lactantes', 'deambulantes', 's2', 's3', 's4', 's5']
COUNTS = ['matricula', 'cargos', 'horas', 'egresados', 'repitentes', 'sobreedad_alumnos', 'extranjeros']

UA = {'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) Chrome/124 Safari/537.36'}
SHURL = "https://ministeriodeeducaciondelanacion-my.sharepoint.com/personal/{u}/_layouts/15/download.aspx?share={s}"

def norm(s):
    if s is None: return ''
    return unicodedata.normalize('NFKD', str(s)).encode('ascii', 'ignore').decode().strip().lower()

def _get(url, timeout=120):
    return urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=timeout).read()

def ckan_package(year):
    u = f"https://datos.gob.ar/api/3/action/package_search?q=educacion-base-datos-por-escuela-{year}&rows=1"
    return json.loads(_get(u, 60))['result']['results'][0]

def fetch_csv(resource_url, tag):
    os.makedirs(CACHE, exist_ok=True)
    path = os.path.join(CACHE, tag + '.csv')
    if not os.path.exists(path):
        m = re.search(r'/personal/([^/]+)/([^?]+)', resource_url)
        raw = _get(SHURL.format(u=m.group(1), s=m.group(2)))
        open(path, 'wb').write(raw)
    txt = open(path, 'rb').read().decode('utf-8-sig', errors='replace')
    if '<html' in txt[:200].lower():
        raise RuntimeError('descarga no-CSV (HTML) para ' + tag)
    return list(csv.DictReader(io.StringIO(txt), delimiter=';'))

def resource_by(pkg, needle):
    for r in pkg['resources']:
        if needle in norm(r.get('name')) and (r.get('format') or '').upper() == 'CSV':
            return r
    return None

def num(x):
    if x is None: return 0.0
    s = str(x).strip()
    s = s.replace('.', '').replace(',', '.') if re.search(r',\d', s) else s
    try: return float(s)
    except: return 0.0

def salta_rows(rows):
    out = []
    for r in rows:
        prov = next((r[k] for k in r if norm(k) == 'provincia'), None)
        if prov is not None and norm(prov) == PROV:
            out.append(r)
    return out

def keyfields(r):
    dep = sec = amb = ''
    for k in r:
        nk = norm(k)
        if nk == 'departamento': dep = (r[k] or '').strip()
        elif nk == 'sector': sec = (r[k] or '').strip()
        elif nk == 'ambito': amb = (r[k] or '').strip()
    return dep, sec, amb

def sum_cols(r, cols): return sum(num(r.get(c)) for c in cols)

def extract_year(year):
    pkg = ckan_package(year); recs = []
    def add(dep, sec, amb, nivel, met, val):
        recs.append(dict(anio=year, departamento=dep, sector=sec, ambito=amb, nivel=nivel, metrica=met, valor=val))

    r2 = resource_by(pkg, 'usuaria 2')
    if r2:
        for r in salta_rows(fetch_csv(r2['url'], f'{year}_mat')):
            dep, sec, amb = keyfields(r)
            for nivel, gr in (('primaria', PRIM_GRADES), ('secundaria', SEC_GRADES)):
                add(dep, sec, amb, nivel, 'matricula', sum_cols(r, ['_' + g for g in gr]))
                add(dep, sec, amb, nivel, 'repitentes', sum_cols(r, ['r_' + g for g in gr]))
                add(dep, sec, amb, nivel, 'sobreedad_alumnos', sum_cols(r, ['s_' + g for g in gr]))
            add(dep, sec, amb, 'inicial', 'matricula', sum_cols(r, INICIAL_MAT))

    r4 = resource_by(pkg, 'usuaria 4')
    if r4:
        rows = salta_rows(fetch_csv(r4['url'], f'{year}_car'))
        if rows:
            allc = list(rows[0].keys())
            for r in rows:
                dep, sec, amb = keyfields(r)
                for p, nivel in (('ini_', 'inicial'), ('pri_', 'primaria'), ('sec_', 'secundaria')):
                    hs = [c for c in allc if c.startswith(p) and '_hs' in c.lower()]
                    ca = [c for c in allc if c.startswith(p) and '_hs' not in c.lower()]
                    add(dep, sec, amb, nivel, 'horas', sum_cols(r, hs))
                    add(dep, sec, amb, nivel, 'cargos', sum_cols(r, ca))

    r3 = resource_by(pkg, 'usuaria 3')
    if r3:
        for r in salta_rows(fetch_csv(r3['url'], f'{year}_tra')):
            dep, sec, amb = keyfields(r)
            add(dep, sec, amb, 'primaria', 'egresados', num(r.get('primaria_egresados')))
            add(dep, sec, amb, 'secundaria', 'egresados', num(r.get('secundaria_egresados')))

    r6 = resource_by(pkg, 'usuaria 6')
    if r6:
        rows = salta_rows(fetch_csv(r6['url'], f'{year}_pob'))
        if rows:
            allc = list(rows[0].keys()); origins = ['bolivia', 'otrospaisesdeamerica', 'europa', 'asia']
            for r in rows:
                dep, sec, amb = keyfields(r)
                for nivel, suf in (('inicial', 'inicial'), ('primaria', 'primaria'), ('secundaria', 'secundaria')):
                    cols = [c for c in allc if norm(c).endswith(suf) and any(norm(c).startswith(o) for o in origins)]
                    add(dep, sec, amb, nivel, 'extranjeros', sum_cols(r, cols))
    return recs

# ---------- build ----------
def main():
    recs = []
    for y in YEARS:
        print("  procesando", y, "...")
        recs += extract_year(y)
    df = pd.DataFrame(recs)
    df['departamento'] = df['departamento'].str.strip()
    os.makedirs(OUT, exist_ok=True)
    df.to_csv(os.path.join(OUT, "educacion_departamentos_salta_tidy.csv"), index=False, encoding="utf-8-sig")

    piv = df.groupby(['anio', 'departamento', 'nivel', 'metrica'])['valor'].sum().unstack('metrica').reset_index()
    for c in COUNTS:
        if c not in piv: piv[c] = 0.0
    piv['pct_repitencia'] = piv['repitentes'] / piv['matricula'].where(piv['matricula'] > 0)
    piv['pct_sobreedad']  = piv['sobreedad_alumnos'] / piv['matricula'].where(piv['matricula'] > 0)
    piv['pct_extranjeros'] = piv['extranjeros'] / piv['matricula'].where(piv['matricula'] > 0)
    ind = piv[['anio', 'departamento', 'nivel'] + COUNTS + ['pct_repitencia', 'pct_sobreedad', 'pct_extranjeros']] \
        .sort_values(['anio', 'departamento', 'nivel'])

    NAVY, GREY, HDR = "1F3864", "808080", "1F3864"
    thin = Side(style='thin', color="D9D9D9"); bd = Border(left=thin, right=thin, top=thin, bottom=thin)
    def hd(c):
        c.font = Font(bold=True, color="FFFFFF"); c.fill = PatternFill("solid", fgColor=HDR)
        c.alignment = Alignment(horizontal="center", vertical="center", wrap_text=True); c.border = bd
    wb = Workbook(); idx = wb.active; idx.title = "Índice"; idx.sheet_view.showGridLines = False
    idx["A1"] = "Educación por Departamento — Provincia de Salta (2011–2024)"; idx["A1"].font = Font(bold=True, size=15, color=NAVY)
    idx["A2"] = "Relevamiento Anual (bases 'por escuela', agregadas a departamento)"; idx["A2"].font = Font(italic=True, size=11, color="2E5496")
    for i, (a, b) in enumerate([
        ("Fuente:", "datos.gob.ar — «Base de Datos por Escuela» (Secretaría de Educación), 2011-2024."),
        ("Corte grado→nivel:", "Salta (Ley 7546): primaria años 1-7; secundaria 8-12 (+1314)."),
        ("Porcentajes:", "repitencia/sobreedad/extranjeros = conteo / matrícula (hoja Indicadores)."),
        ("Anonimización:", "«Enmascarado» y «Sin datos» son categorías de la fuente; se conservan."),
        ("Comparación:", "Reconstruye el tablero desde su misma fuente; puede diferir levemente."),
    ], start=4):
        idx.cell(row=i, column=1, value=a).font = Font(bold=True, size=10, color=NAVY)
        idx.cell(row=i, column=2, value=b).font = Font(size=9, color=GREY)
    idx.column_dimensions['A'].width = 20; idx.column_dimensions['B'].width = 92

    def write_df(ws, d, pct=()):
        ws.sheet_view.showGridLines = False
        for j, col in enumerate(d.columns, 1): hd(ws.cell(row=1, column=j, value=col))
        for i, (_, row) in enumerate(d.iterrows(), 2):
            for j, col in enumerate(d.columns, 1):
                v = row[col]; cell = ws.cell(row=i, column=j, value=(None if pd.isna(v) else v))
                if col in pct: cell.number_format = '0.0%'
                elif col in COUNTS: cell.number_format = '#,##0'
        ws.freeze_panes = "A2"; ws.auto_filter.ref = f"A1:{get_column_letter(len(d.columns))}{len(d)+1}"
        for j, col in enumerate(d.columns, 1):
            ws.column_dimensions[get_column_letter(j)].width = 26 if col == 'departamento' else (14 if col in ('metrica','nivel','sector','ambito') else 11)

    write_df(wb.create_sheet("Datos (tidy)"), df)
    write_df(wb.create_sheet("Indicadores"), ind, pct=('pct_repitencia', 'pct_sobreedad', 'pct_extranjeros'))
    wb.calculation.fullCalcOnLoad = True
    wb.save(os.path.join(OUT, "Educacion_Departamentos_Salta_2011-2024.xlsx"))

    # validación
    g = df.groupby(['anio', 'departamento', 'nivel', 'metrica'])['valor'].sum().unstack('metrica').fillna(0)
    viol = ((g.get('repitentes', 0) > g.get('matricula', 0) + .5) |
            (g.get('sobreedad_alumnos', 0) > g.get('matricula', 0) + .5) |
            (g.get('extranjeros', 0) > g.get('matricula', 0) + .5)).sum()
    print(f"tidy filas: {len(df)} | indicadores: {len(ind)} | consistencia: {int(viol)} violaciones")

if __name__ == "__main__":
    main()
```

---

## Salidas

| Archivo | Contenido |
|---|---|
| `educacion_departamentos_salta_tidy.csv` | Conteos tidy: `anio, departamento, sector, ambito, nivel, metrica, valor`. |
| `Educacion_Departamentos_Salta_2011-2024.xlsx` | Índice + «Datos (tidy)» + «Indicadores» (totales y % por depto × nivel × año). |
