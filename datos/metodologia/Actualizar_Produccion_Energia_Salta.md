# Actualización — Producción de petróleo y gas por pozo (Salta)

Script reproducible en Python que arma un `.csv` con la **producción de pozos de petróleo y gas
de Salta desde 2018**, agregada, a partir del dataset de la **Secretaría de Energía de la Nación**
«Producción de petróleo y gas por pozo» (portal de datos abiertos, CKAN):
<http://datos.energia.gob.ar/dataset/produccion-de-petroleo-y-gas-por-pozo>.

Al ejecutarlo descubre los recursos anuales publicados, descarga (con caché) los años ≥ 2018,
filtra Salta y reescribe el CSV. Sirve para **actualizar** el dato cada año/mes que la Secretaría
publique. Sector **Energía** del Monitor PDES 2030/2050 (CESS-CFI).

## Qué genera (en la carpeta de trabajo)
- **`Produccion_Petroleo_Gas_Salta_por_area_desde_2018.csv`** — tidy agregado. Una fila por
  combinación de: `anio, mes, areapermisoconcesion, areayacimiento, tipo_de_recurso,
  clasificacion, subclasificacion, tipoextraccion, tipoestado, tipopozo`, con la **suma** de
  `prod_pet, prod_gas, prod_agua, iny_agua, iny_gas, iny_co2, iny_otro, tef, vida_util` y el
  conteo `pozos` (nº de pozos distintos del grupo). Primera columna constante `provincia=Salta`.

## Fuente y método
- **Serie anual "por pozo"** (un CSV por año, ~38 columnas, `,`-delimitado, UTF-8 con BOM). Se
  usa la serie estándar; **no** se mezcla con la variante *DDJJ (abiertas y cerradas)* ni con el
  consolidado *No Convencional* (evita duplicar/distorsionar).
- **Descubrimiento de recursos**: se consulta `package_show` de la API CKAN y se toman los
  recursos cuyo título es «Producción de Pozos de Gas y Petróleo - AAAA» con `AAAA ≥ 2018`. Se
  **une** con un mapa de `resource_id` verificado (2018→2026) para garantizar la cobertura aunque
  el título de algún año no matchee; el descubrimiento agrega años futuros automáticamente.
- **Filtro**: `provincia == "Salta"` (comparación sin acentos). En Salta: cuenca **NOROESTE**,
  todo **CONVENCIONAL**, ~10 áreas de concesión.
- **Agregación**: `groupby(claves).sum()` de las medidas + `nunique(idpozo)`. Medidas numéricas
  con `to_numeric(errors="coerce")`; los NaN suman como 0.

## Notas / caveats
- **Desagregación**: la fuente llega a **área de concesión / yacimiento** (no a departamento). La
  regionalización a departamento del PDES requeriría un cruce cartográfico área→depto (no incluido).
- **Unidades** (según la fuente): `prod_pet` y `prod_agua`, inyecciones de agua en **m³**;
  `prod_gas`, `iny_gas`, `iny_co2` en **miles de m³ (Mm³)**. No se convierten.
- `tef` = fracción de **tiempo efectivo** del mes por pozo; su suma por grupo ≈ "pozos-mes
  efectivos" (interpretación limitada). `vida_util` viene **mayormente vacía** → su suma es parcial.
- `tipoextraccion, tipoestado, tipopozo` son **etiquetas de texto**: se usan como claves de
  agrupación (no se suman).
- **Peso**: cada CSV anual pesa ~130-320 MB (total ~2 GB). Se cachean en `cache_energia/`
  (descarga atómica: se renombra al terminar, no quedan parciales). La primera corrida es lenta.

> **Requisitos:** `pip install pandas`  (descarga con `urllib` estándar).

---

## Script completo

```python
# -*- coding: utf-8 -*-
"""Producción de petróleo y gas por pozo (Salta) desde 2018 -> CSV agregado.
Fuente: Secretaría de Energía de la Nación, dataset CKAN "Producción de petróleo y gas por pozo"."""
import os, re, json, unicodedata, urllib.request
import pandas as pd

OUT = os.path.dirname(os.path.abspath(__file__))   # carpeta del script: datos-drive/
CACHE = "cache_energia"
API = "https://datos.energia.gob.ar/api/3/action/package_show?id=produccion-de-petroleo-y-gas-por-pozo"
PKG = "c846e79c-026c-4040-897f-1ad3543b407c"
DL = "http://datos.energia.gob.ar/dataset/{pkg}/resource/{rid}/download/"
UA = {'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) Chrome/124 Safari/537.36'}
DESDE = 2018
PROV = "salta"

# fallback verificado: resource_id por año de la serie anual "por pozo" (sin DDJJ, sin no convencional)
FALLBACK = {
    2018: "333fd72a-9b83-4bc1-bc94-0f5940b52331", 2019: "8bc0d61c-0408-43d4-a7bc-7178fcb5d37e",
    2020: "c4a4a6a0-e75a-4e12-ae5c-54d53a70348c", 2021: "465be754-a372-4c31-b855-81dc5fe3309f",
    2022: "876b3746-85e2-4039-adeb-b1354436159f", 2023: "231c39b3-e81e-4398-af8d-b115807f2c25",
    2024: "43a09dce-1742-44d0-bc13-f193deaab563", 2025: "6f9f63bd-3f7e-43ab-8743-85997ae1380c",
    2026: "fb7a47a0-cba9-4667-a004-6f6c1c346c23",
}

KEYS = ['anio', 'mes', 'areapermisoconcesion', 'areayacimiento', 'tipo_de_recurso',
        'clasificacion', 'subclasificacion', 'tipoextraccion', 'tipoestado', 'tipopozo']
MEAS = ['prod_pet', 'prod_gas', 'prod_agua', 'iny_agua', 'iny_gas', 'iny_co2', 'iny_otro',
        'tef', 'vida_util']
USE = ['provincia', 'idpozo'] + KEYS + MEAS


def unacc(s):
    return unicodedata.normalize('NFKD', str(s)).encode('ascii', 'ignore').decode().lower().strip()


def discover():
    """package_show -> {anio: resource_id} de la serie anual, UNIDO con el fallback verificado."""
    out = {y: rid for y, rid in FALLBACK.items() if y >= DESDE}
    try:
        raw = urllib.request.urlopen(urllib.request.Request(API, headers=UA), timeout=60).read()
        res = json.loads(raw)['result']['resources']
        pat = re.compile(r'^produccion de pozos de gas y petroleo - (20\d{2})$')
        api = {}
        for r in res:
            m = pat.match(unacc(r.get('name', '')))
            if not m:
                continue
            y = int(m.group(1))
            if y >= DESDE and y not in api:
                api[y] = r['id']
        out.update(api)                          # el descubrimiento agrega años futuros
    except Exception as e:
        print(f"  (package_show falló: {e} -> solo fallback)")
    return out


def download(anio, rid):
    os.makedirs(CACHE, exist_ok=True)
    p = os.path.join(CACHE, f"prod_{anio}.csv")
    if not os.path.exists(p):
        url = DL.format(pkg=PKG, rid=rid) + f"produccin-de-pozos-de-gas-y-petrleo-{anio}.csv"
        print(f"  descargando {anio} ...", flush=True)
        tmp = p + ".tmp"                          # descarga atómica: tmp -> rename al terminar
        with urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=600) as resp, \
                open(tmp, 'wb') as f:
            while True:
                chunk = resp.read(1 << 20)
                if not chunk:
                    break
                f.write(chunk)
        os.replace(tmp, p)
    return p


def load_salta(path):
    """Lee por chunks, filtra provincia==Salta, devuelve las filas crudas de Salta (columnas útiles)."""
    parts = []
    for ch in pd.read_csv(path, sep=',', encoding='utf-8-sig', usecols=lambda c: c in USE,
                          dtype=str, chunksize=200_000):
        ch = ch[ch['provincia'].map(unacc) == PROV]
        if len(ch):
            parts.append(ch)
    if not parts:
        return pd.DataFrame(columns=USE)
    df = pd.concat(parts, ignore_index=True)
    for m in MEAS:
        df[m] = pd.to_numeric(df[m], errors='coerce')
    df['anio'] = pd.to_numeric(df['anio'], errors='coerce').astype('Int64')
    df['mes'] = pd.to_numeric(df['mes'], errors='coerce').astype('Int64')
    for k in KEYS:
        if k not in ('anio', 'mes'):
            df[k] = df[k].fillna('').str.strip()
    return df


def main():
    recs = discover()
    print("Recursos (año -> resource_id):")
    for y in sorted(recs):
        print(f"  {y}: {recs[y]}")

    raw = []
    for y in sorted(recs):
        df = load_salta(download(y, recs[y]))
        print(f"  {y}: {len(df)} filas Salta")
        raw.append(df)
    salta = pd.concat(raw, ignore_index=True)

    agg = (salta.groupby(KEYS, dropna=False)
           .agg(**{m: (m, 'sum') for m in MEAS}, pozos=('idpozo', 'nunique'))
           .reset_index())
    agg.insert(0, 'provincia', 'Salta')
    agg = agg.sort_values(KEYS).reset_index(drop=True)

    os.makedirs(OUT, exist_ok=True)
    dest = os.path.join(OUT, "Produccion_Petroleo_Gas_Salta_por_area_desde_2018.csv")
    agg.to_csv(dest, index=False, encoding='utf-8-sig')

    # --- controles ---
    print("\n== CONTROL ==")
    print(f"filas agregadas: {len(agg)} | crudas Salta: {len(salta)}")
    print(f"años: {sorted(salta['anio'].dropna().unique().tolist())}")
    print(f"áreas concesión: {sorted(agg['areapermisoconcesion'].unique())}")
    for m in MEAS:                                # reconciliación Σ agregado == Σ crudo
        assert abs(agg[m].sum() - salta[m].sum()) < 1e-3, f"RECON FALLA {m}"
    print("reconciliación Σ agregado == Σ crudo: OK")
    print("\nProducción anual Salta (prod_pet m³, prod_gas Mm³, prod_agua m³):")
    print(salta.groupby('anio')[['prod_pet', 'prod_gas', 'prod_agua']].sum().round(0).to_string())
    print(f"\nCSV -> {dest}")
    return agg


if __name__ == "__main__":
    main()
```

## Salidas

| Archivo | Contenido |
|---|---|
| `Produccion_Petroleo_Gas_Salta_por_area_desde_2018.csv` | Producción/inyección de pozos de Salta agregada por año, mes, área de concesión, yacimiento, tipo de recurso, clasificación, subclasificación, tipo de extracción/estado/pozo. |
