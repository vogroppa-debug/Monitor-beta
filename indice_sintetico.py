# -*- coding: utf-8 -*-
"""Índice sintético por ejes del PDES — método B (postes fijos, escala 0-100).

Lo usa `build.py` para la sección «¿Cómo va el plan?» de la portada, y el script
`Indicadores/indice_sintetico/calcular_indice.py` para el Excel con el detalle (provincial y por
departamento). Los dos usan este módulo, así que no pueden diferir.

Selección de indicadores: `datos/Seleccion_indicadores_indice_sintetico.xlsx`, copia de la planilla de
trabajo del CESS «Selección indicadores para Índice Sintético.xlsx», hoja «203» (columna A = índice
provincial, B = departamental; «Indicador» y «Frecuencia» se ubican por encabezado). Para cambiar la
selección, se edita la planilla y se vuelve a copiar a `datos/` con ese nombre.

Reglas (acordadas con el usuario el 22-11-2026):
- Normalización: (x − peor) / (mejor − peor) × 100, con la dirección del `sentido` del spec.
- Ventana común (pedido del usuario el 22-12-2026): todas las series empiezan en ANIO_INICIO (2019).
  De cada serie se usan los datos desde 2019 más el último anterior que sigue vigente en 2019 (el
  Censo 2010, Aprender 2018); lo anterior no entra ni a los postes ni a la línea. Las series que
  empiezan después de 2019 conservan el relleno: antes de su primer dato vale ese primer dato.
- Postes históricos (dentro de la ventana):
    * TASAS Y PORCENTAJES: mínimo y máximo de todos los valores observados, en todos los años, en la
      provincia y en los 23 departamentos (así las series de dos puntos no quedan clavadas en 0 y 100).
    * TOTALES (toneladas, puestos, pesos...): la historia de la PROPIA serie —la provincial para el
      índice provincial, la de cada departamento para el departamental—.
- Ponderación: 1/3 por eje; dentro del eje, igual peso por SUBEJE; dentro del subeje, por indicador.
  Excepción (02-12-2026): el eje Económico-productivo pondera por RAMA según su participación en el
  VAB 2023 (ver RAMAS_PBG en indice_sintetico.py).
- Base: 2019 (un trienio que contiene el año cuenta: 2018-20 vale como 2019); si no hay, el período
  más cercano ANTERIOR a 2019 (el que sigue vigente) y, si no hay ninguno anterior, el primero
  disponible. Último dato: el último año completo. Hasta el 22-12-2026 la base fue 2022.
- Fuera: los neutros, los que no tienen rango y, en el departamental, los que no abren por
  departamento. Los de municipio (permisos de construcción del INDEC) se llevan al departamento de
  su ciudad cabecera con la tabla de municipios de gestión municipal (`muni_depto`). Un departamento sin dato en un indicador no se penaliza: no entra en su promedio.
"""
import re

import openpyxl

import adapters
import catalog
import indicadores as I

ANIO_INICIO = 2019          # año en que empiezan todas las series del índice (y la línea)
ANIO_BASE = 2019            # período base de las tarjetas
EJES = [(k, v["label"]) for k, v in sorted(catalog.EJES_PDES.items(), key=lambda kv: kv[1]["orden"])]
EJE_LABEL = dict(EJES)
DEPTOS = sorted(adapters._SOC_DEPTOS)


# ------------------------------------------------------------------ ponderación por PBG (eje económico)
# Pedido del usuario el 02-12-2026: en el eje Económico-productivo cada indicador pesa según la
# participación de SU RAMA en el Valor Agregado Bruto de Salta de 2023; si una rama tiene varios
# indicadores, su peso se reparte por igual entre ellos (no hay datos de participación dentro de la
# rama). Las ramas sin ningún indicador quedan fuera y el resto se reescala a 100.
# Fuente: «Cuadros_PBG_Salta (revisar).xlsx», hoja Cuadro 103 (Participación porcentual de cada rama
# en el VAB total, años 2004/2023), transcripción del documento «Producto Bruto Geográfico» (CESS),
# pág. 162. Columna 2023, en %; suma 100,1 por redondeo.
EJE_PBG = "economico-productivo"
PBG_ANIO = 2023
# El texto de la ponderación, igual en la portada y en la planilla (indice_excel.py).
PONDERACION = (
    "Los tres ejes pesan lo mismo (1/3). En Sociocultural y en Territorio, ambiente y turismo, los "
    "subejes pesan lo mismo y, dentro de cada subeje, también los indicadores. En Económico-productivo "
    "cada indicador pesa según la participación de su rama de actividad en el Valor Agregado Bruto de "
    "Salta de %d (Producto Bruto Geográfico, CESS). Cuando una rama tiene más de un indicador, su peso "
    "se reparte por igual entre ellos, porque no hay datos de participación dentro de cada rama. Las "
    "ramas sin indicadores (administración pública y servicio doméstico) quedan fuera y las demás se "
    "reescalan. El empleo registrado entra abierto por rubro, cada uno en su rama; las exportaciones "
    "(totales y destinos) cuentan en agro, minería e industria; la remuneración real, la desocupación "
    "y los asalariados sin descuento jubilatorio cuentan en todas las ramas privadas. El índice departamental usa los mismos pesos, porque "
    "no hay PBG por departamento." % PBG_ANIO)
RAMAS_PBG = {
    "A": ("Agricultura, ganadería, caza y silvicultura", 11.0),
    "C": ("Explotación de minas y canteras", 8.0),
    "D": ("Industria manufacturera", 13.3),
    "E": ("Electricidad, gas y agua", 1.3),
    "F": ("Construcción", 6.1),
    "G": ("Comercio", 13.1),
    "H": ("Hotelería y restaurantes", 1.6),
    "I": ("Transporte, almacenamiento y comunicaciones", 6.3),
    "J": ("Intermediación financiera", 4.3),
    "K": ("Servicios inmobiliarios, empresariales y de alquiler", 10.1),
    "L": ("Administración pública y defensa", 8.8),
    "M": ("Enseñanza", 6.7),
    "N": ("Servicios sociales y de salud", 5.0),
    "O": ("Servicios comunitarios, sociales y personales", 3.9),
    "P": ("Hogares con servicio doméstico", 0.6),
}
# (tema, métrica) -> ramas que mide. Un indicador de varias ramas (exportaciones totales) cuenta como
# un indicador más en cada una de ellas.
RAMA_DE = {
    ("agricultura", "produccion_tm"): "A",
    ("ganaderia", "stock_bovino"): "A",
    ("vitivinicultura", "produccion_uva"): "A",
    ("vitivinicultura", "elaboracion_total"): "D",
    ("produccion-energia", "prod_gas"): "C",
    ("produccion-energia", "prod_pet"): "C",
    ("mineria", "recaud_usd"): "C",
    ("azucar-alcohol", "azucar_total_t"): "D",
    ("recaudacion", "recaud_real"): "D",          # recaudación de la industria manufacturera
    ("construccion", "superficie_m2"): "F",
    ("cemento", "despachos_t"): "F",               # despachos a Salta: demanda de la construcción
    ("patentamiento", "inscripciones_iniciales"): "G",
    ("supermercados", "ventas_real"): "G",
    ("energia-electrica", "generacion_gwh"): "E",
    ("consumo-electrico", "consumo_mwh"): "E",
    ("consumo-electrico", "usuarios"): "E",
    ("conectividad", "acc_100_hog"): "I",          # comunicaciones
    ("financiero", "monto_real"): "J",
    ("financiero", "pda_10m"): "J",
    ("id-innovacion", "inv_id_real"): "K",         # I+D: división 73, dentro de la rama K
    ("exportaciones", "fob_usd_total"): "ACD",           # bienes: primarios, MOA/MOI y combustibles
    ("exportaciones", "destinos_equivalentes"): "ACD",
    ("pbg", "vab_const"): "C",                     # VAB de minas y canteras
    ("azucar-alcohol", "alcohol_m3"): "D",
    ("obras-publicas", "monto_mill"): "F",
    ("energia-electrica", "potencia_mw"): "E",
    ("conectividad", "vel_mbps"): "I",             # comunicaciones
    # Indicadores de toda la economía privada (selección del 21-12-2026): cuentan en todas las ramas
    # privadas, las mismas que cubre el empleo registrado del OEDE (sin L ni P).
    ("empleo", "remun_real_idx"): "ACDEFGHIJKMNO",
    ("mercado-laboral", "tasa_desocupacion"): "ACDEFGHIJKMNO",
    ("mercado-laboral", "sin_aporte_ocupados"): "ACDEFGHIJKMNO",
}
# Indicadores que comparten métrica y se distinguen por el rubro fijado en el spec.
RAMA_POR_RUBRO = {
    ("empleo", "empresas"): {"Industria manufacturera": "D", "Comercio": "G",
                             "Informática": "K"},   # informática: división 72, dentro de la rama K
}
# Indicadores que entran al índice abiertos en una dimensión, una serie por rama. El empleo
# registrado es del sector PRIVADO (OEDE): «Servicios» cubre H, I, J, K, M, N y O, no la
# administración pública (L) ni el servicio doméstico (P), que tienen otro régimen.
POR_RUBRO = {
    ("empleo", "empleo"): ("rubro", {
        "Agricultura, ganadería y pesca": "A",
        "Explotación de minas y canteras": "C",
        "Industria manufacturera": "D",
        "Electricidad, gas y agua": "E",
        "Construcción": "F",
        "Comercio": "G",
        "Servicios": "HIJKMNO",
    }),
}


def variantes(tid, nombre, spec, eje):
    """[(nombre, spec, ramas)] con que entra al índice un indicador de la tabla."""
    if eje != EJE_PBG:
        return [(nombre, spec, "")]
    clave = (tid, spec["metrica"])
    if clave in POR_RUBRO:
        dim, mapa = POR_RUBRO[clave]
        cuerpo, par = I._partir_nombre(nombre)
        # El OEDE publica el rubro sólo por departamento (la fila «Salta» es el total): el provincial
        # de cada rubro es la suma de los departamentos, como en el gráfico de empleo por rubro.
        # Cierra con el total provincial (diferencia ≤ 0,2 %; 1,2 % en 2022).
        fx = {k: v for k, v in (spec.get("fixed") or {}).items() if k != "departamento"}
        return [("%s — %s%s" % (cuerpo, rub, " " + par if par else ""),
                 dict(spec, fixed=dict(fx, **{dim: rub})), ramas)
                for rub, ramas in mapa.items()]
    rubro = (spec.get("fixed") or {}).get("rubro")
    if clave in RAMA_POR_RUBRO and rubro in RAMA_POR_RUBRO[clave]:
        return [(nombre, spec, RAMA_POR_RUBRO[clave][rubro])]
    return [(nombre, spec, RAMA_DE.get(clave, ""))]


# ------------------------------------------------------------------ selección
def normalizar(nombre):
    """(ficha, nombre) de una celda «II.8Tasa de mortalidad infantil (...)ⓘ». La ficha es parte de
    la clave: hay indicadores homónimos (la mortalidad infantil del trienio DEIS, II.8, y la anual
    del Ministerio de Salud de Salta, sin ficha)."""
    s = str(nombre).replace("ⓘ", "").strip()
    m = re.match(r"^([IVX]+\.\d+|—)\s*", s)
    ficha = m.group(1) if m and m.group(1) != "—" else ""
    s = s[m.end():] if m else s
    return ficha, re.sub(r"\s+", " ", s).strip()


HOJA_SELECCION = "203"


def leer_seleccion(path):
    """[((ficha, nombre), provincial, departamental)] de las filas de indicador marcadas.

    Hoja «203» (o la primera, en planillas viejas); marcas en las columnas A y B; «Indicador» y
    «Frecuencia» se buscan por encabezado porque la planilla agregó columnas entre ellas."""
    wb = openpyxl.load_workbook(path, data_only=True)
    ws = wb[HOJA_SELECCION] if HOJA_SELECCION in wb.sheetnames else wb.worksheets[0]
    enc = [str(c).strip() if c is not None else "" for c in next(ws.iter_rows(values_only=True))]
    ci, cf = enc.index("Indicador"), enc.index("Frecuencia")
    marca = lambda v: str(v or "").strip().upper() == "X"      # noqa: E731
    sel = []
    for r in ws.iter_rows(min_row=2, values_only=True):
        a, b, nombre, frec = marca(r[0]), marca(r[1]), r[ci], r[cf]
        if (a or b) and nombre and frec:                  # las filas de eje y subeje no tienen frecuencia
            sel.append((normalizar(nombre), bool(a), bool(b)))
    return sel


# Frecuencia de actualización en lenguaje claro, para el listado del índice. La columna «Frecuencia» de la
# tabla dice contra qué período se compara la variación; acá interesa cada cuánto llega un dato nuevo.
_ACTUALIZACION = {
    "Intercensal": "Cada 10 años",
    "Trimestral": "Trimestral",
    "Mensual": "Mensual",
    "Mensual acum.": "Mensual",
}


def actualizacion(frecuencia):
    """Cada cuánto se actualiza el dato. Todo lo demás es anual, aunque se presente por campaña o
    en trienios (DEIS, SNIC, Aprender) o entre años puntuales (Relevamiento Anual)."""
    return _ACTUALIZACION.get(frecuencia, "Anual")


# ------------------------------------------------------------------ series
def specs_de(tid, payload):
    """(nombre de la tabla, spec) del tema: KPIs ya sellados + EXTRA sellados con la misma base."""
    from build import stamp_base          # perezoso: build importa este módulo
    corto, largo = adapters.base_txt()
    out = []
    for s in list(payload["kpis"]) + [stamp_base(x, corto, largo) for x in I.EXTRA.get(tid, [])]:
        u = payload["metricas"].get(s["metrica"], {}).get("unidad", "")
        out.append((I._nombre_con_unidad(s.get("tabla_label") or s["label"], u), s))
    return out


def es_tasa(unidad):
    """Tasas, porcentajes y cocientes (comparables entre territorios) frente a totales."""
    u = (unidad or "").lower()
    return bool(u.startswith("%") or u.startswith("p.p.")
                or re.search(r"\bpor\b|c/|cada|/100|/10k|índice|años", u))


def freq_anual(payload):
    """Control de frecuencia del tema en su opción anual (None si el tema ya es anual)."""
    fr = I._driver_freq(payload)
    if not fr:
        return None
    anual = [v for v, o in fr["map"].items() if o.get("x") == "anio"]
    return {"value": anual[0], "map": fr["map"]} if anual else None


def serie_anual(payload, spec):
    """{año: valor} con años completos, en la agregación anual que usa el sitio."""
    ix = {k: i for i, k in enumerate(payload["fields"])}
    res = I._calcular(payload, ix, spec, freq_anual(payload))
    if res["ultimo"] is None or res["x"] != "anio":
        return {}
    ult = int(str(res["ultimo"])[:4])
    return {int(k): v for k, v in res["mapa"].items() if v is not None and int(str(k)[:4]) <= ult}


# Municipio -> departamento, de la tabla de municipios de gestión municipal (los 60 con su
# cod_indec). Los alias traducen los nombres que usa el INDEC en permisos de construcción.
_MUNI_ALIAS = {"Salta (ciudad)": "Salta", "Metán": "San José de Metán"}
# La tabla de municipios abrevia el departamento de Tartagal.
_DEPTO_ALIAS = {"General San Martín": "General José de San Martín"}
_MUNI_DEPTO = None


def muni_depto():
    global _MUNI_DEPTO
    if _MUNI_DEPTO is None:
        import csv
        with open(adapters._src("Gestion_Municipal_Salta_municipio_1985-2026.csv"),
                  encoding="utf-8-sig") as fh:
            _MUNI_DEPTO = {}
            for r in csv.DictReader(fh):
                d = adapters.norm_dept(r["departamento"].strip())
                _MUNI_DEPTO[r["municipio"].strip()] = _DEPTO_ALIAS.get(d, d)
    return _MUNI_DEPTO


def specs_departamentales(payload, spec):
    """{depto: spec con el territorio cambiado}; {} si el indicador no abre por departamento."""
    fx = dict(spec.get("fixed") or {})
    ix = {k: i for i, k in enumerate(payload["fields"])}
    if "municipio" in ix and "departamento" not in ix:
        # Permisos de construcción (INDEC): relevan sólo la ciudad cabecera de algunos
        # departamentos. El departamento toma el dato de su único municipio relevado.
        md = muni_depto()
        por_depto = {}
        for m in {r[ix["municipio"]] for r in payload["rows"]}:
            if m in ("Total Salta", "Salta"):
                continue
            if _MUNI_ALIAS.get(m, m) not in md:
                raise ValueError("indice_sintetico: municipio sin departamento: %r" % m)
            por_depto.setdefault(md[_MUNI_ALIAS.get(m, m)], []).append(m)
        return {d: dict(spec, fixed=dict(fx, municipio=ms[0]))
                for d, ms in por_depto.items() if len(ms) == 1 and d in DEPTOS}
    if "territorio" in ix and "nivel_geo" in ix:                       # tableros del PDES 2030
        return {d: dict(spec, fixed=dict(fx, nivel_geo="Departamento", territorio=d)) for d in DEPTOS}
    if "departamento" in ix:
        if not ({r[ix["departamento"]] for r in payload["rows"]} & set(DEPTOS)):
            return {}
        return {d: dict(spec, fixed=dict(fx, departamento=d)) for d in DEPTOS}
    if "unidad_geografica" in ix:                                      # vitivinicultura (INV)
        if not ({r[ix["unidad_geografica"]] for r in payload["rows"]} & set(DEPTOS)):
            return {}
        extra = {"nivel": "departamento"} if "nivel" in fx else {}
        return {d: dict(spec, fixed=dict(fx, unidad_geografica=d, **extra)) for d in DEPTOS}
    return {}


# ------------------------------------------------------------------ períodos
def cobertura(spec, anio):
    """(años que cubre, etiqueta): un trienio «2021-23» guardado como 2023 cubre 2021-2023."""
    lab = (spec.get("periodos") or {}).get(str(anio), "")
    m = re.match(r"^(\d{4})-(\d{2,4})$", lab)
    if m:
        fin = int(m.group(2)) if len(m.group(2)) == 4 else int(m.group(1)[:2] + m.group(2))
        return range(int(m.group(1)), fin + 1), lab
    return range(anio, anio + 1), str(anio)


def elegir_base(spec, serie):
    """(año, etiqueta, regla) del período base de una serie."""
    for a in sorted(serie):
        rango, lab = cobertura(spec, a)
        if ANIO_BASE in rango:
            return a, lab, str(ANIO_BASE) if lab == str(ANIO_BASE) else "trienio que contiene %d" % ANIO_BASE
    antes = [a for a in serie if a < ANIO_BASE]
    if antes:
        a = max(antes)
        return a, cobertura(spec, a)[1], "anterior más cercano a %d" % ANIO_BASE
    a = min(serie)
    return a, cobertura(spec, a)[1], "primer dato disponible (posterior a %d)" % ANIO_BASE


def ventana(spec, serie):
    """La serie desde ANIO_INICIO: los períodos que terminan en 2019 o después, más el último
    anterior, que es el que sigue vigente en 2019 (un censo vale hasta el próximo)."""
    if not serie:
        return serie
    fin = {a: cobertura(spec, a)[0][-1] for a in serie}
    previos = [a for a in serie if fin[a] < ANIO_INICIO]
    vigente = max(previos) if previos else None
    return {a: v for a, v in serie.items() if fin[a] >= ANIO_INICIO or a == vigente}


def puntos(spec, serie, peor, mejor):
    """Valores y normalizados en el período base y en el último dato."""
    if not serie or peor == mejor:
        return None
    nz = lambda x: (x - peor) / (mejor - peor) * 100       # noqa: E731
    a0, lab0, regla = elegir_base(spec, serie)
    a1 = max(serie)
    return dict(anio_base=a0, base_lab=lab0, regla=regla, v_base=serie[a0], n_base=nz(serie[a0]),
                anio_ult=a1, ult_lab=cobertura(spec, a1)[1], v_ult=serie[a1], n_ult=nz(serie[a1]))


def trayectoria(spec, serie, peor, mejor, anios):
    """{año: normalizado} para cada año de `anios`, para dibujar el índice como línea.

    Cada dato vale desde el primer año que cubre (el trienio 2021-23 rige desde 2021) hasta el
    siguiente dato: un censo vale hasta el próximo censo. Antes del primer dato se usa ese primer
    dato. Es la misma regla de la base —2019, el anterior más cercano o el primero—, así que en
    2019 la línea pasa por la base de las tarjetas y en el último año por el último dato.
    """
    if not serie or peor == mejor:
        return None
    nz = lambda x: (x - peor) / (mejor - peor) * 100       # noqa: E731
    obs = sorted((cobertura(spec, a)[0][0], a) for a in serie)
    out = {}
    for y in anios:
        previos = [a for ini, a in obs if ini <= y]
        out[y] = nz(serie[previos[-1] if previos else obs[0][1]])
    return out


def postes(sentido, valores):
    lo, hi = min(valores), max(valores)
    return (hi, lo) if sentido == "menor_mejor" else (lo, hi)          # (peor, mejor)


# ------------------------------------------------------------------ cálculo
def calcular(payloads, tabla, seleccion):
    """(indicadores, excluidos). `payloads` y `tabla` son los del build (o leídos de data/*.json)."""
    sel = leer_seleccion(seleccion)
    filas = {(f["ficha"], f["indicador"]): (g, f) for g in tabla for f in g["filas"]}

    inds, excluidos = [], []
    for clave, en_a, en_b in sel:
        if clave not in filas:
            # Un indicador marcado que el sitio ya no publica (o que cambió de nombre) no tira abajo el
            # build: queda afuera y se informa.
            excluidos.append(dict(nombre=(clave[0] + " " if clave[0] else "") + clave[1], ficha=clave[0],
                                  indice="ambos", motivo="Marcado en la selección pero no está en el sitio "
                                                         "(revisar el nombre en la planilla)."))
            continue
        g, f = filas[clave]
        ficha, nombre0 = clave
        p = payloads[f["tema_id"]]
        spec0 = next(s for n, s in specs_de(f["tema_id"], p)
                     if n == nombre0 and s.get("ficha", "") == ficha)
        for nombre, spec, ramas in variantes(f["tema_id"], nombre0, spec0, g["id"]):
            m = _medir(p, g, f, clave, nombre, spec, ramas, en_a, en_b, excluidos)
            if m:
                inds.append(m)
    return inds, excluidos


def _medir(p, g, f, clave, nombre, spec, ramas, en_a, en_b, excluidos):
    """El indicador `m` con sus series, postes y puntos; None si queda fuera (y lo anota)."""
    ficha = clave[0]
    unidad = p["metricas"].get(spec["metrica"], {}).get("unidad", "")
    sentido = spec.get("sentido", "mayor_mejor")
    m = dict(nombre=nombre, ficha=ficha, eje=g["id"], subeje=f["subeje"], sentido=sentido, unidad=unidad,
             tasa=es_tasa(unidad), en_a=en_a, en_b=en_b, fuente=f["fuente_corta"], spec=spec,
             ramas=ramas, clave_tabla=clave, frecuencia=f["frecuencia"])
    if sentido == "neutro":
        excluidos.append(dict(m, indice="ambos", motivo="Neutro: no se puede decir si subir es mejor o peor."))
        return None
    if g["id"] == EJE_PBG and not ramas:
        excluidos.append(dict(m, indice="ambos", motivo="Sin rama del PBG asignada "
                                                        "(indice_sintetico.RAMA_DE)."))
        return None
    m["prov"] = ventana(spec, serie_anual(p, spec))
    m["dept"] = {d: s for d, s in ((d, ventana(spec, serie_anual(p, s)))
                 for d, s in specs_departamentales(p, spec).items()) if s}

    # Postes
    if m["tasa"]:
        pool = list(m["prov"].values()) + [v for s in m["dept"].values() for v in s.values()]
        m["origen_postes"] = ("provincia y %d departamentos, desde %d" % (len(m["dept"]), ANIO_INICIO)
                              if m["dept"] else "serie provincial, desde %d" % ANIO_INICIO)
        m["postes_prov"] = postes(sentido, pool) if pool else (0, 0)
        m["postes_dept"] = {d: m["postes_prov"] for d in m["dept"]}
    else:
        m["origen_postes"] = "su propia serie (total), desde %d" % ANIO_INICIO
        m["postes_prov"] = postes(sentido, list(m["prov"].values())) if m["prov"] else (0, 0)
        m["postes_dept"] = {d: postes(sentido, list(s.values())) for d, s in m["dept"].items()}

    m["p_prov"] = puntos(spec, m["prov"], *m["postes_prov"])
    if en_a and m["p_prov"] is None:
        excluidos.append(dict(m, indice="provincial", motivo="Sin rango: el mejor y el peor valor coinciden."))
        m["en_a"] = False
    m["p_dept"] = {d: pt for d, pt in ((d, puntos(spec, s, *m["postes_dept"][d]))
                   for d, s in m["dept"].items()) if pt}
    if en_b and not m["dept"]:
        excluidos.append(dict(m, indice="departamental",
                              motivo="No abre por departamento (sólo provincia o municipios)."))
        m["en_b"] = False
    return m if (m["en_a"] or m["en_b"]) else None


def item(m, nb, nu):
    """La tupla que consume `agregar`."""
    return (m["eje"], m["subeje"], nb, nu, m["ramas"])


def pesos_en_eje(items, pos):
    """Peso (sin normalizar) de cada item dentro de su eje, para el valor en la posición `pos`
    (2 = base, 3 = último); 0 si el item no tiene ese valor.

    Eje ponderado por PBG: suma, sobre las ramas del item, de participación de la rama / indicadores
    con dato en esa rama. Demás ejes: 1 / subejes con dato / indicadores con dato del subeje, que
    da el promedio simple de los subejes. En los dos casos el eje es el promedio ponderado de sus
    items con estos pesos (las ramas o subejes sin dato quedan fuera y el resto se reescala)."""
    por_sub, por_rama = {}, {}
    for it in items:
        if it[pos] is None:
            continue
        por_sub[(it[0], it[1])] = por_sub.get((it[0], it[1]), 0) + 1
        for r in it[4]:
            por_rama[(it[0], r)] = por_rama.get((it[0], r), 0) + 1
    subs_eje = {}
    for (eje, _se) in por_sub:
        subs_eje[eje] = subs_eje.get(eje, 0) + 1
    out = []
    for it in items:
        eje = it[0]
        if it[pos] is None:
            out.append(0.0)
        elif eje == EJE_PBG:
            out.append(sum(RAMAS_PBG[r][1] / por_rama[(eje, r)] for r in it[4]))
        else:
            out.append(1.0 / subs_eje[eje] / por_sub[(eje, it[1])])
    return out


def agregar(items):
    """items: [(eje, subeje, n_base, n_ult, ramas)] -> (subejes, ejes, general) con niveles base y
    último. Los subejes son el promedio ponderado de sus indicadores con los mismos pesos que el eje
    (en los ejes sin PBG, el promedio simple) y llevan su `peso` en el eje; el eje ponderado por PBG
    lleva además el nivel de cada rama."""
    prom = lambda xs: sum(xs) / len(xs) if xs else None    # noqa: E731

    def pond(pares):
        pares = [(w, x) for w, x in pares if w and x is not None]
        tw = sum(w for w, _ in pares)
        return sum(w * x for w, x in pares) / tw if tw else None

    wb, wu = pesos_en_eje(items, 2), pesos_en_eje(items, 3)
    tot_u = {}
    for it, w in zip(items, wu):
        tot_u[it[0]] = tot_u.get(it[0], 0) + w
    subejes = {}
    for k in dict.fromkeys((it[0], it[1]) for it in items):
        sel = [(it, b, u) for it, b, u in zip(items, wb, wu) if (it[0], it[1]) == k]
        su = sum(u for _i, _b, u in sel)
        subejes[k] = {"b": pond([(b, it[2]) for it, b, _u in sel]),
                      "u": pond([(u, it[3]) for it, _b, u in sel]),
                      "n": sum(1 for it, _b, _u in sel if it[3] is not None),
                      "peso": su / tot_u[k[0]] if tot_u.get(k[0]) else None}
    ejes = {}
    for eje, _ in EJES:
        sel = [(it, b, u) for it, b, u in zip(items, wb, wu) if it[0] == eje]
        ses = [v for (e, _s), v in subejes.items() if e == eje]
        ejes[eje] = {"b": pond([(b, it[2]) for it, b, _u in sel]),
                     "u": pond([(u, it[3]) for it, _b, u in sel]),
                     "n_sub": len([v for v in ses if v["u"] is not None]),
                     "n_ind": sum(v["n"] for v in ses)}
        if eje == EJE_PBG:
            ramas = {}
            for it, _b, _u in sel:
                for r in it[4]:
                    d = ramas.setdefault(r, {"b": [], "u": []})
                    if it[2] is not None:
                        d["b"].append(it[2])
                    if it[3] is not None:
                        d["u"].append(it[3])
            ejes[eje]["ramas"] = {r: {"b": prom(v["b"]), "u": prom(v["u"]), "n": len(v["u"])}
                                  for r, v in sorted(ramas.items())}
    gen = {"b": prom([v["b"] for v in ejes.values() if v["b"] is not None]),
           "u": prom([v["u"] for v in ejes.values() if v["u"] is not None])}
    return subejes, ejes, gen


def pesos_efectivos(items):
    """Peso de cada item en el índice general (lista alineada con `items`), según el último dato:
    1/ejes con dato × su peso dentro del eje."""
    w = pesos_en_eje(items, 3)
    tot = {}
    for it, x in zip(items, w):
        tot[it[0]] = tot.get(it[0], 0) + x
    n_ejes = sum(1 for v in tot.values() if v)
    return [x / tot[it[0]] / n_ejes if tot[it[0]] else 0.0 for it, x in zip(items, w)]


def rebase(b, u):
    return u / b * 100 if (b not in (None, 0) and u is not None) else None


# ------------------------------------------------------------------ portada
def _num(x):
    return "" if x is None else ("%.1f" % x).replace(".", ",").replace("-", "−")


def resumen_portada(payloads, tabla, seleccion):
    """Lo que muestra la portada: el índice general y los tres ejes, provinciales."""
    inds, excluidos = calcular(payloads, tabla, seleccion)
    prov = [m for m in inds if m["en_a"]]
    items = [item(m, m["p_prov"]["n_base"], m["p_prov"]["n_ult"]) for m in prov]
    subejes, ejes, gen = agregar(items)
    peso_de = {id(m): w for m, w in zip(prov, pesos_efectivos(items))}

    def tarjeta(label, d, n_ind=None, n_sub=None, general=False):
        cambio = (d["u"] - d["b"]) if (d["u"] is not None and d["b"] is not None) else None
        return {"label": label, "general": general, "actual": _num(d["u"]), "base": _num(d["b"]),
                # Sin signo: la flecha de la tarjeta ya dice si subió o bajó.
                "cambio": _num(abs(cambio)) if cambio is not None else "",
                "cls": "flat" if cambio is None or abs(cambio) < 0.05 else ("up" if cambio > 0 else "down"),
                "base100": _num(rebase(d["b"], d["u"])), "n_ind": n_ind, "n_sub": n_sub}

    # -- tablero: trayectoria anual del índice (la dibuja assets/js/indice.js, en líneas)
    anios = list(range(ANIO_INICIO, max(m["p_prov"]["anio_ult"] for m in prov) + 1))
    orden_sub = I._orden_subejes(catalog.TAGS, catalog.SUBEJE_ORDEN)

    def por_anio(trays):
        """trays: [(eje, subeje, ramas, {año: normalizado})] -> [(subejes, ejes, general)] por año."""
        return [agregar([(e, se, t[a], t[a], rs) for e, se, rs, t in trays]) for a in anios]

    def col(niveles, f):
        return [_r(f(n)) for n in niveles]

    trays = [(m["eje"], m["subeje"], m["ramas"],
              trayectoria(m["spec"], m["prov"], *m["postes_prov"], anios=anios)) for m in prov]
    niv = por_anio([t for t in trays if t[3]])
    provincial = {"general": col(niv, lambda n: n[2]["u"]), "ejes": []}
    for e, lab in EJES:
        ses = sorted({se for (ee, se) in subejes if ee == e and subejes[(ee, se)]["u"] is not None},
                     key=lambda x: (orden_sub.get(x, 99), x))
        provincial["ejes"].append({
            "id": e, "label": lab, "serie": col(niv, lambda n, e=e: n[1][e]["u"]),
            "pbg": e == EJE_PBG,
            "subejes": [{"label": se, "n": subejes[(e, se)]["n"], "peso": _r(subejes[(e, se)]["peso"] * 100),
                         "serie": col(niv, lambda n, k=(e, se): n[0][k]["u"])} for se in ses]})

    departamental = []
    for d in DEPTOS:
        tr = [(m["eje"], m["subeje"], m["ramas"],
               trayectoria(m["spec"], m["dept"][d], *m["postes_dept"][d], anios=anios))
              for m in inds if m["en_b"] and d in m["p_dept"]]
        tr = [t for t in tr if t[3]]
        if not tr:
            continue
        nd = por_anio(tr)
        departamental.append({
            "depto": d, "general": col(nd, lambda n: n[2]["u"]),
            "ejes": {e: col(nd, lambda n, e=e: n[1][e]["u"]) for e, _l in EJES},
            "n_ejes": len({t[0] for t in tr}), "n_ind": len(tr)})

    # -- listado de indicadores del índice, por eje y subeje, en el orden de la tabla del sitio
    orden_fila = {(f["ficha"], f["indicador"]): i for i, f in enumerate(f for g in tabla for f in g["filas"])}
    listado = []
    for e, lab in EJES:
        mi = sorted((m for m in inds if m["eje"] == e), key=lambda m: orden_fila.get(m["clave_tabla"], 9999))
        ses = sorted({m["subeje"] for m in mi}, key=lambda x: (orden_sub.get(x, 99), x))
        listado.append({"label": lab, "subejes": [{"label": se, "filas": [
            {"ficha": m["ficha"], "nombre": m["nombre"], "prov": m["en_a"], "dept": m["en_b"],
             "sentido": "sube" if m["sentido"] == "mayor_mejor" else "baja",
             "base": m["p_prov"]["base_lab"] if m["en_a"] else "",
             "ult": m["p_prov"]["ult_lab"] if m["en_a"] else "",
             "fuente": m["fuente"], "actualizacion": actualizacion(m["frecuencia"]),
             # peso dentro de su eje, en %, en el índice provincial
             "peso": _r(peso_de[id(m)] * 100 * len([x for x in ejes.values() if x["u"] is not None]))
                     if id(m) in peso_de else None,
             "ramas": ", ".join(RAMAS_PBG[r][0] for r in m["ramas"])}
            for m in mi if m["subeje"] == se]} for se in ses]})

    return {
        "listado": listado,
        "tarjetas": [tarjeta("Índice general", gen, len(items), general=True)]
                    + [tarjeta(lab, ejes[e], ejes[e]["n_ind"], ejes[e]["n_sub"]) for e, lab in EJES],
        "n_indicadores": len(items),
        "n_indicadores_dept": sum(1 for m in inds if m["en_b"]),
        "excluidos": ["%s (%s): %s" % (e["nombre"], e["indice"], e["motivo"]) for e in excluidos],
        "tablero": {
            "anios": anios,
            "anio_base": ANIO_BASE,
            "eje_pbg": EJE_PBG,
            "pbg_anio": PBG_ANIO,
            "ejes": [{"id": e, "label": lab} for e, lab in EJES],
            "provincial": provincial,
            "departamental": departamental,
        },
    }


def _r(x):
    return None if x is None else round(x, 1)
