# Actualización — Producción minera de Salta por sustancia

Genera `Produccion_Minera_Salta_sustancia_anual.csv`: el volumen anual declarado de **18
sustancias** —13 minerales y 5 rocas de aplicación— en la provincia de Salta, **2016–2025**, con
su unidad de medida.

Qué significa cada cosa y cuáles son sus límites está en
`Metodologia_Produccion_Minera_Salta.md`. Lo imprescindible, antes de tocar nada: **es una
declaración de canon minero, no un inventario de producción**. Una celda vacía significa «no
declarado», nunca cero, y 59 de las 180 celdas están vacías. Y **no hay un total sumable**:
conviven toneladas, metros cúbicos, metros cuadrados, toneladas métricas secas y onzas.

## Lo que no se deduce mirando el portal

La producción minera está **partida en tres archivos** del mismo organismo, y el enlace que uno
encuentra primero es sólo uno de ellos:

| archivo | qué trae | filas | separador |
|---|---|---|---|
| `03_produccion_minera_sustancias_salta_2016_2025.csv` | 13 sustancias | 130 | `,` |
| `04_produccion_rocas_aplicacion_salta_2016_2025.csv` | 5 rocas de aplicación | 50 | `,` |
| `19_mineria_hidrocarburos_produccion.csv` | las mismas sustancias, sin celdas vacías | 83 | `;` |

**El tercero no aporta dato nuevo: aporta un control.** Repite las mismas cifras en otro formato,
y el script las coteja una por una en cada corrida.

Ese tercer archivo se titula «Producción Minera **e Hidrocarburos**» y no trae ningún
hidrocarburo; su descripción menciona áridos y rocas que tampoco trae. No es un error del
script: es así en el origen.

Los tres recursos se resuelven por la **API de CKAN** (`package_show?id=<nombre-del-dataset>`),
no por URL fija: el portal cambia la ruta de descarga en cada actualización. Hay URL de respaldo
por si la API no responde, y el script avisa cuando tiene que usarla.

## 1. Requisitos

Sólo la biblioteca estándar de Python 3. No hace falta `pandas` ni `openpyxl`.

## 2. Correr el script

```powershell
cd G:\Documents\CESS\Indicadores\datos-drive
```

```powershell
python actualizar_produccion_minera_salta.py --refrescar
```

La descarga son unos 20 KB en tres archivos, cacheados en `fuentes/produccion_minera_salta/`.
Sin `--refrescar` reutiliza lo que ya está.

Para ver el mapa completo de unidades y todos los saltos de magnitud:

```powershell
python actualizar_produccion_minera_salta.py --detalle
```

Opciones: `--salida DIR`, `--fuentes DIR`, `--refrescar`, `--detalle`.

## 3. Verificar antes de dar por buena la actualización

1. **El formato numérico.** Las tres fuentes tienen que leerse en **configuración inglesa**. El
   script lo decide por columna y lo imprime con su criterio. Si alguna dijera «latina» o
   «ambigua», **parar**: los números estarían mal y hay que revisar la fuente antes de publicar.

2. **El cotejo cruzado.** Tiene que decir **83 celdas, 0 diferencias**. Es el control más fuerte
   que admite este dataset. Si el portal agrega un año, el número sube y hay que actualizar el
   control correspondiente, pero las diferencias tienen que seguir en cero.

3. **El panel.** 18 sustancias × 10 años = 180 filas, 0 faltantes, 0 repetidas.

4. **Las unidades.** `0 con unidad inconsistente`. Si una sustancia cambia de unidad entre años,
   la comparación temporal de esa fila deja de valer y hay que decirlo.

5. **Los valores de control** — los doce tienen que dar `OK`:

| control | valor |
|---|---|
| Filas · sustancias · años | 180 · 18 · 10 |
| Celdas con dato | 121 de 180 |
| Celdas cotejadas contra el portal | 83 |
| Boratos 2025 | 96.087 tn |
| Áridos 2016 | 123.295 m³ |
| Arcilla 2023 | 581.775 tn |
| Doré oro y plata 2021 | 110.861 onzas |
| Diatomita, años con dato | 0 |

   **Estos valores cambian cuando el portal publica un año nuevo.** Si cambian los años ya
   publicados, el organismo revisó la serie: eso hay que mirarlo antes de actualizar la lista
   `CONTROLES` del script y las tablas de la metodología.

6. **Los saltos de orden de magnitud.** Hoy hay **uno**: el carbonato de litio en 2025, a 148
   veces la mediana de su propia serie. **No es un error de parseo** —el formato ya se verificó—
   sino el cambio de forma mineral declarada que explica la metodología. Si aparecen saltos
   nuevos, revisarlos uno por uno antes de publicar; si son reales, documentarlos, no
   corregirlos.

7. **El año nuevo.** Revisar a mano que las sustancias que venían declarando sigan declarando, y
   que las que se cortan (Yeso, Caliza y Lajas desde 2020, Cloruro de Litio desde 2024) no hayan
   vuelto sin aviso.

## 4. Qué hacer con el CSV

**Hoy no alimenta ningún tema del sitio**: es un dataset suelto, en `datos-drive/`. Ya está en
formato largo y listo para un adaptador si alguna vez se arma el tablero. Si se arma, el
problema de diseño a resolver es el de las unidades: no hay un total sumable, así que los
gráficos tienen que separarse por unidad o por sustancia.

Si se sumara al sitio, conviene copiar también la metodología:

```powershell
Copy-Item G:\Documents\CESS\Indicadores\datos-drive\Metodologia_Produccion_Minera_Salta.md,G:\Documents\CESS\Indicadores\datos-drive\Actualizar_Produccion_Minera_Salta.md G:\Documents\CESS\Indicadores\sitio-indicadores\datos\metodologia\ -Force
```

## 5. Lo que queda afuera

- **Las exportaciones mineras** por grupo y rubro (2019 al 1° trimestre de 2026, 120 filas en
  millones de US$ FOB), que publica el mismo organismo. Es valor, no producción física: está en el
  dataset hermano `Exportaciones_Mineras_Salta_rubro_anual.csv`, con su runbook
  `Actualizar_Exportaciones_Mineras_Salta.md`. Los dos comparten el caché en
  `fuentes/produccion_minera_salta/`, y el script de exportaciones lee este CSV para calcular el
  precio implícito por onza del doré.
- **La apertura por departamento o por yacimiento**: el portal no la publica.
- **El empalme con la Secretaría de Minería de la Nación**, que usa otra metodología y otra
  clasificación y no cerraría con ésta.

## Script completo

Es el mismo archivo que `datos-drive/actualizar_produccion_minera_salta.py`, copiado acá para
que el runbook se sostenga solo.

```python
# -*- coding: utf-8 -*-
"""
Produccion minera fisica de Salta por sustancia -- serie anual 2016-2025.

Genera:

    Produccion_Minera_Salta_sustancia_anual.csv

ORIGEN
    Portal de datos abiertos de Salta (CKAN), organismo "Ministerio de Produccion y Mineria",
    licencia CC-BY. Los tres archivos salen de la misma oficina: Secretaria de Mineria y Energia
    de la Provincia -- Subprograma Canon y Estadisticas Mineras.

        03_produccion_minera_sustancias_salta_2016_2025.csv   13 sustancias x 10 anios  (sep ',')
        04_produccion_rocas_aplicacion_salta_2016_2025.csv     5 rocas     x 10 anios  (sep ',')
        19_mineria_hidrocarburos_produccion.csv               83 filas, solo cotejo    (sep ';')

    El tercero NO aporta dato nuevo: repite las mismas cifras de sustancias sin las celdas
    vacias, en otro formato. Se baja para cotejar uno contra otro en cada corrida.

QUE ES ESTE DATO, Y QUE NO
    Es una DECLARACION DE CANON MINERO, no un inventario de produccion. Solo 121 de las 180
    celdas tienen dato: una celda vacia significa "no declarado", nunca cero. La Diatomita
    figura en el catalogo y no tiene un solo dato en diez anios. El litio es discontinuo y
    cambia de forma mineral declarada de un anio a otro. Yeso, Caliza y Lajas se cortan
    despues de 2020-2021.

NO HAY UN TOTAL SUMABLE
    Cinco unidades conviven en el mismo archivo: tn, m3, m2, DMT (toneladas metricas secas, para
    el concentrado de cobre) y Onzas (para el dore de oro y plata). Sumar entre sustancias no
    significa nada. El script verifica que cada sustancia conserve UNA sola unidad en toda la
    serie, para que un cambio en el origen no pase inadvertido.

COLUMNA `clasificacion`
    `grupo` es el corte del propio portal (sustancias / rocas de aplicacion) y se conserva
    intacto. `clasificacion` es un agrupamiento PROPIO -- metaliferos, litio, no metaliferos y
    rocas de aplicacion -- agregado para que el dataset se pueda leer sin recorrer las 18
    sustancias. Esta documentado en Metodologia_Produccion_Minera_Salta.md.

Formato de salida (convencion del repo): separador ',', decimal '.', sin separador de miles,
UTF-8 con BOM.

Correr:  python actualizar_produccion_minera_salta.py [--salida DIR] [--fuentes DIR]
                                                      [--refrescar] [--detalle]
"""

import argparse
import collections
import csv
import io
import json
import os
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

# Los recursos se resuelven por la API de CKAN; las URL de respaldo son las vigentes al
# 7-dic-2026 y solo se usan si la API no responde.
RECURSOS = {
    "sustancias": {
        "dataset": "produccion-minera-segun-sustancias-salta-2016-2025",
        "archivo": "03_produccion_minera_sustancias.csv",
        "sep": ",",
        "col": "sustancia_mineral",
        "respaldo": (PORTAL + "/dataset/c63ef0b4-1428-415a-889a-63d64708a220/resource/"
                     "1c62b43b-84a3-40b2-93a0-a982cb65f121/download/"
                     "03_produccion_minera_sustancias_salta_2016_2025.csv"),
    },
    "rocas": {
        "dataset": "produccion-minera-rocas-aplicacion-salta-2016-2025",
        "archivo": "04_produccion_rocas_aplicacion.csv",
        "sep": ",",
        "col": "roca_aplicacion",
        "respaldo": (PORTAL + "/dataset/f6fbc263-14c3-4175-9d9b-a486e12de25e/resource/"
                     "04e7208c-83af-413c-a0f8-aa2654e717b6/download/"
                     "04_produccion_rocas_aplicacion_salta_2016_2025.csv"),
    },
    "cotejo": {
        "dataset": ("produccion-minera-e-hidrocarburos-minerales-metaliferos-no-metaliferos-"
                    "y-rocas"),
        "archivo": "19_mineria_hidrocarburos_produccion.csv",
        "sep": ";",
        "col": "recurso_mineral",
        "respaldo": (PORTAL + "/dataset/9e0e4b0e-6d35-4a48-894a-5ba7417f98ae/resource/"
                     "a9e03ee3-d262-40c5-9202-9be6a3123375/download/"
                     "19_mineria_hidrocarburos_produccion.csv"),
    },
}

SALIDA = "Produccion_Minera_Salta_sustancia_anual.csv"
CAMPOS = ["anio", "grupo", "clasificacion", "sustancia", "unidad", "produccion"]

GRUPO_SUSTANCIAS = "Sustancias minerales"
GRUPO_ROCAS = "Rocas de aplicación"
ORDEN_GRUPO = [GRUPO_SUSTANCIAS, GRUPO_ROCAS]

# Agrupamiento propio (ver docstring). Las claves van con la grafia EXACTA de la fuente: el
# portal escribe "Dore Oro y Plata" sin tilde y asi se conserva, para no romper la trazabilidad.
CLASIFICACION = {
    "Concentrado de Cobre": "Metalíferos",
    "Dore Oro y Plata": "Metalíferos",
    "Carbonato de Litio": "Litio",
    "Cloruro de Litio": "Litio",
    "Hidróxido de Litio": "Litio",
    "Salmuera de Litio": "Litio",
    "Boratos": "No metalíferos",
    "Cloruro de Sodio": "No metalíferos",
    "Diatomita": "No metalíferos",
    "Ónix": "No metalíferos",
    "Perlita": "No metalíferos",
    "Puzolana": "No metalíferos",
    "Yeso": "No metalíferos",
    "Áridos": "Rocas de aplicación",
    "Caliza": "Rocas de aplicación",
    "Canto Rodado": "Rocas de aplicación",
    "Arcilla": "Rocas de aplicación",
    "Lajas": "Rocas de aplicación",
}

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


def url_del_recurso(clave, destino, refrescar=False):
    """URL del CSV, resuelta por la API de CKAN. Cae al respaldo si no responde."""
    spec = RECURSOS[clave]
    api = PORTAL + "/api/3/action/package_show?id=" + spec["dataset"]
    crudo = bajar(api, destino, "package_show_%s.json" % clave, refrescar)
    if crudo:
        try:
            paquete = json.loads(crudo.decode("utf-8"))["result"]
            for r in paquete.get("resources", []):
                if (r.get("format") or "").upper() == "CSV" and r.get("url"):
                    print("   %-11s %s" % (clave + ":", r.get("name")))
                    return r["url"]
        except Exception as e:
            inc("no se pudo leer la API de CKAN para %s: %s" % (clave, e))
    inc("se usa la URL de respaldo de %s: la API de CKAN no sirvio una" % clave)
    return spec["respaldo"]


def fmt_num(v):
    """Numero para el CSV: sin separador de miles y sin '.0' decorativo."""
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
            salida["produccion"] = fmt_num(fila["produccion"])
            w.writerow({c: salida[c] for c in campos})
    print("   %s  (%d filas)" % (ruta, len(filas)))


# ------------------------------------------------------------------- formato numerico y lectura

def detectar_configuracion(valores):
    """Configuracion numerica de una columna: 'inglesa', 'latina' o 'ambigua', con su criterio.

    Es la comprobacion decisiva: si la fuente viniera en configuracion latina y se leyera como
    inglesa, 2.027,22 se convertiria en 2,02722 o fallaria, y la serie quedaria arruinada en
    silencio. Se decide a nivel de columna, no valor por valor.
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


def numero(s, etiqueta, fila):
    """Texto -> float en configuracion inglesa. Audita lo que no parsea."""
    t = str(s).strip()
    if not t:
        return None
    if "," in t:
        inc("coma en un campo numerico (%s, %s): %r" % (etiqueta, fila, s))
        return None
    try:
        return float(t)
    except ValueError:
        inc("valor no numerico (%s, %s): %r" % (etiqueta, fila, s))
        return None


def leer(datos, clave):
    """[dict] desde uno de los CSV del portal, con las columnas ya normalizadas."""
    spec = RECURSOS[clave]
    texto = datos.decode("utf-8-sig")
    filas = []
    crudos = []
    for r in csv.DictReader(io.StringIO(texto), delimiter=spec["sep"]):
        nombre = (r.get(spec["col"]) or "").strip()
        anio = (r.get("anio") or r.get("año") or "").strip()
        crudo = (r.get("produccion") or r.get("volumen_produccion") or "").strip()
        if not nombre or not anio.isdigit():
            continue
        crudos.append(crudo)
        filas.append({
            "anio": int(anio),
            "sustancia": nombre,
            "unidad": (r.get("unidad") or r.get("unidad_medida") or "").strip(),
            "produccion": numero(crudo, clave, "%s %s" % (nombre, anio)),
        })
    config, criterio = detectar_configuracion(crudos)
    print("   %-11s %3d filas | configuracion %s (%s)"
          % (clave + ":", len(filas), config, criterio))
    if config == "latina":
        inc("%s viene en configuracion LATINA: el script lee en inglesa y los valores serian "
            "incorrectos" % clave)
    return filas


def construir(sus, rocas):
    """Las 180 filas del dataset, con grupo y clasificacion."""
    filas = []
    for origen, grupo in ((sus, GRUPO_SUSTANCIAS), (rocas, GRUPO_ROCAS)):
        for f in origen:
            if f["sustancia"] not in CLASIFICACION:
                inc("sustancia sin clasificacion asignada: %r" % f["sustancia"])
            filas.append({
                "anio": f["anio"],
                "grupo": grupo,
                "clasificacion": CLASIFICACION.get(f["sustancia"], ""),
                "sustancia": f["sustancia"],
                "unidad": f["unidad"],
                "produccion": f["produccion"],
            })
    return filas


# ------------------------------------------------------------------------------- verificaciones

def verif_cotejo(filas, cot):
    """El tercer archivo del portal repite las mismas cifras: tienen que coincidir todas."""
    propio = {(f["sustancia"], f["anio"]): f["produccion"] for f in filas
              if f["produccion"] is not None}
    comparadas = 0
    difs = []
    solo_cotejo = []
    for c in cot:
        k = (c["sustancia"], c["anio"])
        if c["produccion"] is None:
            continue
        if k not in propio:
            solo_cotejo.append(k)
            continue
        comparadas += 1
        if abs(propio[k] - c["produccion"]) > 1e-9:
            difs.append((k, propio[k], c["produccion"]))
    for k, a, b in difs:
        inc("cotejo: %s %d da %s en el archivo de sustancias y %s en el de cotejo"
            % (k[0], k[1], a, b))
    for k in solo_cotejo:
        inc("cotejo: %s %d esta en el archivo de cotejo y no en el de sustancias" % (k[0], k[1]))
    print("   cotejo entre archivos del portal: %d celdas, %d diferencias%s"
          % (comparadas, len(difs),
             "" if not solo_cotejo else ", %d solo en el de cotejo" % len(solo_cotejo)))
    return comparadas


def verif_unidades(filas, detalle=False):
    """Cada sustancia, una sola unidad en toda la serie. Y ningun total sumable entre unidades."""
    por = collections.defaultdict(set)
    for f in filas:
        por[f["sustancia"]].add(f["unidad"])
    mal = {s: u for s, u in por.items() if len(u) != 1}
    for s, u in sorted(mal.items()):
        inc("la sustancia %r cambia de unidad en la serie: %s" % (s, sorted(u)))
    unidades = collections.Counter(f["unidad"] for f in filas)
    print("   unidades: %d sustancias, %d unidades distintas (%s); %d con unidad inconsistente"
          % (len(por), len(unidades),
             ", ".join("%s x%d" % (u, n // 10) for u, n in sorted(unidades.items())), len(mal)))
    if detalle:
        for s in sorted(por):
            print("      %-22s %s" % (s, sorted(por[s])[0]))


def verif_panel(filas):
    """18 sustancias x 10 anios, una vez cada una."""
    subs = sorted({f["sustancia"] for f in filas})
    anios = sorted({f["anio"] for f in filas})
    c = collections.Counter((f["sustancia"], f["anio"]) for f in filas)
    faltan = [(s, a) for s in subs for a in anios if (s, a) not in c]
    repes = [k for k, n in c.items() if n > 1]
    for s, a in faltan:
        inc("falta la fila %s %d" % (s, a))
    for s, a in repes:
        inc("fila repetida: %s %d" % (s, a))
    con_dato = sum(1 for f in filas if f["produccion"] is not None)
    print("   panel: %d sustancias x %d anios = %d filas (%d faltantes, %d repetidas)"
          % (len(subs), len(anios), len(filas), len(faltan), len(repes)))
    print("   celdas con dato: %d de %d (%.0f %%); vacio es 'no declarado', no cero"
          % (con_dato, len(filas), 100.0 * con_dato / len(filas)))
    return subs, anios, con_dato


def saltos_de_magnitud(filas, detalle=False):
    """Valores a mas de 100x de la mediana de su sustancia.

    En una fuente parseada mal esto seria la firma de un separador mal leido. Aca NO lo es: el
    formato numerico ya se verifico inglesa por columna. Son saltos reales de la declaracion
    (el litio cambia de forma mineral, el oro arranca con Lindero), asi que se informan y NO se
    corrigen.
    """
    marcados = []
    por = collections.defaultdict(list)
    for f in filas:
        if f["produccion"]:
            por[f["sustancia"]].append(f)
    for sust, lista in sorted(por.items()):
        if len(lista) < 3:
            continue
        med = statistics.median(x["produccion"] for x in lista)
        if not med:
            continue
        for f in lista:
            r = f["produccion"] / med
            if r > 100 or r < 0.01:
                marcados.append((sust, f["anio"], f["produccion"], r))
    print("   saltos de orden de magnitud: %d (dato real, no artefacto de parseo)" % len(marcados))
    for sust, anio, v, r in (marcados if detalle else marcados[:6]):
        print("      %-22s %d  %12s  (%.0fx la mediana de la sustancia)"
              % (sust, anio, fmt_num(v), r))
    return marcados


def resumen(filas, detalle=False):
    print("\n   cobertura por sustancia:")
    por = collections.defaultdict(list)
    for f in filas:
        por[f["sustancia"]].append(f)
    orden = sorted(por, key=lambda s: (ORDEN_GRUPO.index(por[s][0]["grupo"]), s))
    for s in orden:
        con = sorted(x["anio"] for x in por[s] if x["produccion"] is not None)
        ultimo = max(x["anio"] for x in por[s])
        ult = [x for x in por[s] if x["anio"] == ultimo][0]
        print("      %-22s %-20s %2d/10  %s  ultimo: %10s %s"
              % (s, CLASIFICACION.get(s, ""), len(con),
                 "%d-%d" % (con[0], con[-1]) if con else " sin dato ",
                 fmt_num(ult["produccion"]) or "--", ult["unidad"]))


def _celda(filas, sustancia, anio):
    for f in filas:
        if f["sustancia"] == sustancia and f["anio"] == anio:
            return f["produccion"]
    return None


CONTROLES = [
    ("filas", lambda f, s, a, c, k: len(f), 180),
    ("sustancias", lambda f, s, a, c, k: len(s), 18),
    ("anios", lambda f, s, a, c, k: len(a), 10),
    ("primer anio", lambda f, s, a, c, k: a[0], 2016),
    ("ultimo anio", lambda f, s, a, c, k: a[-1], 2025),
    ("celdas con dato", lambda f, s, a, c, k: c, 121),
    ("celdas cotejadas contra el portal", lambda f, s, a, c, k: k, 83),
    ("Boratos 2025 (tn)", lambda f, s, a, c, k: _celda(f, "Boratos", 2025), 96087.0),
    ("Áridos 2016 (m3)", lambda f, s, a, c, k: _celda(f, "Áridos", 2016), 123295.0),
    ("Arcilla 2023 (tn)", lambda f, s, a, c, k: _celda(f, "Arcilla", 2023), 581775.0),
    ("Dore Oro y Plata 2021 (onzas)",
     lambda f, s, a, c, k: _celda(f, "Dore Oro y Plata", 2021), 110861.0),
    ("Diatomita, anios con dato",
     lambda f, s, a, c, k: sum(1 for x in f if x["sustancia"] == "Diatomita"
                               and x["produccion"] is not None), 0),
]


def verif_control(filas, subs, anios, con_dato, cotejadas):
    ok = 0
    for etiqueta, fn, esperado in CONTROLES:
        valor = fn(filas, subs, anios, con_dato, cotejadas)
        if valor == esperado:
            ok += 1
            marca = "OK "
        else:
            marca = "!! "
            inc("control '%s': se esperaba %s y da %s" % (etiqueta, esperado, valor))
        print("      %s%-38s %12s  (esperado %s)" % (marca, etiqueta, valor, esperado))
    print("   valores de control: %d de %d" % (ok, len(CONTROLES)))


# ------------------------------------------------------------------------------------- principal

def main():
    ap = argparse.ArgumentParser(
        description="Produccion minera fisica de Salta por sustancia (portal de datos de Salta)")
    ap.add_argument("--salida", default=RAIZ, help="Carpeta de salida (por defecto, datos-drive/)")
    ap.add_argument("--fuentes", default=os.path.join(RAIZ, "fuentes", "produccion_minera_salta"),
                    help="Cache de los archivos originales")
    ap.add_argument("--refrescar", action="store_true",
                    help="Vuelve a bajar todo, incluso lo cacheado")
    ap.add_argument("--detalle", action="store_true",
                    help="Lista todas las unidades y todos los saltos de magnitud")
    args = ap.parse_args()

    print("A. Los tres recursos del portal de datos de Salta")
    crudos = {}
    for clave in ("sustancias", "rocas", "cotejo"):
        url = url_del_recurso(clave, args.fuentes, args.refrescar)
        datos = bajar(url, args.fuentes, RECURSOS[clave]["archivo"], args.refrescar)
        if datos is None:
            raise SystemExit("no se pudo bajar el recurso %s" % clave)
        crudos[clave] = datos

    print("B. Lectura y verificacion del formato numerico")
    sus = leer(crudos["sustancias"], "sustancias")
    rocas = leer(crudos["rocas"], "rocas")
    cot = leer(crudos["cotejo"], "cotejo")
    filas = construir(sus, rocas)

    print("C. Verificaciones")
    cotejadas = verif_cotejo(filas, cot)
    subs, anios, con_dato = verif_panel(filas)
    verif_unidades(filas, args.detalle)
    saltos_de_magnitud(filas, args.detalle)
    verif_control(filas, subs, anios, con_dato, cotejadas)
    resumen(filas, args.detalle)

    print("\nD. Escritura")
    filas.sort(key=lambda f: (ORDEN_GRUPO.index(f["grupo"]), f["sustancia"], f["anio"]))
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
