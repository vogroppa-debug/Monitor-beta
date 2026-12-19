# Actualización — Áreas naturales protegidas de Salta

Regenera la tabla de áreas naturales protegidas de Salta (nacionales, provinciales y reservas
privadas) con su superficie y año de creación, a partir de los dos datasets del portal de datos
públicos de Salta:
<https://datospublicos.salta.gob.ar/dataset/areas-naturales-protegidas-nacion-salta> y
<https://datospublicos.salta.gob.ar/dataset/areas-naturales-protegidas-provincia-salta>.

El script **corrige el corrimiento de columnas del CSV provincial** (la superficie viene en
`instrumento_legal` y el año en `tenencia_tierra`), separa lo que no se suma y **termina con un
cartel con la superficie protegida** y el porcentaje del territorio.

Metodología, exclusiones y verificaciones: `Metodologia_Areas_Protegidas_Salta.md`.

## Qué genera (en la carpeta del script, `datos-drive/`)

| Archivo | Contenido |
|---|---|
| `Areas_Protegidas_Salta.csv` | Una fila por área: jurisdicción, categoría, departamento, año, superficie, si se suma y por qué no |
| `cache_areas_protegidas/nacion.csv`, `provincia.csv` | Copias descargadas |

Después de correrlo, copiar el CSV a `datos/` del repositorio y correr `python build.py`.

## 1. Requisitos

```
pip install pandas
```

## 2. Correr el script

```
python actualizar_areas_protegidas_salta.py --refrescar
```

Salida de la corrida del 19/12/2026:

```
  Provinciales: superficie tomada de la columna corrida en 21 áreas
Escrito Areas_Protegidas_Salta.csv: 33 áreas

Excluidas de la suma:
   - Abra de Acay (sin superficie): Sin delimitación legal
   - Angastaco (sin superficie): Sin delimitación legal
   - Quebrada de Cafayate (sin superficie): Sin delimitación legal
   - Reserva de Biósfera de las Yungas (sector Salta) (941.103 ha): Reconocimiento internacional: se superpone con otras áreas
   - Patrimonio de la Humanidad de Qhapaq Ñan (sin superficie): Reconocimiento internacional: se superpone con otras áreas
   - Yaguareté (sin superficie): Monumento natural (especie), sin superficie
   - Tapir (sin superficie): Monumento natural (especie), sin superficie
   - Guacamayo verde (sin superficie): Monumento natural (especie), sin superficie

==============================================================
 SUPERFICIE PROTEGIDA DE SALTA: 1.818.270 ha
   Nacional          191.830 ha  (5 áreas)
   Privada            24.112 ha  (7 áreas)
   Provincial      1.602.328 ha  (13 áreas)
   = 11,7 % del territorio provincial
   Última área creada: 2019
==============================================================
```

## 3. Verificar antes de dar por buena la actualización

- **Avisos «ATENCIÓN»:** si cambió la cantidad de áreas (hoy 5 nacionales y 28 provinciales),
  revisar las nuevas: que tengan superficie y año, y si son un reconocimiento superpuesto (como la
  Reserva de Biosfera) agregarlas a las exclusiones. Después actualizar `ESPERADAS`.
- **«¡el portal corrigió el formato!»:** la superficie ya viene en su columna. El script sigue
  andando; conviene comparar con la versión anterior (`git diff datos/Areas_Protegidas_Salta.csv`).
- **Números raros:** un valor con punto de miles («4.813») se lee como miles; revisar si aparece
  otro formato.

## 4. Si algo falla

| Mensaje | Qué pasó | Qué hacer |
|---|---|---|
| «El dataset … no tiene un recurso CSV» | Cambió el formato o el nombre del dataset | Buscar «áreas protegidas» en el portal y ajustar `DATASETS` |
| Error HTTP al pedir `package_show` | El portal está caído o cambió la API | Reintentar más tarde; usar la caché sin `--refrescar` |

## Script completo

```python
# -*- coding: utf-8 -*-
"""Áreas naturales protegidas de Salta (nacionales y provinciales) -> CSV con superficie por área.

Fuente: portal de datos públicos de Salta (Ministerio de Producción y Minería):
    https://datospublicos.salta.gob.ar/dataset/areas-naturales-protegidas-nacion-salta
    https://datospublicos.salta.gob.ar/dataset/areas-naturales-protegidas-provincia-salta
Las URL de los CSV se piden a la API CKAN del portal (package_show), así que siguen funcionando
si el portal reemplaza el archivo.

ARREGLO DE FORMATO: en el CSV provincial la superficie está corrida una columna (aparece en
«instrumento_legal», con «superficie_aprox_has» vacía) y el año de creación en «tenencia_tierra».
El script toma el primer valor numérico entre las dos columnas, así que sigue andando si lo corrigen.

Salida (en la carpeta del script): Areas_Protegidas_Salta.csv
    nombre_area, jurisdiccion, categoria, departamento, anio_creacion, superficie_ha,
    incluida, motivo_exclusion, fuente
    jurisdiccion: Nacional | Provincial | Privada (reservas privadas del sistema provincial)
    incluida    : sí / no (no = reconocimiento internacional superpuesto o sin superficie)

Uso:
    python actualizar_areas_protegidas_salta.py              # usa la copia en caché si existe
    python actualizar_areas_protegidas_salta.py --refrescar  # vuelve a bajar los archivos
"""
import io
import json
import os
import re
import sys
import urllib.request

import pandas as pd

OUT = os.path.dirname(os.path.abspath(__file__))        # carpeta del script: datos-drive/
CACHE = os.path.join(OUT, "cache_areas_protegidas")
API = "https://datospublicos.salta.gob.ar/api/3/action/package_show?id="
DATASETS = {"nacion": "areas-naturales-protegidas-nacion-salta",
            "provincia": "areas-naturales-protegidas-provincia-salta"}
UA = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) Chrome/124 Safari/537.36"}
SUPERFICIE_SALTA_HA = 15_548_800                          # 155.488 km² (IGN)
SALIDA = "Areas_Protegidas_Salta.csv"
# Cantidad de áreas en la versión revisada a mano (19/12/2026): si cambia, mirar las nuevas.
ESPERADAS = {"nacion": 5, "provincia": 28}


def _get(url):
    return urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=120).read()


def descargar(refrescar=False):
    os.makedirs(CACHE, exist_ok=True)
    rutas = {}
    for clave, ds in DATASETS.items():
        path = os.path.join(CACHE, f"{clave}.csv")
        if refrescar or not os.path.exists(path):
            meta = json.loads(_get(API + ds))["result"]
            csvs = [r for r in meta["resources"] if str(r.get("format", "")).upper() == "CSV"]
            if not csvs:
                sys.exit(f"El dataset {ds} no tiene un recurso CSV.")
            print(f"Descargando {csvs[0]['url']}")
            open(path, "wb").write(_get(csvs[0]["url"]))
        else:
            print(f"Usando la copia en caché: {path}")
        rutas[clave] = path
    return rutas


def num(s):
    """'10350' / '17338.5' / '121,2' / '4.813' (miles) -> float; texto -> None."""
    s = str(s or "").strip()
    if not s or s.lower() == "nan":
        return None
    if re.fullmatch(r"\d{1,3}(\.\d{3})+", s):               # 4.813 / 1.485.972: punto de miles
        s = s.replace(".", "")
    s = s.replace(",", ".")
    try:
        return float(s)
    except ValueError:
        return None


def anio(*vals):
    for v in vals:
        m = re.fullmatch(r"\s*(1[89]\d\d|20\d\d)(\.0)?\s*", str(v or ""))
        if m:
            return int(m.group(1))
    return None


def leer(rutas):
    filas, avisos = [], []
    for clave, path in rutas.items():
        d = pd.read_csv(path, dtype=str, encoding="utf-8-sig").fillna("")
        if len(d) != ESPERADAS[clave]:
            avisos.append(f"{clave}: {len(d)} áreas (antes {ESPERADAS[clave]}); revisar las nuevas")
        corrida = 0
        for _, r in d.iterrows():
            sup = num(r.get("superficie_aprox_has"))
            if sup is None and clave == "provincia":
                sup = num(r.get("instrumento_legal"))
                corrida += sup is not None
            a = anio(r.get("anio_creacion"), r.get("tenencia_tierra"))
            cat = (r.get("tipo_area") or r.get("tipo_categoria") or "").strip()
            ten = str(r.get("tenencia_tierra", "")) + " " + str(r.get("plan_gestion_manejo", ""))
            if clave == "nacion":
                jur = "Nacional"
            elif "privad" in ten.lower() and "provincial/privada" not in ten.lower() or "Privada" in cat:
                jur = "Privada"
            else:
                jur = "Provincial"
            motivo = ""
            if cat.lower().startswith("reconocimiento"):
                motivo = "Reconocimiento internacional: se superpone con otras áreas"
            elif sup is None:
                motivo = ("Monumento natural (especie), sin superficie" if not r["departamento"].strip()
                          else "Sin delimitación legal")
            filas.append({
                "nombre_area": r["nombre_area"].strip(), "jurisdiccion": jur, "categoria": cat,
                "departamento": r["departamento"].strip(), "anio_creacion": a,
                "superficie_ha": sup, "incluida": "no" if motivo else "sí",
                "motivo_exclusion": motivo, "fuente": r.get("fuente", "").strip()})
            if not motivo and a is None:
                avisos.append(f"«{r['nombre_area']}» tiene superficie pero no año de creación")
        if clave == "provincia":
            print(f"  Provinciales: superficie tomada de la columna corrida en {corrida} áreas"
                  + ("" if corrida else " (¡el portal corrigió el formato!)"))
    return pd.DataFrame(filas), avisos


def main():
    df, avisos = leer(descargar(refrescar="--refrescar" in sys.argv))
    df["anio_creacion"] = df["anio_creacion"].astype("Int64")
    df.to_csv(os.path.join(OUT, SALIDA), index=False, encoding="utf-8-sig")
    print(f"Escrito {SALIDA}: {len(df)} áreas")
    for a in avisos:
        print("  ATENCIÓN: " + a)

    inc = df[df.incluida == "sí"]
    tot = inc.superficie_ha.sum()
    print("\nExcluidas de la suma:")
    for r in df[df.incluida == "no"].itertuples():
        sup = f"{r.superficie_ha:,.0f} ha".replace(",", ".") if pd.notna(r.superficie_ha) else "sin superficie"
        print(f"   - {r.nombre_area} ({sup}): {r.motivo_exclusion}")
    print("\n" + "=" * 62)
    print(f" SUPERFICIE PROTEGIDA DE SALTA: {tot:,.0f} ha".replace(",", "."))
    for j, s in inc.groupby("jurisdiccion").superficie_ha.agg(["sum", "size"]).iterrows():
        print(f"   {j:<11}{s['sum']:>14,.0f} ha  ({int(s['size'])} áreas)".replace(",", "."))
    print(f"   = {100 * tot / SUPERFICIE_SALTA_HA:.1f} % del territorio provincial".replace(".", ","))
    print(f"   Última área creada: {int(inc.anio_creacion.max())}")
    print("=" * 62)
    return df


if __name__ == "__main__":
    main()
```
