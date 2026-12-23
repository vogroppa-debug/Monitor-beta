# Actualización — Estadísticas vitivinícolas (INV) para Salta, desde 2018

Script reproducible en Python que arma `.csv` + DataFrames de pandas con estadísticas del
**Instituto Nacional de Vitivinicultura** (INV), de los informes anuales de **Cosecha y
Elaboración, Mercado Interno, Mercado Externo e Importaciones**, para **Salta**, desde 2018.
Fuente: los PDF de <https://www.argentina.gob.ar/inv/vinos/estadisticas> (subpáginas `/anuarios`).

## Cobertura geográfica (verificada)
Cada informe se toma al **máximo nivel disponible** para Salta:

| Categoría | Nivel | Detalle |
|---|---|---|
| **Cosecha y Elaboración** | **departamento** | Cachi, Cafayate, La Viña*, Molinos, San Carlos (*hasta 2022) |
| **Mercado Interno** | **departamento** | despacho por departamento de origen (hl) |
| **Mercado Externo** | **provincia** | exportaciones de Salta (no hay apertura por departamento) |
| **Importaciones** | **país** | total nacional (los informes no discriminan Salta) |

Métricas (totales, sin abrir por variedad/tipo):
- cosecha_elaboracion → `produccion_uva` (quintales) y `elaboracion_total` (hectólitros).
- mercado_interno → `despacho_mercado_interno` (hectólitros).
- mercado_externo → `export_volumen` (hl) y `export_valor_fob` (miles US$).
- importaciones → `import_volumen` (hl, nacional).

## Notas
- **Mercado interno** y **externo** publican la **serie completa** en un solo informe (el más
  reciente): interno ~2015→último año por departamento; externo 2000→último por provincia. Se
  filtra desde 2018.
- **Cosecha** es un PDF por año (2021 partido en dos: producción y elaboración).
- **Importaciones**: sólo hay informes anuales para años con importaciones relevantes
  (2018, 2023-2025); 2019-2022 no fueron publicados → quedan como huecos (Argentina casi no
  importó vino esos años).
- Los PDF traen números partidos por espacios (`9 0.759`) y tablas fusionadas multilínea; el
  parser lo maneja (quita espacios internos, formato AR, y desdobla celdas multilínea).
- **Actualizar:** cuando salga un informe nuevo, cambiar la URL del informe (interno/externo)
  o agregar el año (cosecha/importaciones) en los diccionarios de `main()`.

> **Requisitos:** `pip install pdfplumber pandas`

---

## Script completo

```python
# -*- coding: utf-8 -*-
"""INV → estadísticas vitivinícolas de Salta (2018+) → CSV/DataFrame tidy."""
import os, re, urllib.request, unicodedata
import pdfplumber
import pandas as pd

OUT = os.path.dirname(os.path.abspath(__file__))   # carpeta del script: datos-drive/
CACHE = "cache_inv"
B = "https://www.argentina.gob.ar/sites/default/files/"
YEAR_MIN = 2018
UA = {'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) Chrome/124 Safari/537.36'}
SALTA_DEPTS = ['CACHI', 'CAFAYATE', 'MOLINOS', 'SAN CARLOS', 'LA VIÑA', 'LA VINA',
               'ANGASTACO', 'ANIMANÁ', 'ANIMANA']

def up(s):
    return unicodedata.normalize('NFKD', str(s or '')).encode('ascii', 'ignore').decode().upper().strip()

def clean_num(s):
    if s is None: return None
    s = str(s).replace('\n', ' ').replace(' ', '').strip()
    if s in ('', '-', 's/d'): return 0.0 if s == '-' else None
    if not re.match(r'^-?\d[\d.]*(,\d+)?-?$', s): return None
    neg = s.endswith('-'); s = s.rstrip('-').replace('.', '').replace(',', '.')
    try: v = float(s)
    except ValueError: return None
    return -v if neg else v

def last_num(row):
    for c in reversed(row):
        v = clean_num(c)
        if v is not None: return v
    return None

def download(url, tag):
    os.makedirs(CACHE, exist_ok=True)
    path = os.path.join(CACHE, tag + '.pdf')
    if not os.path.exists(path):
        raw = urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=180).read()
        open(path, 'wb').write(raw)
    return path

def find_pages(pdf, must_all):
    toks = [up(t) for t in must_all]
    return [i for i, p in enumerate(pdf.pages) if all(tok in up(p.extract_text() or '') for tok in toks)]

def norm_dept(u):
    u = up(u)
    return {'LA VINA': 'La Viña', 'LA VIÑA': 'La Viña', 'ANIMANA': 'Animaná'}.get(
        u, u.title().replace(' De ', ' de '))

# ---------- COSECHA: producción de uva por departamento (Salta) ----------
def cosecha_produccion(path, year):
    names = {up(d) for d in SALTA_DEPTS}
    with pdfplumber.open(path) as pdf:
        for i in find_pages(pdf, ['PRODUCCION DE UVA', 'DEPARTAMENTO', 'SALTA']):
            for tf in pdf.pages[i].find_tables():
                g = tf.extract()
                hdr = next((r for r in g if r and any(up(c) in names for c in r)), None)
                if not hdr: continue
                depts = {j: up(c) for j, c in enumerate(hdr) if up(c) in names}
                tot = next((r for r in g if r and up(r[0]).startswith('TOTAL SALTA')), None) \
                    or next((r for r in g if r and 'TOTAL' in up(r[0]) and 'APTAS' in up(r[0])), None)
                if tot and depts:
                    out = [(norm_dept(d), 'produccion_uva', 'quintales', clean_num(tot[j]))
                           for j, d in depts.items() if j < len(tot) and clean_num(tot[j]) is not None]
                    if out: return out
        return []

# ---------- COSECHA: elaboración de vino/mostos/jugo por departamento (Salta) ----------
def cosecha_elaboracion(path, year):
    names = {up(d) for d in SALTA_DEPTS}
    with pdfplumber.open(path) as pdf:
        cands = find_pages(pdf, ['ELABORACION', 'HECTOLITRO', 'SALTA'])
        cands = [i for i in cands if 'MOSTO' in up(pdf.pages[i].extract_text() or '')] or cands
        for i in cands:
            for tf in pdf.pages[i].find_tables():
                for r in tf.extract():
                    lines0 = [up(x) for x in str(r[0] or '').split('\n')]
                    hits = [k for k, ln in enumerate(lines0) if ln in names]
                    if not hits: continue
                    lastcell = next((c for c in reversed(r) if c and str(c).strip()), '')
                    tot = str(lastcell).split('\n')
                    out = [(norm_dept(lines0[k]), 'elaboracion_total', 'hectolitros', clean_num(tot[k]))
                           for k in hits if k < len(tot) and clean_num(tot[k]) is not None]
                    if out: return out
        return []

# ---------- MERCADO INTERNO: despacho por departamento de origen (serie) ----------
def mercado_interno_series(path):
    names = {up(d) for d in SALTA_DEPTS}
    with pdfplumber.open(path) as pdf:
        for i in find_pages(pdf, ['SALTA', 'MERCADO INTERNO', 'POR DEPARTAMENTO DE ORIGEN']):
            for tf in pdf.pages[i].find_tables():
                g = tf.extract()
                hdr = next((r for r in g if r and sum(1 for c in r if str(c).strip().isdigit()
                            and len(str(c).strip()) == 4) >= 3), None)
                if not hdr: continue
                yc = {j: int(str(c).strip()) for j, c in enumerate(hdr)
                      if str(c).strip().isdigit() and len(str(c).strip()) == 4}
                for r in g:
                    lines0 = [up(x) for x in str(r[0] or '').split('\n')]
                    hits = [k for k, ln in enumerate(lines0) if ln in names]
                    if len(hits) < 2: continue
                    out = []
                    for j, yr in yc.items():
                        col = str(r[j] or '').split('\n')
                        for k in hits:
                            v = clean_num(col[k]) if k < len(col) else None
                            if v is not None:
                                out.append((norm_dept(lines0[k]), yr, 'despacho_mercado_interno', 'hectolitros', v))
                    if out: return out
        return []

# ---------- MERCADO EXTERNO: exportaciones por provincia (Salta) serie ----------
def mercado_externo_series(path):
    out = []
    with pdfplumber.open(path) as pdf:
        for p in pdf.pages:
            if 'POR PROVINCIA DE ORIGEN' not in up(p.extract_text() or ''): continue
            for tf in p.find_tables():
                g = tf.extract()
                hdr = next((r for r in g if r and any(up(c) == 'SALTA' for c in r)), None)
                if not hdr: continue
                scol = next(j for j, c in enumerate(hdr) if up(c) == 'SALTA')
                top = up(' '.join(str(c) for c in g[0]))
                if 'VALOR' in top or 'FOB' in top: metric, unit = 'export_valor_fob', 'miles_usd'
                elif 'VOLUMEN' in top: metric, unit = 'export_volumen', 'hectolitros'
                else: continue
                for r in g:
                    lines0 = [str(x).strip() for x in str(r[0] or '').split('\n')]
                    yrs = [(k, int(x)) for k, x in enumerate(lines0) if x.isdigit() and len(x) == 4]
                    if not yrs: continue
                    col = str(r[scol] or '').split('\n')
                    for k, yr in yrs:
                        v = clean_num(col[k]) if k < len(col) else None
                        if v is not None:
                            out.append(('Salta', yr, metric, unit, v))
    seen = set(); ded = []
    for rec in out:
        if (rec[1], rec[2]) in seen: continue
        seen.add((rec[1], rec[2])); ded.append(rec)
    return ded

# ---------- IMPORTACIONES: total nacional de vinos (hl) ----------
def importaciones_total(path, year):
    """Total nacional de vinos importados (hl). Del texto: 'en el año YYYY fueron de X hl'."""
    with pdfplumber.open(path) as pdf:
        full = re.sub(r'\s+', ' ', ' '.join((p.extract_text() or '') for p in pdf.pages[:4]))
    m = re.search(r'importaciones totales de vinos.*?fueron de\s+([\d.]+)\s*(?:hl|hect)', full, re.I)
    if m:
        v = clean_num(m.group(1))
        if v is not None:
            return [('Argentina', year, 'import_volumen', 'hectolitros', v)]
    return []

# ============================ MAIN ============================
def main():
    COSECHA = {
        2018: B+"cosecha_y_elaboracion_2018.pdf",
        2019: B+"informe_final_cosecha_y_elaboracion_2019_0.pdf",
        2020: B+"informe_anual_de_cosecha_y_elaboracion_2020_1.pdf",
        2022: B+"2018/10/anuario_cosecha_y_elaboracion_2022.pdf",
        2023: B+"2018/10/anuario_cosecha_y_elaboracion_2023.pdf",
        2024: B+"2018/10/anuario_cosecha_y_elaboracion_2024_0.pdf",
        2025: B+"2018/10/anuario_cosecha_y_elaboracion_2025.pdf",
    }
    COSECHA_2021 = {"prod": B+"2018/10/informe_anual_produccion_2021.pdf",
                    "elab": B+"2018/10/informe_anual_elaboracion_2021.pdf"}
    INTERNO_REPORT = B+"2018/10/informe_anual_mercado_interno_2025.pdf"
    EXTERNO_REPORT = B+"2018/10/informe_anual_exportaciones_2024.pdf"
    IMPORT = {
        2018: B+"importaciones_de_vinos_ano_2018.pdf",
        2023: B+"2018/09/importaciones_de_vino_ano_2023.pdf",
        2024: B+"2018/09/importaciones_de_vino_ano_2024.pdf",
        2025: B+"2018/09/anuario_importaciones_2025.pdf",
    }
    rows = []
    for y, url in sorted(COSECHA.items()):
        p = download(url, f"cos_{y}")
        print("  cosecha", y)
        for dep, met, uni, val in cosecha_produccion(p, y) + cosecha_elaboracion(p, y):
            rows.append(("cosecha_elaboracion", "departamento", dep, y, met, uni, val))
    pp = download(COSECHA_2021["prod"], "cos_2021p"); pe = download(COSECHA_2021["elab"], "cos_2021e")
    for dep, met, uni, val in cosecha_produccion(pp, 2021):
        rows.append(("cosecha_elaboracion", "departamento", dep, 2021, met, uni, val))
    for dep, met, uni, val in cosecha_elaboracion(pe, 2021):
        rows.append(("cosecha_elaboracion", "departamento", dep, 2021, met, uni, val))

    print("  mercado interno")
    for dep, yr, met, uni, val in mercado_interno_series(download(INTERNO_REPORT, "interno_2025")):
        if yr >= YEAR_MIN:
            rows.append(("mercado_interno", "departamento", dep, yr, met, uni, val))

    print("  mercado externo")
    for prov, yr, met, uni, val in mercado_externo_series(download(EXTERNO_REPORT, "externo_2024")):
        if yr >= YEAR_MIN:
            rows.append(("mercado_externo", "provincia", prov, yr, met, uni, val))

    print("  importaciones")
    for y, url in sorted(IMPORT.items()):
        try: p = download(url, f"import_{y}")
        except Exception as e:
            print("    importaciones", y, "no disponible:", e); continue
        for pais, yr, met, uni, val in importaciones_total(p, y):
            rows.append(("importaciones", "pais", pais, yr, met, uni, val))

    df = pd.DataFrame(rows, columns=["categoria", "nivel", "unidad_geografica", "anio",
                                     "metrica", "unidad", "valor"])
    df = df.sort_values(["categoria", "metrica", "anio", "unidad_geografica"]).reset_index(drop=True)
    os.makedirs(OUT, exist_ok=True)
    df.to_csv(os.path.join(OUT, "inv_salta_tidy.csv"), index=False, encoding="utf-8-sig")
    NAMES = {"cosecha_elaboracion": "INV_Cosecha_Elaboracion_Salta_departamento",
             "mercado_interno": "INV_Mercado_Interno_Salta_departamento",
             "mercado_externo": "INV_Mercado_Externo_Salta_provincia",
             "importaciones": "INV_Importaciones_nacional"}
    for cat, sub in df.groupby("categoria"):
        sub.to_csv(os.path.join(OUT, NAMES[cat] + ".csv"), index=False, encoding="utf-8-sig")
    print("filas:", len(df))
    return df

if __name__ == "__main__":
    main()
```

---

## Salidas

| Archivo | Contenido |
|---|---|
| `inv_salta_tidy.csv` | Todo junto (tidy): `categoria, nivel, unidad_geografica, anio, metrica, unidad, valor`. |
| `INV_Cosecha_Elaboracion_Salta_departamento.csv` | Producción de uva y elaboración por departamento. |
| `INV_Mercado_Interno_Salta_departamento.csv` | Despacho al mercado interno por departamento de origen. |
| `INV_Mercado_Externo_Salta_provincia.csv` | Exportaciones de Salta (volumen y valor FOB). |
| `INV_Importaciones_nacional.csv` | Importaciones nacionales de vino (contexto). |
