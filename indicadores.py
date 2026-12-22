# -*- coding: utf-8 -*-
"""indicadores.py — Tabla maestra de indicadores del Monitor, agrupada por eje del PDES.

Replica la lógica de `renderKpis` de `assets/js/charts.js` (agregación, recorte de la cola
de ceros, descarte de años finales incompletos, período homólogo del año anterior) para que
la tabla de la portada diga EXACTAMENTE lo mismo que las tarjetas KPI de cada tablero. Si esa
lógica cambia en el JS, hay que reflejarlo acá: la validación es abrir cada tablero y
comparar la variación y el período.

Además de los KPIs, incluye los indicadores que se publican en algún gráfico pero no tienen
tarjeta (ver `EXTRA`): el `fixed` de cada uno sale del gráfico que los muestra, que es el
filtro ya validado para obtener el agregado provincial.

Línea de base y metas: se leen de `base_valor` / `base_periodo` y `meta_2030` / `meta_2040` /
`meta_2050` en el spec del KPI (`catalog.py`). Mientras no estén definidas, las celdas quedan
vacías. Los valores deben cargarse como NÚMEROS, no como texto ya formateado: la tabla los
formatea (`_valor`) y necesita operar con ellos para la brecha.

Brecha a 2050 = `meta_2050` − último valor observado. Positiva, al indicador le falta subir
para alcanzar la meta; negativa, le falta bajar. Sólo se calcula cuando hay meta 2050 cargada
y un último dato numérico.
"""
import re

import adapters
import programas_pdes

# Metas 2030 (PDES 2024) de las fichas de condiciones de vida que las tienen.
_CV_METAS = {
    7: {"meta_2030": 20,
        "meta_2030_nota": "El PDES fija una cobertura de desagüe a red del 80 % al Censo 2030; "
                          "acá se expresa como su complemento, porque el Monitor mide la "
                          "carencia y no la cobertura."},
}

# Las fichas 3 y 4 de condiciones de vida terminan en «(NBI)», que es calificativo y no
# unidad: se redactan a mano para que el «(%)» pueda ir al final.
_CV_LABEL = {3: "Hogares: condiciones sanitarias, NBI (%)",
             4: "Hogares: capacidad de subsistencia, NBI (%)"}

# Indicadores visibles en un gráfico pero sin tarjeta KPI. Igual entran en la tabla maestra,
# así que los que están documentados llevan su `ficha` como cualquier KPI de `catalog.py`.
EXTRA = {
    "vitivinicultura": [
        {"ficha": "I.9", "label": "Exportaciones de vino (volumen)",
         "tabla_label": "Exportaciones de vino, volumen (hectolitros)", "metrica": "export_volumen",
         "fixed": {"categoria": "mercado_externo", "nivel": "provincia"}},
    ],
    "turismo": [
        {"label": "Pernoctaciones", "metrica": "pernoctaciones", "fixed": {"segmento": "Total"}},
        {"label": "Estadía media", "metrica": "estadia", "fixed": {"segmento": "Total"}},
    ],
    "agricultura": [
        {"ficha": "I.3", "label": "Rendimiento de soja", "metrica": "rendimiento_kgxha",
         "fixed": {"departamento": "Salta", "cultivo": "Soja"},
         "meta_2030": 3100, "sentido": "mayor_mejor",
         "meta_2030_nota": "Meta del PDES 2018: 3,1 toneladas por hectárea. La actualización 2024 "
                           "incluye el rendimiento de los cultivos pero no fija su meta."},
    ] + [
        {"label": "Rendimiento de " + nombre, "metrica": "rendimiento_kgxha",
         "fixed": {"departamento": "Salta", "cultivo": cultivo}, "meta_2030": meta,
         "sentido": "mayor_mejor",
         "meta_2030_nota": "Meta del PDES 2018: %s toneladas por hectárea. La actualización 2024 "
                           "incluye el rendimiento de los cultivos pero no fija su meta."
                           % ("%.1f" % (meta / 1000.0)).replace(".", ",")}
        for nombre, cultivo, meta in (("maíz", "Maíz", 6000), ("poroto", "Poroto", 2000),
                                      ("trigo", "Trigo", 2000))
    ],
    # Empleo agropecuario: suma de los departamentos (la fila provincial existe sólo para el
    # total) y promedio ANUAL, como lo mide el PDES 2018 por la estacionalidad del rubro.
    "empleo": [
        {"label": "Empleo registrado agropecuario", "metrica": "empleo",
         "tabla_label": "Empleo registrado en agricultura, ganadería y pesca",
         "fixed": {"rubro": "Agricultura, ganadería y pesca"}, "tabla_freq": "anual",
         "unidad": "puestos", "meta_2030": 37863, "sentido": "mayor_mejor",
         "meta_2030_nota": "Meta del PDES 2018: 37.863 puestos, promedio anual de los cuatro "
                           "trimestres. La actualización 2024 incluye el indicador pero no fija "
                           "su meta."},
    ] + [
        # Rubros de la grilla de indicadores priorizados: misma lógica que el agropecuario.
        {"label": nombre, "metrica": "empleo", "fixed": {"rubro": rubro}, "tabla_freq": "anual",
         "unidad": "puestos", "sentido": "mayor_mejor", "grafico": "emp-rubro",
         "tabla_nota": "Promedio anual de los cuatro trimestres, sumando los departamentos que "
                       "publica la fuente."}
        for nombre, rubro in (
            ("Empleo registrado en minas y canteras", "Explotación de minas y canteras"),
            ("Empleo registrado en la industria manufacturera", "Industria manufacturera"),
            ("Empleo registrado en el comercio", "Comercio"))
    ] + [
        # Informática (división 72): métrica aparte para no apilarla sobre «Servicios».
        {"label": "Empleo registrado en informática", "metrica": "empleo_rama",
         "fixed": {"rubro": "Informática", "departamento": "Salta"}, "tabla_freq": "anual",
         "unidad": "puestos", "sentido": "mayor_mejor", "grafico": "emp-informatica",
         "tabla_nota": "Promedio anual de los cuatro trimestres; asalariados registrados del "
                       "sector privado en actividades de informática (CIIU rev.3, división 72)."}
    ] + [
        # Empresas por rama (OEDE): indicadores de oferta de la grilla de priorizados.
        {"label": nombre, "metrica": "empresas", "tipo": "oferta",
         "fixed": {"rubro": rubro, "departamento": "Salta", "grano": "anual"},
         "tabla_freq": "anual", "unidad": "empresas", "sentido": "mayor_mejor",
         "grafico": "emp-empresas",
         "tabla_nota": "Empresas privadas con al menos un asalariado registrado, activas en el "
                       "año. Una empresa con personal en varias provincias se cuenta en cada una."}
        for nombre, rubro in (
            ("Empresas industriales", "Industria manufacturera"),
            ("Empresas comerciales", "Comercio"),
            ("Empresas de informática", "Informática"))
    ],
    # Participación de las manufacturas en lo exportado: cociente sobre el total del año.
    "exportaciones": [
        {"label": "Exportaciones %s (%% del total)" % sig, "metrica": "fob_usd",
         "fixed": {"gran_rubro": rubro}, "pct_de": {}, "unidad": "%", "display": "nivel",
         "sentido": "mayor_mejor", "grafico": "expo-gran-rubro", "meta_2030": 20,
         "tabla_nota": "Valor FOB del rubro sobre el total exportado en el año. La variación va "
                       "en puntos porcentuales.",
         "meta_2030_nota": "Meta del PDES 2018: 20 % de las exportaciones totales. " + act}
        for sig, rubro, act in (
            ("MOA", "Manufacturas agropecuarias (MOA)",
             "La actualización 2024 no incluye este indicador."),
            ("MOI", "Manufacturas industriales (MOI)",
             "La actualización 2024 incluye la evolución de las exportaciones MOI pero no fija "
             "su meta."))
    ] + [
        {"label": "Destinos equivalentes de las exportaciones", "metrica": "destinos_equivalentes",
         "fixed": {}, "sentido": "mayor_mejor", "grafico": "expo-concentracion-destinos",
         "tabla_nota": "Inversa del índice de Herfindahl-Hirschman por país de destino: la "
                       "cantidad de mercados de igual tamaño que daría la misma concentración. "
                       "Más destinos equivalentes, exportaciones más diversificadas."},
        {"label": "Participación de los 5 principales rubros exportados (%)",
         "metrica": "top5_rubros_pct", "fixed": {}, "unidad": "%", "display": "nivel",
         "sentido": "neutro", "grafico": "expo-rubro-ranking",
         "tabla_nota": "Valor FOB de los cinco rubros identificados más exportados del año sobre "
                       "el total exportado. Los cinco cambian de un año a otro: se ven en el "
                       "ranking de productos. No cuenta lo confidencial ni los «Resto de…». "
                       "La variación va en puntos porcentuales."},
    ],
    "financiero": [
        {"tipo": "oferta", "ficha": "III.14", "label": "Puntos de acceso al sistema financiero sin agentes", "metrica": "pda_10m",
         "fixed": {"operacion": "PDA", "departamento": "Salta"}},
        # Préstamos al sector agropecuario (BCRA, por actividad y provincia).
        {"label": "Préstamos al sector agropecuario (pesos constantes, {base})",
         "metrica": "agro_real", "fixed": {"operacion": "Agropecuario", "departamento": "Salta"},
         "tabla_freq": "anual", "unidad": "pesos", "sentido": "mayor_mejor",
         "grafico": "fin-agro-grupos",
         "tabla_nota": "Saldo a fin de trimestre, promedio de los cuatro trimestres del año, en "
                       "pesos y moneda extranjera sumados: agricultura, ganadería y silvicultura. "
                       "El reparto por provincia y actividad es una estimación del BCRA."},
        {"label": "Participación del agro en los préstamos de Salta",
         "metrica": "agro_pct", "fixed": {"operacion": "Agropecuario", "departamento": "Salta"},
         "tabla_freq": "anual", "unidad": "%", "display": "nivel", "sentido": "neutro",
         "grafico": "fin-agro-pct",
         "tabla_nota": "Préstamos al sector agropecuario sobre el total de préstamos a "
                       "actividades en Salta, promedio del año. La variación va en puntos "
                       "porcentuales."},
    ],
    "conectividad": [
        {"tipo": "oferta", "label": "Participación de la fibra óptica en los accesos a internet fijo",
         "metrica": "pct_fibra",
         "fixed": {"grano": "trimestral", "departamento": "Salta", "ambito": "Salta",
                   "tecnologia": "Total"},
         "cmp": "quarter", "display": "nivel", "sentido": "mayor_mejor",
         "grafico": "con-fibra-depto",
         "tabla_nota": "Accesos por fibra óptica sobre el total de accesos fijos de la provincia. "
                       "La variación va en puntos porcentuales."},
    ],
    "energia-renovable": [
        {"label": "Generación de energía renovable", "metrica": "generacion_gwh",
         "fixed": {"fuente": "Renovable"}, "tabla_freq": "anual", "sentido": "mayor_mejor",
         "grafico": "ren-gen",
         "tabla_nota": "Fuente «Renovable» de CAMMESA. La generación hidráulica se publica aparte, "
                       "en el gráfico del tablero."},
    ],
    "construccion": [
        {"ficha": "I.15", "label": "Participación en la superficie nacional",
         "metrica": "share_sup_pct", "fixed": {"municipio": "Total Salta"}},
    ],
    # "Generación eléctrica total" pasó a ser KPI del tablero de Energía eléctrica (antes era un
    # extra del tablero de renovables, que ahora sólo cubre lo renovable/hidráulico).
    "salud": [
        {"label": "Tasa de natalidad", "metrica": "tasa_natalidad",
         "fixed": {"departamento": "Salta", "desagregacion": "Total"}, "sentido": "neutro"},
        {"label": "Tasa de mortalidad general", "metrica": "tasa_mortalidad_general",
         "fixed": {"departamento": "Salta", "desagregacion": "Total"},
         "sentido": "menor_mejor"},
        {"label": "Tasa de mortalidad materna", "metrica": "tasa_mortalidad_materna",
         "fixed": {"departamento": "Salta", "desagregacion": "Total"},
         "sentido": "menor_mejor"},
        {"tipo": "oferta", "label": "Egresos hospitalarios", "metrica": "egresos",
         "fixed": {"departamento": "Salta", "desagregacion": "Total"}},
        {"tipo": "oferta", "label": "Camas disponibles", "metrica": "camas_disponibles",
         "fixed": {"departamento": "Salta", "desagregacion": "Total"}},
    ],
    # Temas sociales: una fila por ficha de las Notas técnicas integradas de indicadores
    # sociales que no tiene tarjeta KPI en su tablero. Las fichas con varias aperturas (nivel,
    # sexo, edad, categoría) muestran la que dice el `tabla_label`; el resto está en el gráfico.
    # `_CV_METAS`: metas 2030 del PDES 2024 para las fichas que las tienen. La de desagüe va
    # invertida —el plan fija 80 % de cobertura y acá se mide la carencia—, de ahí la nota.
    "condiciones-vida": [
        dict({"ficha": "I.%d" % n, "label": ind, "metrica": "pct_hogares",
              "fixed": {"departamento": "Salta", "indicador": ind}, "sentido": "menor_mejor",
              "tabla_label": _CV_LABEL.get(n, "Hogares: " + ind[0].lower() + ind[1:])},
             **_CV_METAS.get(n, {}))
        for n, ind in ((3, "Condiciones sanitarias (NBI)"), (4, "Capacidad de subsistencia (NBI)"),
                       (7, "Sin inodoro con descarga de agua"), (8, "No propietarios de la vivienda"),
                       (9, "Sin computadora ni tablet"), (11, "Sin celular con internet"))
    ],
    "salud-reproduccion": [
        {"label": "Esperanza de vida al nacer (mujeres)",
         "tabla_label": "Esperanza de vida al nacer (años). Mujeres", "metrica": "esperanza_vida",
         "fixed": {"departamento": "Salta", "sexo": "Mujeres"}, "grafico": "sr-sexo",
         "sentido": "mayor_mejor", "meta_2030": 84.14,
         "tabla_nota": "Apertura por sexo de la ficha II.1. Se lista aparte porque el PDES fija "
                       "meta 2030 para mujeres y varones por separado, y ninguna para el total."},
        {"label": "Esperanza de vida al nacer (varones)",
         "tabla_label": "Esperanza de vida al nacer (años). Varones", "metrica": "esperanza_vida",
         "fixed": {"departamento": "Salta", "sexo": "Varones"}, "grafico": "sr-sexo",
         "sentido": "mayor_mejor", "meta_2030": 77.96,
         "tabla_nota": "Apertura por sexo de la ficha II.1. Se lista aparte porque el PDES fija "
                       "meta 2030 para mujeres y varones por separado, y ninguna para el total."},
        {"ficha": "II.2", "label": "Tasa bruta de mortalidad", "metrica": "tasa_bruta_mort",
         "fixed": {"departamento": "Salta", "sexo": "Total"}, "sentido": "menor_mejor"},
        {"ficha": "II.3", "label": "Tasa de mortalidad ajustada por edad", "metrica": "tasa_mort_ajustada",
         "fixed": {"departamento": "Salta", "sexo": "Total"}, "sentido": "menor_mejor"},
        {"ficha": "II.4", "label": "Dispersión territorial de la mortalidad ajustada",
         "tabla_label": "Dispersión territorial de la mortalidad ajustada (coeficiente de variación)",
         "tabla_nota": "Entre los 23 departamentos. El tablero muestra la razón de cada uno "
                       "respecto de la tasa provincial.",
         "metrica": "cv_mort_territorial", "fixed": {"departamento": "Salta"},
         "grafico": "sr-vida-mortalidad", "geo": "Departamento",
         "geo_nota": "medida de dispersión entre los 23 departamentos", "sentido": "menor_mejor"},
        {"ficha": "II.6", "label": "Años potenciales de vida perdidos", "metrica": "apvp",
         "fixed": {"departamento": "Salta"}, "sentido": "menor_mejor"},
        {"ficha": "II.9", "label": "Mortalidad de menores de 5 años", "metrica": "mort_menores5",
         "fixed": {"departamento": "Salta"}, "sentido": "menor_mejor"},
        # II.10 (bajo peso al nacer) pasó al tablero «pdes-salud», con los trienios 2018-20 y
        # 2021-23 y apertura por región.
        {"ficha": "II.11", "label": "Mortalidad cardiovascular", "metrica": "mort_cardiovascular",
         "fixed": {"departamento": "Salta"}, "sentido": "menor_mejor"},
        {"ficha": "II.12", "label": "Mortalidad por cáncer", "metrica": "mort_cancer",
         "fixed": {"departamento": "Salta"}, "sentido": "menor_mejor"},
        {"ficha": "II.13", "label": "Mortalidad por diabetes", "metrica": "mort_diabetes",
         "fixed": {"departamento": "Salta"}, "sentido": "menor_mejor"},
        {"ficha": "II.14", "label": "Tasa global de fecundidad", "metrica": "tgf",
         "fixed": {"departamento": "Salta"}, "sentido": "neutro"},
        {"ficha": "II.15", "label": "Tasa general de fecundidad", "metrica": "tasa_gral_fec",
         "fixed": {"departamento": "Salta"}, "sentido": "neutro"},
        {"ficha": "II.16", "label": "Tasas específicas de fecundidad por edad",
         "tabla_label": "Tasa específica de fecundidad, 25 a 29 años",
         "tabla_nota": "La ficha abre siete grupos de edad; la tabla muestra el de mayor "
                       "fecundidad. Todos los grupos, en el gráfico del tablero.",
         "metrica": "tef", "fixed": {"departamento": "Salta", "edad": "25 a 29"}, "sentido": "neutro"},
        {"ficha": "II.17", "label": "Fecundidad de niñas de 10 a 14 años", "metrica": "fec_10_14",
         "fixed": {"departamento": "Salta"}, "sentido": "menor_mejor"},
        {"ficha": "II.19", "label": "Nacimientos de madres menores de 20 años",
         "metrica": "pct_madres_adolesc", "fixed": {"departamento": "Salta"}, "sentido": "menor_mejor"},
        {"ficha": "II.20", "label": "Edad media de la maternidad", "metrica": "edad_media_mat",
         "fixed": {"departamento": "Salta"}, "sentido": "neutro"},
    ],
    "educacion-aprendizajes": [
        # III.1 (matrícula de primaria y secundaria) pasó al tablero «pdes-educacion», con 2018
        # y 2025 y apertura por región.
        {"tipo": "oferta", "ficha": "III.4", "label": "Alumnos por establecimiento (secundaria)",
         "tabla_label": "Alumnos por establecimiento. Secundaria",
         "metrica": "alumnos_establecimiento",
         "fixed": {"departamento": "Salta", "nivel": "Secundaria"}, "sentido": "neutro"},
        {"tipo": "oferta", "ficha": "III.5", "label": "Alumnos por cargo docente (secundaria)",
         "tabla_label": "Alumnos por cargo docente. Secundaria", "metrica": "alumnos_cargo",
         "fixed": {"departamento": "Salta", "nivel": "Secundaria"}, "sentido": "neutro"},
        {"ficha": "III.6", "label": "Alumnos extranjeros (secundaria)",
         "tabla_label": "Alumnos extranjeros (% de la matrícula). Secundaria",
         "metrica": "pct_extranjeros",
         "fixed": {"departamento": "Salta", "nivel": "Secundaria"}, "sentido": "neutro"},
        {"ficha": "III.9", "label": "Alumnos de 6.º grado sin sobreedad", "metrica": "aprender_sobreedad",
         "fixed": {"departamento": "Salta", "categoria": "Sin sobreedad"}, "sentido": "mayor_mejor"},
        {"ficha": "III.10", "label": "Alumnos de 6.º grado en el quintil socioeconómico más bajo",
         "metrica": "aprender_nse", "fixed": {"departamento": "Salta", "categoria": "Q1 (más bajo)"},
         "sentido": "menor_mejor"},
    ],
    "seguridad": [
        {"ficha": "IV.1", "label": "Tasa de suicidio, media 2021-2023", "metrica": "tasa_suicidio_trienio",
         "fixed": {"departamento": "Salta"}, "sentido": "menor_mejor"},
        {"ficha": "IV.2", "label": "Tasa de suicidio, media 2017-2024", "metrica": "tasa_suicidio_1724",
         "fixed": {"departamento": "Salta", "sexo": "Total"}, "sentido": "menor_mejor"},
        {"ficha": "IV.3", "label": "Tasa de suicidio de varones, media 2017-2024",
         "tabla_nota": "La ficha incluye casos y tasas de ambos sexos; mujeres, en el gráfico.",
         "metrica": "tasa_suicidio_1724", "fixed": {"departamento": "Salta", "sexo": "Varones"},
         "grafico": "seg-sexo", "sentido": "menor_mejor"},
        {"ficha": "IV.6", "label": "Suicidios de adolescentes sobre el total",
         "metrica": "pct_suicidio_adolesc", "fixed": {"departamento": "Salta"}, "sentido": "menor_mejor"},
        {"ficha": "IV.7", "label": "Suicidios por ahorcamiento", "metrica": "pct_ahorcamiento",
         "fixed": {"departamento": "Salta"}, "sentido": "neutro"},
        {"ficha": "IV.8", "label": "Suicidios en domicilio particular", "metrica": "pct_domicilio",
         "fixed": {"departamento": "Salta"}, "sentido": "neutro"},
    ],
}


# ------------------------------------------------------------------ desagregación territorial
# Dimensiones geográficas, de la apertura MÁS FINA a la más gruesa: gana la primera que el
# indicador tenga abierta. `unidad_geografica` (vitivinicultura) son departamentos con otro
# nombre de columna, por eso comparte etiqueta.
GEO_NIVELES = [
    ("localidad",         "Localidad",       "localidades"),
    ("municipio",         "Municipio",       "municipios"),
    ("area_operativa",    "Área operativa",  "áreas operativas"),
    ("departamento",      "Departamento",    "departamentos"),
    ("unidad_geografica", "Departamento",    "departamentos"),
]


# Forma corta del nivel territorial para la columna «Apertura» de la tabla; el nombre completo
# queda en el texto del mouse.
_GEO_CORTO = {"Departamento": "Depto.", "Departamento y región": "Depto./región"}


# Paréntesis final del nombre («(índice 0-100)», «(c/ 100 mil hab.)»). La tabla lo imprime como
# un bloque que no se corta, para que cuando el nombre no entra en una línea pase ENTERO al
# renglón de abajo en vez de partirse por la mitad («(índice» arriba y «0-100)» abajo).
_RE_PAR_FINAL = re.compile(r"^(.*\S)\s+(\([^()]*\))$")


def _partir_nombre(nombre):
    m = _RE_PAR_FINAL.match(nombre)
    return (m.group(1), m.group(2)) if m else (nombre, "")


def _desagregacion(payload, ix, spec):
    """Nivel territorial en el que se publica ESTE indicador.

    Se mide sobre las filas de su métrica, no sobre el tablero: dentro de un mismo tema
    conviven series provinciales y series abiertas (en salud, las tasas vitales son sólo
    provinciales y la internación llega a departamento). Se excluyen los tokens provinciales,
    los agregados nacionales y los valores enmascarados: si lo único que queda es el total,
    el indicador es provincial.

    `geo` en el spec del KPI pisa el cálculo, para el caso en que la apertura territorial del
    concepto viva en una métrica hermana (ver `nacidos_vivos` / `nacidos_vivos_res` en salud).
    """
    if spec.get("geo"):
        return spec["geo"], spec.get("geo_nota", "")
    excl = (adapters.NON_GEO | adapters.PROVINCIAL_TOKENS | adapters.NON_DEPT
            | {"", "Total", "—", None})
    mi = ix["metrica"]
    for dim, label, plural in GEO_NIVELES:
        if dim not in ix:
            continue
        di = ix[dim]
        vals = {r[di] for r in payload["rows"] if r[mi] == spec["metrica"]} - excl
        if len(vals) > 1:
            return label, "%d %s con datos" % (len(vals), plural)
    return "Provincia", "Se publica sólo como total provincial"


# ------------------------------------------------------------------ motor (espejo de charts.js)
def _agregar(rows, ix, metrica, fixed, x, agg):
    xi, mi, vi = ix[x], ix["metrica"], ix["valor"]
    pares = [(ix[d], fixed[d]) for d in fixed if d in ix and fixed[d] is not None]
    acc, cnt = {}, {}
    for r in rows:
        if r[mi] != metrica:
            continue
        if any(str(r[i]) != str(v) for i, v in pares):
            continue
        xv = r[xi]
        acc[xv] = acc.get(xv, 0) + (r[vi] or 0)
        cnt[xv] = cnt.get(xv, 0) + 1
    if agg == "mean":
        acc = {k: acc[k] / cnt[k] for k in acc}
    return acc


def _serie(payload, ix, spec, x, grano, agg):
    fx = dict(spec.get("fixed") or {})
    if grano is not None and "grano" in ix:
        fx["grano"] = grano          # el grano de la frecuencia PISA al del `fixed` (igual que el JS)
    acc = _agregar(payload["rows"], ix, spec["metrica"], fx, x, agg)
    claves = sorted(acc, key=int) if x == "anio" else sorted(acc, key=str)
    xs = [str(k) for k in claves]
    mapa = {str(k): acc[k] for k in acc}
    while xs and not mapa.get(xs[-1]):   # recorte de la cola de ceros
        xs.pop()
    return xs, mapa


def _periodo_previo(p):
    m = re.match(r"^(\d{4})(.*)$", str(p))
    return str(int(m.group(1)) - 1) + m.group(2) if m else None


def _driver_freq(payload):
    """Primer gráfico con control de frecuencia: fija la granularidad de los KPIs."""
    for ch in payload["charts"]:
        for c in ch.get("controls", []):
            if c.get("kind") == "freq":
                return {"value": c.get("default") or c["options"][0]["value"],
                        "map": {o["value"]: o for o in c["options"]}}
    return None


def _calcular(payload, ix, spec, freq):
    agg = spec.get("agg") or payload["metricas"].get(spec["metrica"], {}).get("agg", "sum")
    granos = ({r[ix["grano"]] for r in payload["rows"] if r[ix["metrica"]] == spec["metrica"]}
              if "grano" in ix else None)

    def grano_anual():
        if granos is None:
            return None
        return "anual" if "anual" in granos else (sorted(granos)[0] if granos else None)

    fopt = freq["map"][freq["value"]] if freq else None
    x, grano = "anio", grano_anual()
    if fopt and (granos is None or fopt["grano"] in granos):
        x, grano = fopt["x"], (None if granos is None else fopt["grano"])

    xs, mapa = _serie(payload, ix, spec, x, grano, agg)
    if not xs and x != "anio":
        x, grano = "anio", grano_anual()
        xs, mapa = _serie(payload, ix, spec, x, grano, agg)

    # `pct_de`: el indicador es el % que la serie representa sobre la misma métrica con otro
    # `fixed` (p. ej. exportaciones MOA sobre exportaciones totales).
    if spec.get("pct_de") is not None:
        _, den = _serie(payload, ix, dict(spec, fixed=spec["pct_de"]), x, grano, agg)
        mapa = {k: 100.0 * v / den[k] for k, v in mapa.items() if den.get(k)}
        xs = [k for k in xs if k in mapa]

    # En anual, descartar los años finales incompletos contra el grano más fino.
    if x == "anio" and freq:
        fino = None
        for o in freq["map"].values():
            if o["x"] in ("trimestre", "mes"):
                fino = o
        if fino and granos and fino["grano"] in granos:
            fxs, _ = _serie(payload, ix, spec, fino["x"], fino["grano"], agg)
            cnt = {}
            for p in fxs:
                cnt[str(p)[:4]] = cnt.get(str(p)[:4], 0) + 1
            if cnt:
                # Los años anteriores al primero con dato fino son historia sólo anual (otra
                # fuente, como construcción 2019-2020): no están incompletos. Espejo de charts.js.
                maxc, primero = max(cnt.values()), min(cnt)
                xs = [y for y in xs if cnt.get(str(y), 0) >= maxc
                      or (str(y) not in cnt and str(y) < primero)]

    ult = xs[-1] if xs else None
    ahora = mapa.get(ult) if ult is not None else None
    # Con qué se compara: por defecto, el mismo período del año anterior. Con `var: "anterior"`
    # —censos, trienios, relevamientos espaciados—, el período anterior CON DATO de la serie:
    # 2022 contra 2010, el trienio 2021-23 contra el 2018-20. Espejo de renderKpis (charts.js).
    if spec.get("var") == "anterior":
        prevk = xs[-2] if len(xs) > 1 else None
    else:
        prevk = _periodo_previo(ult) if ult is not None else None
    prev = mapa.get(prevk) if prevk is not None else None
    pct = (ahora / prev - 1) * 100 if (ahora is not None and prev not in (None, 0)) else None
    dif = (ahora - prev) if (ahora is not None and prev is not None) else None
    return {"x": x, "grano": grano, "ultimo": ult, "prev": prevk,
            "pct": pct, "dif": dif, "valor": ahora, "mapa": mapa}


# ------------------------------------------------------------------ formato
_MESES = ["ene", "feb", "mar", "abr", "may", "jun", "jul", "ago", "sep", "oct", "nov", "dic"]
_FREC = {"mensual": "Mensual", "trimestral": "Trimestral", "anual": "Anual",
         "acumulado": "Mensual acum."}


def _per(spec, p):
    """Cómo se muestra el período `p` de este indicador: el spec puede declarar `periodos`
    ({"2023": "2021-23"}) para las series que guardan un trienio con su último año."""
    if p is None:
        return ""
    return (spec.get("periodos") or {}).get(str(p)) or _periodo_corto(p)


def _periodo_corto(p):
    """2025 -> 2025 | 2025-T3 -> 3T2025 | 2026-03 -> mar-2026"""
    if p is None:
        return ""
    p = str(p)
    m = re.match(r"^(\d{4})-T(\d)$", p)
    if m:
        return "%sT%s" % (m.group(2), m.group(1))
    m = re.match(r"^(\d{4})-(\d{2})$", p)
    if m:
        return "%s-%s" % (_MESES[int(m.group(2)) - 1], m.group(1))
    return p


def _frecuencia(res, tema_id):
    """Frecuencia deducida de la serie. El spec puede pisarla con `frecuencia`.

    Un dato de una sola toma no tiene frecuencia y acá caería en "Anual", que sugiere una serie
    que no existe. Para esos casos el KPI declara `"frecuencia": "Toma única"`.
    """
    if res["x"] == "anio" and res["grano"] in ("trimestral", "mensual"):
        return "Anual"          # suma por año de un grano más fino (`tabla_freq: "anual"`)
    if res["grano"]:
        return _FREC.get(res["grano"], res["grano"].capitalize())
    if res["x"] == "trimestre":
        return "Trimestral"
    if res["x"] in ("periodo", "mes"):
        return "Mensual"
    return "Anual (campaña)" if tema_id == "agricultura" else "Anual"


def _valor(v):
    """Formatea un valor de línea de base, meta o brecha para la tabla maestra.

    Los indicadores del Monitor van de tasas de 9,6 a matrículas de 380.000, así que la
    cantidad de decimales se elige por magnitud. Un valor cargado como texto se deja pasar.
    """
    if v is None or v == "":
        return ""
    if isinstance(v, str):
        return v
    signo = "+" if v > 0 else ("−" if v < 0 else "")
    a = abs(v)
    if a >= 1000:
        txt = "{:,.0f}".format(a).replace(",", ".")
    elif a >= 10:
        txt = "{:.1f}".format(a).replace(".", ",")
    else:
        txt = "{:.2f}".format(a).replace(".", ",")
    return signo, txt


# Denominador de una tasa: no es unidad del VALOR sino parte de la definición del indicador,
# así que viaja al NOMBRE —«Mortalidad materna (c/ 100 mil nacidos vivos)»— y la celda del
# último dato queda con el número solo. `c/` = «cada». Sin esto la columna se estiraba a 33
# caracteres («16,2 por cien mil hab. de 10 a 19») y la tabla no entraba a 1.280 px.
_DENOMINADOR = {
    "por cien mil hab.": "c/ 100 mil hab.",
    "por cien mil habitantes": "c/ 100 mil hab.",
    "por mil habitantes": "c/ mil hab.",
    "por mil hab.": "c/ mil hab.",
    "por mil nacidos vivos": "c/ mil nacidos vivos",
    "por cien mil nacidos vivos": "c/ 100 mil nacidos vivos",
    "por diez mil nacidos vivos": "c/ 10 mil nacidos vivos",
    "por mil mujeres": "c/ mil mujeres",
    "por mil mujeres de 15 a 49": "c/ mil mujeres de 15 a 49",
    "por mil niñas": "c/ mil niñas",
    # El nombre ya acota la edad («Tasa de suicidio adolescente (10 a 19)»): no se repite.
    "por cien mil hab. de 10 a 19": "c/ 100 mil hab.",
    "años por cien mil hab.": "años c/ 100 mil hab.",
    "hijos por mujer": "hijos c/ mujer",
}

# Unidades que el nombre del indicador ya enuncia: no se repiten.
_UNIDAD_REDUNDANTE = {"accesos/100 hogares", "consultas/hab.", "nacimientos", "defunciones"}

# Cómo se escribe cada unidad DENTRO del nombre. Las que no figuran acá van tal cual.
# Los «% de hogares» / «% de alumnos» se reducen a «%» porque el sujeto ya está en el nombre.
_UNIDAD_NOMBRE = {
    "% de hogares": "%", "% de alumnos": "%", "% de nacidos vivos": "%",
    "% de la matrícula": "%", "camas (promedio)": "promedio",
    "PDA/10k": "c/ 10 mil adultos",
    # Planillas del PDES 2030: el sujeto ya está en el nombre del indicador.
    "% de personas": "%", "% de ocupados": "%", "% de secciones": "%",
}

# Paréntesis final con un denominador ya escrito a mano en la etiqueta, para no duplicarlo.
_RE_DENOM = re.compile(r"\s*\((?:por|cada|c/)\s[^)]*\)\s*$", re.I)


def _ya_dice(nombre, texto):
    """¿El nombre ya enuncia la unidad? «Egresos hospitalarios» no necesita «(egresos)».

    Por palabra completa, no por subcadena: una unidad corta como «ha» o «t» aparece dentro de
    cualquier palabra y haría desaparecer la unidad de media tabla. Las que empiezan con un
    signo —«% de la matrícula»— no tienen borde de palabra y se buscan literales.
    """
    if re.match(r"\w", texto, re.U):
        return re.search(r"(?<!\w)" + re.escape(texto) + r"(?!\w)", nombre, re.I | re.U) is not None
    return texto in nombre


def _nombre_con_unidad(nombre, unidad):
    """Mete la unidad en el NOMBRE del indicador: «Stock bovino total (cabezas)».

    La unidad es propiedad del indicador, no de cada medición, así que la celda del último dato
    queda sólo con el número. Se deriva acá en vez de editar 115 etiquetas a mano: queda
    sincronizado si una métrica cambia de unidad.

    Un nombre que YA termina en paréntesis se deja intacto: o bien ese paréntesis es la unidad
    («Remuneración real (índice dic-23 = 100)»), o bien es un calificativo y hay que redactar el
    nombre a mano con `tabla_label` («Esperanza de vida al nacer (años). Mujeres»). La excepción
    son los denominadores de tasa, que se agregan siempre porque antes se escribían de formas
    distintas: a esos se les quita el paréntesis viejo para no duplicarlo.
    """
    u = str(unidad or "")
    if not u or u in _UNIDAD_REDUNDANTE:
        return nombre
    if u in _DENOMINADOR:
        return "%s (%s)" % (_RE_DENOM.sub("", nombre).strip(), _DENOMINADOR[u])
    texto = _UNIDAD_NOMBRE.get(u, u)
    if _ya_dice(nombre, texto):
        return nombre
    if nombre.rstrip().endswith(")"):
        return nombre
    return "%s (%s)" % (nombre.rstrip(), texto)


def _num_dato(v):
    """Número del último dato para la tabla.

    Desde mil millones se compacta —«4,6 B», «119,7 mil M»— como en las tarjetas KPI de los
    tableros: un monto de 16 dígitos no se lee en una celda. Por DEBAJO van todos los dígitos,
    porque ahí está la comparación que motiva la columna: «1.073.532 cabezas» contra su meta de
    «2.000.000» sólo se lee si ambos están en la misma escala.
    """
    if v is None:
        return ""
    a = abs(v)
    if a >= 1e12:
        txt = "{:.1f} B".format(v / 1e12)
    elif a >= 1e9:
        txt = "{:.1f} mil M".format(v / 1e9)
    elif a >= 1000:
        return "{:,.0f}".format(v).replace(",", ".").replace("-", "−")
    elif float(v) == int(v):
        return "{:.0f}".format(v).replace("-", "−")   # un entero no lleva «,0»
    elif a >= 10:
        txt = "{:.1f}".format(v)
    else:
        txt = "{:.2f}".format(v)
    return txt.replace(".", ",", 1).replace("-", "−")


def _dato(v, unidad):
    """Celda de «Último dato»: sólo el número. La unidad vive en el nombre del indicador."""
    return "" if v is None else _num_dato(v)


def _medida(v, unidad):
    """Valor observado con su unidad, para la tarjeta de síntesis de la portada.

    Los indicadores van de tasas de 9,6 a matrículas de 380.000: los decimales se eligen
    por magnitud, igual que `_valor`. El % va pegado al número; el resto, separado.
    """
    if v is None:
        return ""
    a = abs(v)
    if a >= 1000:
        txt = "{:,.0f}".format(v).replace(",", ".")
    elif float(v) == int(v):
        txt = "{:.0f}".format(v)    # un entero (municipios, obras, personas) no lleva «,0»
    elif a >= 10:
        txt = "{:.1f}".format(v).replace(".", ",")
    else:
        txt = "{:.2f}".format(v).replace(".", ",")
    txt = txt.replace("-", "−")
    u = str(unidad or "")
    if u.startswith("%"):
        return txt + "%"
    return (txt + " " + u).strip()


def _grafico(payload, metrica):
    """Gráfico del tablero que publica esta métrica: destino del enlace de la tarjeta.

    Primero por la métrica base del gráfico; si no, por las opciones de sus controles
    (`kind: "metric"` las lista como strings; `kind: "mode"`, como `metric` de cada opción).
    Si ninguno la publica, la tarjeta enlaza a la cabecera del tablero.
    """
    for ch in payload["charts"]:
        if ch.get("metrica") == metrica:
            return ch["id"]
    for ch in payload["charts"]:
        for c in ch.get("controls", []):
            for o in c.get("options") or []:
                if (o.get("metric") if isinstance(o, dict) else o) == metrica:
                    return ch["id"]
    return None


def _celda(v):
    """Base y metas: conservan el signo negativo (un déficit puede ser la línea de base),
    pero no llevan '+' explícito."""
    r = _valor(v)
    if isinstance(r, str):
        return r
    signo, txt = r
    return (signo if signo == "−" else "") + txt


def _meta(v):
    """Formatea una meta respetando la precisión con que el plan la fijó.

    `_valor` elige los decimales por MAGNITUD (>= 10 -> un decimal), y eso redondeaba la meta
    de esperanza de vida de varones de 77,96 a "78,0" y mostraba el entero 4 como "4,00". Una
    meta es una cifra oficial: entera va sin decimales (10, 2.000.000) y con decimales lleva
    los suyos, hasta dos (84,14).

    Desde mil millones se compacta como el último dato (`_num_dato`), para que dato y meta se
    lean en la misma escala, pero sin redondear la cifra del plan: 2.144.000.000 -> «2,144 mil M».
    """
    if v is None or v == "":
        return ""
    if isinstance(v, str):
        return v
    for escala, sufijo in ((1e12, "B"), (1e9, "mil M")):
        if abs(v) >= escala:
            txt = ("%.6f" % (v / escala)).rstrip("0").rstrip(".")
            return txt.replace(".", ",") + " " + sufijo
    if float(v) == int(v):
        return "{:,.0f}".format(v).replace(",", ".")
    entero, _, dec = "{:,.2f}".format(v).partition(".")
    return entero.replace(",", ".") + "," + dec.rstrip("0")

def _brecha(v):
    """Brecha: SÍ lleva signo, porque el sentido es la mitad de la información."""
    r = _valor(v)
    return r if isinstance(r, str) else (r[0] + r[1])


def _num(v):
    """Coerción a float de un valor cargado en catalog.py; None si no es numérico."""
    if v is None or v == "":
        return None
    try:
        return float(str(v).replace(".", "").replace(",", ".")) if isinstance(v, str) else float(v)
    except (TypeError, ValueError):
        return None


def _pct(v):
    return "{:.1f}".format(v).replace(".", ",")


def _en_pp(spec, metricas):
    """True si la variación de este indicador va en PUNTOS PORCENTUALES.

    Se aplica cuando el KPI declara `display: "nivel"` y la unidad es un porcentaje: son los
    cocientes (resultado fiscal en % del gasto primario), donde el % interanual de un
    porcentaje no significa nada. No se extiende al resto de las métricas en % (ocupación
    hotelera, participación renovable, share de construcción) porque sus tarjetas SÍ muestran
    variación relativa y la tabla no debe contradecir al tablero.
    """
    if spec.get("display") != "nivel":
        return False
    if spec.get("pct_de") is not None:      # cociente armado acá: la métrica de base no es un %
        return True
    u = str(metricas.get(spec["metrica"], {}).get("unidad", ""))
    return u.startswith("%") or u == "p.p."


# ------------------------------------------------------------------ API
# ------------------------------------------------------------------ clase del indicador
# Orden de lectura dentro de cada subeje: primero lo que se obtiene, después lo que se ofrece.
TIPOS = [("resultado", "De resultados"), ("oferta", "De oferta o proceso")]
_TIPO_LABEL = dict(TIPOS)
_TIPO_ORDEN = {k: i for i, (k, _) in enumerate(TIPOS)}


def _tipo(spec):
    t = spec.get("tipo", "resultado")
    if t not in _TIPO_LABEL:
        raise RuntimeError("Indicador '%s': `tipo` desconocido %r (válidos: %s)."
                           % (spec.get("label"), t, ", ".join(_TIPO_LABEL)))
    return t


def _por_tipo(filas, clave="filas"):
    """Parte una lista de filas YA ORDENADA en bloques consecutivos de la misma clase."""
    bloques = []
    for f in filas:
        if not bloques or bloques[-1]["id"] != f["tipo"]:
            bloques.append({"id": f["tipo"], "label": f["tipo_label"], clave: []})
        bloques[-1][clave].append(f)
    return bloques


# ------------------------------------------------------------------ semáforo de metas
# Orden de lectura: de mejor a peor y, al final, lo que todavía no se puede evaluar.
SEM_ESTADOS = [("verde", "En camino"), ("amarillo", "Atención"),
               ("rojo", "Rezago"), ("gris", "Sin información")]
_SEM_LABEL = dict(SEM_ESTADOS)
_SEM_UMBRALES = {"verde": 90, "amarillo": 70}

# Por qué un indicador queda en gris. La clave agrupa; el texto es el que lee el usuario.
_SEM_MOTIVO = {
    "sin_meta": "sin meta cuantificada",
    "sin_base": "con meta, pero sin línea de base",
    "sin_dato": "sin dato publicado",
    "meta_igual_base": "con la meta igual a la línea de base",
}


def _avance(spec, valor, umbrales=None):
    """Avance del indicador hacia su meta 2030 y el color que le toca.

        avance = (último dato − línea de base) / (meta − línea de base) × 100

    La fórmula no necesita saber si el indicador tiene que subir o bajar: el signo del
    denominador lo resuelve. Un avance negativo es un indicador que se aleja de la meta.

    Sin línea de base no hay avance que calcular, con UNA excepción: si el último dato ya
    cumple la meta, eso es cierto cualquiera haya sido el punto de partida. Para afirmarlo sí
    hace falta la dirección, y sólo se usa si el spec declara `sentido` de forma explícita: con
    el valor por defecto se podría dar por cumplida una meta que en realidad es un techo.

    Devuelve {estado, pct, txt, clave, motivo}; `pct` es None cuando no se pudo calcular.
    """
    u = umbrales or _SEM_UMBRALES
    meta, base, dato = _num(spec.get("meta_2030")), _num(spec.get("base_valor")), _num(valor)

    def gris(clave):
        return {"estado": "gris", "pct": None, "txt": "", "clave": clave,
                "motivo": "No se puede calcular el avance: el indicador está %s."
                          % _SEM_MOTIVO[clave]}

    if dato is None:
        return gris("sin_dato")
    if meta is None:
        return gris("sin_meta")
    # Con base también: si la base ya estaba más allá de la meta (maíz, exportaciones MOI), el
    # denominador cambia de signo y la fórmula pintaría de rojo una meta cumplida.
    sentido = spec.get("sentido")
    if (sentido == "mayor_mejor" and dato >= meta) or (sentido == "menor_mejor" and dato <= meta):
        return {"estado": "verde", "pct": 100.0, "txt": "Meta alcanzada", "clave": "alcanzada",
                "motivo": "El último dato ya cumple la meta 2030." + (
                    "" if base is not None else " No tiene línea de base cargada, pero no hace "
                                                "falta para afirmarlo.")}
    if base is None:
        return gris("sin_base")
    if meta == base:
        return gris("meta_igual_base")

    pct = (dato - base) / (meta - base) * 100
    estado = "verde" if pct >= u["verde"] else ("amarillo" if pct >= u["amarillo"] else "rojo")
    if pct >= 100:
        txt = "Meta alcanzada"
    else:
        txt = ("%d %%" % round(pct)).replace("-", "−")
    return {"estado": estado, "pct": pct, "txt": txt, "clave": "calculado",
            "motivo": "Recorrió el %s del camino entre la línea de base y la meta 2030."
                      % ("%d %%" % round(pct)).replace("-", "−")}


def semaforo(grupos, umbrales=None, top=5):
    """Resumen del semáforo para la portada, a partir de la salida de `tabla()`.

    Cuenta los cuatro estados sobre TODOS los indicadores —los grises también: la cobertura
    del cálculo es parte del resultado, no una nota al pie—, los abre por eje y arma las dos
    listas. «Mejores desempeños» y «Mayores rezagos» no se pisan: la primera toma los que no
    están en rojo y la segunda sólo los que sí, así que con pocos indicadores calculados el
    mismo no aparece en las dos.
    """
    u = umbrales or _SEM_UMBRALES
    reglas = {
        "verde": "%d %% de avance o más" % u["verde"],
        "amarillo": "entre %d y %d %%" % (u["amarillo"], u["verde"] - 1),
        "rojo": "menos de %d %%" % u["amarillo"],
        "gris": "falta la meta, la línea de base o el dato",
    }
    filas = [dict(f, eje_label=g["label"]) for g in grupos for f in g["filas"]]

    def contar(fs):
        return {k: sum(1 for f in fs if f["sem_estado"] == k) for k, _ in SEM_ESTADOS}

    total = contar(filas)
    calculados = [f for f in filas if f["sem_pct"] is not None]
    motivos = {}
    for f in filas:
        if f["sem_estado"] == "gris":
            motivos[f["sem_clave"]] = motivos.get(f["sem_clave"], 0) + 1
    ejes = []
    for g in grupos:
        c = contar(g["filas"])
        ejes.append({"id": g["id"], "label": g["label"], "n": len(g["filas"]),
                     "calculados": sum(1 for f in g["filas"] if f["sem_pct"] is not None),
                     "partes": [{"id": k, "label": lab, "n": c[k]} for k, lab in SEM_ESTADOS]})
    return {
        "n": len(filas),
        "calculados": len(calculados),
        "estados": [{"id": k, "label": lab, "n": total[k], "regla": reglas[k]}
                    for k, lab in SEM_ESTADOS],
        "motivos": [{"n": n, "texto": _SEM_MOTIVO[k]}
                    for k, n in sorted(motivos.items(), key=lambda kv: -kv[1])],
        "ejes": ejes,
        "mejores": sorted([f for f in calculados if f["sem_estado"] != "rojo"],
                          key=lambda f: -f["sem_pct"])[:top],
        "rezagos": sorted([f for f in calculados if f["sem_estado"] == "rojo"],
                          key=lambda f: f["sem_pct"])[:top],
    }


def _subeje(spec, tema, tags_meta):
    """Subeje del indicador: el propio, el del tema, o la etiqueta de su PRIMER tag.

    En el eje económico-productivo los subejes SON los ejes transversales (tags), así que el
    primer tag alcanza. Sociocultural y territorio-ambiente-turismo usan una taxonomía temática
    y declaran `subeje` en el tema (`catalog.py`).
    """
    if spec.get("subeje"):
        return spec["subeje"]
    if tema.get("subeje"):
        return tema["subeje"]
    for tg in tema.get("tags", []):
        if tg in tags_meta:
            # `corto` existe porque los labels de TAGS son largos (encabezados de la portada)
            # y en una columna partirían la fila en dos líneas.
            return tags_meta[tg].get("corto") or tags_meta[tg]["label"]
    return "—"


def _clase_color(spec, direccion):
    """Color de la variación según si SUBIR es una buena noticia (espejo de `kpiClaseColor`
    en assets/js/charts.js: si cambia una, hay que cambiar la otra).

    `sentido` en el spec del KPI (catalog.py): "mayor_mejor" (por defecto) | "menor_mejor" |
    "neutro". La flecha siempre marca la dirección real del cambio; esto sólo elige el color.
    """
    sentido = spec.get("sentido", "mayor_mejor")
    if sentido == "neutro":
        return direccion + " neutro"
    if sentido == "menor_mejor":
        return direccion + " invertido"
    return direccion


def _orden_ficha(f):
    """Clave de orden de una fila dentro de su subeje: el correlativo de su ficha.

    El romano no entra: ES el subeje, y `qc_fichas` (build.py) verifica que coincida. Las filas
    sin ficha van al final del subeje, conservando entre ellas el orden anterior. Hoy no pasa
    —los 38 del eje económico tienen ficha y los otros 18 no tienen ninguno—, pero deja el orden
    definido si se suma un indicador antes de que se le escriba la ficha."""
    cod = f.get("ficha") or ""
    if "." not in cod:
        return (1, 0)
    return (0, int(cod.split(".")[1]))


def _orden_subejes(tags_meta, subeje_orden):
    """Orden de aparición de los subejes: los tags por su `orden`, y encima `SUBEJE_ORDEN`
    para los ejes que declaran su propia taxonomía."""
    orden = {}
    for v in tags_meta.values():
        orden[v["label"]] = v["orden"]
        if v.get("corto"):
            orden[v["corto"]] = v["orden"]
    orden.update(subeje_orden)
    return orden


def _fuente(payload, chart_id, cortas):
    """Fuente del indicador: la del gráfico que lo publica si tiene una propia, si no la del tema.

    `construir_tema` ya dejó en cada gráfico su fuente efectiva (propia o heredada), así que basta
    con buscar el gráfico. Devuelve (texto completo, forma corta, texto del mouse); sin forma
    corta, las tres iguales.
    """
    ch = next((c for c in payload["charts"] if c["id"] == chart_id), None)
    completa = (ch or {}).get("fuente") or payload["fuente"]
    corta = (cortas or {}).get(completa, completa)
    if isinstance(corta, (tuple, list)):
        return completa, corta[0], corta[1]
    return completa, corta, completa


def _base_anio(res, anio):
    """Valor del mismo período del año `anio` que el último dato (2T2026 -> 2T2024).

    Devuelve (valor, período) o (None, None) si la serie no tiene dato en ese período.
    """
    ult = res.get("ultimo")
    if ult is None or anio is None:
        return None, None
    clave = str(anio) + str(ult)[4:]
    v = res.get("mapa", {}).get(clave)
    return (v, clave) if v is not None else (None, None)


def tabla(payloads, catalogo, ejes_pdes_meta, tags_meta, subeje_orden, ciiu_secciones=None,
          umbrales=None, fuentes_cortas=None, base_anio=None):
    """payloads: {tema_id: payload}; catalogo: temas livianos YA ORDENADOS;
    ejes_pdes_meta: catalog.EJES_PDES; tags_meta: catalog.TAGS;
    subeje_orden: catalog.SUBEJE_ORDEN; ciiu_secciones: catalog.CIIU_SECCIONES (letra→nombre).
    Devuelve [{id, label, filas, has_ciiu, subgrupos: [{label, filas}]}]."""
    ciiu_secciones = ciiu_secciones or {}
    orden_tag = _orden_subejes(tags_meta, subeje_orden)
    # CIIU representativa por tablero (para ordenar dentro del subeje); los sin letra van al final.
    ciiu_orden_tema = {t["id"]: (t.get("ciiu_orden") or "￿") for t in catalogo}
    filas = []
    for t in catalogo:
        payload = payloads[t["id"]]
        ix = {f: i for i, f in enumerate(payload["fields"])}
        freq = _driver_freq(payload)
        specs = list(payload["kpis"]) + EXTRA.get(t["id"], [])
        for s in specs:
            f = freq
            if freq and s.get("tabla_freq") in freq["map"]:
                f = dict(freq, value=s["tabla_freq"])    # sólo la tabla; el tablero no cambia
            res = _calcular(payload, ix, s, f)
            desag, desag_nota = _desagregacion(payload, ix, s)
            pp = _en_pp(s, payload["metricas"])
            v = res["dif"] if pp else res["pct"]
            if v is None:
                var_txt, var_cls = "sin base", "none"
                ref = ""
            else:
                direccion = "flat" if abs(v) < 0.05 else ("up" if v > 0 else "down")
                flecha = "≈" if direccion == "flat" else ("▲" if direccion == "up" else "▼")
                var_cls = _clase_color(s, direccion)
                var_txt = "%s %s %s" % (flecha, _pct(abs(v)), "p.p." if pp else "%")
                ref = _per(s, res["prev"])
            # Brecha a 2050: cuánto le falta al indicador para llegar a la meta final.
            # Queda vacía hasta que se carguen las metas en catalog.py.
            m2050, actual = _num(s.get("meta_2050")), _num(res.get("valor"))
            brecha = (m2050 - actual) if (m2050 is not None and actual is not None) else None

            # Letra CIIU: override por KPI, o la del tema; sólo se muestra en económico-productivo.
            ciiu = s.get("ciiu") or t.get("ciiu") or ""

            _unidad = payload["metricas"].get(s["metrica"], {}).get("unidad", "")
            # Línea de base: la escrita a mano en el spec manda; si no, el dato de `base_anio`.
            if _num(s.get("base_valor")) is not None:
                b_val, b_per, b_origen = _num(s.get("base_valor")), s.get("base_periodo", ""), "spec"
            else:
                b_val, b_clave = _base_anio(res, base_anio)
                b_per, b_origen = _periodo_corto(b_clave) if b_clave else "", "serie"
            sem = _avance(dict(s, base_valor=b_val), res.get("valor"), umbrales)
            _chart = s.get("grafico") or _grafico(payload, s["metrica"])
            _fte, _fte_corta, _fte_title = _fuente(payload, _chart, fuentes_cortas)
            _nombre = _nombre_con_unidad(s.get("tabla_label") or s["label"], _unidad)
            _cuerpo, _par = _partir_nombre(_nombre)
            _prog = programas_pdes.asignar(
                s, t["id"], t.get("eje_pdes"),
                {k: v["label"] for k, v in ejes_pdes_meta.items()})
            filas.append({
                **_prog,
                # Misma clave que programas_pdes y priorizados: (tema, nombre sin período base).
                "clave": (t["id"], programas_pdes.nombre_clave(s.get("tabla_label") or s["label"])),
                "eje": t.get("eje_pdes"),
                "subeje": _subeje(s, t, tags_meta),
                "tipo": _tipo(s), "tipo_label": _TIPO_LABEL[_tipo(s)],
                "ciiu": ciiu, "ciiu_label": ciiu_secciones.get(ciiu, ""),
                "indicador": _nombre,
                "indicador_cuerpo": _cuerpo, "indicador_par": _par,
                "ficha": s.get("ficha", ""),
                "nota": s.get("tabla_nota", ""),
                "tema_id": t["id"], "tema_title": t["title"],
                "chart_id": _chart,
                "fuente": _fte, "fuente_corta": _fte_corta, "fuente_title": _fte_title,
                "geo_corto": _GEO_CORTO.get(desag, desag),
                "geo": desag, "geo_nota": desag_nota,
                "valor_txt": _medida(res["valor"], _unidad),
                "dato_txt": _dato(res["valor"], _unidad),
                "frecuencia": (s.get("frecuencia") or payload.get("frecuencia")
                               or _frecuencia(res, t["id"])),
                "ultimo": _per(s, res["ultimo"]),
                "base_valor": _celda(s.get("base_valor")),
                "base_periodo": s.get("base_periodo", ""),
                "base_txt": _dato(b_val, _unidad) if b_val is not None else "",
                "base_per": b_per, "base_origen": b_origen,
                "meta_2030": _meta(s.get("meta_2030")),
                "meta_2030_nota": s.get("meta_2030_nota", ""),
                "meta_2040": _meta(s.get("meta_2040")),
                "meta_2050": _meta(s.get("meta_2050")),
                "brecha_2050": _brecha(brecha),
                "var_txt": var_txt, "var_cls": var_cls, "var_ref": ref,
                "sem_estado": sem["estado"], "sem_label": _SEM_LABEL[sem["estado"]],
                "sem_pct": sem["pct"], "sem_txt": sem["txt"],
                "sem_clave": sem["clave"], "sem_motivo": sem["motivo"],
            })

    grupos = []
    for eje_id, eje in sorted(ejes_pdes_meta.items(), key=lambda kv: kv[1]["orden"]):
        sub = [f for f in filas if f["eje"] == eje_id]
        if not sub:
            continue
        # Ordenadas por subeje y, dentro de cada subeje, por el número de ficha, de modo que la
        # numeración de las notas técnicas se lea corrida (I.1, I.2, I.3...). Las filas sin ficha
        # caen al final del subeje ordenadas como antes: por la letra CIIU del tablero, que deja
        # contiguos a los indicadores de un mismo tablero (el orden estable conserva el de los
        # KPIs dentro del tablero).
        # Antes que la ficha manda la CLASE: dentro de cada subeje van primero los indicadores de
        # resultados y después los de oferta o proceso, así que la numeración se lee corrida
        # dentro de cada clase y no a lo largo de todo el subeje.
        sub.sort(key=lambda f: (orden_tag.get(f["subeje"], 99), _TIPO_ORDEN[f["tipo"]],
                                _orden_ficha(f),
                                ciiu_orden_tema.get(f["tema_id"], "￿"), f["tema_title"]))
        # El subeje pasa a ser SUBTÍTULO (fila de encabezado), no una columna: agrupamos las
        # filas consecutivas del mismo subeje conservando el orden ya fijado.
        subgrupos = []
        for f in sub:
            if not subgrupos or subgrupos[-1]["label"] != f["subeje"]:
                subgrupos.append({"label": f["subeje"], "filas": []})
            subgrupos[-1]["filas"].append(f)
        for sg in subgrupos:
            sg["tipos"] = _por_tipo(sg["filas"])
        grupos.append({"id": eje_id, "label": eje["label"], "filas": sub,
                       "has_ciiu": eje_id == "economico-productivo", "subgrupos": subgrupos})
    return grupos


def explorar(grupos, tags_meta, subeje_orden):
    """Sección "Explorar por eje del PDES" de la portada: una tarjeta por INDICADOR.

    Toma la salida de `tabla()` y la reagrupa en eje → subeje, de modo que la síntesis del
    menú cuenta exactamente los mismos indicadores que la tabla maestra. No hay grupo
    residual: cada indicador tiene que caer en un subeje declarado (`subeje` en el tema o en
    el KPI, o el primer tag del tema), y si alguno queda sin subeje el build aborta.
    """
    orden = _orden_subejes(tags_meta, subeje_orden)
    huerfanos = ["%s (%s)" % (f["indicador"], f["tema_id"])
                 for g in grupos for f in g["filas"] if not f["subeje"] or f["subeje"] == "—"]
    if huerfanos:
        raise RuntimeError(
            "Indicadores sin subeje: %s. Hay que declarar `subeje` en el tema o en el KPI "
            "(catalog.py); la portada no arma grupos residuales." % ", ".join(huerfanos))
    out = []
    for g in grupos:
        porsub = {}
        for f in g["filas"]:
            porsub.setdefault(f["subeje"], []).append(f)
        subgrupos = [{"label": k, "indicadores": v, "tipos": _por_tipo(v, "indicadores")}
                     for k, v in
                     sorted(porsub.items(), key=lambda kv: (orden.get(kv[0], 99), kv[0]))]
        out.append({"id": g["id"], "label": g["label"],
                    "n": len(g["filas"]), "subgrupos": subgrupos})
    return out
