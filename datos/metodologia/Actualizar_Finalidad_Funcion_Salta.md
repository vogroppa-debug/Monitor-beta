# Actualización anual — Gasto por Finalidad y Función (Provincia de Salta)

Script reproducible en Python para reconstruir, **cada año**, la ejecución del gasto
provincial **clasificado por finalidad y función**, a partir de los PDF publicados en
<https://presupuesto.salta.gob.ar/finalidad_funcion/>.

Construye un **`DataFrame` de pandas** (formato largo/*tidy*) con, para cada año, cada
partida de la clasificación (finalidad → función → subfunción) y cada columna de **objeto
del gasto**, el monto **ejecutado acumulado a diciembre**. A partir de ese DataFrame
exporta el Excel `Ejecucion_Finalidad_Funcion_Salta_<desde>-<hasta>.xlsx` con:

- Hoja **«Serie (total)»** — filas = finalidad/función/subfunción (código compuesto
  `1` / `1.1` / `1.3.1`), columnas = años, valor = total ejecutado.
- Una hoja **«Matriz AAAA»** por año — reproduce el cuadro completo finalidad × objeto.

> **Ámbito:** se toma la página **«Consolidado»** (Administración Central + Organismos
> Descentralizados), el mismo ámbito que los archivos de ejecución por objeto del gasto,
> para que sean comparables.

---

## Cómo actualizar cada año

1. Entrar a <https://presupuesto.salta.gob.ar/finalidad_funcion/> y localizar el PDF del
   **acumulado a diciembre** del nuevo ejercicio. El nombre sigue el patrón
   `FinalidadMMYY.pdf` (MM = mes, YY = año); p. ej. diciembre 2025 = `Finalidad1225.pdf`.
   Algún año usa un nombre descriptivo (2024 = `Gastos-por-Finalidad-y-Funcion-12-2024.pdf`).
2. Agregar **una línea** al diccionario `URLS`, p. ej.:
   ```python
   2026: "https://presupuesto.salta.gob.ar/wp-content/uploads/2027/07/Finalidad1226.pdf",
   ```
3. Ejecutar el script. Descarga lo que falte, reparsea todo y regenera el Excel.

> **Requisitos:** `pip install pdfplumber openpyxl pandas requests`

---

## Notas metodológicas (por qué el parser hace lo que hace)

- **Estructura distinta a la de objeto del gasto.** Cada PDF trae **3 páginas**:
  Administración Central, Organismos Descentralizados y **Consolidado** (la que se usa,
  índice `2`). Cada cuadro es una **matriz de doble entrada**: filas = finalidad / función
  / subfunción; columnas = objeto del gasto + un total. Muestra un **único importe: la
  ejecución acumulada** (no hay columnas de crédito original/definitivo aquí).
- **Segmentación de columnas:** `page.find_tables()` separa bien las columnas (igual que
  en el PGB). En las páginas angostas los números vienen partidos por espacios
  (`3` + `46.441…`); se corrige **quitando los espacios internos** de cada celda numérica
  antes de convertir (formato AR: `.`=miles, `,`=decimales, `-` final = negativo).
- **Detección de nivel jerárquico** (lo más delicado): NO sirve el patrón punto‑espacio,
  porque bajo la finalidad 1 las funciones se escriben «1. Legislativa» (con espacio) pero
  bajo las finalidades 2‑5 se escriben «1.Seguridad Interior» (sin espacio). La regla
  robusta e **independiente de la escala de la página**:
  - **finalidad** = el nombre está en MAYÚSCULAS;
  - entre las no‑finalidad, **función** = las de menor sangría `x0`, **subfunción** = las
    de mayor `x0` (corte en el punto medio del rango de `x0`).
- **Código compuesto:** finalidad `F`, función `F.f`, subfunción `F.f.s`, tomando el
  ordinal que encabeza cada renglón.
- **Validaciones** (deben cumplirse los 5 años): total general = Σ finalidades; cada
  finalidad = Σ de sus funciones; cada función = Σ de sus subfunciones; y en cada fila el
  total = Σ de las columnas de objeto (esto confirma la extracción numérica).

---

## Script completo

```python
# -*- coding: utf-8 -*-
"""
Gasto por finalidad y función — Provincia de Salta.
Reconstruye la ejecución acumulada a diciembre desde los PDF y arma DataFrame + Excel.
Ejecutable cada año: basta agregar la URL del nuevo ejercicio a URLS.
"""
import os, re, sys
import requests
import pdfplumber
import pandas as pd
from openpyxl import Workbook
from openpyxl.styles import Font, PatternFill, Alignment, Border, Side
from openpyxl.utils import get_column_letter

# --------------------------------------------------------------------------- #
# 1) CONFIGURACIÓN — agregar la URL del PDF de diciembre de cada año nuevo     #
# --------------------------------------------------------------------------- #
URLS = {
    2021: "https://presupuesto.salta.gob.ar/wp-content/uploads/2022/10/Finalidad1221.pdf",
    2022: "https://presupuesto.salta.gob.ar/wp-content/uploads/2023/09/Finalidad1222.pdf",
    2023: "https://presupuesto.salta.gob.ar/wp-content/uploads/2024/07/Finalidad1223.pdf",
    2024: "https://presupuesto.salta.gob.ar/wp-content/uploads/2025/09/Gastos-por-Finalidad-y-Funcion-12-2024.pdf",
    2025: "https://presupuesto.salta.gob.ar/wp-content/uploads/2026/07/Finalidad1225.pdf",
    # 2026: "https://presupuesto.salta.gob.ar/wp-content/uploads/2027/07/Finalidad1226.pdf",
}
PDF_DIR = "pdfs_ff"
OUT_DIR = os.path.dirname(os.path.abspath(__file__))   # carpeta del script: datos-drive/

# --------------------------------------------------------------------------- #
# 2) PARSER                                                                    #
# --------------------------------------------------------------------------- #
NUM = re.compile(r'^-?\d[\d.]*,\d{2}-?$')

def clean_num(s):
    """Celda -> float | None. Quita espacios internos (arregla números partidos)."""
    if s is None: return None
    s = s.replace('\n', ' ').replace(' ', '').strip()
    if s in ('', '-'): return 0.0 if s == '-' else None
    if not NUM.match(s): return None
    neg = s.endswith('-'); s = s.rstrip('-').replace('.', '').replace(',', '.')
    try: v = float(s)
    except ValueError: return None
    return -v if neg else v

def split_ord(label):
    m = re.match(r'^(\d+)\.\s*(.*)$', (label or '').strip())
    if not m: return None, (label or '').strip()
    return int(m.group(1)), m.group(2).strip()

def row_indents(page):
    """(x0, label) por cada renglón de datos (empieza con 'N.' o TOTAL), en orden y."""
    lines = {}
    for w in page.extract_words():
        lines.setdefault(round(w['top']), []).append(w)
    out = []
    for y in sorted(lines):
        ws = sorted(lines[y], key=lambda z: z['x0'])
        label = ' '.join(w['text'] for w in ws)
        if re.match(r'^\d+\.', ws[0]['text']) or label.replace(' ', '').startswith('TOTAL'):
            out.append((ws[0]['x0'], label))
    return out

def clean_header(raw):
    """Nombre limpio del clasificador por objeto para una columna."""
    r = re.sub(r'\s+', ' ', (raw or '').upper()).strip()
    if r == 'TOTAL': return 'TOTAL'
    if 'PERSONAL' in r: return 'Gastos en Personal'
    if 'CONSUMO' in r: return 'Bienes de Consumo'
    if 'SERVICIOS NO PERS' in r: return 'Servicios No Personales'
    if 'PREEXIST' in r: return 'Bienes de Uso — Bienes Preexistentes'
    if 'CONSTRUCC' in r: return 'Bienes de Uso — Construcciones'
    if 'MAQUIN' in r: return 'Bienes de Uso — Maquinaria y Equipo'
    if 'OTROS GASTOS' in r: return 'Otros Gastos'
    if r == 'OTROS': return 'Bienes de Uso — Otros'
    if 'CTES' in r: return 'Transferencias Corrientes'
    if 'CAPITAL' in r: return 'Transferencias de Capital'
    if 'ACTIVOS FINANC' in r: return 'Activos Financieros'
    if 'DEUDA' in r: return 'Servicio de la Deuda'
    return (raw or '').replace('\n', ' ')

def parse_consolidado(path):
    """(headers_limpios, filas) de la página CONSOLIDADO (índice 2)."""
    with pdfplumber.open(path) as pdf:
        page = pdf.pages[2]
        g = page.find_tables()[0].extract()
        indents = row_indents(page)
    tot_i = next(i for i, r in enumerate(g) if (r[0] or '').replace(' ', '').startswith('TOTAL'))
    ncol = max(len(r) for r in g)
    raw = [''] * ncol
    for r in g[:tot_i]:
        for j, c in enumerate(r):
            if c and c.strip():
                raw[j] = (raw[j] + ' ' + c.strip().replace('\n', ' ')).strip()
    headers = ['Finalidad / Función / Subfunción'] + \
              (['TOTAL'] + [clean_header(h) for h in raw[2:]] if ncol > 1 else [])
    data = g[tot_i:]
    if len(data) != len(indents):
        raise RuntimeError(f'{path}: find_tables={len(data)} vs words={len(indents)}')
    is_fin = lambda cell: (lambda o, n: o is not None and n and n.replace(' ', '').isupper())(*split_ord(cell))
    nf_x = [x0 for r, (x0, _) in zip(data, indents)
            if not (r[0] or '').replace(' ', '').startswith('TOTAL')
            and not is_fin(r[0] or '') and split_ord(r[0] or '')[0] is not None]
    cut = (min(nf_x) + max(nf_x)) / 2 if nf_x else None
    rows = []; cur_fin = cur_fun = None
    for r, (x0, _) in zip(data, indents):
        label = (r[0] or '').strip()
        vals = [clean_num(c) for c in r[1:]]
        if label.replace(' ', '').startswith('TOTAL'):
            rows.append({'code': '0', 'level': 'total', 'name': 'TOTAL', 'vals': vals}); continue
        ordn, name = split_ord(label)
        if ordn is None: continue
        if name.replace(' ', '').isupper():
            lvl = 'finalidad'; cur_fin = ordn; cur_fun = None; code = str(ordn)
        elif cut is None or x0 <= cut:
            lvl = 'funcion'; cur_fun = ordn; code = f'{cur_fin}.{ordn}'
        else:
            lvl = 'subfuncion'; code = f'{cur_fin}.{cur_fun}.{ordn}'
        rows.append({'code': code, 'level': lvl, 'name': name, 'vals': vals})
    return headers, rows

# --------------------------------------------------------------------------- #
# 3) DESCARGA + DATAFRAME (tidy)                                               #
# --------------------------------------------------------------------------- #
def download(year, url):
    os.makedirs(PDF_DIR, exist_ok=True)
    path = os.path.join(PDF_DIR, f"finalidad_{year}.pdf")
    if not os.path.exists(path):
        print(f"  descargando {year} ...")
        r = requests.get(url, timeout=180); r.raise_for_status()
        open(path, 'wb').write(r.content)
    return path

def build_dataframe(urls):
    """
    DataFrame largo: anio | codigo | nivel | nombre | objeto | valor
    (objeto == 'TOTAL' es el total de la fila; el resto, cada columna de objeto).
    Devuelve también los headers por año (para las matrices).
    """
    registros = []; headers_por_anio = {}
    for year in sorted(urls):
        path = download(year, urls[year])
        print(f"  parseando {year} ...")
        headers, rows = parse_consolidado(path)
        headers_por_anio[year] = headers
        objetos = headers[1:]  # TOTAL + columnas de objeto
        for rw in rows:
            for k, obj in enumerate(objetos):
                registros.append({
                    'anio': year, 'codigo': rw['code'], 'nivel': rw['level'],
                    'nombre': rw['name'], 'objeto': obj,
                    'valor': rw['vals'][k] if k < len(rw['vals']) else None,
                })
    return pd.DataFrame(registros), headers_por_anio

# --------------------------------------------------------------------------- #
# 4) EXCEL                                                                     #
# --------------------------------------------------------------------------- #
NAVY, BLUE, L1, L2, L3, GREY = "1F3864", "2E5496", "D9E1F2", "EDF1F9", "F5F8FC", "808080"
_thin = Side(style='thin', color="D0D0D0")
_bd = Border(left=_thin, right=_thin, top=_thin, bottom=_thin)
def _hd(c):
    c.font = Font(bold=True, color="FFFFFF"); c.fill = PatternFill("solid", fgColor=NAVY)
    c.alignment = Alignment(horizontal="center", vertical="center", wrap_text=True); c.border = _bd
def _key(c): return tuple(int(x) for x in c.split('.'))
def _depth(lvl): return 0 if lvl in ('total', 'finalidad') else (1 if lvl == 'funcion' else 2)

def to_excel(df, headers_por_anio, out_path):
    years = sorted(df['anio'].unique())
    wb = Workbook()

    # -- Índice --
    idx = wb.active; idx.title = "Índice"; idx.sheet_view.showGridLines = False
    idx["A1"] = "Provincia de Salta — Gasto por Finalidad y Función"
    idx["A1"].font = Font(bold=True, size=15, color=NAVY)
    idx["A2"] = "Ejecución acumulada a diciembre — Consolidado (Adm. Central + Org. Descentralizados)"
    idx["A2"].font = Font(italic=True, size=11, color=BLUE)
    idx["A3"] = "Fuente: https://presupuesto.salta.gob.ar/finalidad_funcion/ (PDF de diciembre, página «Consolidado»)."
    idx["A3"].font = Font(size=9, color=GREY)
    conten = [("Serie (total)", "Serie temporal: total ejecutado por finalidad/función/subfunción")]
    conten += [(f"Matriz {y}", f"Cuadro completo {y}: finalidad × objeto del gasto") for y in years]
    r = 6
    for name, desc in conten:
        c = idx.cell(row=r, column=1, value=name); c.hyperlink = f"#'{name}'!A1"
        c.font = Font(color="0563C1", underline="single", bold=True)
        idx.cell(row=r, column=2, value=desc).font = Font(size=10); r += 1
    r += 1
    idx.cell(row=r, column=1, value="Fuentes (PDF por año):").font = Font(bold=True, size=10, color=NAVY); r += 1
    for y in years:
        idx.cell(row=r, column=1, value=str(y))
        c = idx.cell(row=r, column=2, value=URLS[y]); c.hyperlink = URLS[y]
        c.font = Font(color="0563C1", underline="single", size=9); r += 1
    idx.column_dimensions['A'].width = 16; idx.column_dimensions['B'].width = 92

    # -- Serie (total) --
    tot = df[df['objeto'] == 'TOTAL']
    info = (tot.sort_values('nombre', key=lambda s: s.str.len())
               .drop_duplicates('codigo', keep='last').set_index('codigo'))
    codes = sorted(tot['codigo'].unique(), key=_key)
    wide = tot.pivot_table(index='codigo', columns='anio', values='valor', aggfunc='first').reindex(codes)
    s = wb.create_sheet("Serie (total)"); s.sheet_view.showGridLines = False
    s["A1"] = "Gasto por Finalidad y Función — Total ejecutado por año"
    s["A1"].font = Font(bold=True, size=14, color=NAVY)
    s["A2"] = "Ejecución acumulada a diciembre, en pesos corrientes. Consolidado."
    s["A2"].font = Font(italic=True, size=10, color=BLUE)
    H = 5
    for j, h in enumerate(["Código", "Finalidad / Función / Subfunción"] + [str(y) for y in years], 1):
        _hd(s.cell(row=H, column=j, value=h))
    rr = H + 1; ncols = 2 + len(years)
    for c in codes:
        lvl = info.at[c, 'nivel']; nm = info.at[c, 'nombre']
        s.cell(row=rr, column=1, value=("" if c == '0' else c))
        cell = s.cell(row=rr, column=2, value=("TOTAL GENERAL" if c == '0' else nm))
        cell.alignment = Alignment(indent=_depth(lvl))
        for k, y in enumerate(years):
            v = wide.at[c, y] if y in wide.columns else None
            v = None if pd.isna(v) else v
            cc = s.cell(row=rr, column=3 + k, value=v); cc.number_format = '#,##0'; cc.border = _bd
        s.cell(row=rr, column=1).border = _bd; s.cell(row=rr, column=2).border = _bd
        if lvl in ('total', 'finalidad'):
            for j in range(1, ncols + 1):
                x = s.cell(row=rr, column=j); x.font = Font(bold=True, color=NAVY); x.fill = PatternFill("solid", fgColor=L1)
        elif lvl == 'funcion':
            for j in range(1, ncols + 1): s.cell(row=rr, column=j).fill = PatternFill("solid", fgColor=L2)
            s.cell(row=rr, column=2).font = Font(bold=True, size=10)
        else:
            for j in range(1, ncols + 1):
                x = s.cell(row=rr, column=j); x.font = Font(size=10); x.fill = PatternFill("solid", fgColor=L3)
        rr += 1
    s.column_dimensions['A'].width = 9; s.column_dimensions['B'].width = 44
    for k in range(len(years)): s.column_dimensions[get_column_letter(3 + k)].width = 20
    s.freeze_panes = "C6"; s.auto_filter.ref = f"A{H}:{get_column_letter(2 + len(years))}{rr - 1}"

    # -- Matriz por año --
    for y in years:
        d = df[df['anio'] == y]
        headers = headers_por_anio[y]
        order = (d.drop_duplicates('codigo').assign(k=lambda t: t['codigo'].map(_key))
                   .sort_values('k'))
        ws = wb.create_sheet(f"Matriz {y}"); ws.sheet_view.showGridLines = False
        ws["A1"] = f"Gasto por Finalidad y Función × Objeto del Gasto — {y}"
        ws["A1"].font = Font(bold=True, size=13, color=NAVY)
        ws["A2"] = "Ejecución acumulada al 31.12 — Consolidado, en pesos corrientes. Reproduce el cuadro publicado."
        ws["A2"].font = Font(italic=True, size=9, color=BLUE)
        ws["A3"] = URLS[y]; ws["A3"].hyperlink = URLS[y]
        ws["A3"].font = Font(size=8, color="0563C1", underline="single")
        cols = ["Código"] + headers
        H = 5
        for j, h in enumerate(cols, 1): _hd(ws.cell(row=H, column=j, value=h))
        rr = H + 1; nc = len(cols)
        vpiv = d.pivot_table(index='codigo', columns='objeto', values='valor', aggfunc='first')
        for _, row in order.iterrows():
            c = row['codigo']; lvl = row['nivel']
            ws.cell(row=rr, column=1, value=("" if c == '0' else c))
            cell = ws.cell(row=rr, column=2, value=("TOTAL GENERAL" if c == '0' else row['nombre']))
            cell.alignment = Alignment(indent=_depth(lvl))
            for k, obj in enumerate(headers[1:]):     # objeto columns after the label
                v = vpiv.at[c, obj] if (c in vpiv.index and obj in vpiv.columns) else None
                v = None if pd.isna(v) else v
                cc = ws.cell(row=rr, column=3 + k, value=v); cc.number_format = '#,##0'; cc.border = _bd
            ws.cell(row=rr, column=1).border = _bd; ws.cell(row=rr, column=2).border = _bd
            if lvl in ('total', 'finalidad'):
                for j in range(1, nc + 1):
                    x = ws.cell(row=rr, column=j); x.font = Font(bold=True, color=NAVY, size=9); x.fill = PatternFill("solid", fgColor=L1)
            elif lvl == 'funcion':
                for j in range(1, nc + 1): ws.cell(row=rr, column=j).fill = PatternFill("solid", fgColor=L2)
                ws.cell(row=rr, column=2).font = Font(bold=True, size=9)
            else:
                for j in range(1, nc + 1): ws.cell(row=rr, column=j).font = Font(size=9)
            rr += 1
        ws.column_dimensions['A'].width = 8; ws.column_dimensions['B'].width = 34
        for k in range(len(headers) - 1): ws.column_dimensions[get_column_letter(3 + k)].width = 17
        ws.freeze_panes = "C6"; ws.auto_filter.ref = f"A{H}:{get_column_letter(nc)}{rr - 1}"

    wb.calculation.fullCalcOnLoad = True
    os.makedirs(os.path.dirname(out_path), exist_ok=True)
    wb.save(out_path)
    print("guardado:", out_path)

# --------------------------------------------------------------------------- #
# 5) VALIDACIÓN                                                                #
# --------------------------------------------------------------------------- #
def validar(df):
    print("\n== Validaciones ==")
    tot = df[df['objeto'] == 'TOTAL']
    for y in sorted(df['anio'].unique()):
        d = tot[tot['anio'] == y].set_index('codigo')['valor']
        g = d.get('0', 0)
        sfin = sum(v for c, v in d.items() if '.' not in c and c != '0')
        ok_tot = abs(g - sfin) < 1
        # hijos suman al padre (una comparación por nivel)
        bad = 0
        for c, v in d.items():
            if c in ('0',): continue
            hijos = [vv for cc, vv in d.items() if cc.startswith(c + '.') and cc.count('.') == c.count('.') + 1]
            if hijos and abs(sum(hijos) - v) > 1: bad += 1
        # fila = suma de objetos
        dy = df[(df['anio'] == y) & (df['objeto'] != 'TOTAL')]
        toty = df[(df['anio'] == y) & (df['objeto'] == 'TOTAL')].set_index('codigo')['valor']
        badrow = 0
        for c, sub in dy.groupby('codigo'):
            s = sub['valor'].dropna().sum()
            if c in toty and toty[c] is not None and abs(toty[c] - s) > 1: badrow += 1
        print(f"  {y}: total=Σfinalidades:{ok_tot}  nivel=Σhijos ok:{bad == 0}  fila=Σobjeto ok:{badrow == 0}")

# --------------------------------------------------------------------------- #
# 6) MAIN                                                                      #
# --------------------------------------------------------------------------- #
def main():
    try: sys.stdout.reconfigure(encoding='utf-8')
    except Exception: pass
    print("Construyendo DataFrame de finalidad y función...")
    df, headers_por_anio = build_dataframe(URLS)
    y0, y1 = df['anio'].min(), df['anio'].max()
    print(f"\nDataFrame: {len(df)} filas | {df['codigo'].nunique()} partidas | años {y0}-{y1}")
    df.to_csv(os.path.join(OUT_DIR, "finalidad_funcion_salta_tidy.csv"),
              index=False, encoding="utf-8-sig")
    to_excel(df, headers_por_anio,
             os.path.join(OUT_DIR, f"Ejecucion_Finalidad_Funcion_Salta_{y0}-{y1}.xlsx"))
    validar(df)

if __name__ == "__main__":
    main()
```

---

## Salidas que genera

| Archivo | Contenido |
|---|---|
| `finalidad_funcion_salta_tidy.csv` | DataFrame largo (`anio, codigo, nivel, nombre, objeto, valor`) — base para cualquier análisis. |
| `Ejecucion_Finalidad_Funcion_Salta_<y0>-<y1>.xlsx` | Índice + «Serie (total)» + una «Matriz AAAA» por año. |

El rango `<y0>-<y1>` sale solo del diccionario `URLS`: al agregar un año, el nombre del
archivo y las hojas se actualizan automáticamente.
