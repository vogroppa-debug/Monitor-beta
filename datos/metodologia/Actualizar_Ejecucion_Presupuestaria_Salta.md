# Actualización anual — Ejecución presupuestaria por objeto del gasto (Provincia de Salta)

Script reproducible en Python para reconstruir, **cada año**, la matriz de ejecución
presupuestaria por objeto del gasto de la Provincia de Salta a partir de los PDF
publicados en <https://presupuesto.salta.gob.ar/gastos_por_objeto/>.

Construye un **`DataFrame` de pandas** (formato largo/*tidy*) con, para cada ítem del
clasificador por objeto y año:

- **Crédito Definitivo** (= Crédito Original + Modificaciones; rotulado «Crédito Vigente» en 2021‑2022).
- **Ejecución final** (= «Compromisos Contraídos» = «Compromisos en Orden de Pago» en 2023‑2025; = «Ejecutado» en 2021‑2022).

y a partir de ese DataFrame exporta los dos Excel en formato matriz (ítems × años):

- `Ejecucion_Presupuestaria_Objeto_Gasto_Salta_<desde>-<hasta>.xlsx` (crédito definitivo)
- `Ejecucion_Compromisos_Objeto_Gasto_Salta_<desde>-<hasta>.xlsx` (ejecución final)

---

## Cómo actualizar cada año

1. Entrar a <https://presupuesto.salta.gob.ar/gastos_por_objeto/> y localizar el **PDF
   consolidado de diciembre** del nuevo ejercicio (Administración Central + Organismos
   Descentralizados, acumulado a diciembre).
2. Copiar su URL y agregar **una sola línea** al diccionario `URLS` de abajo, p. ej.:
   ```python
   2026: "https://presupuesto.salta.gob.ar/wp-content/uploads/2027/07/Gastos1226.pdf",
   ```
3. Ejecutar el script. Descarga los PDF que falten, reparsea todo y regenera los dos Excel.

> **Requisitos:** `pip install pdfplumber openpyxl pandas requests`

---

## Notas metodológicas (por qué el parser calibra por coordenadas)

- Los importes están en **formato argentino**: `.` separa miles, `,` los decimales y un
  `-` final indica negativo (p. ej. `28.786.588,00-`).
- Los números vienen **alineados a la derecha**, así que la coordenada estable para
  identificar una columna es `x1` (borde derecho), no `x0`.
- **Los PDF de 2021‑2022 tienen otro layout y otros rótulos** que los de 2023‑2025. Para
  no depender de posiciones fijas ni del texto del encabezado, el parser **se calibra con
  la fila del código `1`** (Gastos en Personal), que siempre está completa: toma el `x1`
  de su *n*-ésima columna numérica y luego lee esa misma banda en todas las filas.
  - `col_idx=2` → 3ª columna numérica = **Crédito Definitivo / Vigente**.
  - `col_idx=3` → 4ª columna numérica = **Ejecución final** (Ejecutado / Compromisos).
- El **código** (1 dígito = partida principal, 2 = parcial, 3 = subparcial) es el
  identificador único. Los **conceptos vienen truncados desde el propio PDF** (p. ej. los
  códigos 51 y 52 comparten prefijo); se conserva el texto más largo hallado entre años.
- Ordenamiento jerárquico: `key = tuple(int(d) for d in codigo)` ⇒ `"4" < "41" < "42" < "5"`.

---

## Script completo

```python
# -*- coding: utf-8 -*-
"""
Ejecución presupuestaria por objeto del gasto — Provincia de Salta.
Reconstruye la serie desde los PDF de diciembre y arma un DataFrame + dos Excel.
Ejecutable cada año: basta agregar la URL del nuevo ejercicio a URLS.
"""
import os
import re
import sys
import requests
import pdfplumber
import pandas as pd
from openpyxl import Workbook
from openpyxl.styles import Font, PatternFill, Alignment, Border, Side
from openpyxl.utils import get_column_letter

# ----------------------------------------------------------------------------- #
# 1) CONFIGURACIÓN — agregar aquí la URL del PDF de diciembre de cada año nuevo  #
# ----------------------------------------------------------------------------- #
URLS = {
    2021: "https://presupuesto.salta.gob.ar/wp-content/uploads/2022/10/Gastos1221.pdf",
    2022: "https://presupuesto.salta.gob.ar/wp-content/uploads/2023/09/Gastos1222.pdf",
    2023: "https://presupuesto.salta.gob.ar/wp-content/uploads/2024/07/Gastos1223.pdf",
    2024: "https://presupuesto.salta.gob.ar/wp-content/uploads/2025/09/Gastos-por-Objeto-Consolidado-12-2024.pdf",
    2025: "https://presupuesto.salta.gob.ar/wp-content/uploads/2026/07/Gastos1225.pdf",
    # 2026: "https://presupuesto.salta.gob.ar/wp-content/uploads/2027/07/GastosXXXX.pdf",
}

PDF_DIR = "pdfs"                                        # carpeta de descarga (cache)
OUT_DIR = os.path.dirname(os.path.abspath(__file__))   # carpeta del script: datos-drive/

# ----------------------------------------------------------------------------- #
# 2) PARSER DE PDF                                                               #
# ----------------------------------------------------------------------------- #
NUM = re.compile(r'^\d[\d.]*,\d{2}-?$')                 # 1.234.567,89  /  ...,89-
CODE = re.compile(r'^\d{1,3}$')                         # 1, 2, 41, 421, ...

def parse_num(s):
    """Convierte un importe en formato AR a float (negativo si termina en '-')."""
    s = s.strip()
    if not s:
        return None
    neg = s.endswith('-')
    s = s.rstrip('-').strip().replace('.', '').replace(',', '.')
    try:
        v = float(s)
    except ValueError:
        return None
    return -v if neg else v

def _rows(page):
    """Agrupa las palabras de la página en renglones (por coordenada y)."""
    lines = {}
    for w in page.extract_words():
        lines.setdefault(round(w['top']), []).append(w)
    for y in sorted(lines):
        yield sorted(lines[y], key=lambda z: z['x0'])

def parse_pdf(path, col_idx):
    """
    Devuelve {codigo: {'concepto': str, 'val': float|None}} para la columna col_idx.
      col_idx=2 -> Crédito Definitivo/Vigente ; col_idx=3 -> Ejecución final.
    Calibra la banda x de la columna usando la fila del código '1'.
    """
    rows = {}
    with pdfplumber.open(path) as pdf:
        ref = firstnum = None
        # -- calibración: primera fila cuyo primer token sea '1' pegado al margen --
        for page in pdf.pages:
            for ws in _rows(page):
                if ws and ws[0]['text'].strip() == '1' and ws[0]['x0'] < 45:
                    nums = [w for w in ws if NUM.match(w['text'])]
                    if len(nums) > col_idx:
                        ref = nums[col_idx]['x1']          # borde derecho de la columna
                        firstnum = nums[0]['x0']           # inicio de la 1ª cifra
                        break
            if ref:
                break
        if ref is None:
            raise RuntimeError('no se pudo calibrar la columna en ' + path)

        lo, hi = ref - 20, ref + 18                        # banda x de la columna
        chi = firstnum - 4                                 # fin de la zona de concepto
        # -- lectura de todas las filas de ítem --
        for page in pdf.pages:
            for ws in _rows(page):
                if not ws:
                    continue
                code = ws[0]['text'].strip()
                if not CODE.match(code) or ws[0]['x0'] > 45:
                    continue
                concepto = ' '.join(
                    w['text'] for w in ws
                    if 50 <= w['x0'] < chi and not NUM.match(w['text'])
                ).strip()
                val = None
                for w in ws:
                    if lo <= w['x1'] <= hi and NUM.match(w['text']):
                        val = parse_num(w['text'])
                        break
                if code in rows:                            # code repetido: completar si faltaba
                    if rows[code]['val'] is None and val is not None:
                        rows[code]['val'] = val
                    continue
                rows[code] = {'concepto': concepto, 'val': val}
    return rows

# ----------------------------------------------------------------------------- #
# 3) DESCARGA (con cache local)                                                  #
# ----------------------------------------------------------------------------- #
def download(year, url):
    os.makedirs(PDF_DIR, exist_ok=True)
    path = os.path.join(PDF_DIR, f"gastos_{year}.pdf")
    if not os.path.exists(path):
        print(f"  descargando {year} ...")
        r = requests.get(url, timeout=120)
        r.raise_for_status()
        with open(path, "wb") as f:
            f.write(r.content)
    return path

# ----------------------------------------------------------------------------- #
# 4) CONSTRUCCIÓN DEL DATAFRAME (formato largo / tidy)                           #
# ----------------------------------------------------------------------------- #
def build_dataframe(urls):
    """
    DataFrame con columnas:
      anio | codigo | nivel | concepto | definitivo | ejecucion
    Una fila por (año, código).
    """
    registros = []
    for year in sorted(urls):
        path = download(year, urls[year])
        print(f"  parseando {year} ...")
        defin = parse_pdf(path, col_idx=2)                 # crédito definitivo
        ejec = parse_pdf(path, col_idx=3)                  # ejecución final
        for code in sorted(set(defin) | set(ejec), key=lambda c: tuple(int(d) for d in c)):
            concepto = (defin.get(code, {}).get('concepto')
                        or ejec.get(code, {}).get('concepto') or '')
            registros.append({
                'anio': year,
                'codigo': code,
                'nivel': len(code),                        # 1=principal, 2=parcial, 3=subparcial
                'concepto': concepto,
                'definitivo': defin.get(code, {}).get('val'),
                'ejecucion': ejec.get(code, {}).get('val'),
            })
    df = pd.DataFrame(registros)
    # concepto único por código = el texto más largo hallado (evita truncados menores)
    mejor = (df.assign(_l=df['concepto'].str.len())
               .sort_values('_l')
               .drop_duplicates('codigo', keep='last')
               .set_index('codigo')['concepto'])
    df['concepto'] = df['codigo'].map(mejor)
    return df

# ----------------------------------------------------------------------------- #
# 5) EXPORTACIÓN A EXCEL (matriz ítems × años, con estilo por nivel)            #
# ----------------------------------------------------------------------------- #
NAVY, BLUE, L1, L2, GREY = "1F3864", "2E5496", "D9E1F2", "EDF1F9", "808080"
_thin = Side(style='thin', color="D0D0D0")
_border = Border(left=_thin, right=_thin, top=_thin, bottom=_thin)

def pivot(df, valor):
    """Matriz código × año para la columna de valor indicada (definitivo|ejecucion)."""
    key = lambda c: tuple(int(d) for d in c)
    codes = sorted(df['codigo'].unique(), key=key)
    wide = (df.pivot(index='codigo', columns='anio', values=valor)
              .reindex(codes))
    concepto = df.drop_duplicates('codigo').set_index('codigo')['concepto']
    return wide, concepto

def to_excel(df, valor, out_path, titulo, subtitulo, fuente):
    wide, concepto = pivot(df, valor)
    years = list(wide.columns)
    presente = df.pivot(index='codigo', columns='anio', values='concepto').reindex(wide.index)

    wb = Workbook(); ws = wb.active; ws.title = "Por objeto del gasto"
    ws.sheet_view.showGridLines = False
    ws["A1"] = titulo
    ws["A1"].font = Font(name="Calibri", bold=True, size=14, color=NAVY)
    ws["A2"] = subtitulo
    ws["A2"].font = Font(name="Calibri", italic=True, size=10, color=BLUE)
    ws["A3"] = fuente
    ws["A3"].font = Font(name="Calibri", size=8, color=GREY)

    HROW = 5
    for j, h in enumerate(["Código", "Concepto"] + [str(y) for y in years], 1):
        c = ws.cell(row=HROW, column=j, value=h)
        c.font = Font(name="Calibri", bold=True, color="FFFFFF")
        c.fill = PatternFill("solid", fgColor=NAVY)
        c.alignment = Alignment(horizontal="center", vertical="center")
        c.border = _border

    r = HROW + 1
    for code in wide.index:
        lvl = len(code)
        ws.cell(row=r, column=1, value=code)
        ws.cell(row=r, column=2, value=concepto[code]).alignment = Alignment(indent=(lvl - 1) * 2)
        for k, y in enumerate(years):
            v = wide.at[code, y]
            # presente en el PDF pero neteado a cero -> 0 ; ausente -> celda vacía
            if pd.isna(v) and pd.notna(presente.at[code, y]):
                v = 0
            v = None if pd.isna(v) else v
            cell = ws.cell(row=r, column=3 + k, value=v)
            cell.number_format = '#,##0'
            cell.border = _border
        ws.cell(row=r, column=1).border = _border
        ws.cell(row=r, column=2).border = _border
        if lvl == 1:
            for j in range(1, 3 + len(years)):
                cc = ws.cell(row=r, column=j)
                cc.font = Font(name="Calibri", bold=True, color=NAVY)
                cc.fill = PatternFill("solid", fgColor=L1)
        elif lvl == 2:
            for j in range(1, 3 + len(years)):
                ws.cell(row=r, column=j).fill = PatternFill("solid", fgColor=L2)
            ws.cell(row=r, column=2).font = Font(name="Calibri", bold=True, size=10)
        else:
            for j in range(1, 3 + len(years)):
                ws.cell(row=r, column=j).font = Font(name="Calibri", size=10)
        r += 1

    ws.column_dimensions['A'].width = 9
    ws.column_dimensions['B'].width = 42
    for k in range(len(years)):
        ws.column_dimensions[get_column_letter(3 + k)].width = 18
    ws.freeze_panes = "C6"
    ws.auto_filter.ref = f"A{HROW}:{get_column_letter(2 + len(years))}{r - 1}"
    wb.calculation.fullCalcOnLoad = True
    os.makedirs(os.path.dirname(out_path), exist_ok=True)
    wb.save(out_path)
    print("guardado:", out_path)

# ----------------------------------------------------------------------------- #
# 6) VALIDACIONES                                                                #
# ----------------------------------------------------------------------------- #
def validar(df):
    print("\n== Validaciones ==")
    # a) ejecución <= definitivo
    viol = df[(df['definitivo'].notna()) & (df['ejecucion'].notna())
              & (df['ejecucion'] > df['definitivo'] + 1)]
    print(f"  ejecución > definitivo: {len(viol)} casos (esperado 0)")
    # b) los hijos suman al padre (nivel 1 vs suma de sus parciales) por año
    for year in sorted(df['anio'].unique()):
        d = df[df['anio'] == year]
        for col in ('definitivo', 'ejecucion'):
            principales = d[d['nivel'] == 1]
            for _, p in principales.iterrows():
                hijos = d[(d['nivel'] == 2) & (d['codigo'].str.startswith(p['codigo']))]
                if not hijos.empty and pd.notna(p[col]):
                    dif = abs(hijos[col].sum() - p[col])
                    if dif > 1:
                        print(f"  [{year}] {col} código {p['codigo']}: "
                              f"suma hijos difiere en {dif:,.0f}")
    print("  (sin líneas arriba = todo cuadra)")

# ----------------------------------------------------------------------------- #
# 7) MAIN                                                                        #
# ----------------------------------------------------------------------------- #
def main():
    try:
        sys.stdout.reconfigure(encoding='utf-8')           # tildes correctas en consola
    except Exception:
        pass
    print("Construyendo DataFrame de ejecución presupuestaria...")
    df = build_dataframe(URLS)
    print(f"\nDataFrame: {len(df)} filas (año×código), "
          f"{df['codigo'].nunique()} ítems, años {df['anio'].min()}-{df['anio'].max()}")

    # opcional: guardar el DataFrame crudo para otros análisis
    df.to_csv(os.path.join(OUT_DIR, "ejecucion_presupuestaria_salta_tidy.csv"),
              index=False, encoding="utf-8-sig")

    y0, y1 = df['anio'].min(), df['anio'].max()
    to_excel(
        df, 'definitivo',
        os.path.join(OUT_DIR, f"Ejecucion_Presupuestaria_Objeto_Gasto_Salta_{y0}-{y1}.xlsx"),
        "Provincia de Salta — Ejecución presupuestaria por objeto del gasto",
        "Consolidado Administración Central y Organismos Descentralizados — Monto Definitivo "
        "(Crédito Vigente) acumulado a diciembre de cada año, en pesos corrientes",
        "Fuente: https://presupuesto.salta.gob.ar/gastos_por_objeto/ (PDF de diciembre). "
        "2021-2022 la columna se rotula «Crédito Vigente»; 2023-2025 «Monto Definitivo» "
        "(ambos = Crédito Original + Modificaciones).",
    )
    to_excel(
        df, 'ejecucion',
        os.path.join(OUT_DIR, f"Ejecucion_Compromisos_Objeto_Gasto_Salta_{y0}-{y1}.xlsx"),
        "Provincia de Salta — Ejecución presupuestaria por objeto del gasto (ejecución final)",
        "Consolidado Administración Central y Organismos Descentralizados — Compromisos "
        "contraídos / en órdenes de pago (ejecución final) acumulados a diciembre, en pesos corrientes",
        "Fuente: https://presupuesto.salta.gob.ar/gastos_por_objeto/ (PDF de diciembre). "
        "Columna tomada: «Ejecutado» (2021-2022) = «Compromisos Contraídos» = "
        "«Compromisos en Orden de Pago» (2023-2025; idénticas en la fuente).",
    )
    validar(df)

if __name__ == "__main__":
    main()
```

---

## Salidas que genera

| Archivo | Contenido |
|---|---|
| `ejecucion_presupuestaria_salta_tidy.csv` | DataFrame largo (una fila por año×código, con `definitivo` y `ejecucion`) — base para cualquier análisis posterior. |
| `Ejecucion_Presupuestaria_Objeto_Gasto_Salta_<y0>-<y1>.xlsx` | Matriz ítems × años del **crédito definitivo**. |
| `Ejecucion_Compromisos_Objeto_Gasto_Salta_<y0>-<y1>.xlsx` | Matriz ítems × años de la **ejecución final**. |

El rango de años (`<y0>-<y1>`) sale automáticamente del diccionario `URLS`, así que al
agregar un año los nombres de archivo se actualizan solos.
