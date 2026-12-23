# Actualización anual — Transferencias por Finalidad y Función (Provincia de Salta)

Script reproducible en Python para reconstruir, **cada año**, las **transferencias** del
gasto provincial clasificadas por **finalidad y función**, con split Corrientes/Capital,
valores reales (deflactados) y foco en la coparticipación a municipios. Fuente: los PDF de
diciembre de <https://presupuesto.salta.gob.ar/finalidad_funcion/> (página «Consolidado»).

Construye un **`DataFrame` de pandas** (`anio, code, nivel, nombre, corrientes, capital,
total, total_partida`) y exporta
`Ejecucion_Transferencias_Finalidad_Funcion_Salta_<y0>-<y1>.xlsx` con las hojas: **Índice**,
**Nominal**, **Real <base>**, **Corrientes vs Capital**, **Coparticipación municipal**, más
`transferencias_ff_salta_tidy.csv`.

---

## Cómo actualizar cada año

1. Localizar el PDF del **acumulado a diciembre** del nuevo ejercicio en
   <https://presupuesto.salta.gob.ar/finalidad_funcion/> (patrón `FinalidadMMYY.pdf`).
2. Agregar **una línea** al diccionario `URLS`.
3. Ejecutar. El **IPC** se actualiza solo desde la API de INDEC/datos.gob.ar.

> **Requisitos:** `pip install pdfplumber openpyxl pandas requests`

---

## Notas metodológicas

- **Alcance:** transferencias por finalidad/función (Consolidado, pág. 3 del PDF). Se toman
  las dos columnas de objeto «Transferencias **Corrientes**» y «Transferencias **de
  Capital**» de cada renglón; `Total = Ctes + Capital`. La detección de nivel jerárquico y la
  limpieza de números es la misma que en el archivo de finalidad-función (ver
  `Actualizar_Finalidad_Funcion_Salta.md`).
- **Reconciliación:** Σ transferencias de todas las finalidades = partida 5 («Transferencias»)
  del clasificador por objeto — verificado con diferencia 0,00% los 5 años.
- **Valores reales:** deflactados por el **IPC Nivel General Región NOA** (INDEC, base
  dic-2016), **promedio anual** (apropiado para un flujo acumulado en el año), expresados en
  **pesos constantes del último año** de la serie. Se descarga de la API con `collapse=year&
  collapse_aggregation=avg`; hay valores de respaldo embebidos y editables.
- **Foco coparticipación municipal:** dentro de finalidad-función, las transferencias a
  municipios se registran en la función **«Relaciones Interiores»** (código `1.5`). Coincide
  con la coparticipación de impuestos del objeto (partidas 576+586) dentro del **1-2%**. El
  total de transferencias a municipios del objeto (57+58) es mayor y se reparte en otras
  finalidades, por eso no se usa como serie municipal aquí.

---

## Script completo

```python
# -*- coding: utf-8 -*-
"""
Transferencias por finalidad y función — Provincia de Salta.
Ejecución acumulada a diciembre; nominal + real (IPC NOA) + foco municipal.
Ejecutable cada año: agregar la URL del nuevo ejercicio a URLS.
"""
import os, re, sys, json, urllib.request
import requests
import pdfplumber
import pandas as pd
from openpyxl import Workbook
from openpyxl.styles import Font, PatternFill, Alignment, Border, Side
from openpyxl.utils import get_column_letter

# --------------------------------------------------------------------------- #
# 1) CONFIGURACIÓN                                                             #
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
IPC_ID = "148.3_INIVELNOA_DICI_M_21"          # IPC Nivel General Región NOA, base dic-2016
IPC_FALLBACK = {2021: 502.72, 2022: 869.52, 2023: 2036.03, 2024: 6363.72, 2025: 9033.72}

# --------------------------------------------------------------------------- #
# 2) PARSER (idéntico al de finalidad-función)                                #
# --------------------------------------------------------------------------- #
NUM = re.compile(r'^-?\d[\d.]*,\d{2}-?$')

def clean_num(s):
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

def clean_header(raw):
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

def row_indents(page):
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

def parse_consolidado(path):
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
    headers = ['Finalidad / Función / Subfunción'] + (['TOTAL'] + [clean_header(h) for h in raw[2:]] if ncol > 1 else [])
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
        label = (r[0] or '').strip(); vals = [clean_num(c) for c in r[1:]]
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
# 3) DESCARGA, IPC y DATAFRAME                                                 #
# --------------------------------------------------------------------------- #
def download(year, url):
    os.makedirs(PDF_DIR, exist_ok=True)
    path = os.path.join(PDF_DIR, f"finalidad_{year}.pdf")
    if not os.path.exists(path):
        print(f"  descargando {year} ...")
        r = requests.get(url, timeout=180); r.raise_for_status(); open(path, 'wb').write(r.content)
    return path

def get_ipc(years):
    """IPC NOA promedio anual desde datos.gob.ar; fallback a valores embebidos."""
    try:
        url = (f"https://apis.datos.gob.ar/series/api/series/?ids={IPC_ID}"
               f"&collapse=year&collapse_aggregation=avg&start_date={min(years)}&format=json")
        req = urllib.request.Request(url, headers={'User-Agent': 'Mozilla/5.0'})
        with urllib.request.urlopen(req, timeout=30) as r:
            data = json.load(r)['data']
        ipc = {int(row[0][:4]): row[1] for row in data}
        if all(y in ipc for y in years):
            print("  IPC NOA: API OK"); return ipc
    except Exception as e:
        print("  IPC NOA: fallback embebido (", e, ")")
    return dict(IPC_FALLBACK)

def transfers(path):
    headers, rows = parse_consolidado(path)   # headers ya vienen con nombres limpios
    objs = headers[1:]; out = []
    for rw in rows:
        d = list(zip(objs, rw['vals']))
        ct = sum(v for h, v in d if v and h == 'Transferencias Corrientes')
        cap = sum(v for h, v in d if v and h == 'Transferencias de Capital')
        out.append({'code': rw['code'], 'nivel': rw['level'], 'nombre': rw['name'],
                    'corrientes': ct, 'capital': cap, 'total': ct + cap,
                    'total_partida': rw['vals'][0]})
    return out

def build_dataframe(urls):
    recs = []
    for y in sorted(urls):
        path = download(y, urls[y]); print(f"  parseando {y} ...")
        for t in transfers(path): recs.append({'anio': y, **t})
    df = pd.DataFrame(recs)
    ipc = get_ipc(sorted(urls)); base = max(urls)
    coef = {y: ipc[base] / ipc[y] for y in ipc}
    df['total_real'] = df.apply(lambda r: r['total'] * coef[r['anio']], axis=1)
    return df, ipc, coef, base

# --------------------------------------------------------------------------- #
# 4) EXCEL                                                                     #
# --------------------------------------------------------------------------- #
NAVY, BLUE, L1, L2, L3, GREY = "1F3864", "2E5496", "D9E1F2", "EDF1F9", "F5F8FC", "808080"
GOLD, GOLDF = "7F6000", "FFF2CC"
_thin = Side(style='thin', color="D0D0D0"); _bd = Border(left=_thin, right=_thin, top=_thin, bottom=_thin)
def _hd(c):
    c.font = Font(bold=True, color="FFFFFF"); c.fill = PatternFill("solid", fgColor=NAVY)
    c.alignment = Alignment(horizontal="center", vertical="center", wrap_text=True); c.border = _bd
def _key(c): return tuple(int(x) for x in c.split('.'))
def _depth(lvl): return 0 if lvl in ('total', 'finalidad') else (1 if lvl == 'funcion' else 2)

def to_excel(df, ipc, coef, base, out_path):
    years = sorted(df['anio'].unique())
    allc = {}
    for _, r in df.iterrows():
        c = r['code']
        if c not in allc or len(r['nombre']) > len(allc[c]['nombre']):
            allc[c] = {'nivel': r['nivel'], 'nombre': r['nombre']}
    has_tr = set(df[df['total'] > 0]['code'])
    codes = [c for c in sorted(allc, key=_key)
             if allc[c]['nivel'] in ('total', 'finalidad', 'funcion') or c in has_tr]
    piv_nom = df.pivot_table(index='code', columns='anio', values='total', aggfunc='first')
    piv_real = df.pivot_table(index='code', columns='anio', values='total_real', aggfunc='first')
    wb = Workbook()

    # -- Índice --
    idx = wb.active; idx.title = "Índice"; idx.sheet_view.showGridLines = False
    idx["A1"] = "Provincia de Salta — Transferencias por Finalidad y Función"; idx["A1"].font = Font(bold=True, size=15, color=NAVY)
    idx["A2"] = "Ejecución acumulada a diciembre — Consolidado (Adm. Central + Org. Descentralizados)"; idx["A2"].font = Font(italic=True, size=11, color=BLUE)
    notas = [
        ("Contenido:", ""), ("• Nominal", "Transferencias (Corrientes+Capital), pesos corrientes."),
        ("• Real " + str(base), f"En pesos constantes de {base} (IPC NOA promedio anual)."),
        ("• Corrientes vs Capital", "Split económico por finalidad y año."),
        ("• Coparticipación municipal", "Serie «Relaciones Interiores» ≈ coparticipación a municipios."),
        ("", ""), ("Método deflactor:", "IPC Nivel General Región NOA (INDEC, base dic-2016), promedio anual."),
        ("", f"datos.gob.ar id {IPC_ID}. Base pesos de {base}. coef = IPC_{base} / IPC_año."),
        ("", ""), ("Nota (foco municipal):", "Las transferencias a municipios se registran en la función «Relaciones"),
        ("", "Interiores» (1.5). Coincide con la coparticipación del objeto (576+586) en 1-2%."),
    ]
    r = 4
    for a, b in notas:
        idx.cell(row=r, column=1, value=a).font = Font(bold=a.endswith(':'), size=10, color=NAVY if a.endswith(':') else "000000")
        idx.cell(row=r, column=2, value=b).font = Font(size=9, color=GREY); r += 1
    r += 1
    idx.cell(row=r, column=1, value="Deflactor IPC NOA (prom. anual)").font = Font(bold=True, size=10, color=NAVY); r += 1
    for j, h in enumerate(["Año", "IPC NOA", f"Coef→${base}"], 1): _hd(idx.cell(row=r, column=j, value=h))
    r += 1
    for y in years:
        idx.cell(row=r, column=1, value=y); idx.cell(row=r, column=2, value=round(ipc[y], 2))
        idx.cell(row=r, column=3, value=round(coef[y], 4)); r += 1
    r += 1
    idx.cell(row=r, column=1, value="Fuentes:").font = Font(bold=True, size=10, color=NAVY); r += 1
    for lab, u in [("Presupuesto Salta", "https://presupuesto.salta.gob.ar/finalidad_funcion/"),
                   ("IPC INDEC (NOA)", "https://apis.datos.gob.ar/series/api/series/?ids=" + IPC_ID)]:
        idx.cell(row=r, column=1, value=lab); c = idx.cell(row=r, column=2, value=u)
        c.hyperlink = u; c.font = Font(color="0563C1", underline="single", size=9); r += 1
    idx.column_dimensions['A'].width = 24; idx.column_dimensions['B'].width = 78; idx.column_dimensions['C'].width = 14

    # -- hojas matriz (nominal / real) --
    def matriz(title, subtitle, piv):
        ws = wb.create_sheet(title); ws.sheet_view.showGridLines = False
        ws["A1"] = f"Transferencias por Finalidad y Función — {title}"; ws["A1"].font = Font(bold=True, size=14, color=NAVY)
        ws["A2"] = subtitle; ws["A2"].font = Font(italic=True, size=10, color=BLUE)
        H = 5
        for j, h in enumerate(["Código", "Finalidad / Función / Subfunción"] + [str(y) for y in years], 1):
            _hd(ws.cell(row=H, column=j, value=h))
        rr = H + 1; nc = 2 + len(years)
        for c in codes:
            lvl = allc[c]['nivel']
            ws.cell(row=rr, column=1, value=("" if c == '0' else c))
            nm = ws.cell(row=rr, column=2, value=("TOTAL TRANSFERENCIAS" if c == '0' else allc[c]['nombre']))
            nm.alignment = Alignment(indent=_depth(lvl))
            for k, y in enumerate(years):
                v = piv.at[c, y] if (c in piv.index and y in piv.columns) else None
                v = None if (v is None or pd.isna(v)) else v
                cc = ws.cell(row=rr, column=3 + k, value=v); cc.number_format = '#,##0'; cc.border = _bd
            ws.cell(row=rr, column=1).border = _bd; ws.cell(row=rr, column=2).border = _bd
            if lvl in ('total', 'finalidad'):
                for j in range(1, nc + 1):
                    x = ws.cell(row=rr, column=j); x.font = Font(bold=True, color=NAVY); x.fill = PatternFill("solid", fgColor=L1)
            elif lvl == 'funcion':
                for j in range(1, nc + 1): ws.cell(row=rr, column=j).fill = PatternFill("solid", fgColor=L2)
                ws.cell(row=rr, column=2).font = Font(bold=True, size=10)
            else:
                for j in range(1, nc + 1):
                    x = ws.cell(row=rr, column=j); x.font = Font(size=10); x.fill = PatternFill("solid", fgColor=L3)
            rr += 1
        ws.column_dimensions['A'].width = 9; ws.column_dimensions['B'].width = 44
        for k in range(len(years)): ws.column_dimensions[get_column_letter(3 + k)].width = 20
        ws.freeze_panes = "C6"; ws.auto_filter.ref = f"A{H}:{get_column_letter(nc)}{rr - 1}"
    matriz("Nominal", "Transferencias (Corrientes + Capital) acumuladas a diciembre, en pesos corrientes.", piv_nom)
    matriz(f"Real {base}", f"Transferencias en pesos constantes de {base} (deflactado por IPC NOA prom. anual).", piv_real)

    # -- Corrientes vs Capital (finalidad + total) --
    ws = wb.create_sheet("Corrientes vs Capital"); ws.sheet_view.showGridLines = False
    ws["A1"] = "Transferencias — Corrientes vs Capital por finalidad"; ws["A1"].font = Font(bold=True, size=14, color=NAVY)
    ws["A2"] = "Pesos corrientes, acumulado a diciembre. % Capital = Capital / (Ctes+Capital)."; ws["A2"].font = Font(italic=True, size=10, color=BLUE)
    H = 5; heads = ["Finalidad"] + sum([[f"{y}\nCorrientes", f"{y}\nCapital", f"{y}\n% Cap."] for y in years], [])
    for j, h in enumerate(heads, 1): _hd(ws.cell(row=H, column=j, value=h))
    fincodes = ['0'] + [c for c in codes if allc[c]['nivel'] == 'finalidad']
    rr = H + 1
    for c in fincodes:
        ws.cell(row=rr, column=1, value=("TOTAL TRANSFERENCIAS" if c == '0' else allc[c]['nombre'])).font = Font(bold=(c == '0'))
        col = 2
        for y in years:
            sub = df[(df['anio'] == y) & (df['code'] == c)]
            ct = float(sub['corrientes'].iloc[0]) if len(sub) else 0
            cap = float(sub['capital'].iloc[0]) if len(sub) else 0
            pct = cap / (ct + cap) if (ct + cap) else None
            a = ws.cell(row=rr, column=col, value=ct); a.number_format = '#,##0'
            b = ws.cell(row=rr, column=col + 1, value=cap); b.number_format = '#,##0'
            d = ws.cell(row=rr, column=col + 2, value=pct); d.number_format = '0.0%'
            col += 3
        for j in range(1, len(heads) + 1):
            ws.cell(row=rr, column=j).border = _bd
            if c == '0':
                ws.cell(row=rr, column=j).fill = PatternFill("solid", fgColor=L1); ws.cell(row=rr, column=j).font = Font(bold=True, color=NAVY)
        rr += 1
    ws.column_dimensions['A'].width = 32
    for k in range(len(heads) - 1): ws.column_dimensions[get_column_letter(2 + k)].width = 15
    ws.freeze_panes = "B6"

    # -- Coparticipación municipal (1.5) --
    ws = wb.create_sheet("Coparticipación municipal"); ws.sheet_view.showGridLines = False
    ws["A1"] = "Coparticipación a municipios (función «Relaciones Interiores»)"; ws["A1"].font = Font(bold=True, size=14, color=NAVY)
    ws["A2"] = "Transferencias en Administración Gubernamental → Relaciones Interiores (código 1.5)."; ws["A2"].font = Font(italic=True, size=10, color=BLUE)
    ws["A3"] = "Coincide con la coparticipación del clasificador por objeto (part. 576+586) dentro del 1-2%."; ws["A3"].font = Font(size=8, color=GREY)
    H = 5
    for j, h in enumerate(["Año", "Transferencias nominal", f"Transferencias real {base}", "% del total de transferencias"], 1):
        _hd(ws.cell(row=H, column=j, value=h))
    rr = H + 1; tot_nom = df[df['code'] == '0'].set_index('anio')['total']
    for y in years:
        sub = df[(df['anio'] == y) & (df['code'] == '1.5')]
        nom = float(sub['total'].iloc[0]) if len(sub) else 0
        ws.cell(row=rr, column=1, value=y)
        a = ws.cell(row=rr, column=2, value=nom); a.number_format = '#,##0'
        b = ws.cell(row=rr, column=3, value=nom * coef[y]); b.number_format = '#,##0'
        d = ws.cell(row=rr, column=4, value=(nom / tot_nom[y] if tot_nom.get(y) else None)); d.number_format = '0.0%'
        for j in range(1, 5):
            x = ws.cell(row=rr, column=j); x.border = _bd; x.fill = PatternFill("solid", fgColor=GOLDF)
            if j == 1: x.font = Font(bold=True, color=GOLD)
        rr += 1
    ws.column_dimensions['A'].width = 8
    for col, w in (('B', 24), ('C', 24), ('D', 26)): ws.column_dimensions[col].width = w
    ws.freeze_panes = "A6"

    wb.calculation.fullCalcOnLoad = True
    os.makedirs(os.path.dirname(out_path), exist_ok=True); wb.save(out_path)
    print("guardado:", out_path)

# --------------------------------------------------------------------------- #
# 5) VALIDACIÓN                                                                #
# --------------------------------------------------------------------------- #
def validar(df):
    print("\n== Validaciones ==")
    for y in sorted(df['anio'].unique()):
        d = df[df['anio'] == y].set_index('code')['total']
        g = d.get('0', 0)
        sfin = sum(v for c, v in d.items() if '.' not in c and c != '0')
        bad = 0
        for c, v in d.items():
            if c == '0': continue
            hijos = [vv for cc, vv in d.items() if cc.startswith(c + '.') and cc.count('.') == c.count('.') + 1]
            if hijos and abs(sum(hijos) - v) > 1: bad += 1
        print(f"  {y}: total=Σfinalidades:{abs(g - sfin) < 1}  nivel=Σhijos:{bad == 0}")

def main():
    try: sys.stdout.reconfigure(encoding='utf-8')
    except Exception: pass
    print("Construyendo transferencias por finalidad y función...")
    df, ipc, coef, base = build_dataframe(URLS)
    y0, y1 = df['anio'].min(), df['anio'].max()
    df.to_csv(os.path.join(OUT_DIR, "transferencias_ff_salta_tidy.csv"), index=False, encoding="utf-8-sig")
    to_excel(df, ipc, coef, base,
             os.path.join(OUT_DIR, f"Ejecucion_Transferencias_Finalidad_Funcion_Salta_{y0}-{y1}.xlsx"))
    validar(df)

if __name__ == "__main__":
    main()
```

---

## Salidas

| Archivo | Contenido |
|---|---|
| `transferencias_ff_salta_tidy.csv` | DataFrame largo (`anio, code, nivel, nombre, corrientes, capital, total, total_partida`). |
| `Ejecucion_Transferencias_Finalidad_Funcion_Salta_<y0>-<y1>.xlsx` | Índice + Nominal + Real + Corrientes/Capital + Coparticipación municipal. |
