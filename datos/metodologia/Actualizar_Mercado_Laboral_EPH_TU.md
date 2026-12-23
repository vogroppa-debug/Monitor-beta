# Actualización — Mercado laboral de Salta (EPH Total Urbano, terceros trimestres)

Genera `Mercado_Laboral_EPH_TotalUrbano_Salta_3T.csv`: tasas de actividad, empleo, desocupación,
subocupación, ocupados plenos, sobreocupados y ocupados demandantes de empleo, asalariados sin
descuento jubilatorio y ocupados por categoría ocupacional, para **Gran Salta, Resto Salta y el
total provincial urbano**, en los **terceros trimestres de 2016 a 2025**.

Qué significa cada cosa y cuáles son sus límites está en `Metodologia_Mercado_Laboral_EPH_TU.md`.
Lo imprescindible: es la **EPH Total Urbano**, el operativo del tercer trimestre que amplía la
muestra a las localidades de 2.000 habitantes o más, y es el único que releva el **resto urbano**
de la provincia (aglomerado 55). La EPH continua, con sus 31 aglomerados, sólo tiene el Gran
Salta (aglomerado 23).

## Lo que no se deduce mirando el portal

Las bases usuarias están en la carpeta **`eahu`** del FTP del INDEC —no en `eph`, donde están las
de la EPH continua— y **no piden ninguna autenticación**:

```
https://www.indec.gob.ar/ftp/cuadros/menusuperior/eahu/EPH_Tot_Urbano_3T_<año>.zip
```

Hay un zip por tercer trimestre, de 2016 a 2025. Cada uno trae la base de personas y la de
hogares, con separador `;` y encoding latin-1.

**La forma del zip cambia entre años**: unos traen los `.txt` en la raíz y otros dentro de una
subcarpeta. El script busca el archivo que empieza con `personas` **dentro del zip** y lo lee
en memoria, sin extraer nada a disco: descomprimidos, los diez años pesan 340 MB, y así el
caché se queda en los 42 MB de los zips.

**La API del catálogo del INDEC no sirve para esto** —pide un token JWT y además publica las tasas
de la EPH continua, sin el resto urbano—. Está explicado en la metodología.

## 1. Requisitos

Biblioteca estándar de Python 3, más **openpyxl** si se quiere el cotejo contra el Excel del CESS
(muy recomendado: es la verificación principal).

```powershell
python -c "import openpyxl; print(openpyxl.__version__)"
```

## 2. Correr el script

```powershell
cd G:\Documents\CESS\Indicadores\datos-drive
```

```powershell
python actualizar_mercado_laboral_eph_tu.py --refrescar
```

La primera corrida baja unos 45 MB en diez zips y los deja cacheados en
`fuentes/eph_total_urbano/`. Sin `--refrescar` reutiliza lo que ya está.

Para ver todas las diferencias del cotejo en vez de las primeras diez:

```powershell
python actualizar_mercado_laboral_eph_tu.py --detalle-cotejo
```

Opciones: `--salida DIR`, `--fuentes DIR`, `--refrescar`, `--excel RUTA`, `--detalle-cotejo`. El Excel de
referencia también se puede indicar con la variable `CESS_EPH_EXCEL`; si no, se busca en una carpeta
`EPH` al lado del sitio o dos niveles arriba del script (el esquema viejo, `CESS\EPH\`).

## 3. Verificar antes de dar por buena la actualización

1. **El cotejo contra el INDEC.** Compara el total provincial contra las cifras del informe
   oficial del operativo (2021-2025, cinco tasas). Tiene que decir **25 celdas, 0
   diferencias**. Es el único control externo: el informe publica la provincia, no el corte
   por aglomerado.

2. **El cotejo contra el Excel del CESS.** Es la verificación que justifica publicar este
   dataset: compara celda por celda la hoja «Tasas Especificas» de
   `CESS\EPH\Mercado Laboral EPH TOT URB.xlsx` —todos los años, los tres dominios, los diez
   universos y las tasas de actividad, empleo y desocupación— contra lo calculado en Python.

   Tiene que decir **900 celdas comparadas, 0 diferencias**. Si el Excel no está en su lugar el
   script avisa y sigue, pero entonces el dataset queda sin su control más fuerte.

   **Cuando se agregue un año nuevo**, el Excel todavía no lo va a tener: el cotejo seguirá dando
   0 diferencias sobre las celdas que sí existen, y el año nuevo hay que mirarlo a mano contra el
   anterior.

3. **Identidades** — `0 desvíos en PEA = ocupados + desocupados, 0 tasas fuera de rango`.

4. **Casos muestrales.** El script lista los cortes con menos de 30 observaciones. Hoy no hay
   ninguno: el más chico tiene 147 casos. Si aparecen, se publican igual pero hay que decirlo al
   usar esos números.

5. **Valores de control** — los trece tienen que dar `OK`:

| control | valor |
|---|---|
| Años · dominios · universos | 10 · 3 · 10 |
| Gran Salta 2025: casos · personas | 1.882 · 673.936 |
| Resto Salta 2025: casos · personas | 1.752 · 675.400 |
| Actividad 2024: Total · Gran · Resto | 0,4326 · 0,4586 · 0,4064 |
| Empleo 2024: Total · Resto | 0,4095 · 0,3843 |
| Desocupación 2024, Total provincia | 0,0534 |

   **Estos valores cambian cuando el INDEC publica un tercer trimestre nuevo**, que es una vez al
   año y con varios meses de retraso. Si cambian los años ya publicados, el INDEC revisó la base
   —puede pasar— y eso hay que mirarlo antes de actualizar la lista `CONTROLES` del script y las
   tablas de la metodología.

6. **El año nuevo.** No está en el Excel de referencia, así que se revisa a mano: que las tasas
   sean plausibles contra el año anterior y que ningún corte se dispare.

## 4. Qué hacer con el CSV

Alimenta el tema **`mercado-laboral`** del sitio: cinco gráficos —tasas de desocupación, de
asalariados sin descuento jubilatorio, de empleo y de actividad, y ocupados por categoría
ocupacional— y cuatro indicadores de portada. Después de regenerar el CSV hay que copiarlo al
sitio y volver a construir:

```powershell
Copy-Item G:\Documents\CESS\Indicadores\datos-drive\Mercado_Laboral_EPH_TotalUrbano_Salta_3T.csv G:\Documents\CESS\Indicadores\sitio-indicadores\datos\ -Force
```

```powershell
cd G:\Documents\CESS\Indicadores\sitio-indicadores
```

```powershell
python build.py
```

Y copiar las dos metodologías, que el sitio publica junto al tema:

```powershell
Copy-Item G:\Documents\CESS\Indicadores\datos-drive\Metodologia_Mercado_Laboral_EPH_TU.md,G:\Documents\CESS\Indicadores\datos-drive\Actualizar_Mercado_Laboral_EPH_TU.md G:\Documents\CESS\Indicadores\sitio-indicadores\datos\metodologia\ -Force
```

## 5. Los CSV por gráfico

`exportar_graficos_mercado_laboral.py` escribe en `graficos_mercado_laboral/` un archivo por
gráfico del tablero, en formato ancho —una fila por año y una columna por serie— y con todas las
combinaciones que los selectores permiten ver, no sólo la vista que abre por defecto. No
recalcula nada: lee el JSON que dejó `build.py`, así que **se corre después** de construir el
sitio.

```powershell
cd G:\Documents\CESS\Indicadores\datos-drive
```

```powershell
python exportar_graficos_mercado_laboral.py
```

Tiene que terminar en `Sin incidencias.`, y el archivo de categorías, en `0 persona(s) de
desvío`: es el control de que las cuatro categorías suman el total de ocupados.

## Script completo

Es el mismo archivo que `datos-drive/actualizar_mercado_laboral_eph_tu.py`, copiado acá para que
el runbook se sostenga solo.

```python
# -*- coding: utf-8 -*-
"""
Mercado laboral de Salta segun la EPH TOTAL URBANO -- terceros trimestres, 2016-2025.

Genera:

    Mercado_Laboral_EPH_TotalUrbano_Salta_3T.csv

QUE ES LA EPH TOTAL URBANO Y POR QUE ES ESTA Y NO LA OTRA
    La EPH continua releva 31 aglomerados urbanos cuatro veces al ano. Salta es uno de ellos
    (aglomerado 23, el Gran Salta); el resto urbano de la provincia NO se releva en ese operativo.

    La EPH Total Urbano es el operativo del TERCER TRIMESTRE que amplia la muestra para cubrir
    las localidades urbanas de 2.000 habitantes o mas. En su base aparecen 54 aglomerados en vez
    de 32, y para Salta se abren dos dominios:

        aglomerado 23 -> Gran Salta
        aglomerado 55 -> Resto Salta (el resto urbano de la provincia)

    En el tercer trimestre de 2025 el Resto Salta son 675.400 personas, practicamente tantas como
    el Gran Salta (673.936). Es media provincia urbana que la EPH continua no ve.

    La API de tasas del INDEC (api.indec.gob.ar, dataset `mercado_trabajo_eph`) NO sirve para
    esto por dos motivos independientes: exige un token JWT que se obtiene registrando una cuenta,
    y aunque se tuviera, publica las tasas de la EPH continua, sin el resto urbano.

FUENTE
    Bases usuarias publicas del INDEC, sin autenticacion, una por tercer trimestre:

        https://www.indec.gob.ar/ftp/cuadros/menusuperior/eahu/EPH_Tot_Urbano_3T_<anio>.zip

    Cada zip trae `personas_tot.urb_3T_<anio>.txt` y la base de hogares. Separador ';',
    encoding latin-1. OJO: la forma del zip cambia entre anios -- algunos traen los .txt en la
    raiz y otros dentro de una subcarpeta-, asi que el script recorre el arbol extraido en vez de
    asumir una ruta.

COTEJO CONTRA LA IMPLEMENTACION DE REFERENCIA DEL CESS
    El CESS ya calculaba estas tasas con una sintaxis de Stata
    (`CESS/EPH/Mercado Laboral EPH TOT URB.do`) cuyos resultados estan en el Excel homonimo.
    Si ese Excel esta disponible, el script compara celda por celda los diez anios, los tres
    dominios y los diez universos de la hoja "Tasas Especificas", y reporta cualquier diferencia
    mayor a 0,0001. Es la verificacion principal de este dataset.

Formato de salida (convencion del repo): separador ',', decimal '.', sin separador de miles,
UTF-8 con BOM.

Correr:  python actualizar_mercado_laboral_eph_tu.py [--salida DIR] [--fuentes DIR] [--refrescar]
                                                     [--excel RUTA] [--detalle-cotejo]
"""

import argparse
import collections
import csv
import io
import os
import sys
import zipfile
import urllib.request

try:
    sys.stdout.reconfigure(encoding="utf-8")
except Exception:
    pass

RAIZ = os.path.dirname(os.path.abspath(__file__))


def _carpeta_sitio(desde):
    """Carpeta del sitio (la que tiene build.py), sin rutas fijas: la variable CESS_SITIO (la
    fija actualizar_todo.py); si no, la primera carpeta hacia arriba de `desde` con build.py y
    catalog.py (Monitor-beta/datos/metodologia -> Monitor-beta/); si no, una carpeta hermana
    sitio-indicadores o Monitor-beta (el esquema viejo datos-drive/ + sitio-indicadores/)."""
    if os.environ.get("CESS_SITIO"):
        return os.path.abspath(os.environ["CESS_SITIO"])

    def es_sitio(d):
        return os.path.isfile(os.path.join(d, "build.py")) and os.path.isfile(os.path.join(d, "catalog.py"))
    d = os.path.abspath(desde)
    while True:
        if es_sitio(d):
            return d
        if os.path.dirname(d) == d:
            break
        d = os.path.dirname(d)
    for nombre in ("sitio-indicadores", "Monitor-beta"):
        d = os.path.join(os.path.dirname(os.path.abspath(desde)), nombre)
        if es_sitio(d):
            return d
    return os.path.join(os.path.dirname(os.path.abspath(desde)), "sitio-indicadores")
UA = {"User-Agent": "Mozilla/5.0 (compatible; CESS-Indicadores/1.0)"}

BASE_URL = ("https://www.indec.gob.ar/ftp/cuadros/menusuperior/eahu/"
            "EPH_Tot_Urbano_3T_%d.zip")
ANIO_DESDE = 2016
TRIMESTRE = 3
SALIDA = "Mercado_Laboral_EPH_TotalUrbano_Salta_3T.csv"
CAMPOS = ["anio", "trimestre", "dominio", "aglomerado_cod", "universo", "indicador", "unidad",
          "valor", "casos", "poblacion_expandida"]

# El Excel de referencia del CESS, para el cotejo. Si no esta, el script avisa y sigue.
# Se indica con --excel o con la variable CESS_EPH_EXCEL; si no, se busca una carpeta EPH (donde
# el CESS guarda la sintaxis de Stata y su Excel de resultados) al lado del sitio o dos niveles
# arriba de este script (el esquema viejo: datos-drive -> Indicadores -> CESS/EPH).
EXCEL_NOMBRE = "Mercado Laboral EPH TOT URB.xlsx"
_CANDIDATOS_EXCEL = [os.path.join(os.path.dirname(_carpeta_sitio(RAIZ)), "EPH", EXCEL_NOMBRE),
                     os.path.join(os.path.dirname(os.path.dirname(RAIZ)), "EPH", EXCEL_NOMBRE)]
EXCEL_REF = os.environ.get("CESS_EPH_EXCEL") or next(
    (p for p in _CANDIDATOS_EXCEL if os.path.exists(p)), _CANDIDATOS_EXCEL[-1])

# Los dos aglomerados de Salta en la base Total Urbano, y el total provincial urbano.
GRAN_SALTA = 23
RESTO_SALTA = 55
DOMINIOS = [
    ("Total provincia", (GRAN_SALTA, RESTO_SALTA), "23+55"),
    ("Gran Salta", (GRAN_SALTA,), "23"),
    ("Resto Salta", (RESTO_SALTA,), "55"),
]

# Umbral por debajo del cual un corte no sostiene una tasa. Se publica igual, marcado.
CASOS_MINIMOS = 30

incidencias = []


def inc(msg):
    incidencias.append(msg)


def num(x):
    """Texto -> float, o None. Las bases traen enteros y vacios."""
    t = str(x).strip()
    if not t:
        return None
    try:
        return float(t)
    except ValueError:
        return None


# ------------------------------------------------------------------- universos e indicadores
# Los diez universos son los mismos que calcula la sintaxis de referencia del CESS. "Mujeres" y
# "Varones" se entienden de 14 anios y mas; las jefaturas de hogar van sin filtro de edad, como
# en el .do original.
def _mujer(r):
    return r["sexo"] == 2.0


def _varon(r):
    return r["sexo"] == 1.0


def _edad(r, desde, hasta=None):
    e = r["edad"]
    if e is None or e < desde:
        return False
    return hasta is None or e <= hasta


UNIVERSOS = [
    ("poblacion_total", "Población total", lambda r: True),
    ("poblacion_14_y_mas", "Población de 14 años y más", lambda r: _edad(r, 14)),
    ("mujeres_14_y_mas", "Mujeres de 14 años y más", lambda r: _mujer(r) and _edad(r, 14)),
    ("varones_14_y_mas", "Varones de 14 años y más", lambda r: _varon(r) and _edad(r, 14)),
    ("jefas_de_hogar", "Jefas de hogar", lambda r: r["jefe"] and _mujer(r)),
    ("jefes_de_hogar", "Jefes de hogar", lambda r: r["jefe"] and _varon(r)),
    ("mujeres_14_29", "Mujeres de 14 a 29 años", lambda r: _mujer(r) and _edad(r, 14, 29)),
    ("mujeres_30_64", "Mujeres de 30 a 64 años", lambda r: _mujer(r) and _edad(r, 30, 64)),
    ("varones_14_29", "Varones de 14 a 29 años", lambda r: _varon(r) and _edad(r, 14, 29)),
    ("varones_30_64", "Varones de 30 a 64 años", lambda r: _varon(r) and _edad(r, 30, 64)),
]

# Las tasas, con su denominador explicito. Poblacion = el universo; PEA = los activos de ese
# universo. Actividad y empleo van sobre poblacion; todo el resto, sobre la PEA, que es la
# convencion del INDEC y la que reproduce el Excel de referencia.
TASAS = [
    ("tasa_actividad", "Tasa de actividad", "pea", "poblacion"),
    ("tasa_empleo", "Tasa de empleo", "ocupados", "poblacion"),
    ("tasa_desocupacion", "Tasa de desocupación", "desocupados", "pea"),
    ("tasa_subocupacion", "Tasa de subocupación", "subocupados", "pea"),
    ("tasa_ocupados_demandantes", "Tasa de ocupados demandantes de empleo",
     "ocupados_demandantes", "pea"),
    ("tasa_ocupados_plenos", "Tasa de ocupados plenos", "ocupados_plenos", "pea"),
    ("tasa_sobreocupacion", "Tasa de sobreocupación", "sobreocupados", "pea"),
    # Asalariados sin descuento jubilatorio, con los DOS denominadores. NO se llama "tasa de
    # informalidad": ese nombre designa el indicador oficial del INDEC, que mide "ocupacion
    # principal informal" -un concepto mas amplio, que incluye cuentapropistas no registrados- y
    # no es comparable con esto. El primero reproduce la hoja "Asa" del Excel del CESS.
    ("tasa_sin_aporte_ocupados", "Asalariados sin descuento jubilatorio (sobre ocupados)",
     "asalariados_informales", "ocupados"),
    ("tasa_sin_aporte_asalariados", "Asalariados sin descuento jubilatorio (sobre asalariados)",
     "asalariados_informales", "asalariados"),
]
# Las cantidades expandidas que se publican, para que cualquiera pueda recalcular cualquier
# cociente sin volver a la microdata.
CANTIDADES = [
    ("poblacion", "Población"),
    ("pea", "Población económicamente activa"),
    ("ocupados", "Ocupados"),
    ("desocupados", "Desocupados"),
    ("subocupados", "Subocupados"),
    ("asalariados", "Asalariados"),
    ("asalariados_formales", "Asalariados con descuento jubilatorio"),
    ("asalariados_informales", "Asalariados sin descuento jubilatorio"),
    ("patrones", "Patrones"),
    ("cuenta_propia", "Cuenta propia"),
    ("trabajadores_familiares", "Trabajadores familiares sin remuneración"),
]


# --------------------------------------------------------------------------- descarga y lectura

def bajar(url, destino, nombre, refrescar=False):
    """Bytes del recurso, con cache permanente en `destino`."""
    os.makedirs(destino, exist_ok=True)
    ruta = os.path.join(destino, nombre)
    if os.path.exists(ruta) and not refrescar:
        with open(ruta, "rb") as f:
            return f.read()
    req = urllib.request.Request(url, headers=UA)
    try:
        with urllib.request.urlopen(req, timeout=300) as r:
            datos = r.read()
    except Exception as e:
        inc("no se pudo bajar %s (%s): %s" % (nombre, url, e))
        return None
    with open(ruta, "wb") as f:
        f.write(datos)
    return datos


def leer_personas(datos, anio):
    """[dict] con lo unico que hace falta de cada persona de Salta, leido del zip en memoria.

    NO se extrae a disco: los diez anios descomprimidos pesan ~340 MB y el cache solo tiene que
    guardar los zips, que son ~45 MB. Ademas la forma del zip cambia entre anios -algunos traen
    los .txt en la raiz y otros dentro de una subcarpeta-, asi que el archivo de personas se
    busca por nombre dentro del zip en vez de componer una ruta.
    """
    try:
        z = zipfile.ZipFile(io.BytesIO(datos))
    except Exception as e:
        inc("el zip de %d no se pudo abrir: %s" % (anio, e))
        return []
    nombre = None
    for n in z.namelist():
        base = n.rsplit("/", 1)[-1].lower()
        if base.startswith("personas") and base.endswith(".txt"):
            nombre = n
            break
    if nombre is None:
        inc("no se encontro la base de personas dentro del zip de %d" % anio)
        return []

    filas = []
    with z.open(nombre) as cruda:
        f = io.TextIOWrapper(cruda, encoding="latin-1", newline="")
        for r in csv.DictReader(f, delimiter=";"):
            aglo = num(r.get("AGLOMERADO"))
            if aglo is None or int(aglo) not in (GRAN_SALTA, RESTO_SALTA):
                continue
            estado = num(r.get("ESTADO"))
            intensi = num(r.get("INTENSI"))
            filas.append({
                "anio": anio,
                "aglomerado": int(aglo),
                "pondera": num(r.get("PONDERA")) or 0.0,
                "sexo": num(r.get("CH04")),
                "edad": num(r.get("CH06")),
                "jefe": num(r.get("CH03")) == 1.0,
                "activo": estado in (1.0, 2.0),
                "ocupado": estado == 1.0,
                "desocupado": estado == 2.0,
                "subocupado": intensi == 1.0,
                "ocupado_pleno": intensi == 2.0,
                "sobreocupado": intensi == 3.0,
                "demandante": estado == 1.0 and num(r.get("PP03J")) == 1.0,
                # Categoria ocupacional del ocupado: 1 patron, 2 cuenta propia, 3 asalariado,
                # 4 trabajador familiar sin remuneracion.
                "cat_ocup": num(r.get("CAT_OCUP")) if estado == 1.0 else None,
                # PP07H == 1 es "le descuentan para la jubilacion". Un asalariado sin ese
                # descuento es lo que el CESS llama asalariado informal.
                "con_aporte": num(r.get("PP07H")) == 1.0,
            })
    return filas


# ------------------------------------------------------------------------------------ calculo

def agregados(filas, aglos, cumple):
    """Totales ponderados y casos sin ponderar de un dominio x universo."""
    a = dict.fromkeys(("poblacion", "pea", "ocupados", "desocupados", "subocupados",
                       "ocupados_plenos", "sobreocupados", "ocupados_demandantes",
                       "asalariados", "asalariados_formales", "asalariados_informales",
                       "patrones", "cuenta_propia", "trabajadores_familiares"), 0.0)
    casos = 0
    for r in filas:
        if r["aglomerado"] not in aglos or not cumple(r):
            continue
        w = r["pondera"]
        casos += 1
        a["poblacion"] += w
        if r["activo"]:
            a["pea"] += w
        if r["ocupado"]:
            a["ocupados"] += w
        if r["desocupado"]:
            a["desocupados"] += w
        if r["subocupado"]:
            a["subocupados"] += w
        if r["ocupado_pleno"]:
            a["ocupados_plenos"] += w
        if r["sobreocupado"]:
            a["sobreocupados"] += w
        if r["demandante"]:
            a["ocupados_demandantes"] += w
        c = r["cat_ocup"]
        if c == 1.0:
            a["patrones"] += w
        elif c == 2.0:
            a["cuenta_propia"] += w
        elif c == 3.0:
            a["asalariados"] += w
            if r["con_aporte"]:
                a["asalariados_formales"] += w
            else:
                a["asalariados_informales"] += w
        elif c == 4.0:
            a["trabajadores_familiares"] += w
    return a, casos


def calcular(filas_por_anio):
    """Todas las filas del CSV: anio x dominio x universo x indicador."""
    out = []
    flojos = []
    for anio in sorted(filas_por_anio):
        filas = filas_por_anio[anio]
        for dom, aglos, cod in DOMINIOS:
            for uni, uni_lbl, cumple in UNIVERSOS:
                a, casos = agregados(filas, aglos, cumple)
                if casos < CASOS_MINIMOS:
                    flojos.append((anio, dom, uni, casos))
                base = {"anio": anio, "trimestre": TRIMESTRE, "dominio": dom,
                        "aglomerado_cod": cod, "universo": uni_lbl, "casos": casos}
                for clave, lbl, numer, denom in TASAS:
                    d = a[denom]
                    out.append(dict(base, indicador=lbl, unidad="proporción",
                                    valor=round(a[numer] / d, 6) if d else "",
                                    poblacion_expandida=int(round(d))))
                for clave, lbl in CANTIDADES:
                    out.append(dict(base, indicador=lbl, unidad="personas",
                                    valor=int(round(a[clave])),
                                    poblacion_expandida=int(round(a["poblacion"]))))
    if flojos:
        inc("%d cortes con menos de %d casos muestrales; se publican, pero una tasa calculada "
            "sobre tan pocas observaciones no se sostiene. El menor es %s"
            % (len(flojos), CASOS_MINIMOS,
               " / ".join(str(x) for x in min(flojos, key=lambda t: t[3]))))
    return out


# ------------------------------------------------------------------------------ verificaciones

# Mapa de la hoja "Tasas Especificas" del Excel de referencia: fila inicial de cada bloque (la
# de "Tasa de la poblacion total", 1-based) y el orden de los diez universos debajo.
EXCEL_BLOQUES = [("Tasa de actividad", 4), ("Tasa de empleo", 19), ("Tasa de desocupación", 33)]
EXCEL_DOMINIOS = ["Total provincia", "Gran Salta", "Resto Salta"]


def verif_excel(out, ruta, detalle=False):
    """Coteja celda por celda contra la implementacion de referencia del CESS."""
    if not os.path.exists(ruta):
        print("   (no esta el Excel de referencia en %s: no se coteja)" % ruta)
        inc("no se pudo cotejar contra el Excel de referencia: no se encontro %s" % ruta)
        return
    try:
        import openpyxl
    except ImportError:
        print("   (sin openpyxl: no se coteja contra el Excel de referencia)")
        inc("no se pudo cotejar contra el Excel: falta openpyxl")
        return
    ws = openpyxl.load_workbook(ruta, read_only=True, data_only=True)["Tasas Especificas"]
    filas = list(ws.iter_rows(values_only=True))
    # Fila 1: "3º Trim AAAA" cada tres columnas; fila 2: los tres dominios.
    cols = {}
    for j, v in enumerate(filas[0]):
        if v and "Trim" in str(v):
            try:
                cols[int(str(v)[-4:])] = j
            except ValueError:
                pass
    idx = {(r["anio"], r["dominio"], r["universo"], r["indicador"]): r["valor"] for r in out}
    comparadas = difs = 0
    peor = (0.0, None)
    for anio, j0 in sorted(cols.items()):
        for met, fila0 in EXCEL_BLOQUES:
            for k, (uni, uni_lbl, _f) in enumerate(UNIVERSOS):
                celda = filas[fila0 - 1 + k]
                for d, dom in enumerate(EXCEL_DOMINIOS):
                    j = j0 + d
                    esperado = celda[j] if j < len(celda) else None
                    if not isinstance(esperado, float):
                        continue
                    calc = idx.get((anio, dom, uni_lbl, met))
                    if calc in (None, ""):
                        continue
                    comparadas += 1
                    dif = abs(float(calc) - esperado)
                    if dif > abs(peor[0]):
                        peor = (dif, (anio, dom, uni_lbl, met))
                    if dif > 0.0001:
                        difs += 1
                        if detalle or difs <= 10:
                            inc("cotejo: %d %s / %s / %s -> calculado %.4f, Excel %.4f"
                                % (anio, dom, uni_lbl, met, float(calc), esperado))
    print("   cotejo contra el Excel del CESS: %d celdas comparadas, %d diferencias "
          "(mayor desvio %.6f%s)" % (comparadas, difs, peor[0],
                                     "" if peor[1] is None else " en %s" % (peor[1],)))
    if comparadas < 500:
        inc("el cotejo compar%s solo %d celdas: se esperaban cerca de 900"
            % ("ó", comparadas))


def verif_identidades(out):
    """pea = ocupados + desocupados, y tasas dentro de rango."""
    por = collections.defaultdict(dict)
    for r in out:
        por[(r["anio"], r["dominio"], r["universo"])][r["indicador"]] = r["valor"]
    malas = rangos = 0
    for k, d in sorted(por.items()):
        pea, ocu, des = d.get("Población económicamente activa"), d.get("Ocupados"), \
            d.get("Desocupados")
        if None not in (pea, ocu, des) and abs(pea - (ocu + des)) > 1:
            malas += 1
            inc("PEA no cierra en %s: %s contra %s + %s" % (k, pea, ocu, des))
        for lbl in [t[1] for t in TASAS]:
            v = d.get(lbl)
            if isinstance(v, float) and not 0.0 <= v <= 1.0:
                rangos += 1
                inc("tasa fuera de 0-1: %s %s = %s" % (k, lbl, v))
    print("   identidades: %d desvios en PEA = ocupados + desocupados, %d tasas fuera de rango"
          % (malas, rangos))


# Cifras publicadas por el INDEC para el total provincial urbano de Salta, en porcentaje.
# Fuente: "EPH total urbano. Principales tasas del tercer trimestre de 2025", Informes tecnicos
# Vol. 10 n 37, cuadros por provincia. Es el unico control externo posible: el informe publica el
# total de la provincia, no el corte por aglomerado.
INDEC_ANIOS = [2021, 2022, 2023, 2024, 2025]
INDEC_SALTA = {
    "Tasa de actividad": [43.0, 42.8, 44.9, 43.3, 42.9],
    "Tasa de empleo": [40.0, 40.0, 42.2, 40.9, 40.6],
    "Tasa de desocupación": [7.1, 6.6, 6.0, 5.3, 5.4],
    "Tasa de ocupados demandantes de empleo": [19.5, 18.0, 16.6, 18.7, 16.1],
    "Tasa de subocupación": [14.6, 11.6, 11.4, 12.4, 11.5],
}


def verif_indec(out):
    """Coteja el total provincial contra las cifras publicadas por el INDEC."""
    comparadas = difs = 0
    for ind, serie in INDEC_SALTA.items():
        for anio, esperado in zip(INDEC_ANIOS, serie):
            calc = _tasa(out, anio, "Total provincia", ind)
            if calc is None:
                continue
            comparadas += 1
            v = round(100.0 * calc, 1)
            if abs(v - esperado) > 0.05:
                difs += 1
                inc("cotejo INDEC: %d %s -> calculado %.1f, publicado %.1f"
                    % (anio, ind, v, esperado))
    esperadas = len(INDEC_ANIOS) * len(INDEC_SALTA)
    print("   cotejo contra el INDEC (total provincial, 2021-2025): %d celdas, %d diferencias"
          % (comparadas, difs))
    if comparadas < esperadas:
        inc("el cotejo contra el INDEC compar%s %d celdas y se esperaban %d"
            % ("ó", comparadas, esperadas))


def verif_categorias(out):
    """asalariados + patrones + cuenta propia + familiares = ocupados.

    Es lo que sostiene el grafico apilado del tablero: si no cierra, el apilado muestra un total
    que no es el de ocupados.
    """
    partes = ["Asalariados", "Patrones", "Cuenta propia",
              "Trabajadores familiares sin remuneración"]
    malas = comparadas = 0
    peor = 0.0
    for anio in sorted({r["anio"] for r in out}):
        for dom, _a, _c in DOMINIOS:
            ocu = _busca(out, anio, dom, "Población total", "Ocupados")
            if ocu is None:
                continue
            suma = 0.0
            for lbl in partes:
                r = _busca(out, anio, dom, "Población total", lbl)
                if r is not None:
                    suma += r["valor"]
            comparadas += 1
            d = abs(suma - ocu["valor"])
            peor = max(peor, d)
            # Tolerancia de 1 por mil: la fuente deja algun ocupado sin categoria declarada.
            if d > 0.001 * max(ocu["valor"], 1):
                malas += 1
                inc("las categorias ocupacionales no suman los ocupados en %d / %s: %.0f contra "
                    "%.0f" % (anio, dom, suma, ocu["valor"]))
    print("   categorias ocupacionales: %d combinaciones, %d no cierran contra ocupados "
          "(mayor diferencia %.0f personas)" % (comparadas, malas, peor))


def _busca(out, anio, dom, uni, ind):
    for r in out:
        if (r["anio"], r["dominio"], r["universo"], r["indicador"]) == (anio, dom, uni, ind):
            return r
    return None


def _tasa(out, anio, dom, ind, uni="Población total"):
    """El valor crudo, SIN redondear.

    Redondear aca a cuatro decimales y despues formatear a uno hacia 6,7 lo que el INDEC publica
    como 6,6 (la desocupacion de 2022 es 0,066488: a cuatro decimales da 0,0665 y sube al
    formatear). El redondeo se hace una sola vez, al mostrar.
    """
    r = _busca(out, anio, dom, uni, ind)
    return r["valor"] if r and r["valor"] != "" else None


CONTROLES = [
    ("anios (terceros trimestres)", lambda o: len({r["anio"] for r in o}), 10),
    ("dominios", lambda o: len({r["dominio"] for r in o}), 3),
    ("universos", lambda o: len({r["universo"] for r in o}), 10),
    ("Gran Salta 2025: casos",
     lambda o: _busca(o, 2025, "Gran Salta", "Población total", "Población")["casos"], 1882),
    ("Gran Salta 2025: personas",
     lambda o: _busca(o, 2025, "Gran Salta", "Población total", "Población")["valor"], 673936),
    ("Resto Salta 2025: casos",
     lambda o: _busca(o, 2025, "Resto Salta", "Población total", "Población")["casos"], 1752),
    ("Resto Salta 2025: personas",
     lambda o: _busca(o, 2025, "Resto Salta", "Población total", "Población")["valor"], 675400),
    ("actividad 2024, Total provincia",
     lambda o: round(_tasa(o, 2024, "Total provincia", "Tasa de actividad"), 4), 0.4326),
    ("actividad 2024, Gran Salta",
     lambda o: round(_tasa(o, 2024, "Gran Salta", "Tasa de actividad"), 4), 0.4586),
    ("actividad 2024, Resto Salta",
     lambda o: round(_tasa(o, 2024, "Resto Salta", "Tasa de actividad"), 4), 0.4064),
    ("empleo 2024, Total provincia",
     lambda o: round(_tasa(o, 2024, "Total provincia", "Tasa de empleo"), 4), 0.4095),
    ("empleo 2024, Resto Salta",
     lambda o: round(_tasa(o, 2024, "Resto Salta", "Tasa de empleo"), 4), 0.3843),
    ("desocupación 2024, Total provincia",
     lambda o: round(_tasa(o, 2024, "Total provincia", "Tasa de desocupación"), 4), 0.0534),
]


def verif_control(out):
    ok = 0
    for etiqueta, fn, esperado in CONTROLES:
        try:
            valor = fn(out)
        except Exception as e:
            valor = "error: %s" % e
        if valor == esperado:
            ok += 1
            marca = "OK "
        else:
            marca = "!! "
            inc("control '%s': se esperaba %s y da %s" % (etiqueta, esperado, valor))
        print("      %s%-38s %12s  (esperado %s)" % (marca, etiqueta, valor, esperado))
    print("   valores de control: %d de %d" % (ok, len(CONTROLES)))


def resumen(out):
    print("\n   Salta urbano, tercer trimestre de cada anio (%):")
    print("      %-6s %-32s %-32s" % ("", "ACTIVIDAD", "DESOCUPACION"))
    print("      %-6s %10s %10s %10s %10s %10s %10s"
          % ("anio", "Total", "Gran Salta", "Resto", "Total", "Gran Salta", "Resto"))
    for anio in sorted({r["anio"] for r in out}):
        v = []
        for ind in ("Tasa de actividad", "Tasa de desocupación"):
            for dom, _a, _c in DOMINIOS:
                t = _tasa(out, anio, dom, ind)
                v.append(100 * t if t is not None else float("nan"))
        print("      %-6d %10.1f %10.1f %10.1f %10.1f %10.1f %10.1f" % (anio, *v))


# ------------------------------------------------------------------------------------- principal

def escribir_csv(ruta, campos, filas):
    with open(ruta, "w", encoding="utf-8-sig", newline="") as f:
        w = csv.DictWriter(f, fieldnames=campos)
        w.writeheader()
        w.writerows(filas)
    print("   %s  (%d filas)" % (ruta, len(filas)))


def main():
    ap = argparse.ArgumentParser(
        description="Mercado laboral de Salta segun la EPH Total Urbano (terceros trimestres)")
    ap.add_argument("--salida", default=RAIZ, help="Carpeta de salida (por defecto, la del script)")
    ap.add_argument("--fuentes", default=os.path.join(RAIZ, "fuentes", "eph_total_urbano"),
                    help="Cache de las bases usuarias")
    ap.add_argument("--refrescar", action="store_true",
                    help="Vuelve a bajar todo, incluso lo cacheado")
    ap.add_argument("--excel", default=EXCEL_REF,
                    help="Excel de referencia del CESS para el cotejo")
    ap.add_argument("--detalle-cotejo", action="store_true",
                    help="Lista todas las diferencias del cotejo, no solo las primeras diez")
    args = ap.parse_args()

    import datetime
    hasta = datetime.date.today().year

    print("A. Bases usuarias de la EPH Total Urbano (terceros trimestres)")
    filas_por_anio = {}
    for anio in range(ANIO_DESDE, hasta + 1):
        datos = bajar(BASE_URL % anio, args.fuentes, "EPH_Tot_Urbano_3T_%d.zip" % anio,
                      args.refrescar)
        if datos is None or not datos[:2] == b"PK":
            # El anio en curso puede no estar publicado todavia: no es un error.
            if anio >= hasta - 1:
                print("   %d: todavia no publicado" % anio)
                incidencias[:] = [m for m in incidencias
                                  if "EPH_Tot_Urbano_3T_%d.zip" % anio not in m]
                continue
            inc("el zip de %d no se pudo bajar o no es un zip" % anio)
            continue
        filas = leer_personas(datos, anio)
        if not filas:
            continue
        filas_por_anio[anio] = filas
        print("   %d: %d personas de Salta en la base (%d Gran Salta, %d Resto Salta)"
              % (anio, len(filas),
                 sum(1 for r in filas if r["aglomerado"] == GRAN_SALTA),
                 sum(1 for r in filas if r["aglomerado"] == RESTO_SALTA)))
    if not filas_por_anio:
        raise SystemExit("no se pudo leer ninguna base de la EPH Total Urbano")

    print("B. Calculo de tasas y cantidades")
    out = calcular(filas_por_anio)

    print("C. Verificaciones")
    verif_indec(out)
    verif_excel(out, args.excel, args.detalle_cotejo)
    verif_identidades(out)
    verif_categorias(out)
    verif_control(out)
    resumen(out)

    print("\nD. Escritura")
    escribir_csv(os.path.join(args.salida, SALIDA), CAMPOS, out)

    if incidencias:
        print("\nINCIDENCIAS (%d):" % len(incidencias))
        for i, m in enumerate(incidencias, 1):
            print("  %2d. %s" % (i, m))
    else:
        print("\nSin incidencias.")


if __name__ == "__main__":
    main()
```
