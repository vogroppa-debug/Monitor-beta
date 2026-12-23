# Actualización — Producción de petróleo y gas de Salta por DEPARTAMENTO

Regionaliza al nivel de **departamento** la producción de pozos de petróleo y gas de Salta desde
2018 (sector **Energía** del Monitor PDES 2030/2050, CESS-CFI). Complementa a
`Actualizar_Produccion_Energia_Salta.md` (que agrega por **área de concesión**).

**Cómo se regionaliza (sin supuestos de asignación):** la fuente de producción por pozo no trae
departamento, pero el recurso **«Capítulo IV - Pozos»** del mismo dataset trae la **coordenada de
cada pozo** (campo `geojson`). Cada pozo se **geolocaliza a su departamento** con la API
**georef** (IGN/INDEC, límites oficiales) y se suma la producción por departamento. Así, las
áreas que cruzan más de un departamento (Aguaragüe, El Vinalar, Santa Victoria, Puesto Guardián)
quedan correctamente repartidas **pozo por pozo**, no forzadas a un solo departamento.

## Qué genera (en la carpeta de trabajo)
- **`Produccion_Petroleo_Gas_Salta_por_departamento_desde_2018.csv`** — tidy mensual:
  `departamento, anio, mes, tipo_de_recurso`, suma de `prod_pet, prod_gas, prod_agua, iny_agua,
  iny_gas, iny_co2, iny_otro, tef, vida_util` + `pozos`.
- **`Produccion_Petroleo_Gas_Salta_por_departamento_anual.csv`** — ídem, agregado por año.
- **`Diccionario_Areas_Departamento_Salta.csv`** — trazabilidad del cruce: por cada área de
  concesión, en qué departamento(s) caen sus pozos y con qué participación (% de pozos).

## Fuentes y método
- Producción por pozo (serie anual «Producción de Pozos de Gas y Petróleo - AAAA», 2018→último) —
  Secretaría de Energía de la Nación, dataset CKAN `produccion-de-petroleo-y-gas-por-pozo`.
- Padrón con coordenada: recurso **«Capítulo IV - Pozos»** (`geojson` con el punto de cada pozo).
- Geocodificación inversa: **georef** `apis.datos.gob.ar/georef/api/ubicacion` (bulk), límites
  oficiales IGN/INDEC. El resultado `idpozo → departamento` se **cachea** en `pozo_depto.json`
  (solo se consultan los pozos nuevos en cada corrida).
- Unión `idpozo` producción ↔ padrón; los pozos sin coordenada/sin match → `Sin asignar`.

## Notas / caveats
- **Regionalización a nivel de pozo** (la más confiable posible): elimina el problema de áreas
  que cruzan departamentos. Ej.: Aguaragüe reparte 90,2% Gral. J. de San Martín / 9,8% Orán.
- Cobertura del cruce: de los pozos de Salta con producción, ~99,9% quedan geolocalizados; el
  residual `Sin asignar` es marginal (≈0% del gas y del petróleo) y se reporta como control.
- `Sin asignar` = pozo sin coordenada en el padrón o cuyo punto cae fuera de un polígono
  departamental de georef.
- Mismas unidades y salvedades que el archivo por área (`tef`, `vida_util`, m³ vs miles de m³).
- Departamentos con hidrocarburos en Salta: **General José de San Martín** (concentra el gas),
  **Orán**, **Rivadavia** y bloques exploratorios menores (Anta, Metán, Rosario de la Frontera).

> **Requisitos:** `pip install pandas`. Descarga con `urllib`. La primera corrida baja los CSV
> anuales (~2 GB) y el padrón (~34 MB), y hace 2 llamadas a georef; luego usa caché.

---

## Script completo

```python
# -*- coding: utf-8 -*-
"""Producción de petróleo y gas de Salta REGIONALIZADA por DEPARTAMENTO.
Cada pozo se geolocaliza a su departamento (coordenada del padrón "Capítulo IV - Pozos"
reverse-geocodeada con la API georef del IGN/INDEC) y se suma la producción por departamento."""
import os, json, unicodedata, urllib.request
import pandas as pd

OUT = os.path.dirname(os.path.abspath(__file__))   # carpeta del script: datos-drive/
CACHE = "cache_energia"
PKG = "c846e79c-026c-4040-897f-1ad3543b407c"
DL = "http://datos.energia.gob.ar/dataset/{pkg}/resource/{rid}/download/"
UA = {'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) Chrome/124 Safari/537.36'}
GEOREF = "https://apis.datos.gob.ar/georef/api/ubicacion"
DESDE = 2018
PROV = "salta"

PADRON_RID = "cb5c0f04-7835-45cd-b982-3e25ca7d7751"       # "Capítulo IV - Pozos" (coordenada por pozo)
PADRON_FILE = "capitulo-iv-pozos.csv"

# serie anual "por pozo" (resource_id por año; sin DDJJ ni No Convencional)
FALLBACK = {
    2018: "333fd72a-9b83-4bc1-bc94-0f5940b52331", 2019: "8bc0d61c-0408-43d4-a7bc-7178fcb5d37e",
    2020: "c4a4a6a0-e75a-4e12-ae5c-54d53a70348c", 2021: "465be754-a372-4c31-b855-81dc5fe3309f",
    2022: "876b3746-85e2-4039-adeb-b1354436159f", 2023: "231c39b3-e81e-4398-af8d-b115807f2c25",
    2024: "43a09dce-1742-44d0-bc13-f193deaab563", 2025: "6f9f63bd-3f7e-43ab-8743-85997ae1380c",
    2026: "fb7a47a0-cba9-4667-a004-6f6c1c346c23",
}
MEAS = ['prod_pet', 'prod_gas', 'prod_agua', 'iny_agua', 'iny_gas', 'iny_co2', 'iny_otro', 'tef', 'vida_util']
USE_PROD = ['provincia', 'idpozo', 'anio', 'mes', 'areapermisoconcesion', 'tipo_de_recurso'] + MEAS


def unacc(s):
    return unicodedata.normalize('NFKD', str(s)).encode('ascii', 'ignore').decode().lower().strip()


def download(cache_name, rid, remote=None):
    os.makedirs(CACHE, exist_ok=True)
    p = os.path.join(CACHE, cache_name)
    if not os.path.exists(p):
        url = DL.format(pkg=PKG, rid=rid) + (remote or cache_name)
        print(f"  descargando {cache_name} ...", flush=True)
        tmp = p + ".tmp"
        with urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=600) as r, open(tmp, 'wb') as f:
            while True:
                c = r.read(1 << 20)
                if not c: break
                f.write(c)
        os.replace(tmp, p)
    return p


def load_padron_salta():
    """idpozo -> (lon,lat) para los pozos de Salta del padrón Capítulo IV."""
    p = download(PADRON_FILE, PADRON_RID)
    parts = []
    for ch in pd.read_csv(p, encoding='utf-8-sig', usecols=lambda c: c in ('idpozo', 'provincia', 'geojson'),
                          dtype=str, chunksize=200_000):
        ch = ch[ch['provincia'].map(unacc) == PROV]
        if len(ch): parts.append(ch)
    df = pd.concat(parts, ignore_index=True)

    def xy(g):
        try:
            return tuple(json.loads(g)['coordinates'])
        except Exception:
            return None
    df['xy'] = df['geojson'].map(xy)
    df = df.dropna(subset=['xy']).drop_duplicates('idpozo')
    return dict(zip(df['idpozo'].astype(str), df['xy']))


def geocode(coord_by_pozo):
    """idpozo -> departamento vía georef (bulk, en tandas), con caché en JSON."""
    cache_p = os.path.join(CACHE, "pozo_depto.json")
    cache = json.load(open(cache_p, encoding='utf-8')) if os.path.exists(cache_p) else {}
    pend = [ip for ip in coord_by_pozo if ip not in cache]
    for i in range(0, len(pend), 500):
        batch = pend[i:i + 500]
        body = {"ubicaciones": [{"lat": coord_by_pozo[ip][1], "lon": coord_by_pozo[ip][0],
                                 "aplanar": True, "campos": "provincia.nombre,departamento.nombre"} for ip in batch]}
        req = urllib.request.Request(GEOREF, data=json.dumps(body).encode(),
                                     headers={**UA, 'Content-Type': 'application/json'})
        res = json.loads(urllib.request.urlopen(req, timeout=120).read())['resultados']
        for ip, r in zip(batch, res):
            cache[ip] = r['ubicacion'].get('departamento_nombre')      # None si cae fuera de depto
        print(f"  geocodificados {min(i+500, len(pend))}/{len(pend)}", flush=True)
    json.dump(cache, open(cache_p, 'w', encoding='utf-8'), ensure_ascii=False)
    return cache


def load_prod_salta():
    recs = {y: rid for y, rid in FALLBACK.items() if y >= DESDE}
    parts = []
    for y in sorted(recs):
        p = download(f"prod_{y}.csv", recs[y], remote=f"produccin-de-pozos-de-gas-y-petrleo-{y}.csv")
        for ch in pd.read_csv(p, sep=',', encoding='utf-8-sig', usecols=lambda c: c in USE_PROD,
                              dtype=str, chunksize=200_000):
            ch = ch[ch['provincia'].map(unacc) == PROV]
            if len(ch): parts.append(ch)
        print(f"  producción {y} leída", flush=True)
    df = pd.concat(parts, ignore_index=True)
    for m in MEAS:
        df[m] = pd.to_numeric(df[m], errors='coerce')
    df['anio'] = pd.to_numeric(df['anio'], errors='coerce').astype('Int64')
    df['mes'] = pd.to_numeric(df['mes'], errors='coerce').astype('Int64')
    df['idpozo'] = df['idpozo'].astype(str)
    df['tipo_de_recurso'] = df['tipo_de_recurso'].fillna('').str.strip()
    df['areapermisoconcesion'] = df['areapermisoconcesion'].fillna('').str.strip()
    return df


def main():
    print("== padrón + geocoding ==")
    coord = load_padron_salta()
    print(f"pozos Salta en padrón: {len(coord)}")
    depto_by_pozo = geocode(coord)

    print("== producción ==")
    prod = load_prod_salta()
    prod['departamento'] = prod['idpozo'].map(depto_by_pozo)
    prod['departamento'] = prod['departamento'].where(prod['departamento'].notna() & (prod['departamento'] != ''),
                                                      'Sin asignar')

    os.makedirs(OUT, exist_ok=True)

    mens = (prod.groupby(['departamento', 'anio', 'mes', 'tipo_de_recurso'], dropna=False)
            .agg(**{m: (m, 'sum') for m in MEAS}, pozos=('idpozo', 'nunique')).reset_index()
            .sort_values(['anio', 'mes', 'departamento', 'tipo_de_recurso']))
    mens.to_csv(os.path.join(OUT, "Produccion_Petroleo_Gas_Salta_por_departamento_desde_2018.csv"),
                index=False, encoding='utf-8-sig')

    anual = (prod.groupby(['departamento', 'anio'], dropna=False)
             .agg(**{m: (m, 'sum') for m in MEAS}, pozos=('idpozo', 'nunique')).reset_index()
             .sort_values(['anio', 'departamento']))
    anual.to_csv(os.path.join(OUT, "Produccion_Petroleo_Gas_Salta_por_departamento_anual.csv"),
                 index=False, encoding='utf-8-sig')

    dic = (prod.drop_duplicates('idpozo').groupby(['areapermisoconcesion', 'departamento'])
           .size().reset_index(name='pozos'))
    dic['participacion_pct'] = (dic['pozos'] / dic.groupby('areapermisoconcesion')['pozos']
                                .transform('sum') * 100).round(1)
    dic = dic.sort_values(['areapermisoconcesion', 'pozos'], ascending=[True, False])
    dic.to_csv(os.path.join(OUT, "Diccionario_Areas_Departamento_Salta.csv"), index=False, encoding='utf-8-sig')

    # === control ===
    print("\n== CONTROL ==")
    asign = prod[prod['departamento'] != 'Sin asignar']['idpozo'].nunique()
    print(f"pozos en producción: {prod['idpozo'].nunique()} | con depto: {asign}")
    print(f"departamentos: {sorted(anual['departamento'].unique())}")
    for m in ('prod_pet', 'prod_gas'):
        assert abs(prod[m].sum() - anual[m].sum()) < 1e-3, f"RECON {m}"
    sinasig = prod[prod['departamento'] == 'Sin asignar']['prod_gas'].sum() / max(prod['prod_gas'].sum(), 1) * 100
    print(f"reconciliación Σ OK | gas 'Sin asignar': {sinasig:.2f}%")
    print("\nprod_gas (Mm³) por departamento y año:")
    print(anual.pivot_table(index='anio', columns='departamento', values='prod_gas', aggfunc='sum').round(0).to_string())
    return mens, anual, dic


if __name__ == "__main__":
    main()
```

## Salidas

| Archivo | Contenido |
|---|---|
| `Produccion_Petroleo_Gas_Salta_por_departamento_desde_2018.csv` | Producción/inyección por **departamento**, año, mes y tipo de recurso (regionalización pozo a pozo). |
| `Produccion_Petroleo_Gas_Salta_por_departamento_anual.csv` | Ídem, agregado por año. |
| `Diccionario_Areas_Departamento_Salta.csv` | Correspondencia área de concesión → departamento (participación por nº de pozos). |
