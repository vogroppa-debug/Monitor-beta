# Actualización — Ganadería bovina por departamento (Salta), MAGyP

Script reproducible en Python que arma `.csv` + DataFrames con el **stock bovino de Salta**
del Excel del MAGyP «Stock Bovino por departamento y estratificación al 31-12 (2007-2025)»
(<https://www.argentina.gob.ar/inv/vinos/estadisticas> … área Bovinos → Informes).

## Qué genera
- **`Ganaderia_Stock_Bovino_Salta_departamento_2012-2025.csv`** — tidy: `departamento, anio,
  metrica, valor`. Métricas por departamento y año: `total_bovinos` + categorías (vacas,
  vaquillonas, novillos, novillitos, terneros, terneras, toros, toritos, bueyes) y `cantidad_up`
  (unidades productivas).
- **`Ganaderia_Estratificacion_Bovina_Salta_provincia_2012-2025.csv`** — tidy: `provincia,
  anio, estrato, metrica, valor`. Por estrato de tamaño de rodeo (Hasta 20 … Más de 4000) y
  métrica (establecimientos, cantidad_up, vacas, total_bovinos).

## Evaluación de la fuente (contexto)
- Existe una **base abierta** equivalente (SENASA – Existencias de bovinos/porcinas/ovinas/
  caprinas en datos.gob.ar, por depto y categoría) **pero solo llega a 2019**. Por eso, para
  el dato reciente (2020-2025) a nivel departamento la única fuente es **este Excel**.
- El Excel tiene 2 hojas: **`Stock`** (por **departamento**, categorías, años en filas) y
  **`Estratificación`** (por **provincia**, no departamento; desde 2012).

## Notas / caveats
- El **detalle por departamento existe desde 2012** (2007-2011 en el Excel es solo total
  provincial de Salta; por eso el CSV departamental arranca en 2012).
- Salta tiene 23 departamentos; algún año puede faltar alguno (queda fuera si no hay dato).
- Nombres de departamento con variantes entre años (Rosario De/​de, Candelaria/La Candelaria,
  Capital/La Capital) → se normalizan y se suman duplicados.
- Verificado: la **suma de departamentos = total provincial** del Excel en todos los años, y en
  Estratificación el estrato «Total» = suma de los estratos.
- Leer `.xls` (BIFF) requiere **`xlrd`** (`pip install xlrd`); `openpyxl` no lee `.xls`.

> **Requisitos:** `pip install pandas xlrd`

**Actualizar:** cuando el MAGyP publique una nueva versión del Excel, basta re-ejecutar
(descarga la última y reprocesa). Si cambia la URL, actualizar `PATH`.

---

## Script completo

```python
# -*- coding: utf-8 -*-
"""Stock bovino de Salta por departamento (y estratificación provincial) desde el Excel MAGyP."""
import os, re, unicodedata, urllib.request, urllib.parse
import pandas as pd

OUT = os.path.dirname(os.path.abspath(__file__))   # carpeta del script: datos-drive/
CACHE = "cache_gan"
BASE = "https://www.magyp.gob.ar/sitio/areas/bovinos/informacion_interes/informes/"
PATH = ("_archivos//000001=Series de stock bovino y mapas/000000_Stock/"
        "000000_Stock Bovino por departamento y estratificación al 31-12 (2007-2025).xls")
UA = {'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) Chrome/124 Safari/537.36',
      'Referer': BASE + 'index.php'}

def download():
    os.makedirs(CACHE, exist_ok=True)
    p = os.path.join(CACHE, "stock_bov.xls")
    if not os.path.exists(p):
        url = BASE + urllib.parse.quote(PATH)
        raw = urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=180).read()
        open(p, 'wb').write(raw)
    return p

def num(x):
    if x is None: return None
    if isinstance(x, (int, float)):
        return None if pd.isna(x) else float(x)
    s = str(x).strip()
    if not s or s.lower() == 'nan': return None
    if re.search(r',\d', s): s = s.replace('.', '').replace(',', '.')
    elif re.fullmatch(r'[\d.]+', s): s = s.replace('.', '')
    try: return float(s)
    except: return None

def unacc(s):
    return unicodedata.normalize('NFKD', str(s)).encode('ascii', 'ignore').decode().lower().strip()

DEPT_ALIAS = {
    'rosario de la frontera': 'Rosario de la Frontera', 'rosario de lerma': 'Rosario de Lerma',
    'candelaria': 'La Candelaria', 'la candelaria': 'La Candelaria',
    'capital': 'Capital', 'la capital': 'Capital',
    'general jose de san martin': 'General José de San Martín', 'general guemes': 'General Güemes',
}
def norm_dept(s):
    return DEPT_ALIAS.get(unacc(s), str(s).strip())

CATS = {6: 'vacas', 7: 'vaquillonas', 8: 'novillos', 9: 'novillitos', 10: 'terneros',
        11: 'terneras', 12: 'toros', 13: 'toritos', 14: 'bueyes', 15: 'total_bovinos', 16: 'cantidad_up'}
ESTRATOS = ['Hasta 20', 'Entre 21 y 100', 'Entre 101 y 250', 'Entre 251 y 500', 'Entre 501 y 750',
            'Entre 751 y 1000', 'Entre 1001 y 2000', 'Entre 2001 y 4000', 'Más de 4000', 'Total']
SUB = ['establecimientos', 'cantidad_up', 'vacas', 'total_bovinos']

def build_stock(path):
    df = pd.read_excel(path, sheet_name="Stock", header=None, engine="xlrd")
    rows = []
    for _, r in df.iloc[3:].iterrows():
        anio = str(r[1]).replace('*', '').strip()
        if not anio[:4].isdigit() or unacc(r[2]) != 'salta': continue
        dep = str(r[4]).strip()
        if unacc(dep) in ('total', 'nan', ''): continue
        dep = norm_dept(dep)
        for ci, met in CATS.items():
            v = num(r[ci])
            if v is not None:
                rows.append({'departamento': dep, 'anio': int(anio[:4]), 'metrica': met, 'valor': v})
    out = pd.DataFrame(rows).groupby(['departamento', 'anio', 'metrica'], as_index=False)['valor'].sum()
    return out.sort_values(['anio', 'departamento', 'metrica']).reset_index(drop=True)

def build_estrat(path):
    df = pd.read_excel(path, sheet_name="Estratificación", header=None, engine="xlrd")
    rows = []
    for _, r in df.iloc[4:].iterrows():
        anio = str(r[1]).strip()
        if not anio[:4].isdigit() or unacc(r[2]) != 'salta': continue
        for gi, estr in enumerate(ESTRATOS):
            base = 4 + gi * 4
            for si, met in enumerate(SUB):
                v = num(r[base + si])
                if v is not None:
                    rows.append({'provincia': 'Salta', 'anio': int(anio[:4]),
                                 'estrato': estr, 'metrica': met, 'valor': v})
    return pd.DataFrame(rows).sort_values(['anio', 'estrato', 'metrica']).reset_index(drop=True)

def main():
    path = download()
    stock = build_stock(path); estrat = build_estrat(path)
    os.makedirs(OUT, exist_ok=True)
    stock.to_csv(os.path.join(OUT, "Ganaderia_Stock_Bovino_Salta_departamento_2012-2025.csv"),
                 index=False, encoding="utf-8-sig")
    estrat.to_csv(os.path.join(OUT, "Ganaderia_Estratificacion_Bovina_Salta_provincia_2012-2025.csv"),
                  index=False, encoding="utf-8-sig")
    print("STOCK:", len(stock), "filas |", stock['departamento'].nunique(), "deptos |",
          stock['anio'].min(), "-", stock['anio'].max())
    print("ESTRAT:", len(estrat), "filas |", estrat['anio'].min(), "-", estrat['anio'].max())
    return stock, estrat

if __name__ == "__main__":
    main()
```

## Salidas

| Archivo | Contenido |
|---|---|
| `Ganaderia_Stock_Bovino_Salta_departamento_2012-2025.csv` | Stock bovino por departamento y año (total + categorías + UP). |
| `Ganaderia_Estratificacion_Bovina_Salta_provincia_2012-2025.csv` | Distribución por estrato de tamaño de rodeo (provincial). |
