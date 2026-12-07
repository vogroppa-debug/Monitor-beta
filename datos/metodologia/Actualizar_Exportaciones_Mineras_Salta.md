# Actualización — Exportaciones mineras de Salta por rubro

Genera `Exportaciones_Mineras_Salta_rubro_anual.csv`: el **valor FOB exportado** de los productos
mineros de Salta, abierto por grupo y rubro, de **2019 al primer trimestre de 2026**, en millones
de dólares corrientes. 120 filas = 15 rubros × 8 períodos.

Es el complemento en valor del dataset de producción física
(`Produccion_Minera_Salta_sustancia_anual.csv`). Qué significa cada cosa y cuáles son sus límites
está en `Metodologia_Exportaciones_Mineras_Salta.md`.

## Lo que no se deduce mirando el portal

**Este dataset no es redundante con el tema `exportaciones` del sitio, y la razón importa.** El
Monitor ya publica las exportaciones de Salta desde el INDEC, pero **el secreto estadístico
esconde el oro en 2021, 2024 y 2025**: el valor queda dentro de «Manufacturas de origen
industrial (confidencial)» y no se puede separar. Esta serie provincial sí lo muestra.

En 2022, uno de los dos años plenamente comparables, las dos fuentes coinciden casi al dólar:
**213,582 contra 213,632 millones, 0,02 % de diferencia**. El script hace ese cotejo en cada
corrida contra el archivo del INDEC que ya está en `datos-drive`.

**Tres cosas del archivo de origen que hay que tener presentes:**

1. **`periodo` mezcla años con un trimestre.** Siete años y «1° Trimestre 2026» en la misma
   columna. El script la parte en `anio`, `periodo` (la etiqueta original) y `cobertura`
   (`Anual` / `1° trimestre`). **Para la serie comparable hay que filtrar
   `cobertura == "Anual"`.**
2. **Cero y vacío son cosas distintas**, al revés que en el dataset de producción: 12 ceros
   explícitos (exportación que redondea a cero, menos de 50.000 dólares) y 53 celdas vacías (sin
   exportación registrada).
3. **Un rubro lleva una coma adentro** —«Gránulos, tasquiles y polvo de mármol y arenisca»— y
   viene entrecomillado. Hay que leerlo con el módulo `csv`, no partiendo por comas.

El recurso se resuelve por la **API de CKAN** (`package_show?id=exportaciones-mineras-grupo-rubro-salta-2019-2026`),
no por URL fija: el portal cambia la ruta de descarga en cada actualización. Hay URL de respaldo
y el script avisa cuando tiene que usarla.

## 1. Requisitos

Sólo la biblioteca estándar de Python 3.

Para que los dos cotejos corran hacen falta dos archivos que ya están en `datos-drive`:
`Salta_exportaciones_INDEC_rubro_destino_desde_2021.csv` y
`Produccion_Minera_Salta_sustancia_anual.csv`. Si falta alguno, el script avisa y sigue, pero el
dataset queda sin su control externo.

## 2. Correr el script

```powershell
cd G:\Documents\CESS\Indicadores\datos-drive
```

```powershell
python actualizar_exportaciones_mineras_salta.py --refrescar
```

La descarga son 9 KB. El caché va a `fuentes/produccion_minera_salta/`, junto con el de
producción minera. Sin `--refrescar` reutiliza lo que ya está.

Opciones: `--salida DIR`, `--fuentes DIR`, `--refrescar`, `--detalle`.

## 3. Verificar antes de dar por buena la actualización

1. **El formato numérico.** Tiene que decir **`configuracion inglesa`**. Acá no es un trámite: el
   cobre de 2024 vale `2.371`, que en configuración latina serían 2.371 millones de dólares y en
   inglesa son 2,371 millones. Si alguna vez dijera `latina` o `ambigua`, **parar**: los números
   estarían mal por un factor de mil.

2. **El cotejo contra el INDEC.** Tiene que imprimir los cinco años de 2021 a 2025 y distinguir
   los comparables de los que están bajo secreto. Hoy:

   | año | resultado |
   |---|---|
   | 2021 | bajo secreto estadístico, no comparable |
   | **2022** | **+0,02 %** |
   | 2023 | −5,28 % |
   | 2024 | bajo secreto estadístico, no comparable |
   | 2025 | bajo secreto estadístico, no comparable |

   **Que un año pase de «bajo secreto» a comparable es una buena noticia, no un error**: quiere
   decir que el INDEC levantó el secreto de ese rubro. Lo que hay que mirar es que los años que
   ya eran comparables sigan dando lo mismo.

3. **El panel.** 15 rubros × 8 períodos = 120 filas, 0 faltantes, 0 repetidas y **0 filas
   «Total»**. Si apareciera una fila «Total», hay riesgo de doble conteo y el script lo marca.

4. **Cero contra vacío.** `55 con valor positivo, 12 en cero explicito, 53 vacias`. Si esos
   números se mueven sin que haya un período nuevo, algo cambió en el origen.

5. **`provisorio` constante por período**: `0 periodos mezclados`. Hoy son provisorios 2024,
   2025 y el primer trimestre de 2026.

6. **Los valores de control** — los doce tienen que dar `OK`:

| control | valor |
|---|---|
| Filas · rubros · períodos | 120 · 15 · 8 |
| Celdas vacías · ceros explícitos | 53 · 12 |
| Oro 2022 | 213,582 M US$ |
| Boratos 2019 | 31,142 M US$ |
| Litio 2025 | 134,3 M US$ |
| Total minero 2019 | 49,775 M US$ |
| Total minero 2025 | 502,5 M US$ |
| Total 1° trimestre 2026 | 202,3 M US$ |
| Cotejo INDEC 2022, diferencia | 0,02 % |

   **Ojo con las cifras provisorias.** 2024, 2025 y el trimestre de 2026 pueden cambiar cuando
   la fuente los dé por definitivos: si un control de esos años falla, probablemente no sea un
   error sino una revisión. Hay que confirmarlo contra el portal antes de actualizar la lista
   `CONTROLES` del script y las tablas de la metodología.

7. **El precio implícito del doré.** El script cruza este dataset con el de producción física y
   publica el valor exportado por onza producida. **No es un pase/falla**: sirve para ver que
   las dos series están en el mismo orden de magnitud y que el implícito sigue al precio
   internacional del oro, quedando por debajo —como corresponde a un producto sin refinar—. Si
   ese cociente se despegara, es señal de que una de las dos series cambió de definición.

8. **El período nuevo.** Revisar a mano que los rubros que venían exportando sigan apareciendo y
   que el trimestre parcial no se haya colado como si fuera un año.

## 4. Qué hacer con el CSV

**Hoy no alimenta ningún tema del sitio**: es un dataset suelto, en `datos-drive/`. Si alguna vez
se arma el tablero, dos cuidados de diseño:

- **Filtrar `cobertura == "Anual"`** para cualquier serie temporal, o el trimestre parcial
  aparece como si fuera un año entero.
- Marcar los períodos con `provisorio = 1`.

A diferencia del dataset de producción física, acá **los totales sí son sumables**: la unidad es
única, millones de dólares FOB corrientes.

Si se sumara al sitio, conviene copiar también la metodología:

```powershell
Copy-Item G:\Documents\CESS\Indicadores\datos-drive\Metodologia_Exportaciones_Mineras_Salta.md,G:\Documents\CESS\Indicadores\datos-drive\Actualizar_Exportaciones_Mineras_Salta.md G:\Documents\CESS\Indicadores\sitio-indicadores\datos\metodologia\ -Force
```

## 5. Lo que queda afuera

- **La apertura por país de destino**: el portal no la publica para la serie minera.
- **Dólares constantes**: la serie es FOB corriente y así se publica.
- **La reconciliación con los rubros del INDEC más allá del oro**: el litio y los boratos caen
  dentro de «Productos químicos inorgánicos», que incluye otras cosas y no se puede separar con
  lo publicado.

## Script completo

Es el mismo archivo que `datos-drive/actualizar_exportaciones_mineras_salta.py`, copiado acá
para que el runbook se sostenga solo.

```python
# -*- coding: utf-8 -*-
"""
Exportaciones mineras de Salta por grupo y rubro -- 2019 al 1er trimestre de 2026.

Genera:

    Exportaciones_Mineras_Salta_rubro_anual.csv

ORIGEN
    Portal de datos abiertos de Salta (CKAN), organismo "Ministerio de Produccion y Mineria",
    licencia CC-BY, dataset `exportaciones-mineras-grupo-rubro-salta-2019-2026`. La fuente que
    declara el archivo es "DGE y Censo de Salta / INDEC".

    Es el complemento en VALOR del dataset de produccion fisica
    (Produccion_Minera_Salta_sustancia_anual.csv): aquel mide volumenes declarados al canon,
    este mide dolares exportados.

POR QUE NO ES REDUNDANTE CON EL TEMA `exportaciones` DEL SITIO
    El sitio publica las exportaciones de Salta desde el INDEC (COMEX, provincia de origen),
    pero el SECRETO ESTADISTICO esconde el oro de Salta en 2021, 2024 y 2025: el valor aparece
    dentro de "Manufacturas de origen industrial (confidencial)" y no se puede separar. Esta
    serie provincial si lo muestra. En 2022, el unico anio plenamente comparable junto con 2023,
    las dos fuentes dan practicamente el mismo numero (213,582 contra 213,632 millones: 0,02 %
    de diferencia). El script coteja los dos archivos en cada corrida.

TRES COSAS DEL ARCHIVO QUE HAY QUE SABER
    1. `periodo` MEZCLA anios con un trimestre: siete anios y "1° Trimestre 2026". Sumar o
       graficar por `periodo` compara un trimestre contra anios enteros. Por eso la salida parte
       la columna en `anio`, `periodo` (la etiqueta original, intacta) y `cobertura`.
    2. CERO Y VACIO SON COSAS DISTINTAS, al reves que en el dataset de produccion: hay 53 celdas
       vacias (sin exportacion registrada) y 12 ceros explicitos (exportacion redondeada a cero,
       menos de 50.000 dolares). Ninguno de los dos se toca.
    3. `cifra_provisoria` es constante por periodo: No hasta 2023, Si desde 2024.

UNIDAD
    Millones de dolares FOB CORRIENTES, sin deflactar. Es una unidad unica, asi que -- a
    diferencia del dataset de produccion fisica -- aca los totales SI son sumables.

Formato de salida (convencion del repo): separador ',', decimal '.', sin separador de miles,
UTF-8 con BOM.

Correr:  python actualizar_exportaciones_mineras_salta.py [--salida DIR] [--fuentes DIR]
                                                          [--refrescar] [--detalle]
"""

import argparse
import collections
import csv
import io
import json
import os
import re
import statistics
import sys
import urllib.request

try:
    sys.stdout.reconfigure(encoding="utf-8")
except Exception:
    pass

RAIZ = os.path.dirname(os.path.abspath(__file__))
UA = {"User-Agent": "Mozilla/5.0 (compatible; CESS-Indicadores/1.0)"}
PORTAL = "https://datospublicos.salta.gob.ar"

DATASET = "exportaciones-mineras-grupo-rubro-salta-2019-2026"
ARCHIVO_CACHE = "05_exportaciones_mineras_rubro.csv"
# URL vigente al 7-dic-2026; solo se usa si la API de CKAN no responde.
RESPALDO = (PORTAL + "/dataset/440e895c-48fe-4ccf-9ac5-16db35c03520/resource/"
            "bcc1e4e7-29df-4f2e-8bc9-cf243204320c/download/"
            "05_exportaciones_mineras_rubro_salta_2019_2026.csv")

SALIDA = "Exportaciones_Mineras_Salta_rubro_anual.csv"
CAMPOS = ["anio", "periodo", "cobertura", "provisorio", "grupo_minero", "rubro",
          "valor_fob_millones_usd"]

COBERTURA_ANUAL = "Anual"

# Archivos locales con los que se coteja. Si faltan, el script avisa y sigue.
INDEC_CSV = "Salta_exportaciones_INDEC_rubro_destino_desde_2021.csv"
PRODUCCION_CSV = "Produccion_Minera_Salta_sustancia_anual.csv"
# El oro de Salta se exporta como dore y el INDEC lo clasifica en este rubro.
RUBRO_INDEC_ORO = "Piedras y metales preciosos"
RUBRO_ORO = "Oro"
SUSTANCIA_ORO = "Dore Oro y Plata"

incidencias = []


def inc(msg):
    incidencias.append(msg)


# --------------------------------------------------------------------------- descarga y escritura

def bajar(url, destino, nombre, refrescar=False):
    """Bytes del recurso, con cache permanente en `destino`."""
    os.makedirs(destino, exist_ok=True)
    ruta = os.path.join(destino, nombre)
    if os.path.exists(ruta) and not refrescar:
        with open(ruta, "rb") as f:
            return f.read()
    req = urllib.request.Request(url, headers=UA)
    try:
        with urllib.request.urlopen(req, timeout=180) as r:
            datos = r.read()
    except Exception as e:
        inc("no se pudo bajar %s (%s): %s" % (nombre, url, e))
        return None
    with open(ruta, "wb") as f:
        f.write(datos)
    return datos


def url_del_recurso(destino, refrescar=False):
    """URL del CSV, resuelta por la API de CKAN. Cae al respaldo si no responde."""
    api = PORTAL + "/api/3/action/package_show?id=" + DATASET
    crudo = bajar(api, destino, "package_show_exportaciones.json", refrescar)
    if crudo:
        try:
            paquete = json.loads(crudo.decode("utf-8"))["result"]
            for r in paquete.get("resources", []):
                if (r.get("format") or "").upper() == "CSV" and r.get("url"):
                    print("   recurso: %s" % r.get("name"))
                    return r["url"]
        except Exception as e:
            inc("no se pudo leer la API de CKAN: %s" % e)
    inc("se usa la URL de respaldo del recurso: la API de CKAN no sirvio una")
    return RESPALDO


def fmt_num(v):
    """Numero para el CSV: sin separador de miles y sin '.0' decorativo.

    El cero explicito se conserva como '0', que NO es lo mismo que la celda vacia.
    """
    if v is None:
        return ""
    if float(v).is_integer():
        return "%d" % int(round(v))
    return ("%.6f" % v).rstrip("0").rstrip(".")


def escribir_csv(ruta, campos, filas):
    with open(ruta, "w", encoding="utf-8-sig", newline="") as f:
        w = csv.DictWriter(f, fieldnames=campos)
        w.writeheader()
        for fila in filas:
            salida = dict(fila)
            salida["valor_fob_millones_usd"] = fmt_num(fila["valor_fob_millones_usd"])
            w.writerow({c: salida[c] for c in campos})
    print("   %s  (%d filas)" % (ruta, len(filas)))


# ------------------------------------------------------------------- formato numerico y lectura

def detectar_configuracion(valores):
    """Configuracion numerica de una columna: 'inglesa', 'latina' o 'ambigua', con su criterio.

    Es la comprobacion decisiva, y en este archivo no es un tramite: '2.371' (cobre 2024) seria
    2.371 millones de dolares leido en configuracion latina y 2,371 millones leido en inglesa.
    La columna se decide entera, no valor por valor.
    """
    vals = [v for v in valores if v]
    ambos = [v for v in vals if "." in v and "," in v]
    if ambos:
        # Regla del ultimo separador: el que aparece mas a la derecha es el decimal.
        ultimo = ambos[0].rfind(".") > ambos[0].rfind(",")
        return ("inglesa" if ultimo else "latina",
                "regla del ultimo separador sobre %d valores con ambos separadores" % len(ambos))
    con_coma = [v for v in vals if "," in v]
    con_punto = [v for v in vals if "." in v]
    if con_coma and not con_punto:
        grupos3 = all(len(p) == 3 for v in con_coma for p in v.split(",")[1:])
        return ("latina" if not grupos3 else "ambigua",
                "solo comas; %s" % ("decimales que no agrupan de a 3" if not grupos3
                                    else "todos los grupos de a 3: no se puede decidir"))
    if con_punto and not con_coma:
        decimales = {len(v.split(".")[-1]) for v in con_punto}
        if decimales - {3}:
            return ("inglesa",
                    "solo puntos, con %s decimales: no agrupan de a 3, el punto es decimal"
                    % "/".join(str(d) for d in sorted(decimales)))
        return ("ambigua", "solo puntos y todos con 3 digitos detras: no se puede decidir")
    return ("inglesa", "ningun separador en la columna")


def numero(s, etiqueta):
    """Texto -> float en configuracion inglesa. Audita lo que no parsea."""
    t = str(s).strip()
    if not t:
        return None
    if "," in t:
        inc("coma en un campo numerico (%s): %r" % (etiqueta, s))
        return None
    try:
        return float(t)
    except ValueError:
        inc("valor no numerico (%s): %r" % (etiqueta, s))
        return None


def partir_periodo(p):
    """'2019' -> (2019, 'Anual');  '1° Trimestre 2026' -> (2026, '1° trimestre')."""
    t = str(p).strip()
    if t.isdigit():
        return int(t), COBERTURA_ANUAL
    m = re.search(r"(\d{4})\s*$", t)
    if not m:
        inc("periodo que no se puede interpretar: %r" % p)
        return None, ""
    etiqueta = t[:m.start()].strip()
    cobertura = (etiqueta[0] + etiqueta[1:].lower()) if etiqueta else COBERTURA_ANUAL
    return int(m.group(1)), cobertura


def leer(datos):
    """Las 120 filas del archivo del portal, normalizadas."""
    texto = datos.decode("utf-8-sig")
    filas = []
    crudos = []
    # El rubro "Granulos, tasquiles y polvo de marmol y arenisca" lleva una coma adentro y viene
    # entrecomillado: hay que leerlo con el modulo csv, no partiendo por comas.
    for r in csv.DictReader(io.StringIO(texto), delimiter=","):
        periodo = (r.get("periodo") or "").strip()
        rubro = (r.get("rubro_producto") or "").strip()
        if not periodo or not rubro:
            continue
        crudo = (r.get("valor_fob_millones_usd") or "").strip()
        crudos.append(crudo)
        anio, cobertura = partir_periodo(periodo)
        prov = (r.get("cifra_provisoria") or "").strip()
        if prov not in ("Sí", "Si", "No"):
            inc("cifra_provisoria con un valor inesperado (%s %s): %r" % (rubro, periodo, prov))
        filas.append({
            "anio": anio,
            "periodo": periodo,
            "cobertura": cobertura,
            "provisorio": 1 if prov in ("Sí", "Si") else 0,
            "grupo_minero": (r.get("grupo_minero") or "").strip(),
            "rubro": rubro,
            "valor_fob_millones_usd": numero(crudo, "%s %s" % (rubro, periodo)),
        })
    config, criterio = detectar_configuracion(crudos)
    print("   %d filas | configuracion %s (%s)" % (len(filas), config, criterio))
    if config != "inglesa":
        inc("la columna de valor viene en configuracion %s: el script lee en inglesa y los "
            "valores serian incorrectos" % config)
    return filas


# ------------------------------------------------------------------------------- verificaciones

def verif_panel(filas):
    """15 rubros x 8 periodos, una vez cada uno, y ninguna fila 'Total'."""
    rubros = sorted({f["rubro"] for f in filas})
    periodos = sorted({f["periodo"] for f in filas}, key=lambda p: partir_periodo(p)[0] * 10
                      + (0 if _es_anual(p) else 1))
    c = collections.Counter((f["rubro"], f["periodo"]) for f in filas)
    faltan = [(r, p) for r in rubros for p in periodos if (r, p) not in c]
    repes = [k for k, n in c.items() if n > 1]
    for r, p in faltan:
        inc("falta la fila %s %s" % (r, p))
    for r, p in repes:
        inc("fila repetida: %s %s" % (r, p))
    totales = [r for r in rubros if r.strip().lower().startswith("total")]
    for r in totales:
        inc("hay un rubro 'Total' en la fuente: cuidado con el doble conteo (%r)" % r)
    print("   panel: %d rubros x %d periodos = %d filas (%d faltantes, %d repetidas, "
          "%d filas 'Total')" % (len(rubros), len(periodos), len(filas), len(faltan),
                                 len(repes), len(totales)))
    return rubros, periodos


def _es_anual(periodo):
    return str(periodo).strip().isdigit()


def verif_cero_vacio(filas):
    """Cero y vacio NO son lo mismo en esta fuente, y se cuentan por separado."""
    vacios = sum(1 for f in filas if f["valor_fob_millones_usd"] is None)
    ceros = sum(1 for f in filas if f["valor_fob_millones_usd"] == 0)
    positivos = len(filas) - vacios - ceros
    print("   celdas: %d con valor positivo, %d en cero explicito, %d vacias"
          % (positivos, ceros, vacios))
    print("      el cero es exportacion redondeada a cero; el vacio es ausencia de registro")
    return vacios, ceros


def verif_provisorio(filas):
    """`cifra_provisoria` tiene que ser constante dentro de cada periodo."""
    por = collections.defaultdict(set)
    for f in filas:
        por[f["periodo"]].add(f["provisorio"])
    mal = [p for p, v in por.items() if len(v) != 1]
    for p in mal:
        inc("el periodo %s mezcla filas provisorias y definitivas" % p)
    provisorios = sorted(p for p, v in por.items() if v == {1})
    print("   provisorio: %d periodos mezclados; provisorios: %s"
          % (len(mal), ", ".join(provisorios) or "ninguno"))


def verif_indec(filas, carpeta, detalle=False):
    """Coteja el oro contra el INDEC, declarando los anios que el INDEC tiene bajo secreto.

    El INDEC publica el dore de Salta en el rubro "Piedras y metales preciosos" solo cuando el
    secreto estadistico no lo tapa; el resto de los anios el valor queda dentro de
    "Manufacturas de origen industrial (confidencial)" y NO es comparable. Esos anios se
    informan como no comparables en vez de contarse como diferencia.
    """
    ruta = os.path.join(carpeta, INDEC_CSV)
    if not os.path.exists(ruta):
        inc("no esta %s: el cotejo contra el INDEC no se pudo hacer" % INDEC_CSV)
        print("   cotejo contra el INDEC: NO SE PUDO (falta %s)" % INDEC_CSV)
        return None
    indec = collections.defaultdict(float)
    cubiertos = set()
    with io.open(ruta, encoding="utf-8-sig", newline="") as f:
        for r in csv.DictReader(f):
            try:
                anio = int(r["anio"])
            except (TypeError, ValueError, KeyError):
                continue
            cubiertos.add(anio)
            if (r.get("rubro") or "").strip() == RUBRO_INDEC_ORO:
                try:
                    indec[anio] += float(r["fob_usd"]) / 1e6
                except (TypeError, ValueError):
                    continue
    propio = {f["anio"]: f["valor_fob_millones_usd"] for f in filas
              if f["rubro"] == RUBRO_ORO and _es_anual(f["periodo"])}
    # Solo se coteja dentro de los anios que cubre el archivo del INDEC: 2019 y 2020 quedan
    # afuera porque esa base arranca en 2021.
    anios = sorted(a for a in propio if a in cubiertos)
    fuera = sorted(a for a in propio if a not in cubiertos and propio[a] is not None)
    comparables, secreto, dif_2022 = 0, 0, None
    print("   cotejo contra el INDEC (oro contra 'Piedras y metales preciosos'):")
    if fuera:
        print("      %s fuera de la cobertura del archivo del INDEC (arranca en %d)"
              % (", ".join(str(a) for a in fuera), min(cubiertos)))
    for a in anios:
        p, i = propio.get(a), indec.get(a, 0.0)
        if p is None:
            continue
        if i <= 0:
            secreto += 1
            print("      %d  %9.3f  |  el INDEC lo tiene bajo secreto estadistico: "
                  "no comparable" % (a, p))
            continue
        comparables += 1
        pct = 100.0 * (i - p) / p if p else 0.0
        if a == 2022:
            dif_2022 = round(abs(pct), 2)
        print("      %d  %9.3f  |  INDEC %9.3f  |  diferencia %+6.2f %%" % (a, p, i, pct))
    print("      %d anios comparables, %d bajo secreto estadistico" % (comparables, secreto))
    return dif_2022


def control_precio_implicito(filas, carpeta):
    """Precio implicito por onza, cruzando con la produccion fisica. Solo plausibilidad.

    No es un pase/falla: el dore no es oro puro, y lo exportado en un anio no es lo producido en
    ese anio. Sirve para ver que las dos series estan en el mismo orden de magnitud.
    """
    ruta = os.path.join(carpeta, PRODUCCION_CSV)
    if not os.path.exists(ruta):
        print("   precio implicito: no esta %s, se omite" % PRODUCCION_CSV)
        return
    onzas = {}
    with io.open(ruta, encoding="utf-8-sig", newline="") as f:
        for r in csv.DictReader(f):
            if r["sustancia"] == SUSTANCIA_ORO and r["produccion"]:
                onzas[int(r["anio"])] = float(r["produccion"])
    print("   precio implicito del dore (valor exportado / onzas producidas), solo orientativo:")
    for f in sorted((x for x in filas if x["rubro"] == RUBRO_ORO and _es_anual(x["periodo"])),
                    key=lambda x: x["anio"]):
        oz = onzas.get(f["anio"])
        if oz and f["valor_fob_millones_usd"]:
            print("      %d  %8.0f US$/onza" % (f["anio"],
                                                f["valor_fob_millones_usd"] * 1e6 / oz))


def saltos_de_magnitud(filas, detalle=False):
    """Valores a mas de 100x de la mediana de su rubro.

    En una fuente mal parseada seria la firma de un separador mal leido. Aca el formato numerico
    ya se verifico inglesa, asi que lo que aparezca es dato real: se informa y NO se corrige.
    """
    marcados = []
    por = collections.defaultdict(list)
    for f in filas:
        if f["valor_fob_millones_usd"]:
            por[f["rubro"]].append(f)
    for rubro, lista in sorted(por.items()):
        if len(lista) < 3:
            continue
        med = statistics.median(x["valor_fob_millones_usd"] for x in lista)
        if not med:
            continue
        for f in lista:
            r = f["valor_fob_millones_usd"] / med
            if r > 100 or r < 0.01:
                marcados.append((rubro, f["periodo"], f["valor_fob_millones_usd"], r))
    print("   saltos de orden de magnitud: %d (dato real, no artefacto de parseo)" % len(marcados))
    for rubro, periodo, v, r in (marcados if detalle else marcados[:6]):
        print("      %-34s %-18s %10s  (%.0fx la mediana del rubro)"
              % (rubro, periodo, fmt_num(v), r))
    return marcados


def _total(filas, periodo):
    return round(sum(f["valor_fob_millones_usd"] or 0 for f in filas
                     if f["periodo"] == periodo), 3)


def _celda(filas, rubro, periodo):
    for f in filas:
        if f["rubro"] == rubro and f["periodo"] == periodo:
            return f["valor_fob_millones_usd"]
    return None


def resumen(filas, periodos):
    print("\n   exportaciones mineras por periodo y grupo (millones de US$ FOB):")
    grupos = ["Metalíferos", "No metalíferos", "Rocas de aplicación"]
    print("      %-18s %10s %14s %16s %12s" % ("periodo", "metalif.", "no metalif.",
                                               "rocas aplic.", "TOTAL"))
    for p in periodos:
        vals = []
        for g in grupos:
            vals.append(round(sum(f["valor_fob_millones_usd"] or 0 for f in filas
                                  if f["periodo"] == p and f["grupo_minero"] == g), 1))
        print("      %-18s %10.1f %14.1f %16.1f %12.1f" % (p, vals[0], vals[1], vals[2],
                                                           round(sum(vals), 1)))


CONTROLES = [
    ("filas", lambda f, r, p, v, c, d: len(f), 120),
    ("rubros", lambda f, r, p, v, c, d: len(r), 15),
    ("periodos", lambda f, r, p, v, c, d: len(p), 8),
    ("celdas vacias", lambda f, r, p, v, c, d: v, 53),
    ("ceros explicitos", lambda f, r, p, v, c, d: c, 12),
    ("Oro 2022 (M US$)", lambda f, r, p, v, c, d: _celda(f, "Oro", "2022"), 213.582),
    ("Boratos 2019 (M US$)", lambda f, r, p, v, c, d: _celda(f, "Boratos", "2019"), 31.142),
    ("Litio 2025 (M US$)", lambda f, r, p, v, c, d: _celda(f, "Litio", "2025"), 134.3),
    ("total minero 2019 (M US$)", lambda f, r, p, v, c, d: _total(f, "2019"), 49.775),
    ("total minero 2025 (M US$)", lambda f, r, p, v, c, d: _total(f, "2025"), 502.5),
    ("total 1er trimestre 2026 (M US$)",
     lambda f, r, p, v, c, d: _total(f, "1° Trimestre 2026"), 202.3),
    ("cotejo INDEC 2022, diferencia %", lambda f, r, p, v, c, d: d, 0.02),
]


def verif_control(filas, rubros, periodos, vacios, ceros, dif_2022):
    ok = 0
    for etiqueta, fn, esperado in CONTROLES:
        valor = fn(filas, rubros, periodos, vacios, ceros, dif_2022)
        if valor == esperado:
            ok += 1
            marca = "OK "
        else:
            marca = "!! "
            inc("control '%s': se esperaba %s y da %s" % (etiqueta, esperado, valor))
        print("      %s%-36s %12s  (esperado %s)" % (marca, etiqueta, valor, esperado))
    print("   valores de control: %d de %d" % (ok, len(CONTROLES)))


# ------------------------------------------------------------------------------------- principal

def main():
    ap = argparse.ArgumentParser(
        description="Exportaciones mineras de Salta por grupo y rubro (portal de datos de Salta)")
    ap.add_argument("--salida", default=RAIZ, help="Carpeta de salida (por defecto, datos-drive/)")
    ap.add_argument("--fuentes", default=os.path.join(RAIZ, "fuentes", "produccion_minera_salta"),
                    help="Cache de los archivos originales")
    ap.add_argument("--refrescar", action="store_true",
                    help="Vuelve a bajar todo, incluso lo cacheado")
    ap.add_argument("--detalle", action="store_true",
                    help="Lista todos los saltos de magnitud")
    args = ap.parse_args()

    print("A. El recurso en el portal de datos de Salta")
    url = url_del_recurso(args.fuentes, args.refrescar)
    datos = bajar(url, args.fuentes, ARCHIVO_CACHE, args.refrescar)
    if datos is None:
        raise SystemExit("no se pudo bajar el archivo de exportaciones mineras")

    print("B. Lectura y verificacion del formato numerico")
    filas = leer(datos)
    if not filas:
        raise SystemExit("el archivo vino vacio")

    print("C. Verificaciones")
    rubros, periodos = verif_panel(filas)
    vacios, ceros = verif_cero_vacio(filas)
    verif_provisorio(filas)
    dif_2022 = verif_indec(filas, args.salida, args.detalle)
    control_precio_implicito(filas, args.salida)
    saltos_de_magnitud(filas, args.detalle)
    verif_control(filas, rubros, periodos, vacios, ceros, dif_2022)
    resumen(filas, periodos)

    print("\nD. Escritura")
    filas.sort(key=lambda f: (f["grupo_minero"], f["rubro"], f["anio"],
                              0 if _es_anual(f["periodo"]) else 1))
    escribir_csv(os.path.join(args.salida, SALIDA), CAMPOS, filas)

    if incidencias:
        print("\nINCIDENCIAS (%d):" % len(incidencias))
        for i, m in enumerate(incidencias, 1):
            print("  %2d. %s" % (i, m))
    else:
        print("\nSin incidencias.")


if __name__ == "__main__":
    main()
```
