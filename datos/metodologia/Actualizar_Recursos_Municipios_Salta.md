# Actualizar — Recursos transferidos a los municipios de Salta

Regenera `Salta_recursos_municipios_mensual.csv` (tablero **recursos-municipios**): lo que la
Provincia transfiere a cada uno de los 60 municipios, mensual desde 2021, por tipo de recurso
(coparticipación, regalías, cánones, fondos compensadores y otros), en pesos.

Metodología y verificaciones: `Metodologia_Recursos_Municipios_Salta.md`. Descripción de la
fuente y del parser: `Salta_recursos_municipios.md` (su script se perdió; éste lo reemplaza con la
misma salida).

**Cuidado**: otros scripts de `datos-drive` usan este archivo como padrón de municipios y
departamentos. La grafía de la tabla `MUNICIPIOS` del script no se cambia.

## 1. La fuente (la baja el script)

Contaduría General de la Provincia, «Coparticipación a Municipios», en `economiasalta.gob.ar`:
un PDF por tipo de recurso y por año (<1 MB cada uno). Caché en
`datos-drive\fuentes\contaduria_municipios\`; cada PDF se guarda con la carpeta de subida delante
del nombre (`2026-08_1.-Coparticipacion-….pdf`), porque distintas carpetas repiten nombres.
`enlaces.json` guarda la lista de enlaces leída de las páginas.

- **Sin `--refrescar`** usa `enlaces.json` y baja sólo los PDF que falten, sin leer las páginas.
- **Con `--refrescar`** (así lo corre `actualizar_todo.py`) relee las cinco páginas por año y el
  índice de años anteriores, y vuelve a bajar los PDF del año más reciente (la Contaduría los
  reemplaza a medida que agrega meses).
- Sin lista de enlaces o sin ningún PDF, sale con código 3 (`actualizar_todo.py` lo marca como
  **pendiente**).

Las páginas por año están fijas en `PAGINAS`. Cuando la Contaduría pase 2025 al índice de años
anteriores, `--refrescar` lo avisa: hay que agregar el `page_id` nuevo a `PAGINAS` y el año a
`ANIOS_CON_PAGINA`.

## 2. Requisito

```
pip install pdfplumber
```

## 3. Correr el script

```powershell
cd G:\Documents\CESS\Indicadores\datos-drive
python actualizar_recursos_municipios_salta.py --refrescar
```

Tarda menos de un minuto desde la caché. La consola muestra las filas y meses por año. Controles:
suma de meses = TOTAL de cada PDF, sin municipios desconocidos ni duplicados. Termina con
`Sin incidencias.` o con la lista `Incidencias:`; hoy siempre trae dos, conocidas:

- 2023-09 a 2023-12 no están publicados en la fuente;
- el último mes suele ser parcial (los PDF de coparticipación y regalías llegan un mes después que
  los de fondos compensadores).

Corrida del 9-12-2026: 2021-01 a 2026-07, 20.760 filas, idéntico al archivo que ya leía el sitio.

## 4. Script completo

```python
# -*- coding: utf-8 -*-
"""Recursos transferidos por la Provincia de Salta a sus 60 municipios, mensual por tipo de
recurso (coparticipacion, regalias, canones, fondos compensadores, otros), desde 2021.

Salida (carpeta del script):
    Salta_recursos_municipios_mensual.csv

    python actualizar_recursos_municipios_salta.py               # cache; baja solo lo que falta
    python actualizar_recursos_municipios_salta.py --refrescar   # relee las paginas y vuelve a
                                                                 # bajar los PDF del anio en curso

Fuente: Contaduria General de la Provincia de Salta, "Coparticipacion a Municipios". Un PDF por
tipo de recurso y por anio (tabla municipios x meses + TOTAL). Los enlaces se toman de las
paginas de cada anio (la carpeta de subida no coincide con el anio de los datos); el anio real
se lee del PDF ("EJERCICIO 2.0XX"). Especificacion: Salta_recursos_municipios.md.
"""
import argparse
import csv
import json
import os
import re
import sys
import unicodedata
import urllib.parse
import urllib.request
from html import unescape

import pdfplumber

try:
    sys.stdout.reconfigure(encoding="utf-8")
except Exception:
    pass

HERE = os.path.dirname(os.path.abspath(__file__))
CACHE = os.path.join(HERE, "fuentes", "contaduria_municipios")
INDICE = os.path.join(CACHE, "enlaces.json")
OUT = os.path.join(HERE, "Salta_recursos_municipios_mensual.csv")

SITIO = "https://economiasalta.gob.ar/contaduria/?page_id=%d"
PAGINA_ACTUAL = 1457                        # anio en curso y el anterior
PAGINAS = [1457, 5489, 4431, 3665, 3565]    # 2026-2025, 2024, 2023, 2022, 2021
INDICE_ANTERIORES = 5491                    # indice de anios anteriores (solo control)
ANIOS_CON_PAGINA = {2021, 2022, 2023, 2024}
ANIO_DESDE = 2021
UA = {"User-Agent": "Mozilla/5.0 (compatible; actualizador-de-series/1.0)"}
TOLERANCIA_TOTAL = 5.0                      # pesos; el origen redondea

COLUMNAS = ["anio", "mes", "periodo", "fecha", "municipio", "departamento", "tipo_recurso",
            "grupo", "tipo_recurso_fuente", "monto"]

# Tabla maestra: 60 municipios -> departamento. Grafia fija: otros scripts la usan de padron.
MUNICIPIOS = [
    ("Aguaray", "General José de San Martín"),
    ("Aguas Blancas", "Orán"),
    ("Angastaco", "San Carlos"),
    ("Animaná", "San Carlos"),
    ("Apolinario Saravia", "Anta"),
    ("Cachi", "Cachi"),
    ("Cafayate", "Cafayate"),
    ("Campo Quijano", "Rosario de Lerma"),
    ("Campo Santo", "General Güemes"),
    ("Cerrillos", "Cerrillos"),
    ("Chicoana", "Chicoana"),
    ("Colonia Santa Rosa", "Orán"),
    ("Coronel Moldes", "La Viña"),
    ("El Bordo", "General Güemes"),
    ("El Carril", "Chicoana"),
    ("El Galpón", "Metán"),
    ("El Jardín", "La Candelaria"),
    ("El Potrero", "Rosario de la Frontera"),
    ("El Quebrachal", "Anta"),
    ("El Tala", "La Candelaria"),
    ("Embarcación", "General José de San Martín"),
    ("General Ballivián", "General José de San Martín"),
    ("General Güemes", "General Güemes"),
    ("General Mosconi", "General José de San Martín"),
    ("General Pizarro", "Anta"),
    ("Guachipas", "Guachipas"),
    ("Hipólito Yrigoyen", "Orán"),
    ("Iruya", "Iruya"),
    ("Isla de Cañas", "Iruya"),
    ("Joaquín V. González", "Anta"),
    ("La Caldera", "La Caldera"),
    ("La Candelaria", "La Candelaria"),
    ("La Merced", "Cerrillos"),
    ("La Poma", "La Poma"),
    ("La Viña", "La Viña"),
    ("Las Lajitas", "Anta"),
    ("Los Toldos", "Santa Victoria"),
    ("Metán", "Metán"),
    ("Molinos", "Molinos"),
    ("Nazareno", "Santa Victoria"),
    ("Payogasta", "Cachi"),
    ("Pichanal", "Orán"),
    ("Prof. Salvador Mazza", "General José de San Martín"),
    ("Rivadavia Banda Norte", "Rivadavia"),
    ("Rivadavia Banda Sur", "Rivadavia"),
    ("Rosario de Lerma", "Rosario de Lerma"),
    ("Rosario de la Frontera", "Rosario de la Frontera"),
    ("Río Piedras", "Metán"),
    ("Salta", "Capital"),
    ("San Antonio de los Cobres", "Los Andes"),
    ("San Carlos", "San Carlos"),
    ("San Lorenzo", "Capital"),
    ("San Ramón de la Nueva Orán", "Orán"),
    ("Santa Victoria Este", "Rivadavia"),
    ("Santa Victoria Oeste", "Santa Victoria"),
    ("Seclantás", "Molinos"),
    ("Tartagal", "General José de San Martín"),
    ("Tolar Grande", "Los Andes"),
    ("Urundel", "Orán"),
    ("Vaqueros", "La Caldera"),
]
DEPARTAMENTO = dict(MUNICIPIOS)

# Alias (clave normalizada, ver clave()) -> municipio canonico. Cubre abreviaturas de 2021 y
# nombres truncados de las tablas angostas.
ALIAS = {
    "CAPITAL": "Salta",
    "SALVADORMAZZA": "Prof. Salvador Mazza",
    "PROFSMAZZA": "Prof. Salvador Mazza",
    "PROFSALVADORMAZZA": "Prof. Salvador Mazza",
    "SACOBRES": "San Antonio de los Cobres",
    "SANANTONIODELOSCOBRES": "San Antonio de los Cobres",
    "SVICTESTE": "Santa Victoria Este",
    "SVICTOESTE": "Santa Victoria Oeste",
    "SVICTOESTE": "Santa Victoria Oeste",
    "SVICTOOESTE": "Santa Victoria Oeste",
    "RRIODELERMA": "Rosario de Lerma",
    "RIODELERMA": "Rosario de Lerma",
    "RDELERMA": "Rosario de Lerma",
    "RDELAFRONTERA": "Rosario de la Frontera",
    "RRIODELAFRONTERA": "Rosario de la Frontera",
    "RRIODELAFRONT": "Rosario de la Frontera",
    "RDELAFRONT": "Rosario de la Frontera",
    "JVGONZALEZ": "Joaquín V. González",
    "JOAQUINVGONZALEZ": "Joaquín V. González",
    "SRAMONDELANORAN": "San Ramón de la Nueva Orán",
    "SRAMONDELANUEVAORAN": "San Ramón de la Nueva Orán",
    "SRAMONDEL": "San Ramón de la Nueva Orán",
    "ORAN": "San Ramón de la Nueva Orán",
    "GRALBALLIVIAN": "General Ballivián",
    "GRALGUEMES": "General Güemes",
    "GRALMOSCONI": "General Mosconi",
    "GRALPIZARRO": "General Pizarro",
    "GENERALENRIQUEMOSCONI": "General Mosconi",
    "CNELMOLDES": "Coronel Moldes",
    "HYRIGOYEN": "Hipólito Yrigoyen",
    "RIVADAVIABNORTE": "Rivadavia Banda Norte",
    "RIVADAVIABSUR": "Rivadavia Banda Sur",
    "RIVBANDANORTE": "Rivadavia Banda Norte",
    "RIVBANDASUR": "Rivadavia Banda Sur",
    "RIVBNORTE": "Rivadavia Banda Norte",
    "RIVBSUR": "Rivadavia Banda Sur",
    "COLSANTAROSA": "Colonia Santa Rosa",
    "COLONIASTAROSA": "Colonia Santa Rosa",
    "COLSTAROSA": "Colonia Santa Rosa",
    "APOLSARAVIA": "Apolinario Saravia",
    "CORMOLDES": "Coronel Moldes",
    "GBALLIVIAN": "General Ballivián",
    "HIRIGOYEN": "Hipólito Yrigoyen",
    "RIVBDANORTE": "Rivadavia Banda Norte",
    "RIVBDASUR": "Rivadavia Banda Sur",
    "RIVABDANORTE": "Rivadavia Banda Norte",
    "RIVABDASUR": "Rivadavia Banda Sur",
    "RRIOFRONTERA": "Rosario de la Frontera",
    "SADELOSCOBRES": "San Antonio de los Cobres",
    "SRNORAN": "San Ramón de la Nueva Orán",
    "SALTACAPITAL": "Salta",
    "STAVICTORIAESTE": "Santa Victoria Este",
    "STAVICTORIAOESTE": "Santa Victoria Oeste",
}

# tipo_recurso -> grupo (grafia fija)
GRUPO = {
    "ATN": "Otros",
    "Canon Aguas Minerales": "Canon",
    "Canon Minero": "Canon",
    "Control y Prevención del Dengue": "Otros",
    "Coparticipación Nacional Ley 5082": "Coparticipación",
    "Coparticipación Nacional Ley 7930": "Coparticipación",
    "Coparticipación Provincial Ley 5082": "Coparticipación",
    "Explotación Inmuebles Rurales Ley 7623": "Otros",
    "Fondo Compensador Municipal - Capital": "Fondo compensador",
    "Fondo Compensador Municipal - Corriente": "Fondo compensador",
    "Plan Bicentenario 20% Ley 7931": "Otros",
    "Regalías Gas Productores": "Regalías",
    "Regalías Hidroeléctricas": "Regalías",
    "Regalías Mineras": "Regalías",
    "Regalías Mineras Art 25 Ley 8229": "Regalías",
    "Regalías Mineras Art 26 Ley 8229": "Regalías",
    "Regalías Petróleo Productores": "Regalías",
}
GAS, PETROLEO = "Regalías Gas Productores", "Regalías Petróleo Productores"
GAS_Y_PETROLEO = "gas+petroleo"      # PDF con las dos tablas (2022 en adelante)

MESES = {"ENE": 1, "FEB": 2, "MAR": 3, "ABR": 4, "MAY": 5, "JUN": 6, "JUL": 7, "AGO": 8,
         "SEP": 9, "SET": 9, "OCT": 10, "NOV": 11, "DIC": 12}
MESES_LARGOS = {"ENERO", "FEBRERO", "MARZO", "ABRIL", "MAYO", "JUNIO", "JULIO", "AGOSTO",
                "SEPTIEMBRE", "SETIEMBRE", "OCTUBRE", "NOVIEMBRE", "DICIEMBRE"}

RE_NUMERO = re.compile(r"^-?\d{1,3}(?:\.\d{3})*(?:,\d+)?$|^-?\d+(?:,\d+)?$")

INCIDENCIAS = []


def inc(msg):
    INCIDENCIAS.append(msg)
    print("  ! " + msg)


def sin_acentos(s):
    s = unicodedata.normalize("NFKD", s)
    return "".join(c for c in s if not unicodedata.combining(c))


# --------------------------------------------------------------------------------------------
# Descarga
# --------------------------------------------------------------------------------------------

def leer_url(url, timeout=120):
    # los enlaces traen acentos sin codificar (y a veces ya codificados): se respeta el %
    url = urllib.parse.quote(url, safe=":/?=&%#")
    req = urllib.request.Request(url, headers=UA)
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return r.read()


def nombre_cache(url):
    """.../uploads/2026/08/1.-Coparticipacion-Imp.pdf -> 2026-08_1.-Coparticipacion-Imp.pdf"""
    ruta = urllib.parse.unquote(urllib.parse.urlparse(url).path)
    m = re.search(r"/uploads/(\d{4})/(\d{2})/([^/]+)$", ruta)
    base = ("%s-%s_%s" % m.groups()) if m else ruta.rsplit("/", 1)[-1]
    return re.sub(r"[^A-Za-z0-9._-]+", "-", sin_acentos(base))


def enlaces_pagina(page_id):
    html = leer_url(SITIO % page_id, 60).decode("utf-8", "replace")
    salida = []
    for href in re.findall(r'<a[^>]+href="([^"]+\.pdf)"', html, re.I):
        href = unescape(href)
        if "/wp-content/uploads/" in href and href not in salida:
            salida.append(href)
    return salida


def leer_paginas():
    """[{url, pagina, archivo}] de las paginas de cada anio; None si ninguna responde."""
    enlaces, fallas = [], 0
    for pid in PAGINAS:
        try:
            urls = enlaces_pagina(pid)
        except Exception as e:
            inc("no pude leer la pagina ?page_id=%d (%s)" % (pid, e))
            fallas += 1
            continue
        if not urls:
            inc("la pagina ?page_id=%d no trae enlaces a PDF" % pid)
        print("  ?page_id=%d: %d PDF" % (pid, len(urls)))
        enlaces.extend({"url": u, "pagina": pid, "archivo": nombre_cache(u)} for u in urls)
    if fallas == len(PAGINAS):
        return None
    # si la pagina del anio en curso pasa un anio al indice de anteriores, hay que sumar su
    # page_id a PAGINAS (se miran solo los enlaces a subpaginas de coparticipacion; el menu
    # del sitio trae otros "ANO 2.0XX", p. ej. circulares)
    try:
        html = leer_url(SITIO % INDICE_ANTERIORES, 60).decode("utf-8", "replace")
        anios = {int(a + b) for a, b in
                 re.findall(r'href="[^"]*/coparticipacion-a-municip\w*-ano-(2)-?(0\d\d)/?"', html)}
        sueltos = sorted(a for a in anios if a >= ANIO_DESDE and a not in ANIOS_CON_PAGINA)
        if sueltos:
            inc("el indice de anios anteriores lista %s sin page_id configurado en PAGINAS"
                % ", ".join(map(str, sueltos)))
    except Exception as e:
        print("  no pude leer el indice de anios anteriores (%s)" % e)
    return enlaces


def bajar_pdf(enlace):
    ruta = os.path.join(CACHE, enlace["archivo"])
    datos = leer_url(enlace["url"])
    if not datos.startswith(b"%PDF"):
        raise ValueError("la respuesta no es un PDF")
    parcial = ruta + ".part"
    with open(parcial, "wb") as fh:
        fh.write(datos)
    os.replace(parcial, ruta)
    print("  bajado %s (%d bytes)" % (enlace["archivo"], len(datos)))


def anio_de_texto(txt):
    """'EJERCICIO 2.026', 'Ejercicio 2021', '... DE DICIEMBRE DE 2.024', 'NACIONAL 2021'."""
    cab = txt.upper().split("MUNICIPIO")[0]
    m = (re.search(r"EJERCICIO[^\n]{0,60}?\b(2)\.?(0\d\d)\b", cab) or
         re.search(r"\b(2)\.?(0[2-9]\d)\b", cab))
    return int(m.group(1) + m.group(2)) if m else None


def bajar(refrescar):
    """Enlaces cuyo PDF esta en cache (los que no se pudieron bajar quedan afuera)."""
    os.makedirs(CACHE, exist_ok=True)
    indice = None
    if os.path.exists(INDICE):
        with open(INDICE, encoding="utf-8") as fh:
            indice = json.load(fh)
    if refrescar or indice is None:
        nuevo = leer_paginas()
        if nuevo is not None:
            indice = nuevo
            parcial = INDICE + ".part"
            with open(parcial, "w", encoding="utf-8", newline="\n") as fh:
                json.dump(indice, fh, ensure_ascii=False, indent=1)
            os.replace(parcial, INDICE)
        elif indice is not None:
            inc("no pude leer ninguna pagina de la Contaduria; uso la lista de enlaces en cache")
        else:
            print("No pude leer las paginas de la Contaduria y no hay lista de enlaces en cache")
            sys.exit(3)   # actualizar_todo.py lo marca como pendiente

    # con --refrescar se vuelven a bajar los PDF de la pagina actual cuyo ejercicio es el
    # ultimo de la cache (el anio en curso; el sitio reemplaza esos archivos)
    anios = {}
    if refrescar:
        for e in indice:
            ruta = os.path.join(CACHE, e["archivo"])
            if os.path.exists(ruta):
                try:
                    with pdfplumber.open(ruta) as pdf:
                        anios[e["archivo"]] = anio_de_texto(pdf.pages[0].extract_text() or "")
                except Exception:
                    anios[e["archivo"]] = None
    ultimo = max([a for a in anios.values() if a] or [0])

    disponibles, bajados = [], 0
    for e in indice:
        ruta = os.path.join(CACHE, e["archivo"])
        en_cache = os.path.exists(ruta)
        rebajar = (refrescar and e["pagina"] == PAGINA_ACTUAL and
                   (anios.get(e["archivo"]) or ultimo) >= ultimo)
        if en_cache and not rebajar:
            disponibles.append(e)
            continue
        try:
            bajar_pdf(e)
            bajados += 1
            disponibles.append(e)
        except Exception as ex:
            if en_cache:
                inc("no pude bajar %s (%s); uso el de cache" % (e["archivo"], ex))
                disponibles.append(e)
            else:
                inc("no pude bajar %s (%s) y no hay copia en cache" % (e["url"], ex))
    if not disponibles:
        print("No pude bajar ningun PDF y no hay copias en cache")
        sys.exit(3)
    print("  %d PDF en uso (%d bajados ahora)" % (len(disponibles), bajados))
    return disponibles


# --------------------------------------------------------------------------------------------
# Clasificacion del PDF y nombres de municipio
# --------------------------------------------------------------------------------------------

def texto_fuente(url):
    """Nombre del archivo como texto de origen: '1.-Coparticipacion-Imp.-Nac.-Ley-5082.pdf'
    -> 'Coparticipacion Imp Nac Ley 5082' (con sus acentos)."""
    base = urllib.parse.unquote(urllib.parse.urlparse(url).path).rsplit("/", 1)[-1]
    base = unicodedata.normalize("NFC", re.sub(r"\.pdf$", "", base, flags=re.I))
    base = re.sub(r"(?<=[^\W\d])-\d$", "", base)    # copia de WordPress: ...-1.pdf
    base = re.sub(r"^\d+\.?-", "", base)          # numero de orden
    base = base.replace(".", "").replace("-", " ")
    return re.sub(r"\s+", " ", base).strip()


def clasificar(fuente):
    """tipo_recurso a partir del texto de origen; None = recurso excluido (No Productores)."""
    t = " " + re.sub(r"[^a-z0-9 ]", " ", sin_acentos(fuente).lower()) + " "
    t = re.sub(r"\s+", " ", t)
    if "no productores" in t:
        return None
    if "bicentenario" in t:
        return "Plan Bicentenario 20% Ley 7931"
    if " atn " in t:
        return "ATN"
    if "dengue" in t:
        return "Control y Prevención del Dengue"
    if "fondo comp" in t and "capital" in t:
        return "Fondo Compensador Municipal - Capital"
    if "fondo comp" in t and "corriente" in t:
        return "Fondo Compensador Municipal - Corriente"
    if "7623" in t or "inmuebles rurales" in t:
        return "Explotación Inmuebles Rurales Ley 7623"
    if "hidro" in t:
        return "Regalías Hidroeléctricas"
    if "canon" in t and "aguas" in t:
        return "Canon Aguas Minerales"
    if "canon" in t and "minero" in t:
        return "Canon Minero"
    if "mineras" in t and "art 25" in t:
        return "Regalías Mineras Art 25 Ley 8229"
    if "mineras" in t and "art 26" in t:
        return "Regalías Mineras Art 26 Ley 8229"
    if "mineras" in t:
        return "Regalías Mineras"
    if "gas y petroleo" in t:
        return GAS_Y_PETROLEO
    if "regalias gas" in t:
        return GAS
    if "regalias petroleo" in t:
        return PETROLEO
    if "provincial" in t or "pciales" in t:
        return "Coparticipación Provincial Ley 5082"
    if "7930" in t:
        return "Coparticipación Nacional Ley 7930"
    if "5082" in t:
        return "Coparticipación Nacional Ley 5082"
    return "?"


def clave(s):
    """Mayusculas sin acentos ni signos; el caracter ilegible del PDF queda como '?'."""
    s = sin_acentos(s.replace("�", "?")).upper()
    return re.sub(r"[^A-Z0-9?]", "", s)


CLAVES = {clave(m): m for m, _ in MUNICIPIOS}


def resolver_municipio(nombre):
    k = clave(nombre)
    if not k:
        return None
    if k in CLAVES:
        return CLAVES[k]
    if k in ALIAS:
        return ALIAS[k]
    if "?" in k:
        # el '?' reemplaza una letra acentuada: comodin de una letra
        patron = re.compile(re.escape(k).replace(r"\?", "[A-Z]?"))
        hits = {m for c, m in CLAVES.items() if patron.fullmatch(c)}
        hits |= {m for c, m in ALIAS.items() if patron.fullmatch(c)}
        if len(hits) == 1:
            return hits.pop()
        k = k.replace("?", "")
        if k in CLAVES:
            return CLAVES[k]
        if k in ALIAS:
            return ALIAS[k]
    # nombres truncados en tablas angostas: prefijo unico
    if len(k) >= 5:
        hits = {m for c, m in list(CLAVES.items()) + list(ALIAS.items()) if c.startswith(k)}
        if len(hits) == 1:
            return hits.pop()
    return None


# --------------------------------------------------------------------------------------------
# Parseo por coordenadas
# --------------------------------------------------------------------------------------------

def numero(s):
    """Formato latino '1.234.567,89' -> float."""
    return float(s.replace(".", "").replace(",", "."))


def es_numero(s):
    return bool(RE_NUMERO.match(s))


def mes_de(token):
    t = sin_acentos(token.replace("�", "")).upper().strip(".")
    if t in MESES_LARGOS:
        return MESES[t[:3]]
    return MESES.get(t) if len(t) == 3 else None


def renglones(page):
    """Palabras agrupadas por renglon (top cercano), ordenadas por x."""
    palabras = sorted(page.extract_words(), key=lambda w: (round(w["top"]), w["x0"]))
    filas = []
    for w in palabras:
        if filas and abs(w["top"] - filas[-1][0]) <= 3:
            filas[-1][1].append(w)
        else:
            filas.append([w["top"], [w]])
    return [sorted(ws, key=lambda w: w["x0"]) for _, ws in filas]


def unir_partidos(nums):
    """Reune montos que el PDF corto en dos tokens contiguos ('1' + '48.534.708,77')."""
    salida = []
    for w in nums:
        if salida:
            prev = salida[-1]
            junto = prev["text"] + w["text"]
            if w["x0"] - prev["x1"] < 0.5 and es_numero(junto):
                salida[-1] = dict(prev, text=junto, x1=w["x1"])
                continue
        salida.append(dict(w))
    return salida


def tablas_pdf(ruta, tipo):
    """[(tipo_recurso, municipio_fuente, {mes: monto}, total)] de un PDF.
    tipo GAS_Y_PETROLEO separa las tablas de gas y de petroleo por su titulo."""
    filas, actual = [], (None if tipo == GAS_Y_PETROLEO else tipo)
    with pdfplumber.open(ruta) as pdf:
        for page in pdf.pages:
            cols = None              # [(x_centro, mes o 'T')] del encabezado vigente
            for ws in renglones(page):
                textos = [w["text"] for w in ws]
                plano = clave(" ".join(textos))
                if tipo == GAS_Y_PETROLEO and plano.startswith("REGAL"):
                    gas, petro = "GAS" in plano, "PETR" in plano
                    if gas != petro:
                        actual = GAS if gas else PETROLEO
                        cols = None
                    continue
                if clave(textos[0]).startswith("MUNICIPIO"):
                    meses = [(w, mes_de(w["text"])) for w in ws[1:]]
                    cand = [((w["x0"] + w["x1"]) / 2, m) for w, m in meses if m]
                    if cand:
                        cols = cand + [((w["x0"] + w["x1"]) / 2, "T") for w in ws[1:]
                                       if clave(w["text"]) == "TOTAL"]
                        if actual is None:
                            inc("%s: tabla sin titulo de gas/petroleo" % os.path.basename(ruta))
                    continue
                if cols is None or actual is None:
                    continue
                nombre = [w for w in ws if not es_numero(w["text"])]
                nums = unir_partidos([w for w in ws if es_numero(w["text"])])
                if not nombre:
                    continue
                if re.match(r"P.?GINA\d", plano):
                    continue             # pie de pagina
                if plano.startswith("TOTAL"):
                    cols = None          # fin de la tabla
                    continue
                if not nums:
                    continue
                x_meses = min(x for x, _ in cols)
                if any(w["x0"] > x_meses - 10 for w in nombre):
                    inc("%s: texto inesperado en la fila %r"
                        % (os.path.basename(ruta), " ".join(textos)))
                    continue
                valores, total, choque = {}, None, False
                for w in nums:
                    xc = (w["x0"] + w["x1"]) / 2
                    _, col = min(cols, key=lambda c: abs(c[0] - xc))
                    if col == "T":
                        choque |= total is not None
                        total = numero(w["text"])
                    else:
                        choque |= col in valores
                        valores[col] = numero(w["text"])
                if choque:
                    inc("%s: dos montos en la misma columna en la fila %r"
                        % (os.path.basename(ruta), " ".join(textos)))
                filas.append((actual, " ".join(w["text"] for w in nombre), valores, total))
    return filas


# --------------------------------------------------------------------------------------------
# Armado
# --------------------------------------------------------------------------------------------

def carpeta_subida(url):
    m = re.search(r"/uploads/(\d{4})/(\d{2})/", url)
    return m.group(1) + m.group(2) if m else "000000"


def leer_todo(enlaces):
    """Lee los PDF y elige, para cada (anio, tipo_recurso), un solo archivo."""
    por_clave = {}       # (anio, tipo) -> [(meses, carpeta, archivo, fuente, filas)]
    for e in enlaces:
        ruta = os.path.join(CACHE, e["archivo"])
        fuente = texto_fuente(e["url"])
        tipo = clasificar(fuente)
        if tipo is None:
            continue                         # No Productores: solo total anual
        if tipo == "?":
            inc("%s: no reconozco el tipo de recurso (%s)" % (e["archivo"], fuente))
            continue
        try:
            with pdfplumber.open(ruta) as pdf:
                anio = anio_de_texto(pdf.pages[0].extract_text() or "")
            filas = tablas_pdf(ruta, tipo)
        except Exception as ex:
            inc("%s: no pude leer el PDF (%s)" % (e["archivo"], ex))
            continue
        if anio is None:
            inc("%s: no encuentro el ejercicio en el PDF" % e["archivo"])
            continue
        if anio < ANIO_DESDE:
            continue
        if not filas:
            inc("%s: no encontre tablas de municipios" % e["archivo"])
            continue
        tipos = sorted({f[0] for f in filas})
        for t in tipos:
            sub = [f for f in filas if f[0] == t]
            meses = max([max(f[2]) for f in sub if f[2]] or [0])
            por_clave.setdefault((anio, t), []).append(
                (meses, carpeta_subida(e["url"]), e["archivo"], fuente, sub))
    elegidos = {}
    for k, opciones in sorted(por_clave.items()):
        opciones.sort(key=lambda o: (o[0], o[1], o[2]), reverse=True)
        elegidos[k] = opciones[0]
        for o in opciones[1:]:
            print("  %d %s: uso %s (hasta mes %d), descarto %s (hasta mes %d)"
                  % (k[0], k[1], opciones[0][2], opciones[0][0], o[2], o[0]))
    return elegidos


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--refrescar", action="store_true",
                    help="releer las paginas y volver a bajar los PDF del anio en curso")
    args = ap.parse_args()

    enlaces = bajar(args.refrescar)
    elegidos = leer_todo(enlaces)

    salida, no_reconocidos, n_filas_tabla, n_desvios = {}, {}, 0, 0
    for (anio, tipo), (_, _, archivo, fuente, filas) in sorted(elegidos.items()):
        for _, nombre, valores, total in filas:
            muni = resolver_municipio(nombre)
            if muni is None:
                no_reconocidos.setdefault(nombre, set()).add(archivo)
                continue
            n_filas_tabla += 1
            if total is not None and abs(sum(valores.values()) - total) > TOLERANCIA_TOTAL:
                n_desvios += 1
                inc("%d %s, %s: suma de meses %.2f != TOTAL %.2f (dif %.2f) [%s]"
                    % (anio, tipo, muni, sum(valores.values()), total,
                       sum(valores.values()) - total, archivo))
            for mes, monto in sorted(valores.items()):
                k = (anio, mes, muni, tipo)
                if k in salida:
                    inc("duplicado %d-%02d %s / %s [%s]" % (anio, mes, muni, tipo, archivo))
                    continue
                salida[k] = [anio, mes, "%d%02d" % (anio, mes), "%d-%02d-01" % (anio, mes),
                             muni, DEPARTAMENTO[muni], tipo, GRUPO[tipo], fuente, repr(monto)]
    for nombre, archivos in sorted(no_reconocidos.items()):
        archivos = sorted(archivos)
        inc("municipio no reconocido %r en %d PDF (%s%s)"
            % (nombre, len(archivos), ", ".join(archivos[:3]), ", ..." if len(archivos) > 3 else ""))

    if not salida:
        raise SystemExit("No se obtuvo ninguna fila")
    filas = sorted(salida.values(), key=lambda f: (f[0], f[1], f[7], f[6], f[5], f[4]))

    # controles de cobertura
    periodos = sorted({(f[0], f[1]) for f in filas})
    todos = [(a, m) for a in range(periodos[0][0], periodos[-1][0] + 1) for m in range(1, 13)
             if periodos[0] <= (a, m) <= periodos[-1]]
    faltan = [p for p in todos if p not in set(periodos)]
    if faltan:
        inc("meses sin datos dentro del rango: %s (ningun PDF publicado los trae)"
            % ", ".join("%d-%02d" % p for p in faltan))
    por_mes = {}
    for f in filas:
        d = por_mes.setdefault((f[0], f[1]), [set(), set(), 0])
        d[0].add(f[4])
        d[1].add(f[6])
        d[2] += 1
    ult, ant = periodos[-1], periodos[-2] if len(periodos) > 1 else None
    if ant:
        u, a = por_mes[ult], por_mes[ant]
        if len(u[1]) < len(a[1]) / 2 or u[2] < a[2] / 2:
            inc("%d-%02d parece parcial: %d filas, %d municipios, %d tipos (%s) contra %d filas, "
                "%d municipios, %d tipos en %d-%02d"
                % (ult + (u[2], len(u[0]), len(u[1]), ", ".join(sorted(u[1])), a[2], len(a[0]),
                          len(a[1])) + ant))
    munis = {f[4] for f in filas}
    if len(munis) != len(MUNICIPIOS):
        inc("hay %d municipios con datos (se esperan %d); faltan: %s"
            % (len(munis), len(MUNICIPIOS), ", ".join(sorted(set(DEPARTAMENTO) - munis))))

    parcial = OUT + ".part"
    with open(parcial, "w", encoding="utf-8-sig", newline="") as fh:
        w = csv.writer(fh, lineterminator="\r\n")
        w.writerow(COLUMNAS)
        w.writerows(filas)
    os.replace(parcial, OUT)

    print("%d-%02d a %d-%02d: %d filas, %d municipios, %d departamentos, %d tipos de recurso"
          % (periodos[0] + periodos[-1] + (len(filas), len(munis),
                                           len({f[5] for f in filas}), len({f[6] for f in filas}))))
    print("Control suma de meses vs TOTAL: %d filas-tabla, %d con desvio > $%g"
          % (n_filas_tabla, n_desvios, TOLERANCIA_TOTAL))
    print("Por anio (filas / meses):")
    for a in sorted({p[0] for p in periodos}):
        print("  %d  %5d  %2d" % (a, sum(1 for f in filas if f[0] == a),
                                  sum(1 for p in periodos if p[0] == a)))
    print(len(filas), "filas ->", OUT)
    if INCIDENCIAS:
        print("Incidencias:")
        for x in INCIDENCIAS:
            print(" - " + x)
    else:
        print("Sin incidencias.")


if __name__ == "__main__":
    main()
```
