# -*- coding: utf-8 -*-
"""
catalog.py — Metadatos y definición declarativa de tableros del Monitor CESS.

Cada tema declara: identidad + descripción en lenguaje llano + fuente + palabras
clave (para el buscador) + KPIs + gráficos. Los gráficos son especificaciones que
consume `assets/js/charts.js`; la agregación (filtrar / agrupar / sumar) ocurre en
el navegador para que los filtros sean interactivos.

Spec de gráfico:
  id, type: line | stacked-area | bar | barh | stacked-bar
  title, descr
  x:           dimensión del eje X (anio | periodo | departamento | ...)
  seriesBy:    dimensión que se abre en series (o None = una sola serie)
  metrica:     clave de métrica a graficar (valor donde metrica == esta)
  fixed:       {dim: valor} pre-filtro de igualdad
  controls:    [{dim, label, kind: select|year|metric|freq, all: bool, options:[...],
                 default: valor inicial, allValue/allLabel: qué aplica/muestra la opción "Todos"}]
               freq: opciones [{value,label,x,grano}] que definen el eje X y el `grano` a fijar
               (Trimestral/Anual); el front conmuta la agregación temporal.
  exclude:     valores a excluir del eje X (departamentos "Sin datos"/provincial)
  seriesExclude: valores de `seriesBy` a excluir de las series (p. ej. "Total")
  geoDim:      dimensión geográfica (departamento|unidad_geografica); habilita el
               selector de departamento y la vista de GRILLA (pequeños múltiplos)
  sort:        'desc' | 'asc' | None   (para barh)
  topN:        int (solo barh) - recorta el ranking a las primeras N categorias; sin esto se
               dibujan TODAS y el alto del grafico crece sin tope (p. ej. 146 paises)
  stack:       bool
  yMax:        tope fijo del eje Y (p. ej. 100 en distribuciones porcentuales apiladas)
  unidad:      etiqueta de unidad (si metrica es conmutable, la resuelve el front)
  seriesColor: {nombre de serie: color} - fija el color de esas series por encima de la paleta
               categórica, que reparte por posición alfabética. Para categorías con un color
               convencional (gris para áreas urbanas). El color puede ser una cadena o
               {"light": ..., "dark": ...} si hace falta distinguir por modo.
  provisorio_desde: int - sombrea el eje X desde ese valor con la etiqueta «provisorio».
               Para fuentes cuyos últimos períodos la propia fuente va a reescribir (MapBiomas
               aplica reglas de fin de serie a los últimos cuatro años). Es sólo la marca
               visual: la salvedad va además en `descr`, y parar un KPI en el último período
               firme se hace fijando una dimensión en `fixed` (ver abajo).
  fuente/fuente_url: fuente propia del gráfico (si difiere de la del tema)

Campo de tema opcional:
  advertencia: salvedad que condiciona la lectura del tablero, en un recuadro bajo el título.
       Para lo que el lector tiene que saber ANTES de mirar los gráficos (un dato sin
       verificación humana, una serie provisoria). El `resumen` largo no sirve para esto:
       `tema.html` muestra sólo `resumen_corto`, y el largo va a la tarjeta del buscador.

Campos de tema para la tabla maestra:
  subeje: subeje de la tabla de la portada. Si falta, se usa la etiqueta del PRIMER `tag`
          (válido en el eje económico-productivo, donde los subejes SON los tags).

Spec de KPI (el front muestra la VARIACIÓN INTERANUAL, no el valor absoluto):
  label, metrica, fixed, year('latest'|'latest_complete'|int), unidad, format
  OJO con `year`: NO sirve para parar un indicador en un período anterior al último. Ni
       `renderKpis` (charts.js) ni su espejo `_calcular` (indicadores.py) lo miran: los dos
       toman el último período con dato. Lo único que ambos respetan es `fixed`, así que un
       indicador que deba quedarse en un año firme necesita una dimensión propia en el
       adapter —`serie` en `bosques`— que el KPI fije y los gráficos no.
  tabla_label: nombre para la tabla maestra de la portada (si el `label` es ambiguo fuera
               de su tablero, p. ej. "Vacas" o "Pozos"); tabla_nota: aclaración al pie
  subeje: pisa el subeje del tema para ESTE indicador (temas que mezclan subejes)
  ficha: código de la ficha del indicador en las notas técnicas («III.5»): romano del
       subeje + correlativo. Se carga a mano porque la fuente del documento vive fuera
       del repo (`../notas-tecnicas-fuente/fichas.js`). ORDENA la tabla maestra dentro
       de cada subeje, así que la numeración se lee corrida. Los indicadores todavía sin
       ficha (sociales, turismo, ambiente) lo dejan vacío y van al final de su subeje.
  grafico: id del gráfico al que enlaza la tarjeta del indicador (por defecto, el primero
       que publica su métrica; hace falta cuando varios gráficos comparten métrica).
  tipo: 'resultado' (por defecto) | 'oferta'. Clase del indicador en la tabla de la portada, que
       dentro de cada subeje lista primero los «De resultados» y después los «De oferta o
       proceso». De oferta o proceso son los que miden recursos, capacidad instalada, insumos
       o la actividad de los establecimientos que prestan el servicio (camas, consultas,
       egresos, cargos docentes, gasto, potencia instalada); de resultados, lo que se obtiene
       con ellos o el estado de la población y de la economía (mortalidad, aprendizajes,
       producción, empleo). Sólo se declara en los de
       oferta; `BUILD_NOTES.md` los lista todos para que la clasificación se pueda revisar.
  var: 'anterior' -> la variación se calcula contra el período anterior CON DATO de la serie
       (2022 contra 2010, un trienio contra el anterior), no contra el mismo período del año
       anterior. Para series espaciadas: censos, trienios, relevamientos de años salteados.
       Va siempre junto con una `frecuencia` que diga qué compara («Intercensal», «Entre
       trienios»): la tabla de la portada no aclara la base y se deduce de esa columna. Lo
       aplican `indicadores._calcular` y `renderKpis` (charts.js).
  periodos: {"2023": "2021-23"} -> cómo se muestra cada período en la tabla y en la tarjeta,
       para las series que guardan un trienio con su último año como `anio`.
  (`frecuencia` también puede ir a nivel de TEMA: vale para todos sus indicadores.)
  tabla_freq: valor del control de frecuencia del tablero ('anual', 'trimestral'...) con que
       se calcula ESTE indicador en la tabla maestra y su semáforo. El tablero sigue con el
       `default` de su control. Sirve cuando la meta del plan es anual y el tablero se lee por
       trimestre (producción de petróleo y gas). Lo aplica `indicadores.tabla`.
  frecuencia: pisa la columna "Frecuencia" de la tabla maestra, que si no se deduce de la serie.
       Para un dato de una sola toma ("Toma única"), donde el valor deducido sería "Anual" y
       sugeriría una serie que no existe.
  display: 'nivel' -> muestra el NIVEL en vez de la variación. Pensado para magnitudes con
       signo (resultado fiscal: superávit verde / déficit rojo).
  sentido: 'mayor_mejor' (por defecto) | 'menor_mejor' | 'neutro'
       De qué color se pinta la variación. Por defecto subir es verde y bajar rojo, que es lo
       correcto para producción, empleo o recaudación pero se lee al revés en defunciones o
       tasas de mortalidad ('menor_mejor'), y no significa nada en indicadores de dos filos
       como consultas por habitante u ocupación de camas ('neutro', se muestra sin color).
       La FLECHA siempre marca la dirección real del cambio: esto sólo elige el color. En un
       KPI con display 'nivel', declarar `sentido` además cambia el criterio de color del
       signo del valor a la dirección del cambio (una tasa nunca es negativa, así que su
       signo no informa nada). Lo consumen `kpiClaseColor` (charts.js) e `indicadores.py`.
  geo / geo_nota: pisan la desagregación territorial que la tabla maestra calcula sola.
       Por defecto el nivel sale de las FILAS de la métrica (la apertura más fina con más de
       un valor territorial); sólo hace falta declararlo cuando la apertura del concepto vive
       en una métrica hermana, como `nacidos_vivos` / `nacidos_vivos_res` en salud.
  meta_2030_nota: aclaración al pie de la celda de meta (p. ej. cuando el PDES fija la
       cobertura y el Monitor mide la carencia, y hay que invertir el sentido)
  base_valor / base_periodo: línea de base del PDES y el período al que corresponde
  meta_2030 / meta_2040 / meta_2050: metas del PDES 2050 en los tres cortes
       Cargar `base_valor` y las metas como NÚMEROS, no como texto ya formateado: la tabla
       maestra los formatea sola y necesita operar con ellos para calcular la brecha a 2050
       (= meta_2050 − último dato observado). Van en la MISMA unidad que la métrica.
       Vacías hasta que el PDES las defina; entonces la brecha aparece sola.
       CUIDADO con las métricas en PESOS CONSTANTES (`gasto_real`, `monto_real`, `recaud_real`):
       la base se mueve con el IPC, así que una meta cargada hoy en pesos de un mes quedaría
       desfasada en el próximo build. Para esas métricas, la meta hay que expresarla en términos
       reales relativos (variación, % del gasto) o rebasarla junto con la serie.
  cmp: 'quarter' -> último trimestre completo vs mismo trimestre del año anterior
       (por defecto, año vs año). (`agg` de la métrica sale de metricas[...]: 'sum'|'mean')
"""

AREAS = {
    "economico":    {"label": "Económico-Productivo", "orden": 1},
    "energia":      {"label": "Energía",              "orden": 2},
    "social":       {"label": "Social",               "orden": 3},
    "agropecuario": {"label": "Agropecuario",         "orden": 4},
    "mineria":      {"label": "Minería",              "orden": 5},
    "turismo":      {"label": "Turismo",              "orden": 6},
    "fiscal":       {"label": "Finanzas públicas",    "orden": 7},
    "financiero":   {"label": "Financiero",           "orden": 8},
    "ambiente":     {"label": "Ambiente y energía",   "orden": 9},
    "construccion": {"label": "Construcción",          "orden": 10},
    "ciencia":      {"label": "Ciencia y tecnología",  "orden": 11},
    "institucional": {"label": "Gestión pública",        "orden": 12},
}

# Ejes transversales de desarrollo productivo. Un tema puede tener varios (campo
# `tags`). Son la agrupación principal del menú y la portada; el `area` queda como
# chip de color. Se definen los 5 aunque algún eje aún no tenga temas (fase 2).
# `num` es el romano con que las notas técnicas numeran el subeje: la primera mitad del
# código de ficha de sus indicadores (`III.5`). El build lo usa para verificar que el
# romano de cada ficha coincida con el subeje en el que la fila efectivamente cae.
TAGS = {
    "actividad-productividad":   {"label": "Actividad, estructura productiva y productividad",       "orden": 1, "num": "I",
                                  "corto": "Actividad y productividad",
                                  "descr": "Qué y cuánto se produce en Salta, y con qué productividad."},
    "empleo-capacidades":        {"label": "Empleo y capacidades productivas",                       "orden": 2, "num": "II",
                                  "corto": "Empleo y capacidades",
                                  "descr": "Trabajo registrado, remuneraciones y formación del capital humano."},
    "inversion-financiamiento":  {"label": "Inversión y financiamiento",                             "orden": 3, "num": "III",
                                  "corto": "Inversión y financiamiento",
                                  "descr": "Recursos que financian la actividad y la inversión productiva."},
    "infraestructura-logistica": {"label": "Infraestructura, logística y condiciones para producir", "orden": 4, "num": "IV",
                                  "corto": "Infraestructura y logística",
                                  "descr": "Energía, transporte y servicios que habilitan la producción."},
    "innovacion-mercados":       {"label": "Innovación e inserción en mercados",                     "orden": 5, "num": "V",
                                  "corto": "Innovación y mercados",
                                  "descr": "Exportaciones, diversificación y llegada a nuevos mercados."},
}

# Subejes de la tabla maestra de indicadores. En el eje económico-productivo son los TAGS de
# arriba (se toma el primero del tema); los otros dos ejes usan una taxonomía temática propia,
# declarada tema por tema con el campo `subeje`. El número es solo el orden de aparición.
# Columnas de línea de base, metas 2030/2040/2050 y brecha a 2050 en la tabla de la portada.
# En False se ocultan: las metas del PDES todavía no están definidas y en una presentación una
# docena de columnas vacías distrae. El cálculo sigue intacto en `indicadores.py` y los campos
# `base_valor` / `meta_2030` / ... siguen siendo válidos en el spec de KPI, así que volver a
# mostrarlas es cambiar esto a True y reconstruir.
MOSTRAR_METAS = False

# La meta 2030 vuelve SOLA, sin el resto del bloque de metas: es la única con datos cargados.
# El título lleva la fuente porque existe otra versión del plan (PDES 2018) cuyas metas no
# coinciden con esta —en stock bovino, por ejemplo, fija 3.000.000 en vez de 2.000.000—.
# Fuente: `sectores, objetivos y metas 2024.xlsx`. De sus 64 filas, 27 traen meta 2030 y sólo
# 7 tienen un indicador equivalente en el Monitor: el resto del PDES no quedó cuantificado, o
# mide cosas que el Monitor no publica. Se suman dos metas del capítulo económico de la
# actualización 2024 que vienen como TASA ANUAL (empleo minero ≥ 5 %, generación eléctrica 5 %):
# se llevan a 2030 desde el dato de 2024 (BASE_ANIO), la misma base de la columna «Línea de base».
# Las otras metas porcentuales no se pueden completar: no hay serie en el Monitor o su «línea de
# base 2018» nunca se calculó (el informe 2018 la deja «a establecer»).
# 2026-12-15: columna quitada de la tabla a pedido. Las metas siguen cargadas en cada spec y el
# semáforo de la portada las sigue usando; volver a True la repone.
MOSTRAR_META_2030 = False

# Columna «Línea de base» de la tabla de la portada, antes de la meta 2030. La base es el dato del
# año BASE_ANIO, en el MISMO período del año que el último dato: si el último es 2T2026 la base es
# 2T2024; si es mar-2026, mar-2024; si es anual, el año entero. Así base y último dato son
# comparables (un total anual contra un trimestre sería cuatro veces más grande). Sin dato en ese
# período —series que terminan antes, o la serie consolidada de bosques, que se para en 2021—
# queda vacía. Un `base_valor` escrito a mano en el spec manda sobre el cálculo. Es también la
# base que usa el semáforo. (El bloque de MOSTRAR_METAS trae su propia columna de base: no
# prender los dos a la vez.)
# 2026-12-22: columna oculta a pedido, igual que las metas; volver a True la repone.
MOSTRAR_LINEA_BASE = False
BASE_ANIO = 2024

# Columna CIIU (sección de actividad) en la tabla del eje económico-productivo. Oculta por pedido;
# la letra se sigue cargando y se sigue usando para ORDENAR los indicadores dentro de cada subeje,
# así que volver a mostrarla es cambiar esto a True y reconstruir.
MOSTRAR_CIIU = False
META_2030_TITULO = "Meta 2030 (PDES 2024)"

# Fuentes de las planillas del PDES 2030 (J. Paz, 2026). Van como constantes porque las usan los
# tableros y la tabla de formas cortas.
PDES_FUENTE_CENSO = ("Censos Nacionales de Población, Hogares y Viviendas 2010 y 2022 (INDEC), "
                     "procesamiento de microdatos para el PDES 2030 (J. Paz)")
PDES_FUENTE_SALUD = ("Estadísticas vitales (DEIS, Ministerio de Salud de la Nación), trienios "
                     "2003-2005 a 2021-2023 y años 2024-2025 del total provincial, procesadas "
                     "para el PDES 2030 (J. Paz)")
PDES_FUENTE_EDUCACION = ("Relevamiento Anual 2011-2025 y Aprender 2018-2025 (DiNIEE, Ministerio de "
                         "Capital Humano), procesados para el PDES 2030 (J. Paz)")
PDES_FUENTE_SNIC = ("Sistema Nacional de Información Criminal (SNIC, Ministerio de Seguridad de la "
                    "Nación), tasas anuales 2013-2025, procesado para el PDES 2030 (J. Paz)")

# Forma corta de cada fuente para la columna «Fuente» de la tabla de la portada. La clave es el
# texto COMPLETO de la fuente tal como lo declara el tema (o el gráfico, cuando tiene una propia);
# la celda muestra la forma corta y el texto completo aparece al pasar el mouse; si el valor es un
# par (forma corta, texto del mouse), el mouse muestra ese texto en vez de la fuente completa.
# Una fuente nueva
# sin forma corta se muestra completa y queda anotada en BUILD_NOTES.md para agregarla acá.
FUENTE_CORTA = {
    "BCRA — Préstamos por actividad y provincia (series estadísticas, vol3_ser)": "BCRA",
    "APN y Sistema Provincial de Áreas Protegidas, vía datos públicos de Salta": "APN y Salta",
    "Ministerio de Economía de la Nación — empleo minero por provincia, rubro y género":
        "Min. Economía",
    "ENACOM (datos abiertos de internet); índice elaborado por el CESS": "ENACOM y CESS",
    "ENARGAS — Ente Nacional Regulador del Gas (Datos operativos)": "ENARGAS",
    "Permisos de edificación — INDEC; DGE y Censo (2019-2020)": "INDEC y DGE",
    "CESS sobre la base del Censo Nacional de Población, Hogares y Viviendas 2022 (INDEC/REDATAM)":
        "CNPV 2022",
    "CESS sobre la base de defunciones y nacimientos 2021-2023 (DEIS, Ministerio de Salud) y "
    "Censo 2022 (INDEC)": "DEIS e INDEC",
    "Programa de Estadísticas de Información en Salud — Ministerio de Salud Pública de Salta":
        "Salud Salta",
    "CESS sobre la base del Relevamiento Anual 2025 y Aprender 2025 (Ministerio de Educación de "
    "la Nación)": "Educación Nación",
    "Relevamiento Anual (RA) — Ministerio de Educación de la Nación":
        "Educación Nación",
    "CESS sobre la base del Sistema de Alerta Temprana de Suicidios (SATSSBU, suicidios "
    "2017-2024), DEIS (defunciones 2021-2023) y Censo 2022 (INDEC)": "Alerta Suicidios y DEIS",
    "Estimaciones Agrícolas — Ministerio de Economía (MAGyP)": "MAGyP",
    "Existencias bovinas (SENASA) — Ministerio de Economía (MAGyP)": "SENASA y MAGyP",
    "Instituto Nacional de Vitivinicultura (INV)": "INV",
    "Secretaría de Energía de la Nación — datos abiertos (producción por pozo)":
        "Sec. de Energía",
    "Permisos de edificación — INDEC": "INDEC",
    "OEDE — Observatorio de Empleo y Dinámica Empresarial (Min. de Trabajo / Capital Humano)":
        "OEDE",
    "OEDE (empleo y remuneraciones) e IPC NOA — INDEC (deflactor), vía datos.gob.ar":
        "OEDE e INDEC",
    "Empleo: Ministerio de Economía de la Nación. Producción y exportaciones: Secretaría de Minería y "
    "Energía de Salta (datos abiertos). Recaudación: Secretaría de Minería de la Nación":
        "Min. Economía y Minería",
    "Secretaría de Minería y Energía de Salta, Subprograma Canon y Estadísticas Mineras":
        "Sec. Minería Salta",
    "Secretaría de Minería y Energía de Salta (portal de datos abiertos de Salta), en base a DGE e INDEC":
        "Sec. Minería Salta",
    "Secretaría de Minería de la Nación (aporte tributario del sector, nacional)":
        "Sec. Minería",
    "Esquema Ahorro-Inversión-Financiamiento — Presupuesto de la Provincia de Salta":
        "Ppto. Salta",
    "Dirección General de Rentas — Ministerio de Economía de Salta": "DGR Salta",
    "Banco Central de la República Argentina (BCRA)": "BCRA",
    "Esquema Ahorro-Inversión-Financiamiento provincial — DNAP, Ministerio de Economía de la "
    "Nación": "DNAP",
    "Ejecución presupuestaria — Ministerio de Economía de Salta": "Economía Salta",
    # Con texto propio para el mouse: el pedido fue «Contaduría Gral de la Pvcia», no la fuente
    # completa del tema.
    "Contaduría General de la Provincia de Salta": ("CGP", "Contaduría Gral. de la Pvcia."),
    "CAMMESA — Informe de síntesis mensual": "CAMMESA",
    "ENACOM (datos abiertos de internet) e INDEC (Censo 2022, hogares)": "ENACOM e INDEC",
    "INDEC — Comercio Exterior (COMEX), base anual por provincia de origen": "INDEC, COMEX",
    "RICyT / MINCyT — Indicadores de ciencia y tecnología": "RICyT / MINCyT",
    "Relevamiento propio del CESS sobre canales oficiales (municipios y Ejecutivo provincial)":
        "Elab. propia",
    "Relevamiento propio del CESS (matriz de capacidades de gestión municipal), sobre normas, "
    "Boletín Oficial y documentos de cada instrumento": "Elab. propia",
    "INDEC (censos 2010 y 2022) y DGE Salta (EPH y viviendas del IPV), sistematizados por el "
    "equipo de Territorio, Ambiente y Turismo": "INDEC y DGE",
    "CESS — Producto Bruto Geográfico de la Provincia de Salta (2004-2023)": "CESS, PBG",
    "MapBiomas Argentina — Colección 3 (cobertura y uso; desmonte y vegetación secundaria)":
        "MapBiomas",
    "Encuesta de Ocupación Hotelera (EOH) — INDEC": "INDEC, EOH",
    PDES_FUENTE_CENSO: "CNPV 2010-2022",
    PDES_FUENTE_SALUD: "DEIS",
    PDES_FUENTE_EDUCACION: "RA y Aprender",
    PDES_FUENTE_SNIC: "SNIC",
    "Administración Nacional de Aviación Civil (ANAC)": "ANAC",
    "Asociación de Fabricantes de Cemento Portland (AFCP)": "Asoc. Fab. Cemento",
    "Agencia Nacional de Seguridad Vial (ANSV)": "ANSV",
    "Dirección Nacional de los Registros Nacionales de la Propiedad del Automotor (DNRPA)": "DNRPA",
    "Encuesta de Supermercados — INDEC": "INDEC",
    "Centro Azucarero Argentino (CAA)": "CAA",
    "Jefatura de Gabinete de Ministros de Salta": "Jefat. de gabinete",
    "Ente Regulador de los Servicios Públicos de Salta (ENRESP)": "ENRESP",
    "Inventario nacional de GEI (CMNUCC) — Subsecretaría de Ambiente":
        "Inventario GEI",
    "Encuesta Permanente de Hogares — Total Urbano (INDEC)": "EPH Total Urbano",
}

# Índice sintético por ejes («¿Cómo va el plan?», portada, antes del semáforo). Método B: postes
# fijos 0-100, pesos iguales por eje y por subeje, base 2022. Cálculo en `indice_sintetico.py`; la
# selección de indicadores es la planilla de `datos/`. El detalle (subejes, indicadores, departamentos)
# lo escribe a Excel `Indicadores/indice_sintetico/calcular_indice.py`.
MOSTRAR_INDICE_SINTETICO = True
INDICE_SELECCION = "Seleccion_indicadores_indice_sintetico.xlsx"

# Semáforo de avance hacia la meta 2030 (sección de la portada + marca en la columna de la meta).
# El avance es la parte recorrida del camino entre la línea de base y la meta:
#     avance = (último dato − línea de base) / (meta 2030 − línea de base)
# y sólo se calcula cuando el indicador tiene las tres cosas (`base_valor` y `meta_2030` en su
# spec, y un dato publicado). Lo que no se puede calcular queda en gris, CONTADO y con su
# motivo: es un esqueleto, y que se vea cuánto falta cargar es parte de lo que muestra.
# La regla completa está en `indicadores._avance`.
# 2026-12-22: oculto a pedido (sección y entrada del menú lateral) hasta que se definan las metas;
# el cálculo sigue en `indicadores.py` y volver a True lo repone.
MOSTRAR_SEMAFORO = False
SEMAFORO_UMBRALES = {"verde": 90, "amarillo": 70}   # % de avance: >= verde, >= amarillo, resto rojo
SEMAFORO_TOP = 5                                    # largo de «Mejores desempeños» / «Mayores rezagos»

SUBEJE_ORDEN = {
    # sociocultural
    "Condiciones de vida": 1, "Salud": 2, "Educación": 3, "Trabajo": 4, "Seguridad": 5,
    # territorio, ambiente y turismo
    "Territorio": 1, "Ambiente": 2, "Turismo": 3,
}
# Romano de cada subeje sociocultural en las Notas técnicas integradas de indicadores sociales
# (Dimensiones I a IV). Cumple el papel del `num` de TAGS para el control de fichas.
SUBEJE_NUM = {"Condiciones de vida": "I", "Salud": "II", "Educación": "III", "Seguridad": "IV"}

# Secciones de actividad económica (nomenclador CLANAE/CIIU rev.4). Se muestran como letra
# con tooltip en la Tabla de indicadores del eje económico-productivo. Un indicador declara
# su letra con `ciiu` a nivel de tema (por defecto para todos sus KPIs) o de KPI (override,
# cuando un tema mezcla sectores, p. ej. uva=A vs. vino=C). Sólo se marcan los casos claros.
CIIU_SECCIONES = {
    "A": "Agricultura, ganadería, caza, silvicultura y pesca",
    "B": "Explotación de minas y canteras",
    "C": "Industria manufacturera",
    "D": "Suministro de electricidad, gas, vapor y aire acondicionado",
    "E": "Suministro de agua, cloacas, gestión de residuos, recuperación de materiales y saneamiento público",
    "F": "Construcción",
    "G": "Comercio al por mayor y al por menor; reparación de vehículos automotores y motocicletas",
    "H": "Servicios de transporte y almacenamiento",
    "I": "Servicios de alojamiento y servicios de comida",
    "J": "Información y comunicaciones",
    "K": "Intermediación financiera y servicios de seguros",
    "L": "Servicios inmobiliarios",
    "M": "Servicios profesionales, científicos y técnicos",
    "N": "Actividades administrativas y servicios de apoyo",
    "O": "Administración pública, defensa y seguridad social obligatoria",
    "P": "Enseñanza",
    "Q": "Salud humana y servicios sociales",
    "R": "Servicios artísticos, culturales, deportivos y de esparcimiento",
    "S": "Servicios de asociaciones y servicios personales",
    "T": "Servicios de hogares privados que contratan servicio doméstico",
    "U": "Servicios de organizaciones y órganos extraterritoriales",
}

SITE = {
    "nombre": "Monitor de Indicadores",
    "subtitulo": "Seguimiento del Plan de Desarrollo Estratégico de Salta (PDES 2030)",
    "institucion": "Consejo Económico y Social de Salta (CESS)",
}

# Ejes estratégicos del PDES 2050 (nivel superior de agrupación en la portada y el menú).
# Dentro de cada eje del PDES, los temas se subagrupan por los TAGS transversales de arriba.
EJES_PDES = {
    "sociocultural":               {"label": "Sociocultural",                  "orden": 1,
                                    "descr": "Educación, salud, trabajo y condiciones de vida de la población."},
    "economico-productivo":        {"label": "Económico-productivo",           "orden": 2,
                                    "descr": "Producción, empleo, inversión y financiamiento de la economía salteña."},
    "territorio-ambiente-turismo": {"label": "Territorio, ambiente y turismo",  "orden": 3,
                                    "descr": "Uso del territorio, energía y ambiente, y actividad turística."},
}

TEMAS = [
    # ======================================================================
    {
        "id": "educacion",
        "subeje": "Educación",
        "area": "social",
        "eje_pdes": "sociocultural",
        "title": "Educación por departamento",
        "resumen": (
            "Cuántos alumnos, docentes y egresados hay en el sistema educativo de Salta, "
            "abierto por departamento, nivel (inicial, primaria, secundaria), sector de "
            "gestión (estatal/privado) y ámbito (urbano/rural), entre 2011 y 2024."
        ),
        "resumen_corto": "Alumnos, docentes y egresados del sistema educativo, por departamento.",
        "fuente": "Relevamiento Anual (RA) — Ministerio de Educación de la Nación",
        "fuente_url": "https://www.argentina.gob.ar/capital-humano/educacion/informacion-y-evaluacion-educativa",
        "cobertura": "2011–2024",
        "keywords": [
            "educación", "escuelas", "matrícula", "alumnos", "estudiantes", "docentes",
            "cargos", "repitencia", "repitentes", "egresados", "primaria", "secundaria",
            "inicial", "nivel educativo", "sobreedad", "deserción", "extranjeros",
            "sector estatal", "sector privado", "urbano", "rural",
        ],
        "tags": ["empleo-capacidades"],
        "kpis": [
            {"label": "Matrícula total", "metrica": "matricula", "fixed": {}, "year": "latest",
             "unidad": "alumnos", "format": "int"},
            {"label": "Egresados de secundaria", "metrica": "egresados",
             "fixed": {"nivel": "secundaria"}, "year": "latest", "unidad": "alumnos", "format": "int"},
            {"tipo": "oferta", "label": "Cargos docentes", "metrica": "cargos", "fixed": {}, "year": "latest",
             "unidad": "cargos", "format": "int"},
        ],
        "charts": [
            {"id": "edu-matricula-nivel", "type": "line",
             "title": "Evolución de la matrícula por nivel",
             "descr": "Alumnos matriculados cada año, según el nivel educativo.",
             "x": "anio", "seriesBy": "nivel", "metrica": "matricula", "fixed": {}, "geoDim": "departamento",
             "controls": [{"dim": "departamento", "label": "Departamento", "kind": "select", "all": True}],
             "unidad": "alumnos"},
            {"id": "edu-ranking-depto", "type": "barh",
             "title": "Matrícula por departamento",
             "descr": "Ranking de departamentos por cantidad de alumnos, para el año y el nivel seleccionados.",
             "x": "departamento", "seriesBy": None, "metrica": "matricula", "fixed": {},
             "controls": [
                 {"dim": "anio", "label": "Año", "kind": "year"},
                 {"dim": "nivel", "label": "Nivel", "kind": "select", "all": True},
             ],
             "sort": "desc", "unidad": "alumnos"},
            {"id": "edu-sector", "type": "stacked-area",
             "title": "Matrícula por sector de gestión",
             "descr": "Cómo se reparte la matrícula entre gestión estatal y privada a lo largo del tiempo.",
             "x": "anio", "seriesBy": "sector", "metrica": "matricula", "fixed": {}, "stack": True,
             "geoDim": "departamento",
             "controls": [
                 {"dim": "nivel", "label": "Nivel", "kind": "select", "all": True},
                 {"dim": "departamento", "label": "Departamento", "kind": "select", "all": True},
             ],
             "unidad": "alumnos"},
        ],
    },
    # ======================================================================
    {
        "id": "vitivinicultura",
        "area": "economico",
        "eje_pdes": "economico-productivo",
        "title": "Vitivinicultura (INV)",
        "resumen": (
            "La cadena del vino en Salta: producción de uva y elaboración de vino y mosto por "
            "departamento de los Valles Calchaquíes, despachos al mercado interno y exportaciones "
            "de la provincia, desde 2015 (mercado interno desde 2016)."
        ),
        "resumen_corto": "La cadena del vino en Salta: uva, elaboración y exportaciones.",
        "fuente": "Instituto Nacional de Vitivinicultura (INV)",
        "fuente_url": "https://www.argentina.gob.ar/inv/vinos/estadisticas",
        "cobertura": "2015–2025",
        "keywords": [
            "vino", "vid", "uva", "bodegas", "vitivinicultura", "INV", "cosecha", "elaboración",
            "mosto", "exportaciones", "Cafayate", "Cachi", "Molinos", "San Carlos",
            "Valles Calchaquíes", "mercado interno", "hectolitros", "quintales", "vendimia",
        ],
        "tags": ["actividad-productividad", "innovacion-mercados"],
        "kpis": [
            {"ficha": "I.6", "label": "Producción de uva", "metrica": "produccion_uva", "ciiu": "A",
             "fixed": {"categoria": "cosecha_elaboracion"}, "year": "latest", "unidad": "quintales", "format": "int"},
            {"ficha": "I.7", "label": "Elaboración de vino y mosto", "metrica": "elaboracion_total", "ciiu": "C",
             "fixed": {"categoria": "cosecha_elaboracion"}, "year": "latest", "unidad": "hectolitros", "format": "int"},
            {"ficha": "I.8", "label": "Exportaciones (valor FOB)", "tabla_label": "Exportaciones de vino, valor FOB (miles US$)",
             "metrica": "export_valor_fob",
             "fixed": {"categoria": "mercado_externo"}, "year": "latest", "unidad": "miles US$", "format": "int"},
        ],
        "charts": [
            {"id": "inv-uva-depto", "type": "stacked-area",
             "title": "Producción de uva por departamento",
             "descr": "Quintales de uva cosechada, apilados por departamento de los Valles Calchaquíes.",
             "x": "anio", "seriesBy": "unidad_geografica", "metrica": "produccion_uva",
             "fixed": {"categoria": "cosecha_elaboracion", "nivel": "departamento"}, "stack": True,
             "geoDim": "unidad_geografica",
             "controls": [], "unidad": "quintales"},
            {"id": "inv-elaboracion-depto", "type": "stacked-area",
             "title": "Elaboración de vino y mosto por departamento",
             "descr": "Hectolitros elaborados por departamento.",
             "x": "anio", "seriesBy": "unidad_geografica", "metrica": "elaboracion_total",
             "fixed": {"categoria": "cosecha_elaboracion", "nivel": "departamento"}, "stack": True,
             "geoDim": "unidad_geografica",
             "controls": [], "unidad": "hectolitros"},
            {"id": "inv-exportaciones", "type": "line",
             "title": "Exportaciones de vino de Salta",
             "descr": "Exportaciones provinciales de vino, en valor (miles de US$) o volumen (hectolitros).",
             "x": "anio", "seriesBy": None, "metrica": "export_valor_fob",
             "fixed": {"categoria": "mercado_externo", "nivel": "provincia"},
             "controls": [{"kind": "metric", "label": "Medida",
                           "options": ["export_valor_fob", "export_volumen"]}],
             "unidad": "miles US$"},
        ],
    },
    # ======================================================================
    {
        "id": "produccion-energia",
        "ciiu": "B",
        "area": "energia",
        "eje_pdes": "economico-productivo",
        "title": "Producción de petróleo y gas",
        "resumen": (
            "Producción de hidrocarburos en Salta a partir de los pozos declarados a la Secretaría "
            "de Energía: evolución mensual de gas y petróleo (convencional y no convencional) y "
            "distribución por departamento, desde 2018."
        ),
        "resumen_corto": "Producción de petróleo y gas por departamento y en el tiempo.",
        "fuente": "Secretaría de Energía de la Nación — datos abiertos (producción por pozo)",
        "fuente_url": "https://www.argentina.gob.ar/economia/energia/hidrocarburos/produccion-de-petroleo-y-gas",
        "cobertura": "2018–2026",
        "keywords": [
            "petróleo", "gas", "hidrocarburos", "energía", "pozos", "producción", "extracción",
            "convencional", "no convencional", "Rivadavia", "San Martín", "Orán", "regalías",
            "combustibles", "yacimientos", "shale",
        ],
        "tags": ["actividad-productividad", "infraestructura-logistica"],
        "kpis": [
            # La tabla los lee por AÑO (`tabla_freq`) porque las metas del PDES 2018 son anuales;
            # el tablero sigue por trimestre.
            {"ficha": "I.10", "label": "Producción de gas", "metrica": "prod_gas", "fixed": {"grano": "anual"},
             "year": "latest_complete", "unidad": "miles de m³", "format": "int", "tabla_freq": "anual",
             "meta_2030": 5779000,
             "meta_2030_nota": "Meta del PDES 2018: 5.779 millones de m³ al año. La actualización "
                               "2024 incluye el indicador pero no fija su meta."},
            {"ficha": "I.11", "label": "Producción de petróleo", "metrica": "prod_pet", "fixed": {"grano": "anual"},
             "year": "latest_complete", "unidad": "m³", "format": "int", "tabla_freq": "anual",
             "meta_2030": 642000,
             "meta_2030_nota": "Meta del PDES 2018: 642 mil m³ al año. La actualización 2024 "
                               "incluye el indicador pero no fija su meta."},
            {"tipo": "oferta", "ficha": "I.12", "label": "Pozos", "tabla_label": "Pozos en producción", "metrica": "pozos", "fixed": {"grano": "anual"},
             "year": "latest_complete", "unidad": "pozos", "format": "int"},
        ],
        "charts": [
            {"id": "prod-gas-mensual", "type": "stacked-area",
             "title": "Producción de gas",
             "descr": "Miles de m³ de gas por trimestre, apilados según el tipo de recurso.",
             "x": "trimestre", "seriesBy": "tipo_de_recurso", "metrica": "prod_gas",
             "fixed": {}, "stack": True, "geoDim": "departamento",
             "controls": [
                 {"dim": "departamento", "label": "Departamento", "kind": "select", "all": True},
                 {"kind": "freq", "label": "Frecuencia", "default": "trimestral", "options": [
                     {"value": "trimestral", "label": "Trimestral", "x": "trimestre", "grano": "trimestral"},
                     {"value": "anual", "label": "Anual", "x": "anio", "grano": "trimestral"}]},
             ],
             "unidad": "miles de m³"},
            {"id": "prod-pet-mensual", "type": "stacked-area",
             "title": "Producción de petróleo",
             "descr": "m³ de petróleo por trimestre, apilados según el tipo de recurso.",
             "x": "trimestre", "seriesBy": "tipo_de_recurso", "metrica": "prod_pet",
             "fixed": {}, "stack": True, "geoDim": "departamento",
             "controls": [
                 {"dim": "departamento", "label": "Departamento", "kind": "select", "all": True},
                 {"kind": "freq", "label": "Frecuencia", "default": "trimestral", "options": [
                     {"value": "trimestral", "label": "Trimestral", "x": "trimestre", "grano": "trimestral"},
                     {"value": "anual", "label": "Anual", "x": "anio", "grano": "trimestral"}]},
             ],
             "unidad": "m³"},
            {"id": "prod-ranking-depto", "type": "barh",
             "title": "Producción por departamento",
             "descr": "Ranking de departamentos productores de gas o petróleo, para el año seleccionado.",
             "x": "departamento", "seriesBy": None, "metrica": "prod_gas", "fixed": {"grano": "anual"},
             "controls": [
                 {"dim": "anio", "label": "Año", "kind": "year"},
                 {"kind": "metric", "label": "Recurso", "options": ["prod_gas", "prod_pet"]},
             ],
             "sort": "desc", "unidad": "miles de m³"},
        ],
    },
    # ======================================================================
    {
        "id": "empleo",
        "area": "economico",
        "eje_pdes": "economico-productivo",
        "title": "Empleo registrado y remuneraciones",
        "resumen": (
            "Cuántos puestos de trabajo registrados del sector privado hay en Salta, abiertos por "
            "rama de actividad (rubro) y por departamento, y cómo evolucionó el poder de compra del "
            "salario: la remuneración real, descontada la inflación del NOA (índice base dic-2023 = "
            "100), desde 2019. Suma la cantidad de empresas con empleo registrado en industria, "
            "comercio e informática, y el empleo registrado en informática, desde 2015."
        ),
        "resumen_corto": "Empleo registrado y salario real, por rubro y departamento.",
        "fuente": "OEDE — Observatorio de Empleo y Dinámica Empresarial (Min. de Trabajo / Capital Humano)",
        "fuente_url": "https://www.argentina.gob.ar/trabajo/estadisticas/oede-estadisticas-provinciales",
        "cobertura": "2015–2025",
        "keywords": [
            "empleo", "puestos", "trabajo registrado", "asalariados", "sector privado", "salarios",
            "sueldos", "remuneraciones", "salario real", "remuneración real", "poder adquisitivo",
            "poder de compra", "rubro", "rama de actividad", "sector", "actividad", "OEDE",
            "Capital Humano", "comercio", "servicios", "industria manufacturera", "construcción",
            "agricultura", "minas", "IPC", "inflación", "deflactor", "empresas", "firmas",
            "empleadores", "informática", "software", "tejido productivo",
        ],
        "tags": ["empleo-capacidades"],
        "kpis": [
            {"ficha": "II.1", "label": "Empleo registrado (provincia)", "tabla_label": "Empleo registrado", "metrica": "empleo",
             "fixed": {"grano": "trimestral", "departamento": "Salta", "rubro": "Total"},
             "cmp": "quarter", "year": "latest", "unidad": "puestos", "format": "int"},
            {"ficha": "II.2", "label": "Remuneración real (índice dic-23 = 100)", "metrica": "remun_real_idx",
             "fixed": {"grano": "trimestral", "departamento": "Salta", "rubro": "Total"},
             "cmp": "quarter", "year": "latest", "unidad": "índice", "format": "int"},
        ],
        "charts": [
            {"id": "emp-rubro", "type": "stacked-area",
             "title": "Empleo registrado por rubro",
             "descr": "Puestos de trabajo registrados según la rama de actividad. 'Todos' muestra la "
                      "provincia; cada departamento puede verse por separado.",
             "x": "trimestre", "seriesBy": "rubro", "metrica": "empleo",
             "fixed": {}, "seriesExclude": ["Total"], "stack": True,
             "geoDim": "departamento",
             "controls": [
                 {"dim": "departamento", "label": "Departamento", "kind": "select", "all": True},
                 {"kind": "freq", "label": "Frecuencia", "default": "trimestral", "options": [
                     {"value": "trimestral", "label": "Trimestral", "x": "trimestre", "grano": "trimestral"},
                     {"value": "anual", "label": "Anual", "x": "anio", "grano": "anual"}]},
             ],
             "unidad": "puestos"},
            {"id": "emp-depto", "type": "barh",
             "title": "Empleo por departamento",
             "descr": "Ranking de departamentos por cantidad de puestos registrados, para el año y el "
                      "rubro seleccionados.",
             "x": "departamento", "seriesBy": None, "metrica": "empleo",
             "fixed": {"grano": "anual", "rubro": "Total"},
             "controls": [
                 {"dim": "anio", "label": "Año", "kind": "year"},
                 {"dim": "rubro", "label": "Rubro", "kind": "select", "default": "Total"},
             ],
             "sort": "desc", "unidad": "puestos"},
            {"id": "emp-remun-depto", "type": "barh",
             "title": "Remuneración real por departamento",
             "descr": "Índice de salario real por departamento (base dic-2023 = 100): por encima de 100 "
                      "el poder de compra creció respecto de diciembre de 2023; por debajo, cayó.",
             "x": "departamento", "seriesBy": None, "metrica": "remun_real_idx",
             "fixed": {"grano": "anual", "rubro": "Total"},
             "controls": [{"dim": "anio", "label": "Año", "kind": "year"}],
             "sort": "desc", "unidad": "índice",
             "fuente": "OEDE (empleo y remuneraciones) e IPC NOA — INDEC (deflactor), vía datos.gob.ar",
             "fuente_url": "https://www.indec.gob.ar/indec/web/Nivel4-Tema-3-5-31"},
            {"id": "emp-remun-tiempo", "type": "line",
             "title": "Remuneración real en el tiempo",
             "descr": "Evolución del salario real (base dic-2023 = 100). Muestra la caída de comienzos "
                      "de 2024 y la recuperación posterior. 'Salta (provincial)' es el promedio "
                      "ponderado por empleo.",
             "x": "trimestre", "seriesBy": None, "metrica": "remun_real_idx",
             "fixed": {"rubro": "Total"}, "geoDim": "departamento",
             "controls": [
                 {"dim": "departamento", "label": "Departamento", "kind": "select",
                  "all": True, "allValue": "Salta", "allLabel": "Salta (provincial)"},
                 {"kind": "freq", "label": "Frecuencia", "default": "trimestral", "options": [
                     {"value": "trimestral", "label": "Trimestral", "x": "trimestre", "grano": "trimestral"},
                     {"value": "anual", "label": "Anual", "x": "anio", "grano": "anual"}]},
             ],
             "unidad": "índice",
             "fuente": "OEDE (empleo y remuneraciones) e IPC NOA — INDEC (deflactor), vía datos.gob.ar",
             "fuente_url": "https://www.indec.gob.ar/indec/web/Nivel4-Tema-3-5-31"},
            {"id": "emp-empresas", "type": "line",
             "title": "Empresas por rama de actividad",
             "descr": "Cantidad de empresas privadas con al menos un asalariado registrado en Salta, "
                      "activas en cada año: industria manufacturera, comercio e informática. Una "
                      "empresa con personal en varias provincias se cuenta en cada una. Tocá un rubro "
                      "en la leyenda para ocultarlo y ver mejor los otros.",
             "x": "anio", "seriesBy": "rubro", "metrica": "empresas",
             "fixed": {"grano": "anual", "departamento": "Salta"},
             "controls": [], "unidad": "empresas"},
            {"id": "emp-informatica", "type": "line",
             "title": "Empleo registrado en informática",
             "descr": "Asalariados registrados del sector privado que trabajan en Salta en "
                      "actividades de informática (desarrollo de software, servicios y consultoría "
                      "informática). En la vista anual, promedio de los cuatro trimestres.",
             "x": "trimestre", "seriesBy": None, "metrica": "empleo_rama",
             "fixed": {"rubro": "Informática", "departamento": "Salta"},
             "controls": [
                 {"kind": "freq", "label": "Frecuencia", "default": "trimestral", "options": [
                     {"value": "trimestral", "label": "Trimestral", "x": "trimestre", "grano": "trimestral"},
                     {"value": "anual", "label": "Anual", "x": "anio", "grano": "anual"}]},
             ],
             "unidad": "puestos"},
        ],
    },
    # ======================================================================
    {
        "id": "turismo",
        "subeje": "Turismo",
        "area": "turismo",
        "eje_pdes": "territorio-ambiente-turismo",
        "title": "Turismo (ocupación hotelera)",
        "resumen": (
            "Actividad turística de Salta medida por la Encuesta de Ocupación Hotelera (EOH) del "
            "INDEC: viajeros, pernoctaciones, ocupación de habitaciones y estadía media, "
            "consolidando la Ciudad de Salta y Cafayate, desde 2019. En 2020 la actividad cayó por "
            "el cierre de la pandemia: en abril y mayo no hubo encuesta."
        ),
        "resumen_corto": "Viajeros, pernoctaciones y ocupación hotelera de Salta.",
        "fuente": "Encuesta de Ocupación Hotelera (EOH) — INDEC",
        "fuente_url": "https://www.indec.gob.ar/indec/web/Nivel4-Tema-3-13-56",
        "fuente_links": [
            ("Encuesta de Ocupación Hotelera, cuadros (INDEC)", "https://www.indec.gob.ar/indec/web/Nivel4-Tema-3-13-56"),
            ("Viajeros y pernoctes por localidad (datos.gob.ar)", "https://datos.gob.ar/dataset/encuesta-ocupacion-hotelera-parahotelera-eoh"),
        ],
        "cobertura": "2019–2025",
        "keywords": [
            "turismo", "hotel", "hotelería", "ocupación hotelera", "viajeros", "turistas",
            "pernoctaciones", "estadía", "plazas", "habitaciones", "EOH", "Cafayate",
            "residentes", "no residentes", "extranjeros", "temporada",
        ],
        "tags": ["actividad-productividad"],
        "kpis": [
            {"label": "Ocupación de habitaciones", "metrica": "ocupacion_hab",
             "fixed": {"grano": "trimestral", "segmento": "Total"}, "cmp": "quarter",
             "year": "latest", "unidad": "%", "format": "int"},
            {"label": "Viajeros", "metrica": "viajeros",
             "fixed": {"grano": "trimestral", "segmento": "Total"}, "cmp": "quarter",
             "year": "latest", "unidad": "viajeros", "format": "int"},
        ],
        "charts": [
            {"id": "tur-viajeros", "type": "line",
             "title": "Viajeros por tipo de residencia",
             "descr": "Viajeros hospedados en Salta, según residentes y no residentes en el país."
                      " En 2020, del segundo trimestre en adelante, el INDEC no publica la apertura por residencia (en abril y mayo no hubo encuesta): la línea pasa del primer trimestre de 2020 al de 2021.",
             "x": "trimestre", "seriesBy": "segmento", "metrica": "viajeros",
             "fixed": {"grano": "trimestral"}, "seriesExclude": ["Total"],
             "controls": [
                 {"kind": "freq", "label": "Frecuencia", "default": "trimestral", "options": [
                     {"value": "trimestral", "label": "Trimestral", "x": "trimestre", "grano": "trimestral"},
                     {"value": "mensual", "label": "Mensual", "x": "mes", "grano": "mensual"},
                     {"value": "anual", "label": "Anual", "x": "anio", "grano": "anual"}]},
             ],
             "unidad": "viajeros"},
            {"id": "tur-ocupacion", "type": "line",
             "title": "Ocupación de habitaciones",
             "descr": "Porcentaje de habitaciones ocupadas sobre las disponibles.",
             "x": "trimestre", "seriesBy": None, "metrica": "ocupacion_hab",
             "fixed": {"grano": "trimestral", "segmento": "Total"},
             "controls": [
                 {"kind": "freq", "label": "Frecuencia", "default": "trimestral", "options": [
                     {"value": "trimestral", "label": "Trimestral", "x": "trimestre", "grano": "trimestral"},
                     {"value": "mensual", "label": "Mensual", "x": "mes", "grano": "mensual"},
                     {"value": "anual", "label": "Anual", "x": "anio", "grano": "anual"}]},
             ],
             "unidad": "%"},
            {"id": "tur-pernoctaciones", "type": "stacked-area",
             "title": "Pernoctaciones por tipo de residencia",
             "descr": "Noches de alojamiento (pernoctaciones), de residentes y no residentes."
                      " En 2020, del segundo trimestre en adelante, el INDEC no publica la apertura por residencia (en abril y mayo no hubo encuesta): la línea pasa del primer trimestre de 2020 al de 2021.",
             "x": "trimestre", "seriesBy": "segmento", "metrica": "pernoctaciones",
             "fixed": {"grano": "trimestral"}, "seriesExclude": ["Total"], "stack": True,
             "controls": [
                 {"kind": "freq", "label": "Frecuencia", "default": "trimestral", "options": [
                     {"value": "trimestral", "label": "Trimestral", "x": "trimestre", "grano": "trimestral"},
                     {"value": "mensual", "label": "Mensual", "x": "mes", "grano": "mensual"},
                     {"value": "anual", "label": "Anual", "x": "anio", "grano": "anual"}]},
             ],
             "unidad": "noches"},
            {"id": "tur-estadia", "type": "line",
             "title": "Estadía media",
             "descr": "Cantidad promedio de noches por viajero.",
             "x": "trimestre", "seriesBy": None, "metrica": "estadia",
             "fixed": {"grano": "trimestral", "segmento": "Total"},
             "controls": [
                 {"kind": "freq", "label": "Frecuencia", "default": "trimestral", "options": [
                     {"value": "trimestral", "label": "Trimestral", "x": "trimestre", "grano": "trimestral"},
                     {"value": "mensual", "label": "Mensual", "x": "mes", "grano": "mensual"},
                     {"value": "anual", "label": "Anual", "x": "anio", "grano": "anual"}]},
             ],
             "unidad": "noches"},
        ],
    },
    # ======================================================================
    {
        "id": "agricultura",
        "ciiu": "A",
        "area": "agropecuario",
        "eje_pdes": "economico-productivo",
        "title": "Agricultura por departamento",
        "resumen": (
            "Superficie sembrada y cosechada, producción y rendimiento de los principales cultivos "
            "de Salta (soja, maíz, trigo, poroto, maní y otros), por departamento y campaña, según "
            "las estimaciones agrícolas del MAGyP, desde la campaña 2018/19."
        ),
        "resumen_corto": "Superficie, producción y rendimiento de los cultivos, por departamento.",
        "fuente": "Estimaciones Agrícolas — Ministerio de Economía (MAGyP)",
        "fuente_url": "https://datos.magyp.gob.ar/dataset/estimaciones-agricolas",
        "cobertura": "campañas 2018/19–2024/25",
        "keywords": [
            "agricultura", "agropecuario", "cultivos", "soja", "maíz", "trigo", "poroto", "maní",
            "sorgo", "girasol", "cebada", "siembra", "cosecha", "superficie", "producción",
            "rendimiento", "campaña", "granos", "MAGyP",
        ],
        "tags": ["actividad-productividad"],
        "kpis": [
            {"ficha": "I.1", "label": "Producción total", "tabla_label": "Producción agrícola total", "metrica": "produccion_tm",
             "fixed": {"departamento": "Salta"}, "year": "latest", "unidad": "toneladas", "format": "int"},
            {"tipo": "oferta", "ficha": "I.2", "label": "Superficie sembrada", "metrica": "superficie_sembrada_ha",
             "fixed": {"departamento": "Salta"}, "year": "latest", "unidad": "ha", "format": "int"},
        ],
        "charts": [
            {"id": "agri-superficie", "type": "stacked-area",
             "title": "Superficie sembrada por cultivo",
             "descr": "Hectáreas sembradas cada campaña, apiladas por cultivo.",
             "x": "anio", "seriesBy": "cultivo", "metrica": "superficie_sembrada_ha",
             "fixed": {"departamento": "Salta"}, "stack": True, "geoDim": "departamento",
             "controls": [
                 {"dim": "departamento", "label": "Departamento", "kind": "select",
                  "all": True, "allValue": "Salta", "allLabel": "Salta (provincia)"},
             ],
             "unidad": "ha"},
            {"id": "agri-produccion-depto", "type": "barh",
             "title": "Producción por departamento",
             "descr": "Ranking de departamentos por toneladas producidas, para la campaña y el cultivo seleccionados.",
             "x": "departamento", "seriesBy": None, "metrica": "produccion_tm", "fixed": {},
             "controls": [
                 {"dim": "anio", "label": "Campaña", "kind": "year"},
                 {"dim": "cultivo", "label": "Cultivo", "kind": "select", "all": True},
             ],
             "sort": "desc", "unidad": "toneladas"},
            {"id": "agri-rendimiento", "type": "line",
             "title": "Rendimiento por cultivo",
             "descr": "Kilogramos por hectárea cosechada, según el cultivo.",
             "x": "anio", "seriesBy": None, "metrica": "rendimiento_kgxha",
             "fixed": {"departamento": "Salta", "cultivo": "Soja"}, "geoDim": "departamento",
             "controls": [
                 {"dim": "cultivo", "label": "Cultivo", "kind": "select", "default": "Soja"},
                 {"dim": "departamento", "label": "Departamento", "kind": "select",
                  "all": True, "allValue": "Salta", "allLabel": "Salta (provincia)"},
             ],
             "unidad": "kg/ha"},
        ],
    },
    # ======================================================================
    {
        "id": "gobierno",
        "area": "fiscal",
        "eje_pdes": "economico-productivo",
        "title": "Finanzas públicas provinciales",
        "resumen": (
            "Ejecución del gasto público de la Provincia de Salta: composición por objeto del gasto "
            "(personal, bienes, servicios, transferencias, deuda), por finalidad y función, y las "
            "transferencias corrientes y de capital, en pesos corrientes y constantes de {base_largo}, 2021–2025. "
            "Además, el peso del gasto en personal y de la inversión real directa en el gasto primario, "
            "y de los recursos tributarios propios en los ingresos totales, frente al NOA y al total de "
            "provincias, 2015–2025."
        ),
        "resumen_corto": "Ejecución del gasto provincial, gasto en personal, inversión real directa y recursos propios.",
        "fuente": "Ejecución presupuestaria — Ministerio de Economía de Salta",
        "fuente_url": "https://presupuesto.salta.gob.ar/",
        "cobertura": "2015–2025",
        "keywords": [
            "gasto público", "presupuesto", "ejecución presupuestaria", "finanzas públicas",
            "objeto del gasto", "personal", "bienes de uso", "transferencias", "servicio de la deuda",
            "finalidad", "función", "gasto social", "obra pública", "coparticipación", "erogaciones",
            "gasto en personal", "inversión real directa", "gasto primario", "recursos propios",
            "autonomía fiscal", "recaudación provincial", "AIF",
        ],
        "tags": ["inversion-financiamiento"],
        "kpis": [
            {"tipo": "oferta", "ficha": "III.5", "label": "Gasto ejecutado total (pesos constantes, {base})", "metrica": "gasto_real",
             "fixed": {"clasificador": "objeto", "nivel": "total"}, "year": "latest",
             "unidad": "pesos", "format": "int"},
            {"tipo": "oferta", "ficha": "III.6", "label": "Gasto en personal (pesos constantes, {base})", "metrica": "gasto_real",
             "fixed": {"clasificador": "objeto", "partida": "Gastos en personal"}, "year": "latest",
             "unidad": "pesos", "format": "int"},
            {"tipo": "oferta", "label": "Gasto en personal (% del gasto primario)", "metrica": "pct_aif",
             "tabla_nota": "Esquema AIF (DNAP). Gasto primario = gastos totales − intereses de la deuda. La variación va en puntos porcentuales.",
             "fixed": {"clasificador": "aif", "nivel": "Salta", "partida": "Gasto en personal / gasto primario"},
             "grafico": "gob-personal-primario",
             "year": "latest", "unidad": "%", "format": "int", "display": "nivel", "sentido": "menor_mejor",
             "meta_2030": 50,
             "meta_2030_nota": "Meta del PDES 2018: menos del 50 % del gasto primario. La "
                               "actualización 2024 no incluye este indicador."},
            {"tipo": "oferta", "label": "Inversión real directa (% del gasto primario)", "metrica": "pct_aif",
             "tabla_nota": "Esquema AIF (DNAP): obra pública y bienes de capital. La variación va en puntos porcentuales.",
             "fixed": {"clasificador": "aif", "nivel": "Salta", "partida": "Inversión real directa / gasto primario"},
             "grafico": "gob-ird-primario",
             "year": "latest", "unidad": "%", "format": "int", "display": "nivel", "sentido": "mayor_mejor",
             "meta_2030": 20,
             "meta_2030_nota": "Meta del PDES 2018: más del 20 % del gasto primario. La "
                               "actualización 2024 incluye el indicador pero no fija su meta."},
            {"label": "Recursos tributarios propios (% de ingresos totales)", "metrica": "pct_aif",
             "tabla_nota": "Esquema AIF (DNAP). Grado de autonomía fiscal: recaudación provincial sobre ingresos totales. La variación va en puntos porcentuales.",
             "fixed": {"clasificador": "aif", "nivel": "Salta", "partida": "Recursos tributarios propios / ingresos totales"},
             "grafico": "gob-recursos-propios",
             "year": "latest", "unidad": "%", "format": "int", "display": "nivel", "sentido": "mayor_mejor"},
        ],
        "charts": [
            {"id": "gob-objeto", "type": "stacked-bar",
             "title": "Composición del gasto por objeto",
             "descr": "Distribución del gasto ejecutado según el objeto (personal, bienes, servicios, transferencias, deuda).",
             "x": "anio", "seriesBy": "partida", "metrica": "gasto_real",
             "fixed": {"clasificador": "objeto", "nivel": "principal"}, "stack": True,
             "controls": [
                 {"kind": "mode", "label": "Valores", "default": "real", "options": [
                     {"value": "corriente", "label": "Corrientes", "metric": "gasto_corr"},
                     {"value": "real", "label": "Constantes ({base})", "metric": "gasto_real"},
                     {"value": "pct", "label": "% del total", "metric": "gasto_corr", "percent": True, "unidad": "%"}]},
             ],
             "unidad": "pesos"},
            {"id": "gob-finalidad", "type": "barh",
             "title": "Gasto por finalidad",
             "descr": "Ranking de finalidades del gasto ejecutado, para el año seleccionado.",
             "x": "partida", "seriesBy": None, "metrica": "gasto_real",
             "fixed": {"clasificador": "finalidad"},
             "controls": [
                 {"dim": "anio", "label": "Año", "kind": "year"},
                 {"kind": "mode", "label": "Valores", "default": "real", "options": [
                     {"value": "corriente", "label": "Corrientes", "metric": "gasto_corr"},
                     {"value": "real", "label": "Constantes ({base})", "metric": "gasto_real"}]},
             ],
             "sort": "desc", "unidad": "pesos"},
            {"id": "gob-transferencias", "type": "stacked-bar",
             "title": "Transferencias: corrientes y de capital",
             "descr": "Transferencias ejecutadas, separadas en corrientes y de capital.",
             "x": "anio", "seriesBy": "partida", "metrica": "gasto_real",
             "fixed": {"clasificador": "transferencia"}, "stack": True,
             "controls": [
                 {"kind": "mode", "label": "Valores", "default": "real", "options": [
                     {"value": "corriente", "label": "Corrientes", "metric": "gasto_corr"},
                     {"value": "real", "label": "Constantes ({base})", "metric": "gasto_real"},
                     {"value": "pct", "label": "% del total", "metric": "gasto_corr", "percent": True, "unidad": "%"}]},
             ],
             "unidad": "pesos"},
            {"id": "gob-personal-primario", "type": "line",
             "title": "Gasto en personal sobre gasto primario",
             "descr": "Porcentaje del gasto primario (sin intereses de la deuda) destinado a salarios del sector público. Salta frente al NOA y al total de provincias.",
             "x": "anio", "seriesBy": "nivel", "metrica": "pct_aif",
             "fixed": {"clasificador": "aif", "partida": "Gasto en personal / gasto primario"},
             "controls": [], "unidad": "%",
             "fuente": "Esquema Ahorro-Inversión-Financiamiento provincial — DNAP, Ministerio de Economía de la Nación",
             "fuente_url": "https://www.argentina.gob.ar/economia/sechacienda/coordinacion-fiscal-provincial/ejecucion-presupuestaria-provincial/ejecuciones"},
            {"id": "gob-ird-primario", "type": "line",
             "title": "Inversión real directa sobre gasto primario",
             "descr": "Porcentaje del gasto primario destinado a obra pública y bienes de capital (inversión real directa). Salta frente al NOA y al total de provincias.",
             "x": "anio", "seriesBy": "nivel", "metrica": "pct_aif",
             "fixed": {"clasificador": "aif", "partida": "Inversión real directa / gasto primario"},
             "controls": [], "unidad": "%",
             "fuente": "Esquema Ahorro-Inversión-Financiamiento provincial — DNAP, Ministerio de Economía de la Nación",
             "fuente_url": "https://www.argentina.gob.ar/economia/sechacienda/coordinacion-fiscal-provincial/ejecucion-presupuestaria-provincial/ejecuciones"},
            {"id": "gob-recursos-propios", "type": "line",
             "title": "Recursos tributarios propios sobre ingresos totales",
             "descr": "Grado de autonomía fiscal: recaudación de impuestos provinciales sobre el total de ingresos de la provincia. Salta frente al NOA y al total de provincias.",
             "x": "anio", "seriesBy": "nivel", "metrica": "pct_aif",
             "fixed": {"clasificador": "aif", "partida": "Recursos tributarios propios / ingresos totales"},
             "controls": [], "unidad": "%",
             "fuente": "Esquema Ahorro-Inversión-Financiamiento provincial — DNAP, Ministerio de Economía de la Nación",
             "fuente_url": "https://www.argentina.gob.ar/economia/sechacienda/coordinacion-fiscal-provincial/ejecucion-presupuestaria-provincial/ejecuciones"},
        ],
    },
    # ======================================================================
    {
        "id": "resultado-fiscal",
        "area": "fiscal",
        "eje_pdes": "economico-productivo",
        "title": "Resultado fiscal provincial",
        "resumen": (
            "Resultado fiscal de la Provincia de Salta según el Esquema Ahorro-Inversión-"
            "Financiamiento: ingresos totales, gastos totales y el resultado financiero "
            "(superávit o déficit devengado), con el resultado primario (antes de intereses de la "
            "deuda), mensual desde 2021, en pesos corrientes y constantes de {base_largo}."
        ),
        "resumen_corto": "Ingresos, gastos y resultado financiero de la provincia, mensual.",
        "fuente": "Esquema Ahorro-Inversión-Financiamiento — Presupuesto de la Provincia de Salta",
        "fuente_url": "https://presupuesto.salta.gob.ar/esquema-ahorro-inversion/",
        "cobertura": "2021–2026",
        "keywords": [
            "resultado fiscal", "superávit", "déficit", "resultado financiero", "resultado primario",
            "ahorro inversión financiamiento", "esquema AIF", "ingresos", "recursos", "gastos",
            "erogaciones", "intereses de la deuda", "servicio de la deuda", "finanzas públicas",
            "ejecución", "devengado", "cuentas públicas", "equilibrio fiscal",
        ],
        "tags": ["inversion-financiamiento"],
        "kpis": [
            {"ficha": "III.1", "label": "Ingresos totales (pesos constantes, {base})", "metrica": "monto_real",
             "fixed": {"grano": "acumulado", "concepto": "Ingresos totales"}, "year": "latest",
             "unidad": "pesos", "format": "int"},
            {"tipo": "oferta", "ficha": "III.2", "label": "Gastos totales (pesos constantes, {base})", "metrica": "monto_real",
             "fixed": {"grano": "acumulado", "concepto": "Gastos totales"}, "year": "latest",
             "unidad": "pesos", "format": "int"},
            {"ficha": "III.3", "label": "Resultado financiero (% del gasto primario)",
             "tabla_label": "Resultado financiero, en % del gasto primario",
             "tabla_nota": "Gasto primario = gastos totales − intereses de la deuda. La variación va en puntos porcentuales, no en %: es un cociente. En el acumulado, la comparación válida es contra el mismo mes del año anterior.",
             "metrica": "pct_gprim",
             "fixed": {"grano": "acumulado", "concepto": "Resultado financiero"}, "year": "latest",
             "unidad": "%", "format": "int", "display": "nivel"},
            {"ficha": "III.4", "label": "Resultado primario (% del gasto primario)",
             "tabla_label": "Resultado primario, en % del gasto primario",
             "tabla_nota": "Excluye los intereses de la deuda de ambos lados del cociente. La variación va en puntos porcentuales.",
             "metrica": "pct_gprim",
             "fixed": {"grano": "acumulado", "concepto": "Resultado primario"}, "year": "latest",
             "unidad": "%", "format": "int", "display": "nivel"},
        ],
        "charts": [
            {"id": "fisc-resultado", "type": "line",
             "title": "Resultado financiero (superávit / déficit)",
             "descr": "Resultado financiero devengado (ingresos totales menos gastos totales). Por "
                      "encima de cero hay superávit; por debajo, déficit. El informe de diciembre "
                      "es el cierre anual del ejercicio.",
             "x": "periodo", "seriesBy": None, "metrica": "monto_real",
             "fixed": {"concepto": "Resultado financiero"},
             "controls": [
                 {"kind": "freq", "label": "Vista", "default": "acumulado", "options": [
                     {"value": "acumulado", "label": "Acumulado (año en curso)", "x": "periodo", "grano": "acumulado"},
                     {"value": "mensual", "label": "Mensual", "x": "periodo", "grano": "mensual"}]},
                 {"kind": "mode", "label": "Valores", "default": "real", "options": [
                     {"value": "corriente", "label": "Corrientes", "metric": "monto_corr"},
                     {"value": "real", "label": "Constantes ({base})", "metric": "monto_real"}]},
             ],
             "unidad": "pesos"},
            {"id": "fisc-resultado-pct", "type": "line",
             "title": "Resultado fiscal en % del gasto primario",
             "descr": "Los resultados financiero y primario medidos contra el gasto primario "
                      "(gastos totales menos intereses de la deuda). Al ser un cociente no lo afecta "
                      "la inflación ni el tamaño nominal del presupuesto, así que los años se comparan "
                      "directamente. Por encima de cero hay superávit. En la vista acumulada los meses "
                      "no son comparables entre sí —enero arranca alto y el ratio baja al avanzar el "
                      "año—: hay que comparar cada mes con el mismo mes de otro año.",
             "x": "periodo", "seriesBy": "concepto", "metrica": "pct_gprim", "fixed": {},
             "controls": [
                 {"kind": "freq", "label": "Vista", "default": "acumulado", "options": [
                     {"value": "acumulado", "label": "Acumulado (año en curso)", "x": "periodo", "grano": "acumulado"},
                     {"value": "mensual", "label": "Mensual", "x": "periodo", "grano": "mensual"}]},
             ],
             "unidad": "% del gasto primario"},
            {"id": "fisc-ing-gasto", "type": "line",
             "title": "Ingresos y gastos totales",
             "descr": "Ingresos totales y gastos totales de la ejecución provincial consolidada. La "
                      "brecha entre ambos es el resultado financiero.",
             "x": "periodo", "seriesBy": "concepto", "metrica": "monto_real", "fixed": {},
             "seriesExclude": ["Resultado financiero", "Resultado primario", "Intereses de la deuda",
                               "Gasto primario"],
             "controls": [
                 {"kind": "freq", "label": "Vista", "default": "acumulado", "options": [
                     {"value": "acumulado", "label": "Acumulado (año en curso)", "x": "periodo", "grano": "acumulado"},
                     {"value": "mensual", "label": "Mensual", "x": "periodo", "grano": "mensual"}]},
                 {"kind": "mode", "label": "Valores", "default": "real", "options": [
                     {"value": "corriente", "label": "Corrientes", "metric": "monto_corr"},
                     {"value": "real", "label": "Constantes ({base})", "metric": "monto_real"}]},
             ],
             "unidad": "pesos"},
            {"id": "fisc-primario", "type": "line",
             "title": "Resultado primario y financiero",
             "descr": "Resultado primario (antes de pagar intereses de la deuda) y resultado "
                      "financiero (después). La diferencia entre ambos es el peso de los intereses. "
                      "El resultado primario es un cálculo propio.",
             "x": "periodo", "seriesBy": "concepto", "metrica": "monto_real", "fixed": {},
             "seriesExclude": ["Ingresos totales", "Gastos totales", "Intereses de la deuda",
                               "Gasto primario"],
             "controls": [
                 {"kind": "freq", "label": "Vista", "default": "acumulado", "options": [
                     {"value": "acumulado", "label": "Acumulado (año en curso)", "x": "periodo", "grano": "acumulado"},
                     {"value": "mensual", "label": "Mensual", "x": "periodo", "grano": "mensual"}]},
                 {"kind": "mode", "label": "Valores", "default": "real", "options": [
                     {"value": "corriente", "label": "Corrientes", "metric": "monto_corr"},
                     {"value": "real", "label": "Constantes ({base})", "metric": "monto_real"}]},
             ],
             "unidad": "pesos"},
        ],
    },
    # ======================================================================
    {
        "id": "recaudacion",
        "area": "fiscal",
        "eje_pdes": "economico-productivo",
        "title": "Recaudación de Ingresos Brutos (Convenio Multilateral)",
        "resumen": (
            "Recaudación del Impuesto a las Actividades Económicas (Ingresos Brutos) de Salta bajo "
            "el régimen de Convenio Multilateral, abierta por sector de actividad, mensual desde "
            "2021, en pesos corrientes y constantes de {base_largo}. No incluye a los contribuyentes locales."
        ),
        "resumen_corto": "Ingresos Brutos (Convenio Multilateral) por sector de actividad.",
        "fuente": "Dirección General de Rentas — Ministerio de Economía de Salta",
        "fuente_url": "https://www.dgrsalta.gov.ar/",
        "cobertura": "2021–2026",
        "keywords": [
            "recaudación", "ingresos brutos", "actividades económicas", "convenio multilateral",
            "impuestos", "tributos", "tributario", "DGR", "rentas", "recursos tributarios",
            "sector", "rama de actividad", "comercio", "industria", "minería", "construcción",
            "presión tributaria", "impuesto provincial",
        ],
        "tags": ["inversion-financiamiento", "actividad-productividad"],
        "kpis": [
            {"ficha": "III.7", "label": "Recaudación de Ingresos Brutos (pesos constantes, {base})", "metrica": "recaud_real",
             "fixed": {}, "year": "latest", "unidad": "pesos", "format": "int"},
            {"ficha": "III.8", "label": "Industria manufacturera (pesos constantes, {base})", "ciiu": "C",
             "tabla_label": "Recaudación de la industria manufacturera (pesos constantes)", "metrica": "recaud_real",
             "fixed": {"sector": "Industria manufacturera"}, "year": "latest",
             "unidad": "pesos", "format": "int"},
        ],
        "charts": [
            {"id": "rec-total", "type": "line",
             "title": "Recaudación total en el tiempo",
             "descr": "Recaudación del Impuesto a las Actividades Económicas (Convenio Multilateral), "
                      "sumando todos los sectores.",
             "x": "trimestre", "seriesBy": None, "metrica": "recaud_real", "fixed": {},
             "controls": [
                 {"kind": "freq", "label": "Frecuencia", "default": "trimestral", "options": [
                     {"value": "trimestral", "label": "Trimestral", "x": "trimestre", "grano": "trimestral"},
                     {"value": "mensual", "label": "Mensual", "x": "periodo", "grano": "mensual"},
                     {"value": "anual", "label": "Anual", "x": "anio", "grano": "anual"}]},
                 {"kind": "mode", "label": "Valores", "default": "real", "options": [
                     {"value": "corriente", "label": "Corrientes", "metric": "recaud_corr"},
                     {"value": "real", "label": "Constantes ({base})", "metric": "recaud_real"}]},
             ],
             "unidad": "pesos"},
            {"id": "rec-sector", "type": "stacked-area",
             "title": "Recaudación por sector de actividad",
             "descr": "Composición de la recaudación según el sector de actividad (clasificación CIIU).",
             "x": "trimestre", "seriesBy": "sector", "metrica": "recaud_real", "fixed": {}, "stack": True,
             "controls": [
                 {"kind": "freq", "label": "Frecuencia", "default": "trimestral", "options": [
                     {"value": "trimestral", "label": "Trimestral", "x": "trimestre", "grano": "trimestral"},
                     {"value": "anual", "label": "Anual", "x": "anio", "grano": "anual"}]},
                 {"kind": "mode", "label": "Valores", "default": "real", "options": [
                     {"value": "corriente", "label": "Corrientes", "metric": "recaud_corr"},
                     {"value": "real", "label": "Constantes ({base})", "metric": "recaud_real"},
                     {"value": "pct", "label": "% del total", "metric": "recaud_corr", "percent": True, "unidad": "%"}]},
             ],
             "unidad": "pesos"},
            {"id": "rec-ranking", "type": "barh",
             "title": "Recaudación por sector (ranking)",
             "descr": "Sectores ordenados por recaudación en el año seleccionado.",
             "x": "sector", "seriesBy": None, "metrica": "recaud_real", "fixed": {"grano": "anual"},
             "controls": [
                 {"dim": "anio", "label": "Año", "kind": "year"},
                 {"kind": "mode", "label": "Valores", "default": "real", "options": [
                     {"value": "corriente", "label": "Corrientes", "metric": "recaud_corr"},
                     {"value": "real", "label": "Constantes ({base})", "metric": "recaud_real"}]},
             ],
             "sort": "desc", "unidad": "pesos"},
        ],
    },
    # ======================================================================
    {
        "id": "ganaderia",
        "ciiu": "A",
        "area": "agropecuario",
        "eje_pdes": "economico-productivo",
        "title": "Ganadería bovina",
        "resumen": (
            "Existencias de ganado bovino en Salta al 31 de diciembre de cada año, por departamento "
            "y categoría de hacienda (vacas, novillos, terneros, toros y otras), según el MAGyP, "
            "desde 2012."
        ),
        "resumen_corto": "Stock bovino por departamento y categoría de hacienda.",
        "fuente": "Existencias bovinas (SENASA) — Ministerio de Economía (MAGyP)",
        "fuente_url": "https://datos.magyp.gob.ar/dataset/senasa-existencias-bovinas",
        "cobertura": "2012–2025",
        "keywords": [
            "ganadería", "bovinos", "vacas", "novillos", "terneros", "vaquillonas", "toros",
            "hacienda", "stock", "rodeo", "cabezas", "SENASA", "cría", "invernada", "carne",
        ],
        "tags": ["actividad-productividad"],
        "kpis": [
            {"ficha": "I.4", "label": "Stock bovino total", "metrica": "stock_bovino",
             "fixed": {"categoria": "Total", "departamento": "Salta"}, "year": "latest",
             "unidad": "cabezas", "format": "int",
             "meta_2030": 2000000},
            {"ficha": "I.5", "label": "Vacas", "tabla_label": "Stock de vacas", "metrica": "stock_bovino",
             "fixed": {"categoria": "Vacas", "departamento": "Salta"}, "year": "latest",
             "unidad": "cabezas", "format": "int"},
        ],
        "charts": [
            {"id": "gan-stock", "type": "line",
             "title": "Stock bovino en el tiempo",
             "descr": "Existencias totales de ganado bovino al cierre de cada año.",
             "x": "anio", "seriesBy": None, "metrica": "stock_bovino",
             "fixed": {"categoria": "Total", "departamento": "Salta"}, "geoDim": "departamento",
             "controls": [
                 {"dim": "departamento", "label": "Departamento", "kind": "select",
                  "all": True, "allValue": "Salta", "allLabel": "Salta (provincia)"},
             ],
             "unidad": "cabezas"},
            {"id": "gan-categoria", "type": "stacked-area",
             "title": "Composición del rodeo por categoría",
             "descr": "Cabezas por categoría de hacienda, apiladas.",
             "x": "anio", "seriesBy": "categoria", "metrica": "stock_bovino",
             "fixed": {"departamento": "Salta"}, "seriesExclude": ["Total"], "stack": True,
             "geoDim": "departamento",
             "controls": [
                 {"dim": "departamento", "label": "Departamento", "kind": "select",
                  "all": True, "allValue": "Salta", "allLabel": "Salta (provincia)"},
             ],
             "unidad": "cabezas"},
            {"id": "gan-depto", "type": "barh",
             "title": "Stock bovino por departamento",
             "descr": "Ranking de departamentos por existencias bovinas, para el año seleccionado.",
             "x": "departamento", "seriesBy": None, "metrica": "stock_bovino",
             "fixed": {"categoria": "Total"},
             "controls": [{"dim": "anio", "label": "Año", "kind": "year"}],
             "sort": "desc", "unidad": "cabezas"},
        ],
    },
    # ======================================================================
    # Producto Bruto Geográfico: VAB por rama a precios de 2004 (documento PBG del CESS).
    # Datos: adapters.pbg(). Las participaciones son las calculadas sobre el VAB por rama.
    {
        "id": "pbg",
        "area": "economico",
        "eje_pdes": "economico-productivo",
        "title": "Producto Bruto Geográfico (estructura productiva)",
        "resumen": (
            "Valor Agregado Bruto de Salta por rama de actividad, a precios constantes de 2004, "
            "y el peso de cada rama y de los sectores primario, secundario y terciario, de 2004 "
            "a 2023, según el Producto Bruto Geográfico del CESS. En 2023 minas y canteras "
            "aportó el 8,0 % del VAB y la industria y el comercio juntos, el 26,4 %."
        ),
        "resumen_corto": "VAB por rama a precios de 2004 y participación de cada rama, 2004-2023.",
        "advertencia": (
            "Las participaciones se miden sobre el VAB a precios de 2004 (volumen), como en el "
            "documento: con precios corrientes los pesos serían otros. No hay apertura por "
            "departamento. El total es la suma de las ramas; el documento publica en algunos "
            "años totales y participaciones que no cierran con ella."
        ),
        "fuente": "CESS — Producto Bruto Geográfico de la Provincia de Salta (2004-2023)",
        "fuente_url": "",
        "cobertura": "2004–2023",
        "keywords": [
            "PBG", "PBI", "producto bruto geográfico", "producto bruto", "valor agregado",
            "VAB", "estructura productiva", "ramas de actividad", "sectores", "minería",
            "minas y canteras", "industria", "industria manufacturera", "comercio",
            "agricultura", "servicios", "precios constantes", "crecimiento",
        ],
        "tags": ["actividad-productividad"],
        "kpis": [
            {"label": "VAB de minas y canteras",
             "tabla_label": "VAB de minas y canteras",
             "tabla_nota": ("Valor agregado de la rama a precios constantes de 2004, que permiten "
                            "comparar años: mide volumen, no valor corriente."),
             "metrica": "vab_const", "ciiu": "B",
             "fixed": {"actividad": "Explotación de minas y canteras"},
             "year": "latest", "unidad": "millones de $ de 2004", "format": "int",
             "sentido": "mayor_mejor", "frecuencia": "Anual", "geo": "Provincia",
             "grafico": "pbg-evolucion"},
            {"label": "Participación de minas y canteras en el VAB",
             "tabla_label": "Participación de minas y canteras en el VAB",
             "metrica": "part_pct", "ciiu": "B",
             "fixed": {"actividad": "Explotación de minas y canteras"},
             "year": "latest", "unidad": "% del VAB", "format": "dec1",
             "display": "nivel", "frecuencia": "Anual", "geo": "Provincia",
             "grafico": "pbg-ramas"},
            {"label": "Participación de industria y comercio en el VAB",
             "tabla_label": "Participación de industria y comercio en el VAB",
             "tabla_nota": "Industria manufacturera (13,3 % en 2023) más comercio (13,1 %).",
             "metrica": "part_pct",
             "fixed": {"actividad": "Industria manufacturera y comercio"},
             "year": "latest", "unidad": "% del VAB", "format": "dec1",
             "display": "nivel", "frecuencia": "Anual", "geo": "Provincia",
             "grafico": "pbg-evolucion"},
        ],
        "charts": [
            {"id": "pbg-ramas", "type": "barh",
             "title": "Participación de cada rama en el VAB",
             "descr": ("Peso de cada rama de actividad en el Valor Agregado Bruto de Salta en el "
                       "año elegido, a precios de 2004."),
             "x": "actividad", "seriesBy": None, "metrica": "part_pct",
             "fixed": {"nivel": "Rama"},
             "controls": [{"dim": "anio", "label": "Año", "kind": "year"}],
             "sort": "desc", "unidad": "% del VAB"},
            {"id": "pbg-evolucion", "type": "line",
             "title": "Evolución de una rama, 2004-2023",
             "descr": ("VAB a precios de 2004 o participación en el VAB total de la rama, el "
                       "agregado de industria y comercio o el sector elegido. Minas y canteras "
                       "cayó de 13,5 % del VAB en 2004 a 4,3 % en 2017 y se recuperó a 8,0 % en "
                       "2023."),
             "x": "anio", "seriesBy": None, "metrica": "vab_const", "fixed": {},
             "controls": [
                 {"dim": "actividad", "label": "Actividad", "kind": "select",
                  "default": "Explotación de minas y canteras"},
                 {"kind": "mode", "label": "Medida", "default": "vab", "options": [
                     {"value": "vab", "label": "VAB (millones de $ de 2004)",
                      "metric": "vab_const"},
                     {"value": "part", "label": "% del VAB", "metric": "part_pct",
                      "unidad": "% del VAB"}]},
             ],
             "unidad": "millones de $ de 2004"},
            {"id": "pbg-sectores", "type": "stacked-area",
             "title": "VAB por sector, 2004-2023",
             "descr": ("Primario: agro y minas. Secundario: industria, electricidad, gas y agua, y "
                       "construcción. Terciario: comercio y servicios."),
             "x": "anio", "seriesBy": "actividad", "metrica": "part_pct",
             "fixed": {"nivel": "Sector"}, "stack": True,
             "controls": [
                 {"kind": "mode", "label": "Medida", "default": "part", "options": [
                     {"value": "part", "label": "% del VAB", "metric": "part_pct"},
                     {"value": "vab", "label": "VAB (millones de $ de 2004)",
                      "metric": "vab_const", "unidad": "millones de $ de 2004"}]},
             ],
             "unidad": "% del VAB"},
        ],
    },
    # ======================================================================
    {
        "id": "mineria",
        "ciiu": "B",
        "area": "mineria",
        "eje_pdes": "economico-productivo",
        "title": "Minería",
        "resumen": (
            "Empleo minero registrado en Salta por rubro (litio, metalíferos, no metalíferos, rocas "
            "de aplicación, servicios) y género, desde 2007; producción minera declarada por "
            "sustancia, 2016–2025; exportaciones mineras por grupo y rubro, en dólares FOB, "
            "2019–2025; y el aporte tributario del sector minero a nivel nacional, por empresa e "
            "impuesto, 2019–2023."
        ),
        "resumen_corto": "Empleo, producción y exportaciones mineras de Salta, y aporte tributario del sector.",
        "fuente": "Empleo: Ministerio de Economía de la Nación. Producción y exportaciones: Secretaría de Minería y "
                  "Energía de Salta (datos abiertos). Recaudación: Secretaría de Minería de la Nación",
        "fuente_url": "https://datospublicos.salta.gob.ar/dataset/produccion-minera-segun-sustancias-salta-2016-2025",
        # Pie con un enlace por fuente: el tablero combina tres organismos.
        "fuente_links": [
            ("Empleo (Ministerio de Economía de la Nación)", "https://www.mecon.gob.ar/dataset/Empleo-rubro-genero-prov.csv"),
            ("Producción minera (portal de datos abiertos de Salta)", "https://datospublicos.salta.gob.ar/dataset/produccion-minera-segun-sustancias-salta-2016-2025"),
            ("Exportaciones mineras (portal de datos abiertos de Salta)", "https://datospublicos.salta.gob.ar/dataset/exportaciones-mineras-grupo-rubro-salta-2019-2026"),
            ("Recaudación (Secretaría de Minería de la Nación)", "https://www.argentina.gob.ar/economia/mineria"),
        ],
        "cobertura": "2007–2026",
        "keywords": [
            "minería", "litio", "metalíferos", "no metalíferos", "rocas de aplicación", "empleo minero",
            "puestos", "regalías", "recaudación", "impuestos", "canon", "exportación", "salares",
            "puna", "género", "servicios mineros", "producción minera", "boratos", "oro", "plata",
            "doré", "cobre", "carbonato de litio", "cloruro de litio", "hidróxido de litio",
            "perlita", "áridos", "Lindero", "exportaciones mineras", "dólares FOB",
        ],
        "tags": ["empleo-capacidades", "inversion-financiamiento", "actividad-productividad",
                 "innovacion-mercados"],
        "kpis": [
            {"ficha": "II.3", "label": "Empleo minero (Salta)", "tabla_label": "Empleo minero", "metrica": "empleo_min",
             "fixed": {"grano": "trimestral", "genero": "Total", "rubro": "Total"},
             "cmp": "quarter", "year": "latest", "unidad": "puestos", "format": "int",
             # Actualización 2024 del PDES (cuadro 125): «incremento mínimo de 5 % anual en los puestos
             # de trabajo de la actividad minera». La tasa se lleva a 2030 desde el promedio de 2024
             # (6.022 puestos × 1,05^6; serie revisada, descargada el 23-12-2026). El PDES 2018 partía de 735 puestos (2016) y sólo contaba
             # extracción; esta serie suma servicios mineros, pero la tasa se aplica a la misma serie.
             "meta_2030": 8070,
             "meta_2030_nota": "La actualización 2024 del PDES fija un crecimiento mínimo del 5 % "
                               "anual; la meta lleva esa tasa a 2030 desde el promedio de 2024 "
                               "(6.022 puestos)."},
            {"ficha": "III.9", "label": "Recaudación del sector (USD, nacional)",
             "tabla_label": "Recaudación del sector minero", "subeje": "Inversión y financiamiento",
             "tabla_nota": "Dato nacional del sector, no atribuible a Salta.",
             "metrica": "recaud_usd",
             "fixed": {}, "year": "latest", "unidad": "millones US$", "format": "int"},
            {"label": "Exportaciones mineras (Salta)", "tabla_label": "Exportaciones mineras",
             "subeje": "Innovación y mercados", "grafico": "min-expo-grupo",
             "tabla_nota": "Millones de dólares FOB corrientes, fuente provincial. Incluye el oro, "
                           "que el INDEC oculta por secreto estadístico. Cifras provisorias desde 2024.",
             "metrica": "expo_min", "fixed": {"grano": "anual"}, "year": "latest",
             "unidad": "millones US$", "format": "int"},
            {"label": "Exportaciones de litio", "subeje": "Innovación y mercados",
             "grafico": "min-expo-rubro",
             "tabla_nota": "Millones de dólares FOB corrientes. Cifras provisorias desde 2024.",
             "metrica": "expo_min", "fixed": {"grano": "anual", "rubro_min": "Litio"}, "year": "latest",
             "unidad": "millones US$", "format": "int"},
            {"label": "Producción de boratos", "subeje": "Actividad y productividad",
             "grafico": "min-prod-nometal",
             "tabla_nota": "Producción declarada al canon minero provincial.",
             "metrica": "prod_tn", "fixed": {"grano": "anual", "sustancia": "Boratos"}, "year": "latest",
             "unidad": "toneladas", "format": "int"},
        ],
        "charts": [
            {"id": "min-empleo-rubro", "type": "stacked-area",
             "title": "Empleo minero por rubro",
             "descr": "Puestos de trabajo registrados en minería, según el rubro.",
             "x": "trimestre", "seriesBy": "rubro", "metrica": "empleo_min",
             "fixed": {"grano": "trimestral", "genero": "Total"}, "seriesExclude": ["Total"], "stack": True,
             "controls": [
                 {"kind": "freq", "label": "Frecuencia", "default": "trimestral", "options": [
                     {"value": "trimestral", "label": "Trimestral", "x": "trimestre", "grano": "trimestral"},
                     {"value": "anual", "label": "Anual", "x": "anio", "grano": "anual"}]},
             ],
             "unidad": "puestos",
             "fuente": "Ministerio de Economía de la Nación — empleo minero por provincia, rubro y género",
             "fuente_url": "https://www.mecon.gob.ar/dataset/Empleo-rubro-genero-prov.csv"},
            {"id": "min-empleo-genero", "type": "line",
             "title": "Empleo minero por género",
             "descr": "Puestos registrados en minería, por género.",
             "x": "trimestre", "seriesBy": "genero", "metrica": "empleo_min",
             "fixed": {"grano": "trimestral", "rubro": "Total"}, "seriesExclude": ["Total"],
             "controls": [
                 {"kind": "freq", "label": "Frecuencia", "default": "trimestral", "options": [
                     {"value": "trimestral", "label": "Trimestral", "x": "trimestre", "grano": "trimestral"},
                     {"value": "anual", "label": "Anual", "x": "anio", "grano": "anual"}]},
             ],
             "unidad": "puestos",
             "fuente": "Ministerio de Economía de la Nación — empleo minero por provincia, rubro y género",
             "fuente_url": "https://www.mecon.gob.ar/dataset/Empleo-rubro-genero-prov.csv"},
            {"id": "min-recaud-impuesto", "type": "stacked-bar",
             "title": "Aporte tributario del sector por impuesto (nacional)",
             "descr": "Recaudación del sector minero por tipo de impuesto. Dato nacional, no atribuible a Salta.",
             "x": "anio", "seriesBy": "impuesto", "metrica": "recaud_ars", "fixed": {}, "stack": True,
             "controls": [
                 {"kind": "metric", "label": "Moneda", "options": ["recaud_ars", "recaud_usd"]},
             ],
             "unidad": "millones de $",
             "fuente": "Secretaría de Minería de la Nación (aporte tributario del sector, nacional)",
             "fuente_url": "https://www.argentina.gob.ar/economia/mineria"},
            # --- Producción declarada al canon minero: un gráfico por grupo y por unidad, porque
            # no hay total sumable entre sustancias (toneladas, m³, m², onzas, DMT).
            {"id": "min-prod-litio", "type": "line", "huecos": True,
             "title": "Producción de litio declarada, según la forma mineral",
             "descr": "Toneladas declaradas al canon minero, por forma: carbonato, cloruro, hidróxido "
                      "y salmuera. Cuando una planta cambia la forma que declara, una serie se corta "
                      "y empieza otra aunque la actividad siga: ninguna línea sola es «la producción "
                      "de litio de Salta». Un año sin punto es un año sin declaración, no una "
                      "producción nula.",
             "x": "anio", "seriesBy": "sustancia", "metrica": "prod_tn",
             "fixed": {"grano": "anual", "clasificacion": "Litio"},
             "unidad": "toneladas",
             "fuente": "Secretaría de Minería y Energía de Salta, Subprograma Canon y Estadísticas Mineras",
             "fuente_url": "https://datospublicos.salta.gob.ar/dataset/produccion-minera-segun-sustancias-salta-2016-2025"},
            {"id": "min-prod-nometal", "type": "line", "huecos": True,
             "title": "Producción de minerales no metalíferos",
             "descr": "Toneladas declaradas al canon minero, por sustancia. Los boratos son la serie "
                      "más larga y continua. El yeso dejó de declararse después de 2020, y la "
                      "diatomita figura en el catálogo sin ningún dato.",
             "x": "anio", "seriesBy": "sustancia", "metrica": "prod_tn",
             "fixed": {"grano": "anual", "clasificacion": "No metalíferos"},
             "unidad": "toneladas",
             "fuente": "Secretaría de Minería y Energía de Salta, Subprograma Canon y Estadísticas Mineras",
             "fuente_url": "https://datospublicos.salta.gob.ar/dataset/produccion-minera-segun-sustancias-salta-2016-2025"},
            {"id": "min-prod-metal", "type": "line", "huecos": True,
             "title": "Producción de metalíferos",
             "descr": "Doré de oro y plata en onzas troy y concentrado de cobre en toneladas métricas "
                      "secas, cada uno en su unidad. El salto del doré entre 2020 y 2021 es la puesta "
                      "en marcha del proyecto Lindero.",
             "x": "anio", "seriesBy": "sustancia", "metrica": "prod_onzas",
             "fixed": {"grano": "anual", "clasificacion": "Metalíferos"},
             "controls": [
                 {"kind": "metric", "label": "Producto", "options": ["prod_onzas", "prod_dmt"]},
             ],
             "unidad": "onzas troy",
             "fuente": "Secretaría de Minería y Energía de Salta, Subprograma Canon y Estadísticas Mineras",
             "fuente_url": "https://datospublicos.salta.gob.ar/dataset/produccion-minera-segun-sustancias-salta-2016-2025"},
            {"id": "min-prod-rocas", "type": "line", "huecos": True,
             "title": "Producción de rocas de aplicación",
             "descr": "Volumen declarado al canon minero, separado por unidad de medida: áridos, "
                      "caliza y canto rodado en m³, arcilla en toneladas, lajas en m². Caliza y lajas "
                      "dejaron de declararse después de 2020.",
             "x": "anio", "seriesBy": "sustancia", "metrica": "prod_m3",
             "fixed": {"grano": "anual", "clasificacion": "Rocas de aplicación"},
             "controls": [
                 {"kind": "metric", "label": "Unidad", "options": ["prod_m3", "prod_tn", "prod_m2"]},
             ],
             "unidad": "m³",
             "fuente": "Secretaría de Minería y Energía de Salta, Subprograma Canon y Estadísticas Mineras",
             "fuente_url": "https://datospublicos.salta.gob.ar/dataset/produccion-minera-rocas-aplicacion-salta-2016-2025"},
            # --- Exportaciones mineras (fuente provincial; el INDEC oculta el oro por secreto).
            {"id": "min-expo-grupo", "type": "stacked-bar",
             "title": "Exportaciones mineras por grupo, en dólares FOB",
             "descr": "Millones de dólares FOB corrientes, sin deflactar. A diferencia de la base "
                      "del INDEC, esta serie publica todos los años cada producto minero por "
                      "separado, incluido el oro. Las cifras desde 2024 son provisorias. El portal publica "
                      "también el primer trimestre de 2026, que no se grafica para no compararlo con "
                      "años completos.",
             "x": "anio", "seriesBy": "grupo_minero", "metrica": "expo_min",
             "fixed": {"grano": "anual"}, "stack": True,
             "controls": [
                 {"kind": "mode", "label": "Medida", "default": "usd", "options": [
                     {"value": "usd", "label": "Millones US$", "metric": "expo_min"},
                     {"value": "pct", "label": "% del total", "metric": "expo_min", "percent": True, "unidad": "%"}]},
             ],
             "unidad": "millones US$",
             "fuente": "Secretaría de Minería y Energía de Salta (portal de datos abiertos de Salta), en base a DGE e INDEC",
             "fuente_url": "https://datospublicos.salta.gob.ar/dataset/exportaciones-mineras-grupo-rubro-salta-2019-2026"},
            {"id": "min-expo-rubro", "type": "barh",
             "title": "Exportaciones mineras por rubro",
             "descr": "Rubros ordenados por valor exportado en el año elegido, en millones de dólares "
                      "FOB. Un cero es una exportación menor a 50.000 dólares; un rubro que no "
                      "aparece no exportó ese año.",
             "x": "rubro_min", "seriesBy": None, "metrica": "expo_min", "fixed": {"grano": "anual"},
             "controls": [
                 {"dim": "anio", "label": "Año", "kind": "year"},
             ],
             "sort": "desc", "unidad": "millones US$",
             "fuente": "Secretaría de Minería y Energía de Salta (portal de datos abiertos de Salta), en base a DGE e INDEC",
             "fuente_url": "https://datospublicos.salta.gob.ar/dataset/exportaciones-mineras-grupo-rubro-salta-2019-2026"},
        ],
    },
    # ======================================================================
    {
        "id": "financiero",
        "ciiu": "K",
        "area": "financiero",
        "eje_pdes": "economico-productivo",
        "title": "Crédito y depósitos (BCRA)",
        "resumen": (
            "Préstamos y depósitos del sector privado en Salta según el BCRA, por departamento, en "
            "pesos corrientes y constantes de {base_largo}; y la inclusión financiera medida por los puntos de acceso "
            "cada 10.000 adultos, desde 2019. Suma los préstamos al sector agropecuario "
            "(agricultura, ganadería y silvicultura) y su peso en el crédito de la provincia, desde 2000."
        ),
        "resumen_corto": "Préstamos, depósitos e inclusión financiera, por departamento.",
        "fuente": "Banco Central de la República Argentina (BCRA)",
        "fuente_url": "https://www.bcra.gob.ar/",
        "cobertura": "2019–2026",
        "keywords": [
            "crédito", "préstamos", "depósitos", "banco", "bancos", "financiero", "BCRA",
            "sector privado", "inclusión financiera", "puntos de acceso", "cajeros", "sucursales",
            "ahorro", "financiamiento", "crédito agropecuario", "agro", "agricultura", "ganadería",
            "silvicultura", "forestal",
        ],
        "tags": ["inversion-financiamiento"],
        "kpis": [
            {"ficha": "III.12", "label": "Préstamos al sector privado (pesos constantes, {base})", "metrica": "monto_real",
             "fixed": {"grano": "anual", "departamento": "Salta", "operacion": "Préstamos"},
             "year": "latest_complete", "unidad": "pesos", "format": "int"},
            {"ficha": "III.13", "label": "Depósitos del sector privado (pesos constantes, {base})", "metrica": "monto_real",
             "fixed": {"grano": "anual", "departamento": "Salta", "operacion": "Depósitos"},
             "year": "latest_complete", "unidad": "pesos", "format": "int"},
        ],
        "charts": [
            {"id": "fin-prestamos-depositos", "type": "line",
             "title": "Préstamos y depósitos del sector privado",
             "descr": "Saldos de préstamos y depósitos del sector privado (fin de trimestre).",
             "x": "trimestre", "seriesBy": "operacion", "metrica": "monto_real",
             "fixed": {"grano": "trimestral", "departamento": "Salta"}, "seriesExclude": ["PDA"],
             "geoDim": "departamento",
             "controls": [
                 {"dim": "departamento", "label": "Departamento", "kind": "select",
                  "all": True, "allValue": "Salta", "allLabel": "Salta (provincia)"},
                 {"kind": "mode", "label": "Valores", "default": "real", "options": [
                     {"value": "corriente", "label": "Corrientes", "metric": "monto_corr"},
                     {"value": "real", "label": "Constantes ({base})", "metric": "monto_real"}]},
                 {"kind": "freq", "label": "Frecuencia", "default": "trimestral", "options": [
                     {"value": "trimestral", "label": "Trimestral", "x": "trimestre", "grano": "trimestral"},
                     {"value": "anual", "label": "Anual", "x": "anio", "grano": "anual"}]},
             ],
             "unidad": "pesos"},
            {"id": "fin-credito-depto", "type": "barh",
             "title": "Crédito al sector privado por departamento",
             "descr": "Ranking de departamentos por saldo de préstamos al sector privado, para el año seleccionado.",
             "x": "departamento", "seriesBy": None, "metrica": "monto_real",
             "fixed": {"grano": "anual", "operacion": "Préstamos"},
             "controls": [
                 {"dim": "anio", "label": "Año", "kind": "year"},
                 {"kind": "mode", "label": "Valores", "default": "real", "options": [
                     {"value": "corriente", "label": "Corrientes", "metric": "monto_corr"},
                     {"value": "real", "label": "Constantes ({base})", "metric": "monto_real"}]},
             ],
             "sort": "desc", "unidad": "pesos"},
            {"id": "fin-inclusion", "type": "barh",
             "title": "Inclusión financiera por departamento",
             "descr": "Cajeros, sucursales y terminales de autoservicio cada 10.000 adultos, para el año "
                      "seleccionado. Sin agentes bancarios: el BCRA cambió su conteo en noviembre de 2025.",
             "x": "departamento", "seriesBy": None, "metrica": "pda_10m",
             "fixed": {"grano": "anual", "operacion": "PDA"},
             "controls": [{"dim": "anio", "label": "Año", "kind": "year"}],
             "sort": "desc", "unidad": "PDA/10k"},
            {"id": "fin-agro-grupos", "type": "line",
             "title": "Préstamos al sector agropecuario",
             "descr": "Saldo de préstamos a fin de trimestre a la agricultura, la ganadería y la "
                      "silvicultura en Salta, en pesos y moneda extranjera sumados. En constantes "
                      "la serie empieza a fines de 2016, con el IPC NOA; en corrientes, en 2000. Tocá "
                      "«Agricultura» en la leyenda para ver mejor los otros dos.",
             "x": "trimestre", "seriesBy": "operacion", "metrica": "agro_real",
             "fixed": {"departamento": "Salta"},
             "seriesExclude": ["Agropecuario", "Agro en pesos", "Agro en moneda extranjera"],
             "controls": [
                 {"kind": "mode", "label": "Valores", "default": "real", "options": [
                     {"value": "corriente", "label": "Corrientes", "metric": "agro_corr"},
                     {"value": "real", "label": "Constantes ({base})", "metric": "agro_real"}]},
                 {"kind": "freq", "label": "Frecuencia", "default": "trimestral", "options": [
                     {"value": "trimestral", "label": "Trimestral", "x": "trimestre", "grano": "trimestral"},
                     {"value": "anual", "label": "Anual", "x": "anio", "grano": "anual"}]},
             ],
             "fuente": "BCRA — Préstamos por actividad y provincia (series estadísticas, vol3_ser)",
             "fuente_url": "https://www.bcra.gob.ar/consulta-de-series-estadisticas-en-formato-txt/",
             "unidad": "pesos"},
            {"id": "fin-agro-moneda", "type": "line",
             "title": "Crédito agropecuario en pesos y en moneda extranjera",
             "descr": "El mismo saldo agropecuario, separado por moneda. El tramo en moneda "
                      "extranjera lo expresa el BCRA en pesos, así que también se mueve con el "
                      "tipo de cambio: en 2025 fue el 70% del crédito al agro de Salta.",
             "x": "trimestre", "seriesBy": "operacion", "metrica": "agro_real",
             "fixed": {"departamento": "Salta"},
             "seriesExclude": ["Agricultura", "Ganadería", "Silvicultura", "Agropecuario"],
             "controls": [
                 {"kind": "mode", "label": "Valores", "default": "real", "options": [
                     {"value": "corriente", "label": "Corrientes", "metric": "agro_corr"},
                     {"value": "real", "label": "Constantes ({base})", "metric": "agro_real"}]},
                 {"kind": "freq", "label": "Frecuencia", "default": "trimestral", "options": [
                     {"value": "trimestral", "label": "Trimestral", "x": "trimestre", "grano": "trimestral"},
                     {"value": "anual", "label": "Anual", "x": "anio", "grano": "anual"}]},
             ],
             "fuente": "BCRA — Préstamos por actividad y provincia (series estadísticas, vol3_ser)",
             "fuente_url": "https://www.bcra.gob.ar/consulta-de-series-estadisticas-en-formato-txt/",
             "unidad": "pesos"},
            {"id": "fin-agro-pct", "type": "line",
             "title": "Peso del agro en el crédito de Salta",
             "descr": "Préstamos al sector agropecuario sobre el total de préstamos a actividades "
                      "en Salta (incluye personas físicas), las dos monedas sumadas. No depende de "
                      "la inflación, así que permite mirar toda la serie desde 2000.",
             "x": "trimestre", "seriesBy": None, "metrica": "agro_pct",
             "fixed": {"departamento": "Salta", "operacion": "Agropecuario"},
             "controls": [
                 {"kind": "freq", "label": "Frecuencia", "default": "trimestral", "options": [
                     {"value": "trimestral", "label": "Trimestral", "x": "trimestre", "grano": "trimestral"},
                     {"value": "anual", "label": "Anual", "x": "anio", "grano": "anual"}]},
             ],
             "fuente": "BCRA — Préstamos por actividad y provincia (series estadísticas, vol3_ser)",
             "fuente_url": "https://www.bcra.gob.ar/consulta-de-series-estadisticas-en-formato-txt/",
             "unidad": "%"},
        ],
    },
    # ======================================================================
    {
        "id": "conectividad",
        "area": "ciencia",
        "eje_pdes": "economico-productivo",
        "title": "Conectividad: internet fijo (ENACOM)",
        "resumen": (
            "Accesos a internet fijo en Salta según ENACOM: penetración cada 100 hogares y cada 100 "
            "habitantes, accesos por tecnología y velocidad media de bajada, trimestral desde 2015, con "
            "el total del país como referencia. Por departamento, accesos cada 100 hogares (base Censo "
            "2022) y participación de la fibra óptica, a partir de los datos por localidad de ENACOM "
            "(desde 2026-T2). El índice compuesto de conectividad, que resume velocidad y tecnología, "
            "tiene su propio tablero."
        ),
        "resumen_corto": "Internet fijo: penetración, tecnologías, velocidad y brecha por departamento.",
        "fuente": "ENACOM (datos abiertos de internet) e INDEC (Censo 2022, hogares)",
        "fuente_url": "https://indicadores.enacom.gob.ar/DatosAbiertos/Internet/default.aspx",
        "cobertura": "2015–2026",
        "keywords": [
            "internet", "conectividad", "banda ancha", "fibra óptica", "ENACOM", "accesos",
            "hogares", "velocidad", "Mbps", "telecomunicaciones", "brecha digital", "economía del conocimiento",
            "cablemódem", "ADSL", "wireless", "satelital", "localidad",
        ],
        "tags": ["infraestructura-logistica"],
        "kpis": [
            {"label": "Accesos a internet fijo cada 100 hogares", "metrica": "acc_100_hog",
             "fixed": {"grano": "trimestral", "departamento": "Salta", "ambito": "Salta", "tecnologia": "Total"},
             "cmp": "quarter", "year": "latest", "unidad": "accesos/100 hogares", "format": "dec1"},
            {"label": "Accesos a internet fijo", "metrica": "accesos",
             "fixed": {"grano": "trimestral", "departamento": "Salta", "ambito": "Salta", "tecnologia": "Total"},
             "cmp": "quarter", "year": "latest", "unidad": "accesos", "format": "int"},
            {"tipo": "oferta", "label": "Velocidad media de bajada", "metrica": "vel_mbps",
             "fixed": {"grano": "trimestral", "departamento": "Salta", "ambito": "Salta", "tecnologia": "Total"},
             "cmp": "quarter", "year": "latest", "unidad": "Mbps", "format": "dec1"},
        ],
        "charts": [
            {"id": "con-penetracion", "type": "line",
             "title": "Accesos a internet fijo: Salta y país",
             "descr": "Accesos cada 100 hogares o cada 100 habitantes, por trimestre. Desde 2022 ENACOM usa "
                      "proyecciones del Censo 2022, lo que baja la tasa por hogares.",
             "x": "trimestre", "seriesBy": "ambito", "metrica": "acc_100_hog",
             "fixed": {"grano": "trimestral", "departamento": "Salta", "tecnologia": "Total"},
             "controls": [{"kind": "metric", "label": "Indicador", "options": ["acc_100_hog", "acc_100_hab"]},
                          {"kind": "freq", "label": "Frecuencia", "default": "trimestral", "options": [
                 {"value": "trimestral", "label": "Trimestral", "x": "trimestre", "grano": "trimestral"},
                 {"value": "anual", "label": "Anual (promedio)", "x": "anio", "grano": "anual"}]}],
             "unidad": "accesos/100 hogares"},
            {"id": "con-tecnologia", "type": "stacked-area",
             "title": "Accesos a internet fijo por tecnología en Salta",
             "descr": "Cantidad de accesos por tecnología al final de cada trimestre.",
             "x": "trimestre", "seriesBy": "tecnologia", "metrica": "accesos",
             "fixed": {"grano": "trimestral", "departamento": "Salta", "ambito": "Salta"},
             "seriesExclude": ["Total"], "stack": True,
             "controls": [{"kind": "freq", "label": "Frecuencia", "default": "trimestral", "options": [
                 {"value": "trimestral", "label": "Trimestral", "x": "trimestre", "grano": "trimestral"},
                 {"value": "anual", "label": "Anual (promedio)", "x": "anio", "grano": "anual"}]}],
             "unidad": "accesos"},
            {"id": "con-velocidad", "type": "line",
             "title": "Velocidad media de bajada: Salta y país",
             "descr": "Velocidad media de bajada de los accesos fijos, en Mbps.",
             "x": "trimestre", "seriesBy": "ambito", "metrica": "vel_mbps",
             "fixed": {"grano": "trimestral", "departamento": "Salta", "tecnologia": "Total"},
             "controls": [{"kind": "freq", "label": "Frecuencia", "default": "trimestral", "options": [
                 {"value": "trimestral", "label": "Trimestral", "x": "trimestre", "grano": "trimestral"},
                 {"value": "anual", "label": "Anual (promedio)", "x": "anio", "grano": "anual"}]}],
             "unidad": "Mbps"},
            {"id": "con-depto", "type": "barh",
             "title": "Accesos a internet fijo cada 100 hogares por departamento",
             "descr": "Último trimestre disponible del año seleccionado. Hogares del Censo 2022; en Capital supera "
                      "100 porque incluye accesos de empresas y organismos.",
             "x": "departamento", "seriesBy": None, "metrica": "acc_100_hog_censo",
             "fixed": {"grano": "anual", "ambito": "Salta", "tecnologia": "Total"},
             "controls": [{"dim": "anio", "label": "Año", "kind": "year"}],
             "sort": "desc", "unidad": "accesos/100 hogares"},
            {"id": "con-fibra-depto", "type": "barh",
             "title": "Participación de la fibra óptica por departamento",
             "descr": "Accesos por fibra óptica como % del total de accesos fijos, último trimestre disponible del año.",
             "x": "departamento", "seriesBy": None, "metrica": "pct_fibra",
             "fixed": {"grano": "anual", "ambito": "Salta", "tecnologia": "Total"},
             "controls": [{"dim": "anio", "label": "Año", "kind": "year"}],
             "sort": "desc", "unidad": "%"},
        ],
    },
    # ======================================================================
    {
        "id": "conectividad-icc",
        "area": "ciencia",
        "eje_pdes": "economico-productivo",
        "title": "Índice compuesto de conectividad (ICC)",
        "resumen": (
            "Calidad de la conexión a internet fijo en Salta, en un índice de 0 a 100 elaborado por el "
            "CESS con datos de ENACOM: promedia un subíndice de velocidad (qué parte de los accesos "
            "tiene velocidades altas) y uno de tecnología (qué parte usa fibra óptica, cablemódem u "
            "otras tecnologías). Serie trimestral desde 2014 y apertura por departamento desde 2026-T2."
        ),
        "resumen_corto": "Índice de 0 a 100 de velocidad y tecnología de los accesos a internet fijo.",
        "advertencia": (
            "Mide la composición de los accesos fijos por velocidad contratada y tecnología, no la "
            "velocidad real ni la cobertura de internet móvil. La serie provincial y la apertura por "
            "departamento no ponderan igual el satelital (ver el gráfico por departamento)."
        ),
        "frecuencia": "Trimestral",
        "fuente": "ENACOM (datos abiertos de internet); índice elaborado por el CESS",
        "fuente_url": "https://indicadores.enacom.gob.ar/DatosAbiertos/Internet/default",
        "fuente_links": [
            ("Accesos por rango de velocidad, por provincia (ENACOM)", "https://indicadores.enacom.gob.ar/DatosAbiertos/Internet/accesos-velocidad-rango-provincias.aspx"),
            ("Accesos por tecnología, por provincia (ENACOM)", "https://indicadores.enacom.gob.ar/DatosAbiertos/Internet/accesos-tecnologias-provincias.aspx"),
            ("Accesos por velocidad, por localidad (ENACOM)", "https://indicadores.enacom.gob.ar/DatosAbiertos/Internet/accesos-velocidad-localidades.aspx"),
            ("Accesos por tecnología, por localidad (ENACOM)", "https://indicadores.enacom.gob.ar/DatosAbiertos/Internet/accesos-tecnologias-localidades.aspx"),
        ],
        "cobertura": "2014–2026 (por departamento, desde 2026)",
        "keywords": [
            "índice compuesto de conectividad", "ICC", "conectividad", "internet", "banda ancha",
            "velocidad", "Mbps", "fibra óptica", "cablemódem", "satelital", "ENACOM", "brecha digital",
            "economía del conocimiento", "calidad de internet",
        ],
        "tags": ["infraestructura-logistica"],
        "kpis": [
            {"label": "Índice compuesto de conectividad", "metrica": "icc",
             "fixed": {"grano": "trimestral", "departamento": "Salta",
                       "indice": "Índice compuesto (ICC)"},
             "cmp": "quarter", "year": "latest", "unidad": "puntos (0-100)", "format": "dec1",
             "display": "nivel", "sentido": "mayor_mejor", "grafico": "icc-serie",
             "tabla_nota": "Promedio de los subíndices de velocidad y de tecnología de los accesos a internet fijo, de 0 a 100. La variación va en puntos."},
            {"label": "Subíndice de velocidad de internet fijo", "metrica": "icc",
             "fixed": {"grano": "trimestral", "departamento": "Salta",
                       "indice": "Subíndice de velocidad"},
             "cmp": "quarter", "year": "latest", "unidad": "puntos (0-100)", "format": "dec1",
             "display": "nivel", "sentido": "mayor_mejor", "grafico": "icc-serie",
             "tabla_nota": "Accesos ponderados por rango de velocidad: hasta 1 Mbps pesa 0, de 1 a 10 Mbps 0,25, de 10 a 30 Mbps 0,60 y más de 30 Mbps 1. La variación va en puntos."},
            {"label": "Subíndice de tecnología de internet fijo", "metrica": "icc",
             "fixed": {"grano": "trimestral", "departamento": "Salta",
                       "indice": "Subíndice de tecnología"},
             "cmp": "quarter", "year": "latest", "unidad": "puntos (0-100)", "format": "dec1",
             "display": "nivel", "sentido": "mayor_mejor", "grafico": "icc-serie",
             "tabla_nota": "Accesos ponderados por tecnología: fibra óptica 1, cablemódem 0,75, wireless 0,45, ADSL 0,15 y otras (incluido el satelital) 0. La variación va en puntos."},
        ],
        "charts": [
            {"id": "icc-serie", "type": "line",
             "title": "Índice compuesto de conectividad y sus subíndices",
             "descr": "Serie provincial, de 0 a 100. El índice es el promedio de los dos subíndices. "
                      "En 2024-T3 ENACOM repite los accesos por velocidad de 2023-T4, por eso el "
                      "subíndice de velocidad baja ese trimestre; en 2024-T4 salta de 61 a 78 por un "
                      "cambio en los rangos informados.",
             "x": "trimestre", "seriesBy": "indice", "metrica": "icc",
             "fixed": {"departamento": "Salta"},
             "controls": [
                 {"kind": "freq", "label": "Frecuencia", "default": "trimestral", "options": [
                     {"value": "trimestral", "label": "Trimestral", "x": "trimestre", "grano": "trimestral"},
                     {"value": "anual", "label": "Anual (promedio)", "x": "anio", "grano": "anual"}]},
             ],
             "unidad": "puntos (0-100)"},
            {"id": "icc-depto", "type": "barh",
             "title": "Índice compuesto de conectividad por departamento",
             "descr": "Último trimestre disponible del año, desde la tabla de ENACOM por localidad. "
                      "Acá el satelital pesa 0,45; en la serie provincial ENACOM lo incluye en "
                      "«otros», que pesa 0. Por eso el total de Salta con esta ponderación es más "
                      "alto que el de la serie: en {icc_trim_loc}, {icc_loc_salta} contra "
                      "{icc_prov_salta}.",
             "x": "departamento", "seriesBy": None, "metrica": "icc_loc",
             "fixed": {"grano": "anual"},
             "controls": [{"dim": "indice", "label": "Índice", "kind": "select",
                           "default": "Índice compuesto (ICC)"},
                          {"dim": "anio", "label": "Año", "kind": "year"}],
             "sort": "desc", "unidad": "puntos (0-100)"},
        ],
    },
    # ======================================================================
    {
        "id": "construccion",
        "ciiu": "F",
        "area": "construccion",
        "eje_pdes": "economico-productivo",
        "title": "Construcción (permisos de edificación)",
        "resumen": (
            "Permisos de edificación privada y superficie autorizada en los principales municipios "
            "de Salta (Ciudad de Salta, Orán, Tartagal, General Güemes y Metán), según el relevamiento "
            "del INDEC, y la participación de la provincia en el total nacional, desde 2021. Para 2019 y "
            "2020 se suman el total provincial anual y la Ciudad de Salta, del portal de datos "
            "abiertos de Salta (DGE y Censo)."
        ),
        "resumen_corto": "Permisos y superficie autorizada para construir, por municipio.",
        "fuente": "Permisos de edificación — INDEC; DGE y Censo (2019-2020)",
        "fuente_url": "https://www.indec.gob.ar/indec/web/Nivel4-Tema-3-3-42",
        "fuente_links": [
            ("Permisos de edificación, desde 2021 (INDEC)", "https://www.indec.gob.ar/indec/web/Nivel4-Tema-3-3-42"),
            ("Total provincial 2019-2020 (portal de datos abiertos de Salta)", "https://datospublicos.salta.gob.ar/dataset/permisos-edificacion-superficie-destino-salta-2014-2025"),
            ("Ciudad de Salta 2019-2020 (portal de datos abiertos de Salta)", "https://datospublicos.salta.gob.ar/dataset/permisos-construccion-trimestral-ciudad-salta-2014-2025"),
        ],
        "cobertura": "2019–2026 (por municipio, desde 2021)",
        "keywords": [
            "construcción", "permisos", "edificación", "obra privada", "superficie", "m2",
            "metros cuadrados", "vivienda", "INDEC", "Tartagal", "Orán", "Güemes", "Metán",
            "actividad de la construcción",
        ],
        "tags": ["actividad-productividad", "infraestructura-logistica"],
        "kpis": [
            {"ficha": "I.13", "label": "Superficie autorizada", "tabla_label": "Superficie autorizada a construir",
             "metrica": "superficie_m2",
             "fixed": {"grano": "anual", "municipio": "Total Salta"}, "year": "latest_complete",
             "unidad": "m²", "format": "int"},
            {"ficha": "I.14", "label": "Permisos otorgados", "tabla_label": "Permisos de edificación otorgados",
             "metrica": "permisos",
             "fixed": {"grano": "anual", "municipio": "Total Salta"}, "year": "latest_complete",
             "unidad": "permisos", "format": "int"},
        ],
        "charts": [
            {"id": "constr-superficie", "type": "stacked-area",
             "title": "Superficie autorizada por municipio",
             "descr": "Metros cuadrados autorizados en permisos de edificación, apilados por municipio. "
                      "En 2019 y 2020 sólo hay dato de la Ciudad de Salta: los demás municipios "
                      "empiezan en 2021.",
             "x": "trimestre", "seriesBy": "municipio", "metrica": "superficie_m2",
             "fixed": {"grano": "trimestral"}, "seriesExclude": ["Total Salta"], "stack": True,
             "controls": [
                 {"kind": "freq", "label": "Frecuencia", "default": "trimestral", "options": [
                     {"value": "trimestral", "label": "Trimestral", "x": "trimestre", "grano": "trimestral"},
                     {"value": "mensual", "label": "Mensual", "x": "mes", "grano": "mensual"},
                     {"value": "anual", "label": "Anual", "x": "anio", "grano": "anual"}]},
             ],
             "unidad": "m²"},
            {"id": "constr-permisos", "type": "line",
             "title": "Permisos otorgados (provincia)",
             "descr": "Cantidad de permisos de edificación otorgados en la provincia.",
             "x": "trimestre", "seriesBy": None, "metrica": "permisos",
             "fixed": {"grano": "trimestral", "municipio": "Total Salta"},
             "geoDim": "municipio",
             "controls": [
                 {"kind": "freq", "label": "Frecuencia", "default": "trimestral", "options": [
                     {"value": "trimestral", "label": "Trimestral", "x": "trimestre", "grano": "trimestral"},
                     {"value": "mensual", "label": "Mensual", "x": "mes", "grano": "mensual"},
                     {"value": "anual", "label": "Anual", "x": "anio", "grano": "anual"}]},
             ],
             "unidad": "permisos"},
            {"id": "constr-share", "type": "line",
             "title": "Participación de Salta en el país",
             "descr": "Porcentaje de la superficie autorizada nacional que corresponde a Salta.",
             "x": "trimestre", "seriesBy": None, "metrica": "share_sup_pct",
             "fixed": {"grano": "trimestral", "municipio": "Total Salta"},
             "controls": [
                 {"kind": "freq", "label": "Frecuencia", "default": "trimestral", "options": [
                     {"value": "trimestral", "label": "Trimestral", "x": "trimestre", "grano": "trimestral"},
                     {"value": "anual", "label": "Anual", "x": "anio", "grano": "anual"}]},
             ],
             "unidad": "%"},
            {"id": "constr-ranking", "type": "barh",
             "title": "Superficie autorizada por municipio",
             "descr": "Ranking de municipios por metros cuadrados autorizados, para el año seleccionado.",
             "x": "municipio", "seriesBy": None, "metrica": "superficie_m2",
             "fixed": {"grano": "anual"},
             "controls": [{"dim": "anio", "label": "Año", "kind": "year"}],
             "sort": "desc", "unidad": "m²"},
        ],
    },
    # ======================================================================
    {
        "id": "recursos-municipios",
        "area": "fiscal",
        "eje_pdes": "economico-productivo",
        "title": "Recursos de los municipios",
        "resumen": (
            "Transferencias que reciben los municipios de Salta de la Provincia y la Nación "
            "(coparticipación, regalías, canon minero, fondo compensador y otros), por municipio y "
            "departamento, en pesos corrientes y constantes de {base_largo}, mensual desde 2021."
        ),
        "resumen_corto": "Coparticipación, regalías y otros recursos de los municipios.",
        "fuente": "Contaduría General de la Provincia de Salta",
        "fuente_url": "https://economiasalta.gob.ar/contaduria",
        "cobertura": "2021–2026",
        "keywords": [
            "municipios", "coparticipación", "regalías", "canon minero", "fondo compensador",
            "transferencias", "recursos municipales", "gas", "petróleo", "hidroeléctricas",
            "recaudación", "reparto", "ATN",
        ],
        "tags": ["inversion-financiamiento"],
        "kpis": [
            {"tipo": "oferta", "ficha": "III.10", "label": "Recursos a municipios (pesos constantes, {base})", "metrica": "monto_real",
             "fixed": {"grano": "anual"}, "year": "latest_complete", "unidad": "pesos", "format": "int"},
            {"tipo": "oferta", "ficha": "III.11", "label": "Coparticipación (pesos constantes, {base})", "tabla_label": "Coparticipación a municipios (pesos constantes)",
             "metrica": "monto_real",
             "fixed": {"grano": "anual", "grupo": "Coparticipación"}, "year": "latest_complete",
             "unidad": "pesos", "format": "int"},
        ],
        "charts": [
            {"id": "rec-grupo", "type": "stacked-area",
             "title": "Recursos por tipo",
             "descr": "Transferencias a municipios apiladas por grupo de recurso.",
             "x": "trimestre", "seriesBy": "grupo", "metrica": "monto_real",
             "fixed": {"grano": "trimestral"}, "stack": True, "geoDim": "departamento",
             "controls": [
                 {"dim": "departamento", "label": "Departamento", "kind": "select", "all": True},
                 {"kind": "mode", "label": "Valores", "default": "real", "options": [
                     {"value": "corriente", "label": "Corrientes", "metric": "monto_corr"},
                     {"value": "real", "label": "Constantes ({base})", "metric": "monto_real"},
                     {"value": "pct", "label": "% del total", "metric": "monto_corr", "percent": True, "unidad": "%"}]},
                 {"kind": "freq", "label": "Frecuencia", "default": "trimestral", "options": [
                     {"value": "trimestral", "label": "Trimestral", "x": "trimestre", "grano": "trimestral"},
                     {"value": "anual", "label": "Anual", "x": "anio", "grano": "anual"}]},
             ],
             "unidad": "pesos"},
            {"id": "rec-municipio", "type": "barh",
             "title": "Recursos por municipio",
             "descr": "Ranking de municipios por recursos recibidos, para el año seleccionado.",
             "x": "municipio", "seriesBy": None, "metrica": "monto_real",
             "fixed": {"grano": "anual"},
             "controls": [
                 {"dim": "anio", "label": "Año", "kind": "year"},
                 {"kind": "mode", "label": "Valores", "default": "real", "options": [
                     {"value": "corriente", "label": "Corrientes", "metric": "monto_corr"},
                     {"value": "real", "label": "Constantes ({base})", "metric": "monto_real"}]},
             ],
             "sort": "desc", "unidad": "pesos"},
            {"id": "rec-departamento", "type": "barh",
             "title": "Recursos por departamento",
             "descr": "Ranking de departamentos por recursos recibidos por sus municipios, para el año seleccionado.",
             "x": "departamento", "seriesBy": None, "metrica": "monto_real",
             "fixed": {"grano": "anual"},
             "controls": [
                 {"dim": "anio", "label": "Año", "kind": "year"},
                 {"kind": "mode", "label": "Valores", "default": "real", "options": [
                     {"value": "corriente", "label": "Corrientes", "metric": "monto_corr"},
                     {"value": "real", "label": "Constantes ({base})", "metric": "monto_real"}]},
             ],
             "sort": "desc", "unidad": "pesos"},
        ],
    },
    # ======================================================================
    {
        "id": "energia-renovable",
        "subeje": "Ambiente",
        "area": "ambiente",
        "eje_pdes": "territorio-ambiente-turismo",
        "title": "Energías renovables",
        "resumen": (
            "El peso de las energías renovables e hidráulicas en la matriz eléctrica de Salta según "
            "CAMMESA: qué porcentaje de la generación provincial es de origen limpio y cuánta energía "
            "renovable e hidráulica se produce, desde 2019. La generación eléctrica total y por central "
            "está en el tablero de Energía eléctrica."
        ),
        "resumen_corto": "Peso y generación de las energías renovables e hidráulicas.",
        "fuente": "CAMMESA — Informe de síntesis mensual",
        "fuente_url": "https://cammesaweb.cammesa.com/",
        "cobertura": "2019–2026",
        "keywords": [
            "renovable", "renovables", "energía limpia", "solar", "hidráulica", "biomasa", "eólica",
            "matriz energética", "transición energética", "CAMMESA", "GWh", "Ley 27191",
            "parques solares", "Cafayate", "Altiplano", "ambiente", "descarbonización",
        ],
        "tags": ["innovacion-mercados", "infraestructura-logistica"],
        "kpis": [
            {"label": "Participación renovable", "tabla_label": "Participación renovable en la generación",
             "metrica": "share_renovable_pct",
             "fixed": {"grano": "trimestral"}, "cmp": "quarter", "year": "latest",
             "unidad": "%", "format": "int"},
        ],
        "charts": [
            {"id": "ren-share", "type": "line",
             "title": "Participación de las renovables",
             "descr": "Porcentaje de la generación de origen renovable e hidráulico.",
             "x": "trimestre", "seriesBy": None, "metrica": "share_renovable_pct",
             "fixed": {"grano": "trimestral"},
             "controls": [
                 {"kind": "freq", "label": "Frecuencia", "default": "trimestral", "options": [
                     {"value": "trimestral", "label": "Trimestral", "x": "trimestre", "grano": "trimestral"},
                     {"value": "anual", "label": "Anual", "x": "anio", "grano": "anual"}]},
             ],
             "unidad": "%"},
            {"id": "ren-gen", "type": "stacked-area",
             "title": "Generación de origen renovable e hidráulico",
             "descr": "Energía generada por fuentes limpias (renovable e hidráulica), apilada por "
                      "fuente (GWh). La generación térmica se ve en el tablero de Energía eléctrica.",
             "x": "trimestre", "seriesBy": "fuente", "metrica": "generacion_gwh",
             "fixed": {"grano": "trimestral"}, "seriesExclude": ["Térmica"], "stack": True,
             "controls": [
                 {"kind": "freq", "label": "Frecuencia", "default": "trimestral", "options": [
                     {"value": "trimestral", "label": "Trimestral", "x": "trimestre", "grano": "trimestral"},
                     {"value": "anual", "label": "Anual", "x": "anio", "grano": "anual"}]},
             ],
             "unidad": "GWh"},
        ],
    },
    # ======================================================================
    {
        "id": "bosques",
        "subeje": "Ambiente",
        "area": "ambiente",
        "eje_pdes": "territorio-ambiente-turismo",
        "title": "Bosque nativo y uso del suelo",
        "resumen": (
            "Cuánto bosque nativo queda en Salta, cuánto se desmonta cada año y cuánto se "
            "regenera, por departamento y desde 1987, según MapBiomas Argentina; y en qué se "
            "convierte el territorio, con la cobertura y uso del suelo provincial desde 1985. "
            "Dos salvedades que cambian la lectura: el desmonte es la conversión de bosque a "
            "uso antrópico y no incluye el bosque que pasa a arbustal o pastizal, que se "
            "publica aparte; y los años 2022-2025 son provisorios —la fuente los reescribe "
            "cuando hay años posteriores que confirman o revierten cada cambio—, así que los "
            "indicadores de la portada se detienen en 2021."
        ),
        "resumen_corto": "Bosque nativo, desmonte y regeneración por departamento, y uso del suelo.",
        "fuente": ("MapBiomas Argentina — Colección 3 (cobertura y uso; desmonte y vegetación "
                   "secundaria)"),
        "fuente_url": "https://argentina.mapbiomas.org",
        "cobertura": "1985–2025 (consolidado hasta 2021)",
        "keywords": [
            "bosque", "bosques", "bosque nativo", "desmonte", "deforestación", "tala",
            "regeneración", "MapBiomas", "OTBN", "ordenamiento territorial", "Ley 26331",
            "Chaco", "yungas", "monte", "cobertura del suelo", "uso del suelo", "hectáreas",
            "ambiente", "Anta", "Rivadavia", "Orán", "San Martín", "frontera agropecuaria",
        ],
        "tags": ["actividad-productividad"],
        # Los cuatro fijan `serie: "Consolidada"`, que es lo que los deja en 2021 —el último
        # año que MapBiomas da por cerrado—. No alcanza con `year`: ver la nota del spec de KPI
        # arriba. Los gráficos NO fijan la dimensión, así que muestran hasta 2025.
        "kpis": [
            {"label": "Superficie de bosque nativo", "metrica": "superficie_bosque_ha",
             "tabla_nota": ("Último año consolidado por la fuente. Los gráficos del tablero "
                            "llegan hasta 2025, con la franja provisoria marcada."),
             "fixed": {"serie": "Consolidada", "departamento": "Salta", "clase": "Total"},
             "year": "latest", "unidad": "ha", "format": "int", "sentido": "mayor_mejor"},
            {"label": "Desmonte anual de bosque", "metrica": "desmonte_bosque_ha",
             "tabla_nota": ("Conversión de bosque a uso antrópico; no incluye el bosque que "
                            "pasa a arbustal o pastizal. Último año consolidado por la fuente."),
             "fixed": {"serie": "Consolidada", "departamento": "Salta", "clase": "Total"},
             "year": "latest", "unidad": "ha", "format": "int", "sentido": "menor_mejor"},
            {"label": "Regeneración de bosque", "metrica": "regeneracion_bosque_ha",
             "tabla_nota": ("Vegetación que vuelve sobre suelo que tuvo uso antrópico: no es "
                            "reforestación y no distingue restauración activa de abandono de "
                            "lotes. Último año consolidado por la fuente."),
             "fixed": {"serie": "Consolidada", "departamento": "Salta", "clase": "Total"},
             "year": "latest", "unidad": "ha", "format": "int", "sentido": "mayor_mejor"},
            {"label": "Bosque sobre la superficie provincial",
             "metrica": "share_bosque_pct",
             "tabla_nota": ("Sobre las 15,5 millones de hectáreas de la provincia. Último año "
                            "consolidado por la fuente."),
             "fixed": {"serie": "Consolidada", "departamento": "Salta", "clase": "Total"},
             "year": "latest", "unidad": "%", "format": "dec1", "sentido": "mayor_mejor"},
        ],
        "charts": [
            {"id": "bos-superficie", "type": "line",
             "title": "Evolución del bosque nativo",
             "descr": ("Superficie con bosque al cierre de cada año. Los años 2022-2025 son "
                       "provisorios: la fuente aplica reglas de fin de serie a los últimos "
                       "cuatro años y los reescribe en cada colección nueva."),
             "x": "anio", "seriesBy": None, "metrica": "superficie_bosque_ha",
             "fixed": {"departamento": "Salta", "clase": "Total"}, "geoDim": "departamento",
             "provisorio_desde": 2022,
             "controls": [
                 {"kind": "mode", "label": "Medida", "default": "ha", "options": [
                     {"value": "ha", "label": "Hectáreas", "metric": "superficie_bosque_ha"},
                     {"value": "pct", "label": "% del territorio", "metric": "share_bosque_pct",
                      "unidad": "%"}]},
                 {"dim": "departamento", "label": "Departamento", "kind": "select",
                  "all": True, "allValue": "Salta", "allLabel": "Salta (provincia)"},
             ],
             "unidad": "ha"},
            {"id": "bos-flujos", "type": "line",
             "title": "Desmonte y regeneración",
             "descr": ("Hectáreas que cambian de estado cada año. El desmonte exige conversión a uso antrópico;"
                       "el bosque que pasa a arbustal o pastizal va aparte. Ahí se mezclan degradación, incendios y oscilación"
                       "de la clasificación. La regeneración de los últimos años está subestimada por construcción. "
                       "Datos 2022-2025 son provisorios."),
             "x": "anio", "seriesBy": None, "metrica": "desmonte_bosque_ha",
             "fixed": {"departamento": "Salta", "clase": "Total"}, "geoDim": "departamento",
             "provisorio_desde": 2022,
             "controls": [
                 {"kind": "metric", "label": "Flujo", "options": [
                     "desmonte_bosque_ha", "desmonte_bosque_primario_ha",
                     "desmonte_bosque_secundario_ha", "regeneracion_bosque_ha",
                     "bosque_a_otra_vegetacion_natural_ha", "bosque_perdido_ha"]},
                 {"dim": "departamento", "label": "Departamento", "kind": "select",
                  "all": True, "allValue": "Salta", "allLabel": "Salta (provincia)"},
             ],
             "unidad": "ha"},
            {"id": "bos-ranking", "type": "barh",
             "title": "Ranking por departamento",
             "descr": ("Departamentos ordenados por la medida y el año seleccionados. Los años "
                       "2022-2025 son provisorios: la fuente los reescribe cuando hay años "
                       "posteriores que confirman o revierten cada cambio."),
             "x": "departamento", "seriesBy": None, "metrica": "desmonte_bosque_ha",
             "fixed": {"clase": "Total"},
             "controls": [
                 {"kind": "metric", "label": "Medida", "options": [
                     "desmonte_bosque_ha", "superficie_bosque_ha", "regeneracion_bosque_ha"]},
                 {"dim": "anio", "label": "Año", "kind": "year"},
             ],
             "sort": "desc", "unidad": "ha"},
            {"id": "bos-grupos", "type": "stacked-area",
             "title": "Cobertura y uso del suelo",
             "descr": ("En qué está cubierto el territorio provincial, por grandes grupos. Es "
                       "el contexto que el dato de desmonte no da por sí solo: a qué se "
                       "convierte lo que deja de ser bosque. Dato provincial de la planilla "
                       "oficial de MapBiomas."),
             "x": "anio", "seriesBy": "clase", "metrica": "superficie_grupo_ha",
             "fixed": {"departamento": "Salta"}, "stack": True,
             "provisorio_desde": 2022,
             # Gris para lo urbanizado: es el color con el que se lee una mancha urbana en
             # cualquier mapa de cobertura, y la paleta le tocaba un tono cualquiera.
             "seriesColor": {"Áreas urbanas": {"light": "#6f767e", "dark": "#9aa2ab"}},
             "controls": [
                 {"kind": "mode", "label": "Medida", "default": "ha", "options": [
                     {"value": "ha", "label": "Hectáreas"},
                     {"value": "pct", "label": "% del total", "percent": True, "unidad": "%"}]},
             ],
             "unidad": "ha"},
            {"id": "bos-clases", "type": "barh",
             "title": "Superficie por clase de cobertura",
             "descr": ("Las 18 clases de MapBiomas para el año seleccionado, el detalle de los "
                       "grupos del gráfico anterior. Los años 2022-2025 son provisorios."),
             "x": "clase", "seriesBy": None, "metrica": "superficie_clase_ha",
             "fixed": {"departamento": "Salta"},
             "controls": [{"dim": "anio", "label": "Año", "kind": "year"}],
             "sort": "desc", "unidad": "ha"},
        ],
    },
    # ======================================================================
    {
        "id": "areas-protegidas",
        "subeje": "Ambiente",
        "area": "ambiente",
        "eje_pdes": "territorio-ambiente-turismo",
        "title": "Áreas naturales protegidas",
        "resumen": (
            "Cuánta superficie de Salta está bajo protección en parques y reservas nacionales, "
            "áreas del Sistema Provincial de Áreas Protegidas y reservas privadas reconocidas por "
            "la provincia, y cómo se fue sumando desde la creación del Parque Nacional El Rey, en 1948."
        ),
        "resumen_corto": "Superficie protegida por jurisdicción y por área.",
        "advertencia": (
            "Es la superficie de declaración de cada área, acumulada por año de creación con su "
            "superficie actual: no refleja ampliaciones ni recortes posteriores. Quedan fuera de la "
            "suma la Reserva de Biosfera de las Yungas y el Qhapaq Ñan, que son reconocimientos "
            "internacionales superpuestos a otras áreas, y las áreas sin superficie (Abra de Acay, "
            "Angastaco, Quebrada de Cafayate y los monumentos naturales que protegen especies)."
        ),
        "fuente": "APN y Sistema Provincial de Áreas Protegidas, vía datos públicos de Salta",
        "fuente_url": "https://datospublicos.salta.gob.ar/dataset/areas-naturales-protegidas-provincia-salta",
        "cobertura": "1948–2026",
        "keywords": [
            "áreas protegidas", "áreas naturales protegidas", "parques nacionales", "parque nacional",
            "reservas", "reserva natural", "conservación", "biodiversidad", "SiPAP", "APN",
            "El Rey", "Baritú", "Los Cardones", "Los Andes", "hectáreas",
        ],
        "kpis": [
            {"label": "Superficie de áreas protegidas", "metrica": "sup_ha",
             "fixed": {"grano": "anual", "jurisdiccion": "Total"},
             "year": "latest", "unidad": "ha", "format": "int", "grafico": "ap-acumulada",
             "tabla_nota": "Áreas nacionales, provinciales y reservas privadas reconocidas por la "
                           "provincia, con su superficie de declaración. Sin la Reserva de "
                           "Biosfera de las Yungas (se superpone con otras áreas) ni las áreas sin "
                           "superficie definida."},
            {"label": "Áreas protegidas (% del territorio provincial)", "metrica": "pct_territorio",
             "fixed": {"grano": "anual", "jurisdiccion": "Total"},
             "year": "latest", "unidad": "%", "display": "nivel", "grafico": "ap-pct",
             "tabla_nota": "Superficie protegida sobre los 155.488 km² de la provincia (IGN). La "
                           "variación va en puntos porcentuales."},
        ],
        "charts": [
            {"id": "ap-acumulada", "type": "stacked-area",
             "title": "Superficie protegida acumulada",
             "descr": "Hectáreas protegidas según el año de creación de cada área, por "
                      "jurisdicción. El gran salto es 1980: la Reserva Natural de Uso Múltiple "
                      "Los Andes, con casi 1,5 millones de hectáreas, el 82% del total actual.",
             "x": "anio", "seriesBy": "jurisdiccion", "metrica": "sup_ha",
             "fixed": {"grano": "anual"}, "seriesExclude": ["Total"],
             "controls": [], "unidad": "ha"},
            {"id": "ap-pct", "type": "line",
             "title": "Porcentaje del territorio protegido",
             "descr": "Superficie protegida sobre la superficie de la provincia (155.488 km²).",
             "x": "anio", "seriesBy": None, "metrica": "pct_territorio",
             "fixed": {"grano": "anual", "jurisdiccion": "Total"},
             "controls": [], "unidad": "%"},
            {"id": "ap-areas", "type": "barh",
             "title": "Superficie de cada área",
             "descr": "Las 25 áreas que suman superficie, de mayor a menor. Los Andes no deja ver "
                      "las chicas: el detalle completo está en «Ver datos en tabla».",
             "x": "area", "seriesBy": None, "metrica": "sup_area_ha",
             "fixed": {"grano": "area"}, "controls": [],
             "sort": "desc", "unidad": "ha"},
        ],
    },
    # ======================================================================
    {
        "id": "transparencia",
        "subeje": "Territorio",
        "area": "institucional",
        "eje_pdes": "territorio-ambiente-turismo",
        "title": "Transparencia del sector público",
        "resumen": (
            "Qué información pública publican en sus canales oficiales los 60 municipios de "
            "Salta y el Poder Ejecutivo provincial, medidos con la misma vara: 10 criterios "
            "—presupuesto, ejecución, planta y sueldos, compras, adjudicaciones, declaraciones "
            "juradas, boletín, acceso a la información y datos abiertos— con un puntaje de 0 a 100"
            "Mide publicación en línea, no cumplimiento de la ley, que puede serlo por otro medio."
        ),
        "resumen_corto": ("Qué publican los 60 municipios y el Ejecutivo provincial, "
                          "en 10 criterios."),
        "advertencia": (
            "El índice mide publicación activa en canales oficiales en línea, no cumplimiento de la ley "
            "(e.d., un municipio que entrega información a pedido, en papel o en el Concejo puntúa 0)."
            
        ),
        "fuente": ("Relevamiento propio del CESS sobre canales oficiales (municipios y "
                   "Ejecutivo provincial)"),
        "fuente_url": "https://boletinoficialsalta.gob.ar/Municipios.php",
        "cobertura": "Toma 2026 (municipios 04-11, provincia 07-11)",
        "keywords": [
            "transparencia", "acceso a la información", "información pública", "datos abiertos",
            "municipios", "gobiernos locales", "intendencias", "boletín oficial",
            "declaraciones juradas", "presupuesto municipal", "compras", "contrataciones",
            "adjudicaciones", "rendición de cuentas", "gobierno abierto", "gestión pública",
        ],
        # Ninguno de los cinco ejes transversales de desarrollo productivo describe esto, y el
        # chip quedaría diciendo algo falso. El subeje va declarado arriba, así que la lista
        # vacía no deja al tablero sin agrupar.
        "tags": [],
        "kpis": [
            {"label": "Transparencia del Ejecutivo provincial",
             "tabla_label": "Transparencia del Ejecutivo provincial (índice 0-100)",
             "tabla_nota": ("Relevamiento propio del CESS sobre canales oficiales, 2026-11-07: "
                            "6 criterios en sí, 2 en parcial y 2 en no. Mide publicación activa "
                            "en línea, no cumplimiento legal. Alcance: sólo el Poder Ejecutivo. "
                            "Las evidencias están pendientes de verificación humana."),
             "metrica": "transparencia",
             "fixed": {"nivel": "Ejecutivo provincial"},
             "year": "latest", "unidad": "/100", "format": "int",
             "display": "nivel", "sentido": "mayor_mejor", "frecuencia": "Toma única",
             # La métrica `transparencia` la comparten los 60 municipios, así que el cálculo
             # automático la daría por municipal: este indicador es de una sola unidad.
             "geo": "Provincia", "geo_nota": "Sólo el Poder Ejecutivo provincial",
             "grafico": "tra-nivel"},
            {"tipo": "oferta", "label": "Municipios con sitio web oficial",
             "tabla_label": "Municipios con sitio web oficial (de 60)",
             "tabla_nota": ("Relevamiento propio del CESS, 2026-11-04. Es la lectura menos "
                            "expuesta al efecto piso: 49 de los 60 municipios tienen índice 0 y "
                            "el índice está midiendo, en buena medida, quién tiene página web."),
             "metrica": "municipios_con_sitio",
             "fixed": {"nivel": "Municipio"},
             "year": "latest", "unidad": "municipios", "format": "int",
             "display": "nivel", "sentido": "mayor_mejor", "frecuencia": "Toma única",
             # El dato se releva municipio por municipio (sitio sí/no en cada uno de los 60);
             # el conteo es su resumen, así que la apertura es municipal.
             "geo": "Municipio", "geo_nota": "60 municipios relevados",
             "grafico": "tra-municipios"},
        ],
        "charts": [
            {"id": "tra-criterios", "type": "stacked-bar",
             "title": "Cumplimiento por criterio, en los 60 municipios",
             "descr": ("Cuántos municipios publican cada cosa. Es la lectura más informativa del "
                       "dato: con 49 municipios en cero, el conteo por criterio dice más que "
                       "cualquier promedio. «No verificado» es el canal que existe pero no se "
                       "pudo leer ese día —sitio caído, certificado vencido—: se cuenta aparte "
                       "de «no», que es lo que se buscó y no está."),
             "x": "criterio", "seriesBy": "estado", "metrica": "municipios",
             "fixed": {"nivel": "Municipio"}, "stack": True,
             "seriesColor": {
                 "Sí": {"light": "#16a97a", "dark": "#1fbe8b"},
                 "Parcial": {"light": "#e0a000", "dark": "#f0b52a"},
                 "No": {"light": "#d4625a", "dark": "#e58078"},
                 "No verificado": {"light": "#6f767e", "dark": "#9aa2ab"}},
             "controls": [],
             "unidad": "municipios"},
            {"id": "tra-nivel", "type": "bar",
             "title": "El Ejecutivo provincial frente a los municipios",
             "descr": ("Cumplimiento de cada criterio en una escala de 0 a 100: la provincia "
                       "vale 100 si publica, 50 si publica en parte y 0 si no; los municipios "
                       "son el promedio de los 60. La brecha entre niveles es grande, pero en "
                       "acceso a la información la provincia está detrás de tres municipios."),
             "x": "criterio", "seriesBy": "nivel", "metrica": "puntaje_pct",
             "fixed": {}, "yMax": 100,
             "controls": [],
             "unidad": "/100"},
            {"id": "tra-municipios", "type": "barh",
             "title": "Municipios con puntaje",
             "descr": ("Sólo los municipios que superan el cero: son 11 de 60. Cinco de ellos "
                       "tienen 5 puntos, que vienen únicamente del boletín. Los otros 49 "
                       "municipios quedan en 0; a 40 de ellos no se les halló un sitio "
                       "oficial."),
             "x": "municipio", "seriesBy": None, "metrica": "transparencia",
             "fixed": {"nivel": "Municipio"},
             "controls": [],
             "sort": "desc", "unidad": "/100"},
        ],
    },
    # ======================================================================
    # Gestión municipal: series D1.6 a D1.11 del relevamiento propio (matriz de capacidades de
    # gestión municipal). Datos: adapters.gestion_municipal(). Las series son acumuladas.
    {
        "id": "gestion-municipal",
        "subeje": "Territorio",
        "area": "institucional",
        "eje_pdes": "territorio-ambiente-turismo",
        "title": "Planificación y capacidades de gestión municipal",
        "resumen": (
            "Qué instrumentos de planificación y gestión tienen los 60 municipios de Salta y desde "
            "cuándo: plan urbano, código urbano, Carta Orgánica y Plan Estratégico Territorial "
            "(PET), de 1985 a 2026, por región del PDES. Suma un índice de capacidades que compara "
            "lo que cada municipio tiene con lo que le corresponde por su tamaño. La provincia "
            "nunca sancionó un Plan de Ordenamiento Territorial (D1.6)."
        ),
        "resumen_corto": ("Planes, códigos, Cartas Orgánicas y PET de los 60 municipios, "
                          "1985-2026, e índice de capacidades."),
        "fuente": ("Relevamiento propio del CESS (matriz de capacidades de gestión municipal), "
                   "sobre normas, Boletín Oficial y documentos de cada instrumento"),
        "fuente_url": "https://boletinoficialsalta.gob.ar/Cartas_Organicas.php",
        "cobertura": "1985–2026 (índice: 2026)",
        "keywords": [
            "gestión municipal", "municipios", "gobiernos locales", "planificación territorial",
            "ordenamiento territorial", "POT", "plan urbano", "PIDUA", "PDUA", "código urbano",
            "código de edificación", "Carta Orgánica", "autonomía municipal", "PET",
            "plan estratégico territorial", "capacidades estatales", "regiones",
        ],
        "tags": [],
        "kpis": [
            {"label": "Municipios con plan urbano aprobado",
             "tabla_label": "D1.7 Municipios con plan urbano aprobado (de 60)",
             "tabla_nota": ("PIDUA, PDUA, PEDUA o PUA aprobado por ordenanza: Salta (2003) y La "
                            "Caldera (2015). Otros seis municipios tienen un plan elaborado sin "
                            "aprobación; si se confirman los de Cerrillos y La Merced, pasa a 4."),
             "metrica": "municipios",
             "fixed": {"nivel": "Provincia", "instrumento": "Plan urbano aprobado (D1.7)"},
             "year": "latest", "unidad": "municipios", "format": "int",
             "display": "nivel", "sentido": "mayor_mejor", "frecuencia": "Anual",
             "geo": "Municipio", "geo_nota": "60 municipios y 8 regiones del PDES",
             "grafico": "gm-evolucion"},
            {"label": "Municipios con código urbano vigente",
             "tabla_label": "D1.8 Municipios con código urbano, de ordenamiento o de edificación (de 60)",
             "tabla_nota": ("Salta, La Caldera, San Lorenzo, Coronel Moldes y General Güemes. El de "
                            "General Güemes figura vigente en una fuente secundaria, sin ordenanza "
                            "localizada."),
             "metrica": "municipios",
             "fixed": {"nivel": "Provincia", "instrumento": "Código urbano vigente (D1.8)"},
             "year": "latest", "unidad": "municipios", "format": "int",
             "display": "nivel", "sentido": "mayor_mejor", "frecuencia": "Anual",
             "geo": "Municipio", "geo_nota": "60 municipios y 8 regiones del PDES",
             "grafico": "gm-evolucion"},
            {"label": "Municipios con Carta Orgánica",
             "tabla_label": "D1.9 Municipios con Carta Orgánica vigente (de 29 habilitados)",
             "tabla_nota": ("Sólo pueden dictarla los 29 municipios de más de 10.000 habitantes. "
                            "Coincide con la lista oficial del Boletín Oficial al 15/12/2026. La de "
                            "Rivadavia Banda Norte, sancionada y sin publicar, no se cuenta."),
             "metrica": "municipios",
             "fixed": {"nivel": "Provincia", "instrumento": "Carta Orgánica (D1.9)"},
             "year": "latest", "unidad": "municipios", "format": "int",
             "display": "nivel", "sentido": "mayor_mejor", "frecuencia": "Anual",
             "geo": "Municipio", "geo_nota": "60 municipios y 8 regiones del PDES",
             "grafico": "gm-region"},
            {"label": "Municipios con Plan Estratégico Territorial",
             "tabla_label": "D1.10 Municipios con Plan Estratégico Territorial elaborado (de 60)",
             "tabla_nota": ("Todos de 2018, ninguno con ordenanza de aprobación registrada. 9 se "
                            "cotejaron con el documento; los otros 13 figuran sólo por título en "
                            "la biblioteca de la DNPET."),
             "metrica": "municipios",
             "fixed": {"nivel": "Provincia", "instrumento": "PET elaborado (D1.10)"},
             "year": "latest", "unidad": "municipios", "format": "int",
             "display": "nivel", "sentido": "mayor_mejor", "frecuencia": "Anual",
             "geo": "Municipio", "geo_nota": "60 municipios y 8 regiones del PDES",
             "grafico": "gm-evolucion"},
            {"label": "Índice de capacidades municipales",
             "tabla_label": "D1.11 Índice de capacidades municipales (0-100, promedio de los 60)",
             "tabla_nota": ("Una sola medición. Compara lo que cada municipio tiene con lo que le "
                            "corresponde por tamaño y rol; el relevamiento lo expresa de 0 a 1 "
                            "(0,24). 27 municipios están en 0."),
             "metrica": "indice_capacidades",
             "fixed": {"nivel": "Provincia"},
             "year": "latest", "unidad": "/100", "format": "int",
             "display": "nivel", "sentido": "mayor_mejor", "frecuencia": "Toma única",
             "geo": "Municipio", "geo_nota": "60 municipios y 8 regiones del PDES",
             "grafico": "gm-indice-municipio"},
        ],
        "charts": [
            {"id": "gm-evolucion", "type": "line",
             "title": "Municipios con cada instrumento, 1985-2026",
             "descr": ("Cantidad acumulada: cada municipio cuenta desde el año de su primer "
                       "instrumento. Las Cartas Orgánicas son el único instrumento extendido "
                       "(26 de los 29 municipios que pueden dictarla). «PET verificado» es parte "
                       "de «PET elaborado»: no se suman. En porcentaje, la Carta se mide sobre "
                       "los 29 habilitados y el resto sobre los 60."),
             "x": "anio", "seriesBy": "instrumento", "metrica": "municipios",
             "fixed": {"nivel": "Provincia"},
             "controls": [
                 {"kind": "mode", "label": "Medida", "default": "n", "options": [
                     {"value": "n", "label": "Municipios", "metric": "municipios"},
                     {"value": "pct", "label": "% de municipios", "metric": "pct_municipios",
                      "unidad": "%"}]},
             ],
             "unidad": "municipios"},
            {"id": "gm-region", "type": "barh",
             "title": "Instrumentos por región del PDES",
             "descr": ("Municipios de cada región con el instrumento elegido, en el año elegido. "
                       "Las regiones tienen entre 2 y 14 municipios: el porcentaje las hace "
                       "comparables. Puna y Pre-Puna no tienen municipios que puedan dictar "
                       "Carta Orgánica, así que en ese caso no tienen porcentaje."),
             "x": "region", "seriesBy": None, "metrica": "municipios",
             "fixed": {"nivel": "Región"},
             "controls": [
                 {"dim": "instrumento", "label": "Instrumento", "kind": "select",
                  "default": "Carta Orgánica (D1.9)"},
                 {"dim": "anio", "label": "Año", "kind": "year"},
                 {"kind": "mode", "label": "Medida", "default": "n", "options": [
                     {"value": "n", "label": "Municipios", "metric": "municipios"},
                     {"value": "pct", "label": "% de la región", "metric": "pct_municipios",
                      "unidad": "%"}]},
             ],
             "sort": "desc", "keepZeros": True, "unidad": "municipios"},
            {"id": "gm-indice-region", "type": "barh",
             "title": "Índice de capacidades municipales por región, 2026",
             "descr": ("Promedio simple del índice de los municipios de cada región, de 0 a 100. "
                       "El Área Metropolitana del Valle de Lerma (AMVL) concentra los "
                       "instrumentos aprobados; en Puna y Pre-Puna ningún municipio tiene los que "
                       "le corresponden."),
             "x": "region", "seriesBy": None, "metrica": "indice_capacidades",
             "fixed": {"nivel": "Región"},
             "controls": [],
             "sort": "desc", "keepZeros": True, "unidad": "/100"},
            {"id": "gm-indice-municipio", "type": "barh",
             "title": "Índice de capacidades por municipio, 2026",
             "descr": ("Grado en que cada municipio tiene los instrumentos que le corresponden "
                       "por tamaño y rol: Carta Orgánica (sólo si supera los 10.000 habitantes), "
                       "código, planes e instrumentos supramunicipales. 27 de los 60 municipios "
                       "están en 0."),
             "x": "municipio", "seriesBy": None, "metrica": "indice_capacidades",
             "fixed": {"nivel": "Municipio"},
             "controls": [
                 {"dim": "region", "label": "Región", "kind": "select", "all": True},
             ],
             "sort": "desc", "keepZeros": True, "unidad": "/100"},
        ],
    },
    # ======================================================================
    # Hábitat e infraestructura básica: D2.6 (cloacas) y D2.8 (viviendas del IPV), de la planilla
    # del equipo TAT (los códigos D2.x son los de esa planilla). Va en el eje sociocultural, junto
    # a Condiciones de vida, por decisión del usuario. Datos: adapters.habitat().
    {
        "id": "habitat",
        "subeje": "Condiciones de vida",
        "area": "social",
        "eje_pdes": "sociocultural",
        "title": "Hábitat e infraestructura básica",
        "resumen": (
            "Cobertura de desagüe cloacal de los hogares por departamento y región del PDES en "
            "los censos 2010 y 2022, su evolución anual en las ciudades según la EPH, y las "
            "viviendas y soluciones habitacionales del Instituto Provincial de Vivienda (IPV) "
            "desde 2017. La cobertura cloacal subió de 62,1 % a 69,3 % de los hogares entre "
            "censos; el IPV pasó de 1.662 viviendas en 2017 a 315 en 2025."
        ),
        "resumen_corto": "Cloacas por departamento (censos) y en las ciudades (EPH); viviendas del IPV.",
        "advertencia": (
            "El censo cubre todos los hogares de la provincia y la EPH sólo los urbanos: no son "
            "una misma serie. Las soluciones habitacionales del IPV son ampliaciones y mejoras, "
            "no viviendas nuevas. Las regiones del PDES se aproximan con departamentos "
            "completos: Puna es sólo Los Andes y Yungas sólo Orán."
        ),
        "fuente": "INDEC (censos 2010 y 2022) y DGE Salta (EPH y viviendas del IPV), "
                  "sistematizados por el equipo de Territorio, Ambiente y Turismo",
        "fuente_url": "https://estadisticas.salta.gov.ar/web/",
        "cobertura": "Censos 2010 y 2022; EPH 2021–2025; IPV 2017–2025",
        "keywords": [
            "hábitat", "vivienda", "viviendas", "IPV", "Instituto Provincial de Vivienda",
            "soluciones habitacionales", "déficit habitacional", "cloacas", "red cloacal",
            "desagüe", "saneamiento", "agua de red", "hacinamiento", "infraestructura básica",
            "servicios básicos", "censo", "EPH", "regiones",
        ],
        "tags": [],
        "kpis": [
            {"label": "Hogares con desagüe a red cloacal",
             "tabla_label": "D2.6 Hogares con desagüe a red cloacal",
             "tabla_nota": ("Censo, todos los hogares de la provincia. En las ciudades (EPH, Salta "
                            "Total Urbano, 3.er trimestre) la cobertura fue de 86,4 % en 2025."),
             "metrica": "cloaca_censo",
             "fixed": {"nivel": "Provincia", "territorio": "Salta"},
             "year": "latest", "unidad": "% de hogares", "format": "dec1",
             "display": "nivel", "sentido": "mayor_mejor",
             "frecuencia": "Intercensal", "var": "anterior",
             "geo": "Departamento y región", "geo_nota": "23 departamentos y 8 regiones del PDES",
             "grafico": "hab-cloaca-ranking"},
            {"label": "Viviendas entregadas por el IPV",
             "tabla_label": "D2.8 Viviendas entregadas por el IPV",
             "tabla_nota": ("Viviendas completas por operatoria del IPV. Aparte, 90 soluciones "
                            "habitacionales (ampliaciones y mejoras) en 2025. 2024 fue el piso de "
                            "la serie: 48 viviendas."),
             "metrica": "ipv",
             "fixed": {"nivel": "Provincia", "territorio": "Salta", "tipo": "Viviendas"},
             "year": "latest", "unidad": "viviendas", "format": "int",
             "display": "nivel", "sentido": "mayor_mejor", "frecuencia": "Anual",
             "geo": "Departamento y región", "geo_nota": "23 departamentos y 8 regiones del PDES",
             "grafico": "hab-ipv-serie"},
        ],
        "charts": [
            {"id": "hab-cloaca-ranking", "type": "barh",
             "title": "Hogares con desagüe a red cloacal, por departamento o región",
             "descr": ("Porcentaje de hogares cuyo inodoro desagua a la red pública, en el censo "
                       "elegido. Va de 4 % en La Caldera a 88 % en Capital (2022); La Caldera, "
                       "La Poma y Rivadavia no tenían red en 2010."),
             "x": "territorio", "seriesBy": None, "metrica": "cloaca_censo",
             "fixed": {"indicador": "Desagüe a red cloacal"}, "exclude": ["Salta"],
             "controls": [
                 {"dim": "nivel", "label": "Apertura", "kind": "select", "default": "Departamento"},
                 {"dim": "anio", "label": "Censo", "kind": "year"},
             ],
             "sort": "desc", "keepZeros": True, "unidad": "% de hogares"},
            {"id": "hab-cloaca-censos", "type": "bar",
             "title": "Cobertura cloacal en los censos 2010 y 2022",
             "descr": "El porcentaje de hogares con cloaca en cada censo, para la provincia, un "
                      "departamento o una región del PDES.",
             "x": "anio", "seriesBy": None, "metrica": "cloaca_censo",
             "fixed": {"indicador": "Desagüe a red cloacal"},
             "controls": [
                 {"dim": "territorio", "label": "Territorio", "kind": "select",
                  "all": True, "allValue": "Salta", "allLabel": "Salta (provincia)"},
             ],
             "unidad": "% de hogares"},
            {"id": "hab-eph", "type": "line",
             "title": "Servicios y hacinamiento en las ciudades (EPH)",
             "descr": ("Hogares de Salta Total Urbano con desagüe a red cloacal, con agua de red y "
                       "con hacinamiento crítico (más de tres personas por cuarto), tercer "
                       "trimestre de cada año. Cubre sólo los aglomerados urbanos: no se compara "
                       "con los censos."),
             "x": "anio", "seriesBy": "indicador", "metrica": "pct_eph",
             "fixed": {"nivel": "Total urbano"},
             "controls": [], "unidad": "% de hogares"},
            {"id": "hab-ipv-serie", "type": "bar",
             "title": "Viviendas y soluciones habitacionales del IPV",
             "descr": ("Viviendas completas y soluciones habitacionales (ampliaciones, mejoras o "
                       "modificaciones de una vivienda existente) del Instituto Provincial de "
                       "Vivienda, por año, en la provincia, un departamento o una región. No se "
                       "suman como viviendas."),
             "x": "anio", "seriesBy": "tipo", "metrica": "ipv", "fixed": {},
             "controls": [
                 {"dim": "territorio", "label": "Territorio", "kind": "select",
                  "all": True, "allValue": "Salta", "allLabel": "Salta (provincia)"},
             ],
             "unidad": "unidades"},
            {"id": "hab-ipv-territorio", "type": "barh",
             "title": "Viviendas del IPV por departamento o región",
             "descr": ("Viviendas o soluciones habitacionales del IPV en el año elegido. Las "
                       "intervenciones sin departamento asignado cuentan sólo en el total "
                       "provincial."),
             "x": "territorio", "seriesBy": None, "metrica": "ipv", "fixed": {},
             "exclude": ["Salta"],
             "controls": [
                 {"dim": "tipo", "label": "Tipo", "kind": "select", "default": "Viviendas"},
                 {"dim": "nivel", "label": "Apertura", "kind": "select", "default": "Departamento"},
                 {"dim": "anio", "label": "Año", "kind": "year"},
             ],
             "sort": "desc", "unidad": "unidades"},
        ],
    },
    # ======================================================================
    {
        "id": "energia-electrica",
        "ciiu": "D",
        "area": "energia",
        "eje_pdes": "economico-productivo",
        "title": "Energía eléctrica",
        "resumen": (
            "Generación de energía eléctrica en Salta según CAMMESA: la matriz por fuente (hidráulica, "
            "térmica y renovable), la evolución de la generación por central y la potencia instalada, "
            "desde 2019. El peso de las renovables se sigue en el tablero de Energías renovables."
        ),
        "resumen_corto": "Generación eléctrica total, por fuente y por central, y potencia instalada.",
        "fuente": "CAMMESA — Informe de síntesis mensual",
        "fuente_url": "https://cammesaweb.cammesa.com/",
        "cobertura": "2019–2026",
        "keywords": [
            "energía", "electricidad", "generación eléctrica", "matriz energética", "hidráulica",
            "térmica", "renovable", "CAMMESA", "GWh", "MW", "potencia instalada", "centrales",
            "central", "usina", "infraestructura energética",
        ],
        "tags": ["infraestructura-logistica", "actividad-productividad"],
        "kpis": [
            # Anual (no trimestral) para que el dato se compare con la meta, que es un total anual.
            # Lo que fija la frecuencia de la tabla y de las tarjetas es el control `freq` del primer
            # gráfico del tablero (`indicadores._driver_freq`), por eso ese control arranca en anual.
            # Actualización 2024 del PDES (cuadro 126): «incrementar la generación de energía
            # eléctrica en un 5 % anual», llevado a 2030 desde 2024 (3.765,1 GWh × 1,05^6).
            {"ficha": "IV.1", "label": "Generación eléctrica total", "metrica": "generacion_gwh",
             "fixed": {"grano": "anual"}, "year": "latest",
             "unidad": "GWh", "format": "int",
             "meta_2030": 5046,
             "meta_2030_nota": "La actualización 2024 del PDES fija un crecimiento del 5 % anual; "
                               "la meta lleva esa tasa a 2030 desde la generación de 2024 "
                               "(3.765 GWh)."},
            {"tipo": "oferta", "ficha": "IV.2", "label": "Potencia instalada", "tabla_nota": "Es un stock (fotografía), no un flujo: no corresponde variación interanual. Incluye los 40 MW de El Tabacal (biomasa), que CAMMESA registra como autogenerador: potencia instalada no firme para el mercado.",
             "metrica": "potencia_mw",
             "fixed": {"grano": "anual"}, "year": "latest", "unidad": "MW", "format": "int"},
        ],
        "charts": [
            {"id": "elec-fuente", "type": "stacked-area",
             "title": "Generación eléctrica por fuente",
             "descr": "Energía generada en Salta, apilada por fuente (GWh).",
             "x": "trimestre", "seriesBy": "fuente", "metrica": "generacion_gwh",
             "fixed": {"grano": "trimestral"}, "stack": True,
             "controls": [
                 {"kind": "freq", "label": "Frecuencia", "default": "anual", "options": [
                     {"value": "trimestral", "label": "Trimestral", "x": "trimestre", "grano": "trimestral"},
                     {"value": "anual", "label": "Anual", "x": "anio", "grano": "anual"}]},
             ],
             "unidad": "GWh"},
            {"id": "elec-central", "type": "stacked-area",
             "title": "Generación por central",
             "descr": "Evolución de la energía generada por cada central eléctrica de la provincia "
                      "(GWh por año), apilada. La vista de grilla compara las centrales una a una.",
             "x": "anio", "seriesBy": "central", "metrica": "gen_central_gwh",
             "fixed": {}, "stack": True, "geoDim": "central",
             "controls": [
                 {"dim": "central", "label": "Central", "kind": "select", "all": True},
             ],
             "unidad": "GWh"},
            {"id": "elec-potencia", "type": "barh",
             "title": "Potencia instalada por central",
             "descr": "Potencia eléctrica instalada por central (última información disponible). "
                      "Incluye la central a biomasa del Ingenio El Tabacal (40 MW), que CAMMESA "
                      "publica aparte como autogenerador: su potencia no es firme para el "
                      "mercado, porque abastece primero al ingenio.",
             "x": "central", "seriesBy": None, "metrica": "potencia_mw",
             "fixed": {"grano": "anual"},
             "controls": [],
             "sort": "desc", "unidad": "MW"},
        ],
    },
    # ======================================================================
    {
        "id": "id-innovacion",
        "ciiu": "M",
        "area": "ciencia",
        "eje_pdes": "economico-productivo",
        "title": "Inversión en I+D",
        "resumen": (
            "Inversión provincial en investigación y desarrollo (I+D) de Salta, en pesos corrientes "
            "y constantes, y el personal dedicado a I+D (investigadores/as, becarios/as y personal "
            "técnico), según RICyT/MINCyT, desde 2017 (personal desde 2003)."
        ),
        "resumen_corto": "Inversión y personal en investigación y desarrollo.",
        "fuente": "RICyT / MINCyT — Indicadores de ciencia y tecnología",
        "fuente_url": "https://www.argentina.gob.ar/ciencia/indicadores-cti",
        "cobertura": "2003–2024",
        "keywords": [
            "I+D", "investigación", "desarrollo", "innovación", "ciencia", "tecnología", "CONICET",
            "investigadores", "becarios", "MINCyT", "RICyT", "inversión en conocimiento",
        ],
        "tags": ["innovacion-mercados"],
        "kpis": [
            {"tipo": "oferta", "ficha": "V.3", "label": "Inversión en I+D (millones de $ de 2017)", "metrica": "inv_id_real",
             "fixed": {}, "year": "latest", "unidad": "millones de $", "format": "int"},
            {"tipo": "oferta", "ficha": "V.4", "label": "Investigadores/as y becarios/as", "metrica": "personal_id",
             "fixed": {"funcion": "Investigadores y becarios"}, "year": "latest",
             "unidad": "personas", "format": "int"},
        ],
        "charts": [
            {"id": "id-inversion", "type": "line",
             "title": "Inversión en I+D",
             "descr": "Inversión provincial en investigación y desarrollo.",
             "x": "anio", "seriesBy": None, "metrica": "inv_id_real", "fixed": {},
             "controls": [
                 {"kind": "mode", "label": "Valores", "default": "real", "options": [
                     {"value": "corriente", "label": "Corrientes", "metric": "inv_id_corr"},
                     {"value": "real", "label": "Constantes (2017)", "metric": "inv_id_real"}]},
             ],
             "unidad": "millones de $"},
            {"id": "id-personal", "type": "stacked-bar",
             "title": "Personal en I+D por función",
             "descr": "Personas dedicadas a I+D, según investigadores/becarios y personal técnico y de apoyo.",
             "x": "anio", "seriesBy": "funcion", "metrica": "personal_id", "fixed": {}, "stack": True,
             "controls": [],
             "unidad": "personas"},
        ],
    },

    # ======================================================================
    {
        "id": "exportaciones",
        "area": "economico",
        "eje_pdes": "economico-productivo",
        "title": "Exportaciones",
        "resumen": (
            "Exportaciones de la provincia de Salta desde 2021: cuánto se vendió al exterior, qué "
            "productos y a qué países, en valor (dólares FOB) y en volumen (toneladas)."
        ),
        "resumen_corto": "Qué exporta Salta, a qué países y por cuánto.",
        "fuente": "INDEC — Comercio Exterior (COMEX), base anual por provincia de origen",
        "fuente_url": "https://comex.indec.gob.ar/#/database",
        "cobertura": "2021–2025",
        "keywords": [
            "exportaciones", "comercio exterior", "exportar", "destinos", "mercados externos",
            "países", "dólares", "FOB", "divisas", "toneladas", "volumen exportado",
            "productos primarios", "manufacturas", "MOA", "MOI", "combustibles",
            "legumbres", "poroto", "maíz", "tabaco", "soja", "litio", "borato", "vino",
            "Estados Unidos", "China", "Brasil", "Bélgica", "Chile", "Vietnam",
            "inserción internacional", "diversificación", "secreto estadístico", "INDEC", "COMEX",
        ],
        "tags": ["innovacion-mercados", "actividad-productividad"],
        "kpis": [
            # Total provincial desde 2002 (base anual del INDEC): el detalle por rubro y destino
            # empieza en 2021, pero el total tiene la serie larga.
            {"ficha": "V.1", "label": "Exportaciones totales", "metrica": "fob_usd_total",
             "fixed": {}, "year": "latest", "unidad": "USD", "format": "int",
             "meta_2030": 2144000000,
             "meta_2030_nota": "Meta del PDES 2018: 2.144 millones de dólares FOB."},
            {"ficha": "V.2", "label": "Volumen exportado", "metrica": "peso_ton",
             "fixed": {}, "year": "latest", "unidad": "toneladas", "format": "int"},
        ],
        "charts": [
            {"id": "expo-total", "type": "line",
             "title": "Exportaciones totales, en dólares FOB",
             "descr": "Valor total exportado por Salta cada año. El botón de medida permite ver el "
                      "volumen en toneladas: si el valor sube y el volumen no, la mejora vino de "
                      "los precios y no de una mayor cantidad vendida.",
             "x": "anio", "seriesBy": None, "metrica": "fob_usd", "fixed": {},
             "controls": [
                 {"kind": "mode", "label": "Medida", "default": "usd", "options": [
                     {"value": "usd", "label": "Dólares FOB", "metric": "fob_usd"},
                     {"value": "ton", "label": "Toneladas", "metric": "peso_ton", "unidad": "toneladas"}]},
             ],
             "unidad": "USD"},
            {"id": "expo-gran-rubro", "type": "stacked-area",
             "title": "Composición por tipo de producto, en dólares FOB",
             "descr": "Cómo se reparte lo exportado entre productos primarios, manufacturas de "
                      "origen agropecuario e industrial y combustibles. En '% del total' se lee la "
                      "estructura: cuánto pesa cada tipo de producto, más allá de si el total creció.",
             "x": "anio", "seriesBy": "gran_rubro", "metrica": "fob_usd", "fixed": {}, "stack": True,
             "controls": [
                 {"kind": "mode", "label": "Medida", "default": "usd", "options": [
                     {"value": "usd", "label": "Dólares FOB", "metric": "fob_usd"},
                     {"value": "ton", "label": "Toneladas", "metric": "peso_ton", "unidad": "toneladas"},
                     {"value": "pct", "label": "% del total", "metric": "fob_usd", "percent": True, "unidad": "%"}]},
             ],
             "unidad": "USD"},
            {"id": "expo-rubro-ranking", "type": "barh",
             "title": "Ranking de productos exportados",
             "descr": "Rubros ordenados por valor exportado en el año elegido, en dólares FOB. "
                      "Las categorías 'Confidencial' son operaciones cuyo producto no "
                      "se publica por secreto estadístico: se muestran porque su magnitud es parte "
                      "de la lectura, no porque sean un producto. El oro, que el INDEC oculta en "
                      "2021, 2024 y 2025, se identifica con la serie provincial de exportaciones "
                      "mineras y figura como 'Piedras y metales preciosos'.",
             "x": "rubro", "seriesBy": None, "metrica": "fob_usd", "fixed": {},
             "controls": [
                 {"dim": "anio", "label": "Año", "kind": "year"},
                 {"kind": "mode", "label": "Medida", "default": "usd", "options": [
                     {"value": "usd", "label": "Dólares FOB", "metric": "fob_usd"},
                     {"value": "ton", "label": "Toneladas", "metric": "peso_ton", "unidad": "toneladas"}]},
             ],
             "sort": "desc", "unidad": "USD"},
            {"id": "expo-continente", "type": "stacked-area",
             "title": "Composición por continente de destino, en dólares FOB",
             "descr": "A qué región del mundo se vende. En '% del total' se ve si la provincia "
                      "diversifica destinos o los concentra.",
             "x": "anio", "seriesBy": "continente", "metrica": "fob_usd", "fixed": {}, "stack": True,
             "controls": [
                 {"kind": "mode", "label": "Medida", "default": "usd", "options": [
                     {"value": "usd", "label": "Dólares FOB", "metric": "fob_usd"},
                     {"value": "ton", "label": "Toneladas", "metric": "peso_ton", "unidad": "toneladas"},
                     {"value": "pct", "label": "% del total", "metric": "fob_usd", "percent": True, "unidad": "%"}]},
             ],
             "unidad": "USD"},
            {"id": "expo-destino-ranking", "type": "barh",
             "title": "Principales países de destino",
             "descr": "Los 15 destinos de mayor valor en el año elegido, en dólares FOB. "
                      "Salta exportó a 146 países en el período; el resto queda fuera del gráfico.",
             "x": "pais_destino", "seriesBy": None, "metrica": "fob_usd", "fixed": {},
             "controls": [
                 {"dim": "anio", "label": "Año", "kind": "year"},
                 {"kind": "mode", "label": "Medida", "default": "usd", "options": [
                     {"value": "usd", "label": "Dólares FOB", "metric": "fob_usd"},
                     {"value": "ton", "label": "Toneladas", "metric": "peso_ton", "unidad": "toneladas"}]},
             ],
             "sort": "desc", "topN": 15, "unidad": "USD"},
            {"id": "expo-concentracion-destinos", "type": "line",
             "title": "Concentración de las exportaciones por país de destino, desde 2002",
             "descr": "Índice de Herfindahl-Hirschman: suma de los cuadrados de la participación de "
                      "cada país en lo exportado, de 0 a 10.000. Debajo de 1.500 se considera no "
                      "concentrado; más de 2.500, alto. 'Destinos equivalentes' lo traduce: cuántos "
                      "mercados del mismo tamaño darían la misma concentración. No cuenta los "
                      "destinos que el INDEC publica sólo por continente (desde 2018).",
             "x": "anio", "seriesBy": None, "metrica": "ihh_destinos", "fixed": {},
             "controls": [
                 {"kind": "mode", "label": "Medida", "default": "ihh", "options": [
                     {"value": "ihh", "label": "Índice (0 a 10.000)", "metric": "ihh_destinos"},
                     {"value": "eq", "label": "Destinos equivalentes", "metric": "destinos_equivalentes",
                      "unidad": "destinos"},
                     {"value": "n", "label": "Cantidad de países", "metric": "n_destinos",
                      "unidad": "países"}]},
             ],
             "unidad": "puntos"},
        ],
    },
    # ======================================================================
    {
        "id": "salud",
        "subeje": "Salud",
        "area": "social",
        "eje_pdes": "sociocultural",
        "title": "Salud",
        "resumen": (
            "Cuánta gente nace y muere en Salta cada año, de qué manera (mortalidad infantil, "
            "materna y fetal, peso al nacer) y cuánta atención presta el sistema público: "
            "consultas médicas por habitante, camas disponibles, ocupación y egresos "
            "hospitalarios. Los nacimientos se abren por departamento y por Área Operativa de "
            "residencia; la internación, por departamento para el último año disponible."
        ),
        "resumen_corto": "Nacimientos, defunciones, tasas vitales y actividad hospitalaria.",
        "fuente": "Programa de Estadísticas de Información en Salud — Ministerio de Salud Pública de Salta",
        # Datos provistos por el MSP a solicitud; NO están publicados en un portal → sin enlace a la fuente.
        "fuente_url": "",
        "cobertura": "2020–2025",
        "keywords": [
            "salud", "sanitario", "hospital", "hospitales", "establecimientos asistenciales",
            "nacimientos", "nacidos vivos", "natalidad", "partos", "peso al nacer",
            "bajo peso", "defunciones", "muertes", "mortalidad", "mortalidad infantil",
            "mortalidad materna", "mortalidad neonatal", "defunciones fetales", "TMI",
            "matrimonios", "estadísticas vitales", "hechos vitales", "consultas médicas",
            "camas", "ocupación de camas", "giro de camas", "internación", "egresos",
            "área operativa", "esperanza de vida", "Ministerio de Salud Pública",
        ],
        "kpis": [
            {"label": "Nacidos vivos", "metrica": "nacidos_vivos",
             "fixed": {"departamento": "Salta", "desagregacion": "Total"}, "year": "latest",
             "unidad": "nacimientos", "format": "int", "sentido": "neutro",
             # La serie provincial es por lugar de OCURRENCIA y no se abre; la apertura
             # territorial existe en `nacidos_vivos_res`, por departamento de RESIDENCIA.
             "geo": "Departamento",
             "geo_nota": "23 departamentos con datos, por departamento de residencia de la madre"},
            {"label": "Defunciones", "metrica": "defunciones",
             "fixed": {"departamento": "Salta", "desagregacion": "Total"}, "year": "latest",
             "unidad": "defunciones", "format": "int", "sentido": "menor_mejor"},
            {"label": "Tasa de mortalidad infantil",
             "tabla_label": "Tasa de mortalidad infantil (por mil nacidos vivos)",
             "tabla_nota": "Defunciones de menores de 1 año cada 1.000 nacidos vivos. La variación "
                           "va en puntos, no en porcentaje: es un cociente.",
             "metrica": "tasa_mortalidad_infantil",
             "fixed": {"departamento": "Salta", "desagregacion": "Total"}, "year": "latest",
             "unidad": "por mil nacidos vivos", "format": "int", "display": "nivel",
             "sentido": "menor_mejor"},
            {"tipo": "oferta", "label": "Consultas médicas por habitante", "metrica": "consultas_por_habitante",
             "fixed": {"departamento": "Salta"}, "year": "latest",
             "unidad": "consultas/hab.", "format": "int", "display": "nivel",
             "sentido": "neutro"},
            {"tipo": "oferta", "label": "Ocupación de camas",
             "tabla_label": "Ocupación de camas en establecimientos públicos",
             "metrica": "ocupacion_camas",
             "fixed": {"departamento": "Salta"}, "year": "latest",
             "unidad": "%", "format": "int", "display": "nivel", "sentido": "neutro"},
        ],
        "charts": [
            {"id": "sal-hechos-vitales", "type": "line",
             "title": "Nacimientos, defunciones y matrimonios",
             "descr": "Hechos vitales registrados en la provincia cada año.",
             "x": "anio", "seriesBy": None, "metrica": "nacidos_vivos",
             "fixed": {"departamento": "Salta", "desagregacion": "Total"},
             "controls": [{"kind": "metric", "label": "Hecho vital",
                           "options": ["nacidos_vivos", "defunciones", "matrimonios",
                                       "defunciones_fetales", "defunciones_maternas"]}],
             "unidad": "casos"},
            {"id": "sal-tasas", "type": "line",
             "title": "Tasas vitales",
             "descr": "Natalidad y mortalidad general por mil habitantes; mortalidad infantil por "
                      "mil nacidos vivos y materna por diez mil.",
             "x": "anio", "seriesBy": None, "metrica": "tasa_mortalidad_infantil",
             "fixed": {"departamento": "Salta", "desagregacion": "Total"},
             "controls": [{"kind": "metric", "label": "Tasa",
                           "options": ["tasa_mortalidad_infantil", "tasa_natalidad",
                                       "tasa_mortalidad_general", "tasa_mortalidad_materna"]}],
             "unidad": "por mil"},
            {"id": "sal-mortalidad-infantil", "type": "stacked-bar",
             "title": "Mortalidad infantil por momento de la defunción",
             "descr": "Defunciones de menores de 1 año, separadas entre neonatales (antes de los "
                      "28 días de vida) y posneonatales.",
             "x": "anio", "seriesBy": "desagregacion", "metrica": "defunciones_infantiles",
             "fixed": {"departamento": "Salta"}, "seriesExclude": ["Total"], "stack": True,
             "controls": [],
             "unidad": "defunciones"},
            {"id": "sal-peso-nacer", "type": "stacked-bar",
             "title": "Nacidos vivos por peso al nacer",
             "descr": "Cuántos nacimientos son de bajo peso (menos de 2.500 gramos), un indicador "
                      "temprano de riesgo para la salud del recién nacido.",
             "x": "anio", "seriesBy": "desagregacion", "metrica": "nacidos_vivos",
             "fixed": {"departamento": "Salta"}, "seriesExclude": ["Total"], "stack": True,
             "controls": [
                 {"kind": "mode", "label": "Valores", "default": "abs", "options": [
                     {"value": "abs", "label": "Nacimientos", "metric": "nacidos_vivos"},
                     {"value": "pct", "label": "% del total", "metric": "nacidos_vivos",
                      "percent": True, "unidad": "%"}]},
             ],
             "unidad": "nacimientos"},
            {"id": "sal-nv-depto", "type": "barh",
             "title": "Nacidos vivos por departamento",
             "descr": "Ranking de departamentos por nacimientos, según el departamento de "
                      "residencia de la madre, para el año seleccionado.",
             "x": "departamento", "seriesBy": None, "metrica": "nacidos_vivos_res", "fixed": {},
             "controls": [{"dim": "anio", "label": "Año", "kind": "year"}],
             "sort": "desc", "unidad": "nacimientos"},
            {"id": "sal-nv-serie", "type": "line",
             "title": "Nacidos vivos en el tiempo, por departamento",
             "descr": "Serie de nacimientos por departamento de residencia. La vista de grilla "
                      "compara los 23 departamentos a la vez.",
             "x": "anio", "seriesBy": None, "metrica": "nacidos_vivos_res", "fixed": {},
             "geoDim": "departamento",
             "controls": [
                 {"dim": "departamento", "label": "Departamento", "kind": "select",
                  "all": True, "allValue": "Salta", "allLabel": "Salta (provincia)"},
             ],
             "unidad": "nacimientos"},
            {"id": "sal-nv-ao", "type": "barh",
             "title": "Nacidos vivos por Área Operativa de residencia",
             "descr": "Apertura original de la fuente: la circunscripción sanitaria de cada "
                      "hospital cabecera, más fina que el departamento. Las 20 mayores.",
             "x": "area_operativa", "seriesBy": None, "metrica": "nacidos_vivos_res", "fixed": {},
             "controls": [{"dim": "anio", "label": "Año", "kind": "year"}],
             "sort": "desc", "topN": 20, "unidad": "nacimientos"},
            {"id": "sal-consultas", "type": "line",
             "title": "Consultas médicas",
             "descr": "Consultas atendidas en el subsector público y su relación con la población "
                      "estimada de la provincia.",
             "x": "anio", "seriesBy": None, "metrica": "consultas_por_habitante",
             "fixed": {"departamento": "Salta"},
             "controls": [{"kind": "metric", "label": "Medida",
                           "options": ["consultas_por_habitante", "consultas_medicas"]}],
             "unidad": "consultas/hab."},
            {"id": "sal-internacion", "type": "line",
             "title": "Internación en establecimientos públicos",
             "descr": "Rendimiento de la red pública de internación: camas disponibles, cuánto se "
                      "usan y cuántos pacientes egresan.",
             "x": "anio", "seriesBy": None, "metrica": "ocupacion_camas",
             "fixed": {"departamento": "Salta", "desagregacion": "Total"},
             "controls": [{"kind": "metric", "label": "Indicador",
                           "options": ["ocupacion_camas", "camas_disponibles", "egresos",
                                       "giro_camas", "permanencia_promedio",
                                       "tasa_mortalidad_hospitalaria"]}],
             "unidad": "%"},
            {"id": "sal-internacion-depto", "type": "barh",
             "title": "Internación por departamento (2025)",
             "descr": "Los 53 establecimientos públicos con internación, agregados a su "
                      "departamento. La fuente publica este detalle sólo para 2025, por eso el "
                      "año está fijo. Los cocientes se recalculan sobre los totales del "
                      "departamento, no se promedian entre hospitales.",
             "x": "departamento", "seriesBy": None, "metrica": "ocupacion_camas",
             "fixed": {"anio": 2025},
             "controls": [{"kind": "metric", "label": "Indicador",
                           "options": ["ocupacion_camas", "camas_disponibles", "egresos",
                                       "giro_camas", "permanencia_promedio",
                                       "tasa_mortalidad_hospitalaria"]}],
             "sort": "desc", "unidad": "%"},
        ],
    },
    # ======================================================================
    # Temas sociales (Dimensiones I-IV de las notas técnicas de indicadores sociales):
    # xlsx estáticos, un corte por departamento. Los KPIs muestran el NIVEL (no hay
    # período previo con qué comparar), salvo la tasa anual de suicidio.
    # ======================================================================
    {
        "id": "condiciones-vida",
        # Fuente CNPV: la frecuencia es intercensal, no anual. Esta planilla sólo trae 2022, así
        # que la variación queda «sin base»; la comparación con 2010 está en «pdes-privacion».
        "frecuencia": "Intercensal",
        "subeje": "Condiciones de vida",
        "area": "social",
        "eje_pdes": "sociocultural",
        "title": "Condiciones de vida de los hogares",
        "resumen": (
            "Qué proporción de los hogares de cada departamento tiene necesidades básicas "
            "insatisfechas (NBI), vive en hacinamiento, no tiene agua por cañería o inodoro con "
            "descarga, no es dueña de su vivienda o no tiene computadora ni internet. Datos del "
            "Censo 2022: es una foto, no una serie."
        ),
        "resumen_corto": "Privación material de los hogares (NBI, vivienda, servicios, TIC), por departamento.",
        "fuente": "CESS sobre la base del Censo Nacional de Población, Hogares y Viviendas 2022 (INDEC/REDATAM)",
        "fuente_url": "https://redatam.indec.gob.ar/",
        "cobertura": "2022 (Censo)",
        "keywords": [
            "condiciones de vida", "pobreza estructural", "NBI", "necesidades básicas insatisfechas",
            "hacinamiento", "vivienda", "agua", "agua potable", "cañería", "inodoro", "baño",
            "saneamiento", "tenencia de la vivienda", "propietarios", "inquilinos", "clima educativo",
            "computadora", "tablet", "internet", "celular", "brecha digital", "hogares", "censo 2022",
            "privación",
        ],
        "kpis": [
            {"ficha": "I.1", "label": "Hogares con NBI", "metrica": "pct_hogares",
             "fixed": {"departamento": "Salta", "indicador": "NBI"}, "year": "latest",
             "unidad": "% de hogares", "format": "int", "display": "nivel", "sentido": "menor_mejor",
             "meta_2030": 10, "meta_2030_nota": "El PDES fija la meta al Censo 2030."},
            {"ficha": "I.2", "label": "Hogares con hacinamiento crítico", "metrica": "pct_hogares",
             "fixed": {"departamento": "Salta", "indicador": "Hacinamiento crítico"}, "year": "latest",
             "unidad": "% de hogares", "format": "int", "display": "nivel", "sentido": "menor_mejor",
             "meta_2030": 4, "meta_2030_nota": "El PDES fija la meta al Censo 2030."},
            {"ficha": "I.6", "label": "Hogares sin agua por cañería en la vivienda", "metrica": "pct_hogares",
             "fixed": {"departamento": "Salta", "indicador": "Sin agua por cañería en la vivienda"},
             "year": "latest", "unidad": "% de hogares", "format": "int", "display": "nivel",
             "sentido": "menor_mejor",
             # Sin meta: la del PDES es de cobertura de agua de RED (93 %) y pasó al indicador
             # de personas sin agua de red pública del tablero «pdes-privacion».
             "tabla_nota": "Agua por cañería dentro de la vivienda, cualquiera sea su "
                           "procedencia. La meta del PDES de agua de red está en el indicador "
                           "de personas sin agua de red pública."},
            {"ficha": "I.10", "label": "Hogares sin internet en la vivienda", "metrica": "pct_hogares",
             "fixed": {"departamento": "Salta", "indicador": "Sin internet en la vivienda"},
             "year": "latest", "unidad": "% de hogares", "format": "int", "display": "nivel",
             "sentido": "menor_mejor"},
            {"ficha": "I.5", "label": "Hogares con clima educativo bajo", "metrica": "pct_hogares",
             "tabla_label": "Hogares con clima educativo bajo o muy bajo",
             "fixed": {"departamento": "Salta", "indicador": "Clima educativo bajo o muy bajo"},
             "year": "latest", "unidad": "% de hogares", "format": "int", "display": "nivel",
             "sentido": "menor_mejor"},
        ],
        "charts": [
            {"id": "cv-ranking", "type": "barh",
             "title": "Privación de los hogares por departamento",
             "descr": "Ranking de departamentos según la carencia elegida. Censo 2022.",
             "x": "departamento", "seriesBy": None, "metrica": "pct_hogares", "fixed": {},
             "controls": [
                 {"dim": "indicador", "label": "Carencia", "kind": "select", "default": "NBI"},
                 {"kind": "metric", "label": "Valores", "options": ["pct_hogares", "hogares_priv"]},
             ],
             "sort": "desc", "unidad": "% de hogares"},
            {"id": "cv-perfil", "type": "barh",
             "title": "Perfil de carencias",
             "descr": "Todas las carencias juntas, para la provincia o el departamento elegido.",
             "x": "indicador", "seriesBy": None, "metrica": "pct_hogares", "fixed": {},
             "controls": [
                 {"dim": "departamento", "label": "Departamento", "kind": "select",
                  "all": True, "allValue": "Salta", "allLabel": "Salta (provincia)"},
             ],
             "sort": "desc", "unidad": "% de hogares"},
        ],
    },
    # ======================================================================
    {
        "id": "salud-reproduccion",
        "subeje": "Salud",
        "area": "social",
        "eje_pdes": "sociocultural",
        "title": "Salud y reproducción por departamento",
        "resumen": (
            "Cuánto vive y de qué muere la población de cada departamento: esperanza de vida, "
            "mortalidad general y ajustada por edad, mortalidad prematura, infantil y materna, "
            "y por enfermedades cardiovasculares, cáncer y diabetes. Suma la fecundidad, incluida "
            "la adolescente. Son tasas medias del trienio 2021-2023: una foto, no una serie."
        ),
        "resumen_corto": "Esperanza de vida, mortalidad y fecundidad por departamento (2021-2023).",
        "fuente": "CESS sobre la base de defunciones y nacimientos 2021-2023 (DEIS, Ministerio de Salud) y Censo 2022 (INDEC)",
        "fuente_url": "https://www.argentina.gob.ar/salud/deis",
        "cobertura": "2021–2023 (trienio)",
        "keywords": [
            "salud", "esperanza de vida", "mortalidad", "tasa de mortalidad", "mortalidad ajustada",
            "mortalidad prematura", "años potenciales de vida perdidos", "APVP", "mortalidad infantil",
            "TMI", "mortalidad materna", "menores de 5", "bajo peso al nacer", "cardiovascular",
            "cáncer", "diabetes", "fecundidad", "natalidad", "embarazo adolescente",
            "madres adolescentes", "maternidad", "brecha territorial", "DEIS",
        ],
        "kpis": [
            {"ficha": "II.1", "label": "Esperanza de vida al nacer", "metrica": "esperanza_vida",
             "fixed": {"departamento": "Salta", "sexo": "Total"}, "year": "latest",
             "unidad": "años", "format": "int", "display": "nivel", "sentido": "mayor_mejor"},
            # II.8 (mortalidad infantil) pasó al tablero «pdes-salud»: trienios 2018-20 y 2021-23.
            {"ficha": "II.7", "label": "Mortalidad materna", "metrica": "rmm", "fixed": {"departamento": "Salta"},
             "year": "latest", "unidad": "por cien mil nacidos vivos", "format": "int",
             "display": "nivel", "sentido": "menor_mejor"},
            {"ficha": "II.5", "label": "Mortalidad prematura (30 a 69 años)", "metrica": "mort_prematura",
             "fixed": {"departamento": "Salta"}, "year": "latest", "unidad": "por cien mil hab.",
             "format": "int", "display": "nivel", "sentido": "menor_mejor"},
            # II.18 (fecundidad adolescente) pasó al tablero «pdes-salud».
        ],
        "charts": [
            {"id": "sr-vida-mortalidad", "type": "barh",
             "title": "Esperanza de vida y mortalidad general",
             "descr": "Ranking de departamentos. La mortalidad ajustada por edad permite comparar "
                      "departamentos con poblaciones de distinta edad; la razón compara cada uno "
                      "contra la provincia (1 = igual).",
             "x": "departamento", "seriesBy": None, "metrica": "esperanza_vida", "fixed": {},
             "controls": [
                 {"kind": "metric", "label": "Indicador",
                  "options": ["esperanza_vida", "tasa_mort_ajustada", "tasa_bruta_mort",
                              "razon_brecha_mort"]},
                 {"dim": "sexo", "label": "Sexo", "kind": "select", "default": "Total"},
             ],
             "sort": "desc", "unidad": "años"},
            {"id": "sr-sexo", "type": "bar",
             "title": "Varones y mujeres por departamento",
             "descr": "La brecha entre sexos en esperanza de vida y mortalidad.",
             "x": "departamento", "seriesBy": "sexo", "metrica": "esperanza_vida", "fixed": {},
             "seriesExclude": ["Total"],
             "controls": [
                 {"kind": "metric", "label": "Indicador",
                  "options": ["esperanza_vida", "tasa_mort_ajustada", "tasa_bruta_mort"]},
             ],
             "unidad": "años"},
            {"id": "sr-causas", "type": "barh",
             "title": "Mortalidad prematura y por causas",
             "descr": "Tasas medias anuales por cien mil habitantes, trienio 2021-2023.",
             "x": "departamento", "seriesBy": None, "metrica": "mort_prematura", "fixed": {},
             "controls": [
                 {"kind": "metric", "label": "Indicador",
                  "options": ["mort_prematura", "apvp", "mort_cardiovascular", "mort_cancer",
                              "mort_diabetes"]},
             ],
             "sort": "desc", "unidad": "por cien mil hab."},
            {"id": "sr-materno-infantil", "type": "barh",
             "title": "Salud materno-infantil",
             "descr": "Mortalidad infantil, de menores de 5 años y materna, y bajo peso al nacer. "
                      "En departamentos con pocos nacimientos un solo caso mueve mucho la tasa.",
             "x": "departamento", "seriesBy": None, "metrica": "tmi", "fixed": {},
             "controls": [
                 {"kind": "metric", "label": "Indicador",
                  "options": ["tmi", "mort_menores5", "rmm", "pct_bajo_peso"]},
             ],
             "sort": "desc", "unidad": "por mil nacidos vivos"},
            {"id": "sr-fecundidad", "type": "barh",
             "title": "Fecundidad",
             "descr": "Hijos por mujer, nacimientos por mujer en edad fértil y fecundidad adolescente.",
             "x": "departamento", "seriesBy": None, "metrica": "tgf", "fixed": {},
             "controls": [
                 {"kind": "metric", "label": "Indicador",
                  "options": ["tgf", "tasa_gral_fec", "fec_15_19", "fec_10_14",
                              "pct_madres_adolesc", "edad_media_mat"]},
             ],
             "sort": "desc", "unidad": "hijos por mujer"},
            {"id": "sr-tef", "type": "bar",
             "title": "Fecundidad por edad de la madre",
             "descr": "Nacimientos por cada mil mujeres de cada grupo de edad.",
             "x": "edad", "seriesBy": None, "metrica": "tef", "fixed": {},
             "seriesExclude": ["Total"], "exclude": ["Total"],
             "controls": [
                 {"dim": "departamento", "label": "Departamento", "kind": "select",
                  "all": True, "allValue": "Salta", "allLabel": "Salta (provincia)"},
             ],
             "unidad": "por mil mujeres"},
        ],
    },
    # ======================================================================
    {
        "id": "educacion-aprendizajes",
        "subeje": "Educación",
        "area": "social",
        "eje_pdes": "sociocultural",
        "title": "Trayectorias y aprendizajes por departamento",
        "resumen": (
            "Cómo avanzan los alumnos de primaria y secundaria en cada departamento (repitencia, "
            "egreso, alumnos por escuela y por docente) y qué aprenden: resultados de las pruebas "
            "Aprender de 6.º grado en Lengua y Matemática, sobreedad y nivel socioeconómico. "
            "Datos de 2025: una foto, no una serie."
        ),
        "resumen_corto": "Repitencia, egreso y resultados Aprender 2025, por departamento.",
        "fuente": "CESS sobre la base del Relevamiento Anual 2025 y Aprender 2025 (Ministerio de Educación de la Nación)",
        "fuente_url": "https://www.argentina.gob.ar/capital-humano/educacion/informacion-y-evaluacion-educativa",
        "cobertura": "2025",
        "keywords": [
            "educación", "aprendizajes", "Aprender", "pruebas Aprender", "lengua", "matemática",
            "desempeño", "satisfactorio", "repitencia", "egreso", "tasa de egreso", "sobreedad",
            "nivel socioeconómico", "alumnos por docente", "alumnos por escuela", "extranjeros",
            "primaria", "secundaria", "6to grado", "calidad educativa",
        ],
        "kpis": [
            # III.2 (repitencia en secundaria) pasó al tablero «pdes-educacion»: 2018 y 2025.
            {"ficha": "III.3", "label": "Tasa de egreso aparente de secundaria", "metrica": "tasa_egreso_aparente",
             "fixed": {"departamento": "Salta", "nivel": "Secundaria"}, "year": "latest",
             "unidad": "%", "format": "int", "display": "nivel", "sentido": "mayor_mejor"},
            {"ficha": "III.7", "label": "Lengua: satisfactorio o avanzado", "metrica": "pct_satisf_lengua",
             "tabla_label": "Aprender 6.º grado, Lengua: alumnos en nivel satisfactorio o avanzado",
             "fixed": {"departamento": "Salta"}, "year": "latest", "unidad": "% de alumnos",
             "format": "int", "display": "nivel", "sentido": "mayor_mejor"},
            # III.8 (Aprender Matemática) pasó al tablero «pdes-educacion»: 2018 y 2025.
        ],
        "charts": [
            {"id": "ea-trayectorias", "type": "barh",
             "title": "Trayectorias escolares y recursos",
             "descr": "Ranking de departamentos para el nivel elegido. Relevamiento Anual 2025.",
             "x": "departamento", "seriesBy": None, "metrica": "pct_repitencia", "fixed": {},
             "controls": [
                 {"kind": "metric", "label": "Indicador",
                  "options": ["pct_repitencia", "tasa_egreso_aparente", "alumnos_cargo",
                              "alumnos_establecimiento", "pct_extranjeros", "matricula"]},
                 {"dim": "nivel", "label": "Nivel", "kind": "select", "default": "Secundaria"},
             ],
             "sort": "desc", "unidad": "% de la matrícula"},
            {"id": "ea-aprender-ranking", "type": "barh",
             "title": "Aprender 2025: alumnos con desempeño satisfactorio o avanzado",
             "descr": "Alumnos de 6.º grado que alcanzan al menos el nivel satisfactorio. Los "
                      "departamentos sin dato confiable no aparecen.",
             "x": "departamento", "seriesBy": None, "metrica": "pct_satisf_lengua", "fixed": {},
             "controls": [
                 {"kind": "metric", "label": "Área", "options": ["pct_satisf_lengua", "pct_satisf_mat"]},
             ],
             "sort": "desc", "unidad": "% de alumnos"},
            {"id": "ea-aprender-dist", "type": "stacked-bar",
             "title": "Aprender 2025: distribución de los alumnos de 6.º grado",
             "descr": "Cómo se reparten los alumnos entre niveles de desempeño, años de sobreedad "
                      "o quintiles de nivel socioeconómico, en cada departamento.",
             "x": "departamento", "seriesBy": "categoria", "metrica": "aprender_lengua",
             "fixed": {}, "seriesExclude": ["Total"], "stack": True, "yMax": 100,
             "controls": [
                 {"kind": "metric", "label": "Distribución",
                  "options": ["aprender_lengua", "aprender_matematica", "aprender_sobreedad",
                              "aprender_nse"]},
             ],
             "unidad": "% de alumnos"},
        ],
    },
    # ======================================================================
    {
        "id": "seguridad",
        "subeje": "Seguridad",
        "area": "social",
        "eje_pdes": "sociocultural",
        "title": "Seguridad: suicidios y siniestros viales",
        "resumen": (
            "Cuántas personas mueren por suicidio y por lesiones de tránsito en Salta. Incluye "
            "la serie anual provincial de suicidios desde 2017, las tasas por departamento, "
            "sexo y edad (adolescentes), y cómo y dónde ocurren. La mortalidad por tránsito es la "
            "media del trienio 2021-2023."
        ),
        "resumen_corto": "Suicidios (2017-2024) y mortalidad por lesiones de tránsito, por departamento.",
        "fuente": ("CESS sobre la base del Sistema de Alerta Temprana de Suicidios (SATSSBU, "
                   "suicidios 2017-2024), DEIS (defunciones 2021-2023) y Censo 2022 (INDEC)"),
        "fuente_url": "",
        "cobertura": "2017–2024",
        "keywords": [
            "seguridad", "suicidio", "suicidios", "salud mental", "suicidio adolescente",
            "adolescentes", "razón de masculinidad", "ahorcamiento", "lesiones de tránsito",
            "siniestros viales", "accidentes de tránsito", "seguridad vial", "muertes violentas",
            "causas externas", "SATSSBU",
        ],
        "kpis": [
            {"ficha": "IV.9", "label": "Tasa de suicidio", "metrica": "tasa_suicidio_anual",
             "tabla_label": "Tasa de suicidio (por cien mil habitantes)",
             "fixed": {"departamento": "Salta"}, "year": "latest", "unidad": "por cien mil hab.",
             "format": "int", "display": "nivel", "sentido": "menor_mejor",
             "geo": "Provincia"},
            {"ficha": "IV.5", "label": "Tasa de suicidio adolescente (10 a 19)", "metrica": "tasa_suicidio_adolesc",
             "fixed": {"departamento": "Salta"}, "year": "latest",
             "unidad": "por cien mil hab. de 10 a 19", "format": "int", "display": "nivel",
             "sentido": "menor_mejor"},
            {"ficha": "IV.4", "label": "Razón de suicidio varones / mujeres", "metrica": "razon_masc_suicidio",
             "fixed": {"departamento": "Salta"}, "year": "latest", "unidad": "veces",
             "format": "int", "display": "nivel", "sentido": "neutro"},
            {"ficha": "IV.10", "label": "Mortalidad por lesiones de tránsito", "metrica": "tasa_mort_transito",
             "fixed": {"departamento": "Salta"}, "year": "latest", "unidad": "por cien mil hab.",
             "format": "int", "display": "nivel", "sentido": "menor_mejor"},
        ],
        "charts": [
            {"id": "seg-serie", "type": "line",
             "title": "Suicidios en la provincia, 2017-2024",
             "descr": "Serie provincial: por departamento los casos por año son demasiado pocos "
                      "para una tasa anual confiable. La tasa usa la población del Censo 2022.",
             "x": "anio", "seriesBy": None, "metrica": "tasa_suicidio_anual",
             "fixed": {"departamento": "Salta"},
             "controls": [{"kind": "metric", "label": "Valores",
                           "options": ["tasa_suicidio_anual", "suicidios_anual"]}],
             "unidad": "por cien mil hab."},
            {"id": "seg-ranking", "type": "barh",
             "title": "Suicidios por departamento",
             "descr": "Tasas medias anuales y composición de los casos, 2017-2024 (la tasa del "
                      "trienio, 2021-2023). En departamentos chicos pocos casos mueven mucho la tasa.",
             "x": "departamento", "seriesBy": None, "metrica": "tasa_suicidio_1724", "fixed": {},
             "controls": [
                 {"kind": "metric", "label": "Indicador",
                  "options": ["tasa_suicidio_1724", "tasa_suicidio_trienio", "tasa_suicidio_adolesc",
                              "pct_suicidio_adolesc", "razon_masc_suicidio", "pct_ahorcamiento",
                              "pct_domicilio", "suicidios_1724"]},
             ],
             "sort": "desc", "unidad": "por cien mil hab."},
            {"id": "seg-sexo", "type": "bar",
             "title": "Tasa de suicidio de varones y mujeres",
             "descr": "Tasa media anual 2017-2024 por sexo y departamento.",
             "x": "departamento", "seriesBy": "sexo", "metrica": "tasa_suicidio_1724", "fixed": {},
             "seriesExclude": ["Total"], "controls": [],
             "unidad": "por cien mil hab."},
            {"id": "seg-metodo", "type": "barh",
             "title": "Cómo y dónde ocurren los suicidios",
             "descr": "Casos en la provincia, 2017-2024.",
             "x": "categoria", "seriesBy": None, "metrica": "suicidios_metodo",
             "fixed": {"departamento": "Salta"}, "exclude": ["Total"],
             "controls": [{"kind": "metric", "label": "Según",
                           "options": ["suicidios_metodo", "suicidios_lugar"]}],
             "sort": "desc", "unidad": "casos"},
            {"id": "seg-transito", "type": "barh",
             "title": "Mortalidad por lesiones de tránsito",
             "descr": "Tasa media anual del trienio 2021-2023, no ajustada por edad.",
             "x": "departamento", "seriesBy": None, "metrica": "tasa_mort_transito", "fixed": {},
             "controls": [{"kind": "metric", "label": "Valores",
                           "options": ["tasa_mort_transito", "def_transito"]}],
             "sort": "desc", "unidad": "por cien mil hab."},
        ],
    },

    # ======================================================================
    {
        "id": "seguridad-vial",
        "subeje": "Seguridad",
        "area": "social",
        "eje_pdes": "sociocultural",
        "title": "Seguridad vial",
        "resumen": (
            "Muertos y heridos en siniestros viales en Salta según la Agencia Nacional de Seguridad Vial."
            " Tasas cada 100 mil habitantes y cada 10 mil vehículos"
            "Perfil de las víctimas fatales según movilidad."
        ),
        "resumen_corto": "Cuántos mueren en las rutas y las calles de Salta, y cómo se movían.",
        "advertencia": (
            "Siniestros reportados por provincia. Agencia Nacional de Seguridad Vial (ANSV)."
        ),
        "fuente": "Agencia Nacional de Seguridad Vial (ANSV)",
        "fuente_url": "https://www.argentina.gob.ar/seguridadvial/observatoriovialnacional/anuarios",
        "cobertura": "2016–2025",
        "keywords": [
            "seguridad vial", "siniestros viales", "accidentes de tránsito", "víctimas fatales",
            "muertos en accidentes", "motociclistas", "moto", "ciclistas", "bicicleta",
            "peatones", "tasa de mortalidad vial", "siniestralidad", "ANSV", "observatorio vial",
            "heridos", "lesionados", "parque automotor", "tránsito", "rutas", "casco",
        ],
        "kpis": [
            {"label": "Víctimas fatales en siniestros viales",
             "tabla_label": "Víctimas fatales en siniestros viales",
             "metrica": "victimas_fatales",
             "fixed": {"jurisdiccion": "Salta", "tipo_usuario": "Total"},
             "year": "latest", "unidad": "personas", "format": "int",
             "display": "nivel", "sentido": "menor_mejor", "geo": "Provincia"},
            {"label": "Tasa de mortalidad vial",
             "tabla_label": "Tasa de mortalidad vial (por cien mil habitantes)",
             "metrica": "tasa_mortalidad_100mil",
             "fixed": {"jurisdiccion": "Salta", "tipo_usuario": "Total"},
             "year": "latest", "unidad": "por cien mil hab.", "format": "dec1",
             "display": "nivel", "sentido": "menor_mejor", "geo": "Provincia",
             "grafico": "sv-tasa-comparada"},
            {"label": "Víctimas fatales motociclistas",
             "tabla_label": "Víctimas fatales motociclistas",
             "tabla_nota": "La ANSV dejó de abrir el tipo de usuario de la vía por jurisdicción "
                           "después de 2022, así que este indicador se detiene ahí mientras los "
                           "demás llegan a 2025.",
             "metrica": "victimas_fatales",
             "fixed": {"jurisdiccion": "Salta", "tipo_usuario": "Motociclista"},
             "year": "latest", "unidad": "personas", "format": "int",
             "display": "nivel", "sentido": "menor_mejor", "geo": "Provincia",
             "grafico": "sv-usuario"},
        ],
        "charts": [
            {"id": "sv-tasa-comparada", "type": "line",
             "title": "Mortalidad vial: Salta, el NOA y el país",
             "descr": "Víctimas fatales cada 100 mil habitantes. El NOA son las seis provincias "
                      "que agrupa la propia ANSV, y su tasa es cociente de agregados: víctimas "
                      "fatales del NOA sobre población del NOA, no promedio de las seis tasas.",
             "x": "anio", "seriesBy": "ambito", "metrica": "tasa_mortalidad_100mil",
             "fixed": {"tipo_usuario": "Total"},
             "seriesExclude": ["Otra jurisdicción"],
             "controls": [], "unidad": "por cien mil hab."},
            {"id": "sv-salta", "type": "line",
             "title": "Víctimas y siniestros fatales en Salta",
             "descr": "Siempre hay más víctimas que siniestros, porque en un mismo hecho puede "
                      "morir más de una persona. La ANSV no abrió los siniestros fatales por "
                      "jurisdicción en 2025.",
             "x": "anio", "seriesBy": None, "metrica": "victimas_fatales",
             "fixed": {"jurisdiccion": "Salta", "tipo_usuario": "Total"},
             "controls": [{"kind": "metric", "label": "Valores",
                           "options": ["victimas_fatales", "siniestros_fatales"]}],
             "unidad": "personas"},
            {"id": "sv-usuario", "type": "stacked-area",
             "title": "Víctimas fatales según cómo se movían",
             "descr": "Cuatro de cada diez muertos en las calles y rutas de Salta iban en moto. "
                      "«Otros vehículos» incluye camioneta, utilitario, transporte de carga y de "
                      "pasajeros. Se corta en 2022, que es hasta donde la ANSV lo abre por "
                      "provincia.",
             "x": "anio", "seriesBy": "tipo_usuario", "metrica": "victimas_fatales",
             "fixed": {"jurisdiccion": "Salta"},
             "seriesExclude": ["Total"], "stack": True,
             "controls": [], "unidad": "personas"},
            {"id": "sv-vehiculos", "type": "line",
             "title": "Mortalidad vial por vehículo registrado",
             "descr": "Mirado por vehículo y no por habitante, el cuadro cambia: pesa el tamaño "
                      "del parque. Las dos tasas no son intercambiables. La de la ANSV usa el "
                      "parque total —autos, motos, acoplados y maquinarias— y se corta en 2023, "
                      "que es cuando dejó de publicarla. La otra la calcula el Monitor sobre el "
                      "parque automotor de la DNRPA, que no incluye motos: da más alta porque el "
                      "denominador es menor, pero llega hasta 2025 y su denominador está "
                      "publicado para las tres jurisdicciones.",
             "x": "anio", "seriesBy": "ambito", "metrica": "tasa_fatalidad_10mil_automotor",
             "fixed": {"tipo_usuario": "Total"},
             "seriesExclude": ["Otra jurisdicción"],
             "controls": [{"kind": "metric", "label": "Denominador",
                           "options": ["tasa_fatalidad_10mil_automotor",
                                       "tasa_fatalidad_10mil_veh"]}],
             "unidad": "por diez mil automotores"},
            {"id": "sv-ranking", "type": "barh",
             "title": "Jurisdicciones (ranking)",
             "descr": "Las 24 jurisdicciones ordenadas en el año elegido. El total del país y el "
                      "NOA quedan fuera del ranking porque son agregados.",
             "x": "jurisdiccion", "seriesBy": None, "metrica": "tasa_mortalidad_100mil",
             "fixed": {"tipo_usuario": "Total"},
             "exclude": ["Total del país", "NOA"],
             "controls": [
                 {"dim": "anio", "label": "Año", "kind": "year"},
                 {"kind": "metric", "label": "Indicador",
                  "options": ["tasa_mortalidad_100mil", "tasa_siniestralidad_fatal_100mil",
                              "tasa_fatalidad_10mil_veh", "victimas_fatales",
                              "siniestros_fatales"]},
             ],
             "sort": "desc", "unidad": "por cien mil hab."},
            {"id": "sv-lesionados", "type": "line",
             "title": "Siniestros y personas heridas en Salta",
             "descr": "Lo que no termina en muerte. Es la parte más despareja de la fuente: "
                      "depende de que cada provincia registre los siniestros con lesionados, y "
                      "varias dejaron de hacerlo. Corta en 2022.",
             "x": "anio", "seriesBy": None, "metrica": "personas_heridas",
             "fixed": {"jurisdiccion": "Salta", "tipo_usuario": "Total"},
             "controls": [{"kind": "metric", "label": "Valores",
                           "options": ["personas_heridas", "siniestros_con_lesionados",
                                       "siniestros_con_victimas"]}],
             "unidad": "personas"},
        ],
    },

    # ======================================================================
    {
        "id": "patentamiento",
        "ciiu": "G",
        "area": "economico",
        "eje_pdes": "economico-productivo",
        "title": "Patentamiento de vehículos",
        "resumen": (
            "Vehículos 0 km inscriptos y vehículos usados transferidos en Salta según los "
            "registros de la propiedad del automotor, mensual, abierto en autos, motos y "
            "maquinarias, con el parque automotor de la provincia y la tasa con que se renueva."
        ),
        "resumen_corto": "Cuántos vehículos se patentan en Salta, y cuántos de esos son motos.",
        "advertencia": (
            "El patentamiento se desploma en diciembre y se dispara en enero, todos los años y en "
            "todo el país: inscribir en enero da el año modelo nuevo y eso vale en la reventa. Es "
            "estacionalidad de la fuente, no un salto del dato, y por eso conviene mirarlo "
            "trimestral o anual. Además el parque automotor no incluye motos, así que la tasa de "
            "renovación se calcula sólo sobre autos."
        ),
        "fuente": "Dirección Nacional de los Registros Nacionales de la Propiedad del Automotor (DNRPA)",
        "fuente_url": "https://datos.jus.gob.ar/dataset/estadistica-de-tramites-de-automotores",
        "cobertura": "2000–2026",
        "keywords": [
            "patentamiento", "patentamientos", "inscripciones iniciales", "0 km", "cero kilómetro",
            "transferencias", "usados", "autos", "automóviles", "motos", "motovehículos",
            "maquinarias", "parque automotor", "DNRPA", "registro automotor", "vehículos",
            "consumo durable", "concesionarias", "venta de autos", "renovación de la flota",
        ],
        "tags": ["actividad-productividad"],
        "kpis": [
            {"label": "Vehículos patentados", "tabla_label": "Vehículos patentados (0 km)",
             "metrica": "inscripciones_iniciales",
             "fixed": {"grano": "trimestral", "categoria": "Total"},
             "cmp": "quarter", "year": "latest", "unidad": "vehículos", "format": "int",
             "geo": "Provincia"},
            {"label": "Motos patentadas", "tabla_label": "Motos patentadas (0 km)",
             "tabla_nota": "Dos de cada tres vehículos que se patentan en Salta son motos. Es el "
                           "mismo parque que explica que el 42 % de las víctimas fatales de "
                           "siniestros viales de la provincia sean motociclistas.",
             "metrica": "inscripciones_iniciales",
             "fixed": {"grano": "trimestral", "categoria": "Motos"},
             "cmp": "quarter", "year": "latest", "unidad": "vehículos", "format": "int",
             "geo": "Provincia", "grafico": "pat-categoria"},
            {"label": "Parque automotor", "tabla_label": "Parque automotor (automotores)",
             "tabla_nota": "Automotores en condiciones registrales de circular. No incluye motos: "
                           "la DNRPA no publica el parque de motovehículos.",
             "metrica": "parque_automotor",
             "fixed": {"grano": "trimestral", "categoria": "Autos"},
             "cmp": "quarter", "year": "latest", "unidad": "automotores", "format": "int",
             "geo": "Provincia", "grafico": "pat-parque"},
        ],
        "charts": [
            {"id": "pat-total", "type": "line",
             "title": "Vehículos patentados y transferidos en Salta",
             "descr": "Inscripciones iniciales son vehículos 0 km; transferencias son cambios de "
                      "titular de usados. La serie del total arranca en septiembre de 2013, que "
                      "es desde cuándo la DNRPA publica las tres categorías.",
             "x": "trimestre", "seriesBy": None, "metrica": "inscripciones_iniciales",
             "fixed": {"grano": "trimestral", "categoria": "Total"},
             "controls": [
                 {"kind": "freq", "label": "Frecuencia", "default": "trimestral", "options": [
                     {"value": "trimestral", "label": "Trimestral", "x": "trimestre", "grano": "trimestral"},
                     {"value": "mensual", "label": "Mensual", "x": "mes", "grano": "mensual"},
                     {"value": "anual", "label": "Anual", "x": "anio", "grano": "anual"}]},
                 {"kind": "metric", "label": "Operación",
                  "options": ["inscripciones_iniciales", "transferencias"]},
             ],
             "unidad": "vehículos"},
            {"id": "pat-categoria", "type": "stacked-area",
             "title": "Patentamiento por tipo de vehículo",
             "descr": "Autos, motos y maquinarias, apilados. Las motos entran a la serie en 2007 "
                      "y las maquinarias en septiembre de 2013, que es cuando la DNRPA empieza a "
                      "publicarlas: antes de esas fechas la categoría no existe, no vale cero.",
             "x": "trimestre", "seriesBy": "categoria", "metrica": "inscripciones_iniciales",
             "fixed": {"grano": "trimestral"},
             "seriesExclude": ["Total"], "stack": True,
             "controls": [
                 {"kind": "freq", "label": "Frecuencia", "default": "trimestral", "options": [
                     {"value": "trimestral", "label": "Trimestral", "x": "trimestre", "grano": "trimestral"},
                     {"value": "mensual", "label": "Mensual", "x": "mes", "grano": "mensual"},
                     {"value": "anual", "label": "Anual", "x": "anio", "grano": "anual"}]},
                 {"kind": "metric", "label": "Operación",
                  "options": ["inscripciones_iniciales", "transferencias"]},
             ],
             "unidad": "vehículos"},
            {"id": "pat-motos-pct", "type": "line",
             "title": "Peso de las motos en el patentamiento",
             "descr": "Porcentaje de los vehículos 0 km patentados en Salta que son motos. Es el "
                      "dato que conecta con la seguridad vial: el parque de motos es el que "
                      "explica que cuatro de cada diez muertos en siniestros viales de la "
                      "provincia sean motociclistas.",
             "x": "trimestre", "seriesBy": None, "metrica": "pct_motos",
             "fixed": {"grano": "trimestral", "categoria": "Total"},
             "controls": [
                 {"kind": "freq", "label": "Frecuencia", "default": "trimestral", "options": [
                     {"value": "trimestral", "label": "Trimestral", "x": "trimestre", "grano": "trimestral"},
                     {"value": "mensual", "label": "Mensual", "x": "mes", "grano": "mensual"},
                     {"value": "anual", "label": "Anual", "x": "anio", "grano": "anual"}]},
             ],
             "unidad": "%"},
            {"id": "pat-usados", "type": "line",
             "title": "Usados por cada 0 km",
             "descr": "Transferencias de usados por cada vehículo nuevo patentado. Sube cuando el "
                      "0 km se vuelve inalcanzable y el mercado se mueve al usado.",
             "x": "trimestre", "seriesBy": None, "metrica": "transf_por_inscripcion",
             "fixed": {"grano": "trimestral", "categoria": "Total"},
             "controls": [
                 {"kind": "freq", "label": "Frecuencia", "default": "trimestral", "options": [
                     {"value": "trimestral", "label": "Trimestral", "x": "trimestre", "grano": "trimestral"},
                     {"value": "mensual", "label": "Mensual", "x": "mes", "grano": "mensual"},
                     {"value": "anual", "label": "Anual", "x": "anio", "grano": "anual"}]},
             ],
             "unidad": "veces"},
            {"id": "pat-parque", "type": "line",
             "title": "Parque automotor de Salta",
             "descr": "Automotores en condiciones registrales de circular a fin de cada mes. Es "
                      "un stock, así que al cambiar de frecuencia se promedia, no se suma. No "
                      "incluye motos: la DNRPA no publica el parque de motovehículos.",
             "x": "trimestre", "seriesBy": None, "metrica": "parque_automotor",
             "fixed": {"grano": "trimestral", "categoria": "Autos"},
             "controls": [
                 {"kind": "freq", "label": "Frecuencia", "default": "trimestral", "options": [
                     {"value": "trimestral", "label": "Trimestral", "x": "trimestre", "grano": "trimestral"},
                     {"value": "mensual", "label": "Mensual", "x": "mes", "grano": "mensual"},
                     {"value": "anual", "label": "Anual", "x": "anio", "grano": "anual"}]},
             ],
             "unidad": "automotores"},
            {"id": "pat-renovacion", "type": "line",
             "title": "Renovación de la flota",
             "descr": "Autos 0 km patentados cada mil automotores del parque. Numerador y "
                      "denominador son los dos automotor, así que la tasa cierra. Cuanto más "
                      "baja, más vieja se vuelve la flota que circula.",
             "x": "anio", "seriesBy": None, "metrica": "renovacion_1000",
             "fixed": {"grano": "anual", "categoria": "Autos"},
             "controls": [
                 {"kind": "freq", "label": "Frecuencia", "default": "anual", "options": [
                     {"value": "anual", "label": "Anual", "x": "anio", "grano": "anual"},
                     {"value": "trimestral", "label": "Trimestral", "x": "trimestre", "grano": "trimestral"}]},
             ],
             "unidad": "por mil automotores"},
        ],
    },

    # ======================================================================
    {
        "id": "azucar-alcohol",
        "ciiu": "C",
        "area": "economico",
        "eje_pdes": "economico-productivo",
        "title": "Producción de azúcar y alcohol",
        "resumen": (
            "Producción de los ingenios azucareros de Salta según el Centro Azucarero Argentino, "
            "anual desde 1990: caña molida, azúcar por tipo y alcohol, abierta por ingenio desde "
            "2010 —San Isidro en General Güemes y Tabacal en Orán— y comparada con Jujuy, "
            "Tucumán, el NOA y el total del país."
        ),
        "resumen_corto": "Cuánta caña muele Salta, y cuánta termina en azúcar y cuánta en alcohol.",
        "advertencia": (
            "El dato es por zafra, que va de mayo a mediados de noviembre. Desde 2016 la fuente "
            "informa caña molida bruta, y eso solo ya baja el azúcar por tonelada de caña cerca de "
            "un cuarto en todas las provincias. La apertura por ingenio empieza en 2010: entre "
            "1990 y 2002 la fuente intercambia los dos ingenios de Salta, aunque el total "
            "provincial sea correcto."
        ),
        "fuente": "Centro Azucarero Argentino (CAA)",
        "fuente_url": "https://centroazucarero.com.ar/produccion-de-azucar-2020-2029/",
        "cobertura": "1990–2025",
        "keywords": [
            "azúcar", "azucar", "alcohol", "bioetanol", "etanol", "caña", "caña de azúcar",
            "zafra", "ingenio", "ingenios", "sucroalcoholero", "agroindustria", "San Isidro",
            "Tabacal", "San Martín del Tabacal", "Campo Santo", "Orán", "General Güemes",
            "melaza", "azúcar orgánico", "azúcar refinado", "biocombustibles", "CAA", "molienda",
        ],
        "tags": ["actividad-productividad"],
        "kpis": [
            {"label": "Azúcar producido", "tabla_label": "Azúcar producido en Salta",
             "tabla_nota": "Zafra completa. San Isidro produce hoy más azúcar que Tabacal, que "
                           "destina casi toda su caña a alcohol.",
             "metrica": "azucar_total_t",
             "fixed": {"apertura": "provincia", "categoria": "Salta"},
             "year": "latest", "unidad": "toneladas", "format": "int", "geo": "Provincia"},
            {"label": "Alcohol producido", "tabla_label": "Alcohol producido en Salta",
             "tabla_nota": "Tabacal aporta más del 90 % del alcohol de la provincia. Una parte se "
                           "deshidrata como bioetanol para cortar las naftas.",
             "metrica": "alcohol_m3",
             "fixed": {"apertura": "provincia", "categoria": "Salta"},
             "year": "latest", "unidad": "m³", "format": "int", "geo": "Provincia",
             "grafico": "azu-ingenio"},
            {"label": "Caña molida", "tabla_label": "Caña de azúcar molida en Salta",
             "tabla_nota": "Caña bruta entrada a fábrica. Es la materia prima de las dos cadenas, "
                           "la del azúcar y la del alcohol.",
             "metrica": "cana_molida_t",
             "fixed": {"apertura": "provincia", "categoria": "Salta"},
             "year": "latest", "unidad": "toneladas", "format": "int", "geo": "Provincia"},
        ],
        "charts": [
            {"id": "azu-salta", "type": "line",
             "title": "Producción sucroalcoholera de Salta",
             "descr": "Caña molida, azúcar producido y alcohol producido en la provincia, por "
                      "zafra. La participación compara el azúcar de Salta con el del NOA (Jujuy, "
                      "Salta y Tucumán) y con el del país; desde que los ingenios del Litoral "
                      "dejan de moler, las dos medidas coinciden.",
             "x": "anio", "seriesBy": None, "metrica": "azucar_total_t",
             "fixed": {"apertura": "provincia", "categoria": "Salta"},
             "controls": [
                 {"kind": "metric", "label": "Medida",
                  "options": ["azucar_total_t", "cana_molida_t", "alcohol_m3",
                              "share_pais_pct", "share_noa_pct"]},
             ],
             "unidad": "toneladas"},
            {"id": "azu-ingenio", "type": "stacked-area",
             "title": "Los dos ingenios de Salta",
             "descr": "San Isidro, en Campo Santo (departamento General Güemes), y San Martín del "
                      "Tabacal, en Hipólito Yrigoyen (Orán). Es la ubicación de la fábrica, no la "
                      "del cañaveral. La serie empieza en 2010 porque antes la fuente intercambia "
                      "los dos ingenios.",
             "x": "anio", "seriesBy": "categoria", "metrica": "azucar_total_t",
             "fixed": {"apertura": "ingenio"},
             "seriesExclude": ["Total"], "stack": True,
             "controls": [
                 {"kind": "metric", "label": "Medida",
                  "options": ["azucar_total_t", "alcohol_m3", "cana_molida_t"]},
             ],
             "unidad": "toneladas"},
            {"id": "azu-destino", "type": "line",
             "title": "Qué sale de cada tonelada de caña",
             "descr": "Azúcar obtenido por tonelada de caña molida y litros de alcohol por esa "
                      "misma tonelada. El escalón de 2016 es de definición —la fuente pasa a "
                      "informar caña bruta y el cociente baja en todas las provincias—; lo que "
                      "distingue a Salta es que sigue bajando después, porque su caña va a "
                      "alcohol.",
             "x": "anio", "seriesBy": "categoria", "metrica": "azucar_por_cana_pct",
             "fixed": {"apertura": "provincia"},
             "seriesExclude": ["Litoral", "NOA"],
             "controls": [
                 {"kind": "metric", "label": "Medida",
                  "options": ["azucar_por_cana_pct", "alcohol_por_cana_l_t"]},
             ],
             "unidad": "%"},
            {"id": "azu-tipo", "type": "stacked-area",
             "title": "Azúcar de Salta por tipo",
             "descr": "El refinado y el orgánico recién se publican por separado desde 2023: antes "
                      "estaban dentro de «blanco», así que el quiebre de ese año es de cobertura y "
                      "no de producción. San Isidro es hoy uno de los mayores productores de "
                      "azúcar orgánico del país.",
             "x": "anio", "seriesBy": "categoria", "metrica": "azucar_total_t",
             "fixed": {"apertura": "tipo"}, "stack": True,
             "unidad": "toneladas"},
            {"id": "azu-provincias", "type": "stacked-area",
             "title": "Producción por provincia",
             "descr": "Tucumán, Jujuy, Salta y el Litoral —así llama el CAA a los tres ingenios de "
                      "Santa Fe, que dejan de moler en el tramo final de la serie—.",
             "x": "anio", "seriesBy": "categoria", "metrica": "azucar_total_t",
             "fixed": {"apertura": "provincia"},
             "seriesExclude": ["Total del país", "NOA"], "stack": True,
             "controls": [
                 {"kind": "metric", "label": "Medida",
                  "options": ["azucar_total_t", "cana_molida_t", "alcohol_m3"]},
             ],
             "unidad": "toneladas"},
            {"id": "azu-ranking", "type": "barh",
             "title": "Ingenios del país (ranking)",
             "descr": "Los ingenios del país ordenados por producción en la zafra seleccionada, "
                      "para ubicar a San Isidro y a Tabacal entre sus pares.",
             "x": "categoria", "seriesBy": None, "metrica": "azucar_total_t",
             "fixed": {"apertura": "ranking"},
             "controls": [
                 {"dim": "anio", "label": "Zafra", "kind": "year"},
                 {"kind": "metric", "label": "Medida",
                  "options": ["azucar_total_t", "alcohol_m3", "cana_molida_t"]},
             ],
             "sort": "desc", "unidad": "toneladas"},
        ],
    },
    # ======================================================================
    {
        "id": "obras-publicas",
        "ciiu": "F",
        "area": "construccion",
        "eje_pdes": "economico-productivo",
        "title": "Obras públicas finalizadas",
        "resumen": (
            "Las 2.389 obras públicas terminadas del padrón georreferenciado de la Jefatura de "
            "Gabinete, reclasificadas por el CESS en 31 tipos de obra —cordón cuneta, red de agua, "
            "escuelas, luminarias, defensas de río— y en qué se hizo con cada una: construir, "
            "ampliar, refaccionar o mantener. Abierto por departamento y por municipio."
        ),
        "resumen_corto": "Qué se construyó con obra pública en Salta, y en qué departamento.",
        "advertencia": (
            "Es un padrón al 17 de noviembre de 2026, no una serie: cubre las obras con avance "
            "100 % y el padrón trae 558 más en ejecución o licitación. Las categorías son una "
            "clasificación propia del CESS sobre el texto de cada obra, no un campo de la fuente, "
            "que publica un «tipo» de nueve valores donde «OTRAS» se lleva el 35 %. El monto es el "
            "de contrato en pesos corrientes y la fuente no informa la fecha del precio, así que "
            "no se deflacta ni se compara entre años: la medida comparable es la cantidad de obras."
        ),
        "frecuencia": "Toma única",
        "fuente": "Jefatura de Gabinete de Ministros de Salta",
        "fuente_url": ("https://datospublicos.salta.gob.ar/dataset/"
                       "a3ac6004-0430-42e3-ac16-50c9c5956083"),
        "cobertura": "Padrón 2020–2026",
        "keywords": [
            "obra pública", "obras públicas", "padrón de obras", "infraestructura",
            "cordón cuneta", "adoquinado", "bacheo", "pavimento", "veredas", "luminarias",
            "alumbrado público", "agua potable", "cloacas", "saneamiento", "núcleos húmedos",
            "conexiones domiciliarias", "canales", "desagües", "defensas", "encauzamiento",
            "viviendas", "escuelas", "hospitales", "plazas", "espacio público", "puentes",
            "caminos", "electrificación", "gas", "refacción", "ampliación", "inversión pública",
            "Jefatura de Gabinete", "datos abiertos",
        ],
        "tags": ["infraestructura-logistica"],
        "kpis": [
            {"label": "Obras finalizadas", "tabla_label": "Obras públicas finalizadas",
             "tabla_nota": "Padrón al 17 de noviembre de 2026, obras con avance 100 %. El padrón "
                           "incluye además 558 obras en ejecución o en licitación.",
             "metrica": "obras_n",
             "fixed": {"apertura": "total", "categoria": "Total",
                       "departamento": "Salta", "municipio": "Total Salta"},
             "year": "latest", "unidad": "obras", "format": "int", "geo": "Departamento"},
            {"label": "Monto contratado",
             "tabla_label": "Monto contratado de las obras públicas finalizadas",
             "tabla_nota": "Pesos corrientes del contrato, sumados sin deflactar porque la fuente "
                           "no informa la fecha del precio. Sirve para la composición del padrón, "
                           "no para comparar entre años.",
             "metrica": "monto_mill",
             "fixed": {"apertura": "total", "categoria": "Total",
                       "departamento": "Salta", "municipio": "Total Salta"},
             "year": "latest", "unidad": "millones de pesos corrientes", "format": "int",
             "geo": "Departamento"},
            {"label": "Obras en establecimientos educativos",
             "tabla_label": "Obras públicas finalizadas en establecimientos educativos",
             "tabla_nota": "Es el número que el padrón original no permitía calcular: 222 de "
                           "estas obras venían rotuladas «OTRAS» por la fuente.",
             "metrica": "obras_n",
             "fixed": {"apertura": "categoria", "categoria": "Establecimientos educativos",
                       "departamento": "Salta", "municipio": "Total Salta"},
             "year": "latest", "unidad": "obras", "format": "int", "geo": "Departamento",
             "grafico": "obr-categoria"},
        ],
        "charts": [
            {"id": "obr-categoria", "type": "barh",
             "title": "Qué se construyó",
             "descr": "Las obras terminadas por tipo de obra, según la clasificación que el CESS "
                      "arma leyendo el nombre y la descripción de cada una. La fuente publica un "
                      "campo «tipo» de nueve valores que no permite este corte. El selector abre "
                      "el mismo ranking para un departamento.",
             "x": "categoria", "seriesBy": None, "metrica": "obras_n",
             "fixed": {"apertura": "categoria", "departamento": "Salta",
                       "municipio": "Total Salta"},
             "controls": [
                 {"dim": "departamento", "label": "Departamento", "kind": "select",
                  "default": "Salta"},
                 {"kind": "mode", "label": "Valores", "default": "obras", "options": [
                     {"value": "obras", "label": "Obras", "metric": "obras_n",
                      "unidad": "obras"},
                     {"value": "monto", "label": "Monto", "metric": "monto_mill",
                      "unidad": "millones de pesos corrientes"},
                     {"value": "medio", "label": "Monto medio",
                      "metric": "monto_medio_mill",
                      "unidad": "millones de pesos corrientes"}]},
             ],
             "sort": "desc", "unidad": "obras"},
            {"id": "obr-otras", "type": "barh",
             "title": "Qué había adentro de «OTRAS»",
             "descr": "De las 2.389 obras terminadas, 841 vienen rotuladas «OTRAS» por la fuente, "
                      "que es su bolsa de residuo y el 35 % del padrón. Repartidas por tipo de "
                      "obra quedan así: un cuarto son escuelas. Las que ninguna regla alcanza "
                      "—98, el 4,1 %— quedan en «Otras obras».",
             "x": "categoria", "seriesBy": None, "metrica": "obras_n",
             "fixed": {"apertura": "otras", "departamento": "Salta",
                       "municipio": "Total Salta"},
             "sort": "desc", "unidad": "obras"},
            {"id": "obr-accion", "type": "barh",
             "title": "Construir, ampliar o refaccionar",
             "descr": "El segundo eje de la clasificación: qué se hizo con lo que se intervino. "
                      "«Sin especificar» no es un error del clasificador —un tercio de los "
                      "nombres del padrón dicen sólo el objeto, como «Cordón cuneta en barrio La "
                      "Esperanza», sin decir el verbo—.",
             "x": "categoria", "seriesBy": None, "metrica": "obras_n",
             "fixed": {"apertura": "accion", "departamento": "Salta",
                       "municipio": "Total Salta"},
             "controls": [
                 {"kind": "mode", "label": "Valores", "default": "obras", "options": [
                     {"value": "obras", "label": "Obras", "metric": "obras_n",
                      "unidad": "obras"},
                     {"value": "monto", "label": "Monto", "metric": "monto_mill",
                      "unidad": "millones de pesos corrientes"},
                     {"value": "medio", "label": "Monto medio",
                      "metric": "monto_medio_mill",
                      "unidad": "millones de pesos corrientes"}]},
             ],
             "sort": "desc", "unidad": "obras"},
            {"id": "obr-depto", "type": "barh",
             "title": "Obras por departamento",
             "descr": "Dónde están las obras terminadas. Es la ubicación declarada por la fuente; "
                      "los 23 departamentos tienen al menos una. El monto medio por obra separa "
                      "los departamentos con muchas obras chicas de los que tienen pocas y "
                      "grandes.",
             "x": "departamento", "seriesBy": None, "metrica": "obras_n",
             "fixed": {"apertura": "departamento", "municipio": "Total Salta"},
             "controls": [
                 {"kind": "mode", "label": "Valores", "default": "obras", "options": [
                     {"value": "obras", "label": "Obras", "metric": "obras_n",
                      "unidad": "obras"},
                     {"value": "monto", "label": "Monto", "metric": "monto_mill",
                      "unidad": "millones de pesos corrientes"},
                     {"value": "medio", "label": "Monto medio", "metric": "monto_medio_mill",
                      "unidad": "millones de pesos corrientes"}]},
             ],
             "sort": "desc", "unidad": "obras"},
            {"id": "obr-municipio", "type": "barh",
             "title": "Obras por municipio",
             "descr": "El corte más fino que permite el padrón: los 60 municipios de la "
                      "provincia. La capital figura como «Salta (ciudad)».",
             "x": "municipio", "seriesBy": None, "metrica": "obras_n",
             "fixed": {"apertura": "municipio"},
             "controls": [
                 {"kind": "mode", "label": "Valores", "default": "obras", "options": [
                     {"value": "obras", "label": "Obras", "metric": "obras_n",
                      "unidad": "obras"},
                     {"value": "monto", "label": "Monto", "metric": "monto_mill",
                      "unidad": "millones de pesos corrientes"},
                     {"value": "medio", "label": "Monto medio", "metric": "monto_medio_mill",
                      "unidad": "millones de pesos corrientes"}]},
             ],
             "sort": "desc", "unidad": "obras"},
            {"id": "obr-anio", "type": "bar",
             "title": "Cuándo terminaban",
             "descr": "El único año que trae la fuente es el de finalización prevista, no el de "
                      "finalización real: por eso hay obras ya terminadas con fin previsto en "
                      "2026. Sirve para ver el perfil del padrón, no para medir cuánto se terminó "
                      "cada año.",
             "x": "categoria", "seriesBy": None, "metrica": "obras_n",
             "fixed": {"apertura": "anio_fin", "departamento": "Salta",
                       "municipio": "Total Salta"},
             "unidad": "obras"},
            {"id": "obr-gestion", "type": "barh",
             "title": "Qué área ejecutó",
             "descr": "El área responsable que declara la fuente. Infraestructura concentra la "
                      "mayor parte; Educación aparece separada porque el padrón le imputa las "
                      "obras en escuelas.",
             "x": "categoria", "seriesBy": None, "metrica": "obras_n",
             "fixed": {"apertura": "area", "departamento": "Salta",
                       "municipio": "Total Salta"},
             "controls": [
                 {"kind": "mode", "label": "Valores", "default": "obras", "options": [
                     {"value": "obras", "label": "Obras", "metric": "obras_n",
                      "unidad": "obras"},
                     {"value": "monto", "label": "Monto", "metric": "monto_mill",
                      "unidad": "millones de pesos corrientes"},
                     {"value": "medio", "label": "Monto medio",
                      "metric": "monto_medio_mill",
                      "unidad": "millones de pesos corrientes"}]},
             ],
             "sort": "desc", "unidad": "obras"},
        ],
    },
    # ======================================================================
    {
        "id": "consumo-electrico",
        "ciiu": "D",
        "area": "energia",
        "eje_pdes": "economico-productivo",
        "title": "Consumo eléctrico no residencial",
        "resumen": (
            "Usuarios no residenciales del servicio eléctrico y consumo estimado por "
            "departamento, mes a mes desde enero de 2024, según el Ente Regulador de los "
            "Servicios Públicos. Es el primer dato de demanda del Monitor: el tablero de Energía "
            "eléctrica mide la generación, éste mide el consumo."
        ),
        "resumen_corto": "Cuántos usuarios no residenciales hay y cuánta electricidad consumen.",
        "advertencia": (
            "Cubre sólo el segmento no residencial —comercio, industria y alumbrado público en "
            "una misma bolsa, porque la fuente no los separa—, así que no es la demanda eléctrica "
            "total de la provincia ni se compara con la generación. El consumo total es una "
            "estimación: la fuente lo construye como usuarios por consumo medio, no como la suma "
            "de los medidores. Y la serie de usuarios termina en junio de 2026, porque desde "
            "julio la fuente repite el último padrón conocido en los 23 departamentos a la vez."
        ),
        "frecuencia": "Mensual",
        "fuente": "Ente Regulador de los Servicios Públicos de Salta (ENRESP)",
        "fuente_url": ("https://datospublicos.salta.gob.ar/dataset/"
                       "02134503-89a3-49e6-8ceb-4a74d3d50b5f"),
        "cobertura": "2024–2026",
        "keywords": [
            "electricidad", "energía eléctrica", "consumo eléctrico", "demanda eléctrica",
            "usuarios", "clientes", "no residencial", "comercial", "industrial",
            "alumbrado público", "kWh", "MWh", "tarifa", "ENRESP", "Ente Regulador",
            "servicios públicos", "EDESA", "distribución eléctrica", "datos abiertos",
        ],
        "tags": ["infraestructura-logistica"],
        "kpis": [
            {"label": "Consumo eléctrico no residencial",
             "tabla_label": "Consumo eléctrico no residencial",
             "tabla_nota": "Dato del mes, comparado contra el mismo mes del año anterior "
                           "para neutralizar la estacionalidad, que en esta serie es "
                           "fuerte. Es una estimación de la fuente —usuarios por consumo "
                           "medio—, no la suma de los medidores, y cubre sólo el segmento "
                           "no residencial.",
             "metrica": "consumo_mwh",
             "fixed": {"grano": "mensual", "departamento": "Salta"},
             "year": "latest", "unidad": "MWh", "format": "int",
             "geo": "Departamento"},
            {"label": "Usuarios no residenciales",
             "tabla_label": "Usuarios no residenciales del servicio eléctrico",
             "tabla_nota": "Padrón a fin de mes. El último dato es junio de 2026: desde "
                           "julio la fuente repite el padrón anterior. Es un stock, así "
                           "que al agregar meses se promedia y no se suma.",
             "metrica": "usuarios",
             "fixed": {"grano": "mensual", "departamento": "Salta"},
             "year": "latest", "unidad": "usuarios", "format": "int",
             "geo": "Departamento", "grafico": "elec-usuarios"},
        ],
        "charts": [
            {"id": "elec-consumo", "type": "line",
             "title": "Consumo eléctrico no residencial de Salta",
             "descr": "Consumo estimado del segmento no residencial, mes a mes. La estacionalidad "
                      "es el rasgo dominante: el pico de enero y febrero casi duplica el piso de "
                      "mayo y junio. El dato anual sólo aparece con los doce meses cerrados.",
             "x": "mes", "seriesBy": None, "metrica": "consumo_mwh",
             "fixed": {"grano": "mensual", "departamento": "Salta"},
             "controls": [
                 {"kind": "freq", "label": "Frecuencia", "default": "mensual", "options": [
                     {"value": "mensual", "label": "Mensual", "x": "mes", "grano": "mensual"},
                     {"value": "trimestral", "label": "Trimestral", "x": "trimestre",
                      "grano": "trimestral"},
                     {"value": "anual", "label": "Anual", "x": "anio", "grano": "anual"}]},
             ],
             "unidad": "MWh"},
            {"id": "elec-consumo-depto", "type": "barh",
             "title": "Consumo por departamento",
             "descr": "Consumo anual del segmento no residencial. Capital explica cerca de la "
                      "mitad del total provincial; General Güemes aparece segundo con muchos "
                      "menos usuarios, que es la huella de su industria.",
             "x": "departamento", "seriesBy": None, "metrica": "consumo_mwh",
             "fixed": {"grano": "anual"},
             "controls": [{"dim": "anio", "label": "Año", "kind": "year"}],
             "sort": "desc", "unidad": "MWh"},
            {"id": "elec-usuarios", "type": "line",
             "title": "Usuarios no residenciales de Salta",
             "descr": "Cantidad de usuarios no residenciales con servicio. La serie termina en "
                      "junio de 2026: desde julio la fuente repite el último padrón conocido en "
                      "los 23 departamentos a la vez, así que esos meses no son altas y bajas "
                      "reales. Es un stock, de modo que al cambiar de frecuencia los meses se "
                      "promedian, no se suman.",
             "x": "mes", "seriesBy": None, "metrica": "usuarios",
             "fixed": {"grano": "mensual", "departamento": "Salta"},
             "controls": [
                 {"kind": "freq", "label": "Frecuencia", "default": "mensual", "options": [
                     {"value": "mensual", "label": "Mensual", "x": "mes", "grano": "mensual"},
                     {"value": "trimestral", "label": "Trimestral", "x": "trimestre",
                      "grano": "trimestral"},
                     {"value": "anual", "label": "Anual", "x": "anio", "grano": "anual"}]},
             ],
             "unidad": "usuarios"},
            {"id": "elec-usuarios-depto", "type": "barh",
             "title": "Usuarios por departamento",
             "descr": "Promedio mensual de usuarios no residenciales en el año. El contraste con "
                      "el ranking de consumo muestra qué departamentos consumen mucho con pocos "
                      "usuarios.",
             "x": "departamento", "seriesBy": None, "metrica": "usuarios",
             "fixed": {"grano": "anual"},
             "controls": [{"dim": "anio", "label": "Año", "kind": "year"}],
             "sort": "desc", "unidad": "usuarios"},
            {"id": "elec-depto", "type": "line",
             "title": "Un departamento en particular",
             "descr": "La misma serie para el departamento que se elija, en consumo o en "
                      "usuarios. Sirve para ver si un departamento sigue el patrón estacional de "
                      "la provincia o tiene el suyo.",
             "x": "mes", "seriesBy": None, "metrica": "consumo_mwh",
             "fixed": {"grano": "mensual", "departamento": "Capital"},
             "controls": [
                 {"dim": "departamento", "label": "Departamento", "kind": "select",
                  "default": "Capital"},
                 {"kind": "metric", "label": "Medida",
                  "options": ["consumo_mwh", "usuarios"]},
                 {"kind": "freq", "label": "Frecuencia", "default": "mensual", "options": [
                     {"value": "mensual", "label": "Mensual", "x": "mes", "grano": "mensual"},
                     {"value": "trimestral", "label": "Trimestral", "x": "trimestre",
                      "grano": "trimestral"},
                     {"value": "anual", "label": "Anual", "x": "anio", "grano": "anual"}]},
             ],
             "unidad": "MWh"},
        ],
    },
    # ======================================================================
    {
        "id": "gas-natural",
        "ciiu": "D",
        "area": "energia",
        "eje_pdes": "economico-productivo",
        "title": "Gas natural por redes",
        "resumen": (
            "Cuántos usuarios de gas natural por redes hay en Salta y de qué tipo —hogares, "
            "comercios, industrias, entes oficiales, estaciones de GNC y centrales eléctricas—, "
            "según el ENARGAS, a fin de cada trimestre desde 2000."
        ),
        "resumen_corto": "Usuarios de gas natural por redes, por tipo de usuario.",
        "advertencia": (
            "Cuenta usuarios conectados en condiciones de ser facturados, no hogares: no es el "
            "porcentaje de la población con gas de red, que sale del Censo. La fuente no abre "
            "por departamento."
        ),
        "frecuencia": "Trimestral",
        "fuente": "ENARGAS — Ente Nacional Regulador del Gas (Datos operativos)",
        "fuente_url": "https://www.enargas.gob.ar/secciones/transporte-y-distribucion/datos-operativos.php",
        "cobertura": "2000–2026",
        "keywords": [
            "gas", "gas natural", "red de gas", "gas por redes", "usuarios", "conexiones",
            "Gasnor", "ENARGAS", "distribución de gas", "domiciliarios", "GNC", "servicios públicos",
        ],
        "tags": ["infraestructura-logistica"],
        "kpis": [
            {"tipo": "oferta", "label": "Usuarios de gas natural por redes",
             "tabla_label": "Usuarios de gas natural por redes",
             "tabla_nota": "Usuarios en condiciones de ser facturados a fin de año (diciembre), "
                           "todos los tipos. Es un stock: el año toma el dato de diciembre.",
             "metrica": "usuarios_gas",
             "fixed": {"grano": "anual", "departamento": "Salta", "tipo_usuario": "Total"},
             "year": "latest", "unidad": "usuarios", "format": "int", "grafico": "gas-usuarios",
             "tabla_freq": "anual", "frecuencia": "Anual"},
        ],
        "charts": [
            {"id": "gas-usuarios", "type": "line",
             "title": "Usuarios de gas natural por redes",
             "descr": "Total de usuarios a fin de cada trimestre (en la vista anual, a fin de "
                      "diciembre). La red pasó de unos 92 mil usuarios en 2000 a casi 197 mil en "
                      "2025; desde 2020 crece mucho más despacio.",
             "x": "trimestre", "seriesBy": None, "metrica": "usuarios_gas",
             "fixed": {"departamento": "Salta", "tipo_usuario": "Total"},
             "controls": [
                 {"kind": "freq", "label": "Frecuencia", "default": "trimestral", "options": [
                     {"value": "trimestral", "label": "Trimestral", "x": "trimestre", "grano": "trimestral"},
                     {"value": "anual", "label": "Anual", "x": "anio", "grano": "anual"}]},
             ],
             "unidad": "usuarios"},
            {"id": "gas-usuarios-tipo", "type": "line",
             "title": "Usuarios por tipo",
             "descr": "Los domiciliarios son el 97% de los usuarios. Tocá «Domiciliarios» en la "
                      "leyenda para ocultarlo y ver la evolución de comercios, industrias, entes "
                      "oficiales, estaciones de GNC y centrales eléctricas. Los saltos de comienzos de "
                      "2002 y de fines de 2008 son reclasificaciones entre tipos, no altas reales: "
                      "el total no cambia.",
             "x": "trimestre", "seriesBy": "tipo_usuario", "metrica": "usuarios_gas",
             "fixed": {"departamento": "Salta"}, "seriesExclude": ["Total"],
             "controls": [
                 {"kind": "freq", "label": "Frecuencia", "default": "trimestral", "options": [
                     {"value": "trimestral", "label": "Trimestral", "x": "trimestre", "grano": "trimestral"},
                     {"value": "anual", "label": "Anual", "x": "anio", "grano": "anual"}]},
             ],
             "unidad": "usuarios"},
        ],
    },
    # ======================================================================
    {
        "id": "emisiones-gei",
        "ciiu": "",
        "area": "ambiente",
        "subeje": "Ambiente",
        "eje_pdes": "territorio-ambiente-turismo",
        "title": "Emisiones de gases de efecto invernadero",
        "resumen": (
            "Emisiones de GEI de Salta según el inventario nacional que Argentina reporta a la "
            "Convención Marco de Naciones Unidas sobre el Cambio Climático, abiertas por sector, "
            "subsector y tipo de gas entre 2010 y 2022, con el total publicado con y sin el "
            "sector de uso de la tierra y el ranking de las 24 jurisdicciones."
        ),
        "resumen_corto": "Cuánto emite Salta, de dónde sale y cuánto pesa en el total del país.",
        "advertencia": (
            "Es el inventario nacional territorializado, no una medición hecha en la provincia: "
            "las emisiones se asignan según los datos de actividad que usó el inventario del "
            "país, y lo que no se puede asignar queda en una bolsa nacional que en 2022 es el "
            "12 % del total. El total se publica con y sin el sector de uso de la tierra, porque "
            "en Salta ese sector gobierna la serie. Los valores negativos son absorciones. El "
            "CO2 equivalente usa los potenciales del Quinto Informe del IPCC, y la serie llega "
            "hasta 2022, que es lo último reportado a la CMNUCC."
        ),
        "frecuencia": "Anual",
        "fuente": "Inventario nacional de GEI (CMNUCC) — Subsecretaría de Ambiente",
        "fuente_url": "https://ciam.ambiente.gob.ar/repositorio.php?tid=9&stid=36&did=422",
        "cobertura": "2010–2022",
        "keywords": [
            "emisiones", "gases de efecto invernadero", "GEI", "CO2", "dióxido de carbono",
            "metano", "CH4", "óxido nitroso", "N2O", "carbono", "huella de carbono",
            "cambio climático", "clima", "inventario de emisiones", "CMNUCC", "Acuerdo de París",
            "IPCC", "descarbonización", "ambiente", "desmonte", "uso de la tierra", "UTCUTS",
            "CIAM", "Subsecretaría de Ambiente", "mitigación",
        ],
        "tags": ["actividad-productividad"],
        "kpis": [
            {"label": "Emisiones de GEI", "tabla_label": "Emisiones de gases de efecto invernadero",
             "tabla_nota": "Inventario completo, incluido el uso de la tierra. En Salta ese "
                           "sector domina el total y explica casi toda su variación entre años.",
             "metrica": "emisiones_tco2e",
             "fixed": {"apertura": "total", "categoria": "Total"},
             "year": "latest", "unidad": "toneladas de CO2e", "format": "int",
             "geo": "Provincia", "sentido": "menor_mejor"},
            {"label": "Emisiones sin uso de la tierra",
             "tabla_label": "Emisiones de GEI sin el sector de uso de la tierra",
             "tabla_nota": "Energía, agricultura y ganadería, procesos industriales y residuos. "
                           "Es la parte de la serie que no depende del desmonte.",
             "metrica": "emisiones_sin_uso_tierra_tco2e",
             "fixed": {"apertura": "total", "categoria": "Total"},
             "year": "latest", "unidad": "toneladas de CO2e", "format": "int",
             "geo": "Provincia", "sentido": "menor_mejor",
             "grafico": "gei-total"},
            {"label": "Participación en las emisiones del país",
             "tabla_label": "Participación de Salta en las emisiones de GEI del país",
             "tabla_nota": "Sobre el total nacional, que incluye la bolsa de emisiones no "
                           "asignables a una jurisdicción. Llegó al 9,2 % en 2012, con el pico "
                           "de desmonte.",
             "metrica": "share_pais_pct",
             "fixed": {"apertura": "total", "categoria": "Total"},
             "year": "latest", "unidad": "%", "format": "dec1",
             "geo": "Provincia", "sentido": "menor_mejor"},
        ],
        "charts": [
            {"id": "gei-total", "type": "line",
             "title": "Emisiones de Salta",
             "descr": "La misma provincia admite dos lecturas opuestas según se cuente o no el "
                      "uso de la tierra: con él las emisiones bajan un 35 % entre 2010 y 2022; "
                      "sin él, un 17 %. El pico de 2012 y 2013 y el de 2020 son años de "
                      "desmonte alto. «Absorciones» es el carbono que los sumideros "
                      "capturan cada año —entre 300 mil y 840 mil toneladas—, que "
                      "adentro del inventario queda restado y no se ve.",
             "x": "anio", "seriesBy": None, "metrica": "emisiones_tco2e",
             "fixed": {"apertura": "total", "categoria": "Total"},
             "controls": [
                 {"kind": "metric", "label": "Medida",
                  "options": ["emisiones_tco2e", "emisiones_sin_uso_tierra_tco2e",
                              "absorciones_tco2e", "share_pais_pct"]},
             ],
             "unidad": "toneladas de CO2e"},
            {"id": "gei-sector", "type": "stacked-area",
             "title": "Emisiones por sector",
             "descr": "Los cinco sectores del IPCC. El uso de la tierra —desmonte y cambio de "
                      "uso del suelo— es casi todo lo que se mueve: es lo mismo que el tablero "
                      "de Bosque nativo muestra en hectáreas.",
             "x": "anio", "seriesBy": "categoria", "metrica": "emisiones_tco2e",
             "fixed": {"apertura": "sector"}, "stack": True,
             "unidad": "toneladas de CO2e"},
            {"id": "gei-sector-sin", "type": "stacked-area",
             "title": "Emisiones por sector, sin uso de la tierra",
             "descr": "El mismo apilado sin el sector que lo tapa todo. Acá se ve lo otro: "
                      "energía baja sostenidamente desde 2011, agricultura y ganadería sube "
                      "hasta 2019, y los procesos industriales aparecen recién en 2021, cuando "
                      "entra al inventario un establecimiento de industria química que antes no "
                      "estaba.",
             "x": "anio", "seriesBy": "categoria", "metrica": "emisiones_tco2e",
             "fixed": {"apertura": "sector"},
             "seriesExclude": ["4. Uso de la tierra"], "stack": True,
             "unidad": "toneladas de CO2e"},
            {"id": "gei-subsector", "type": "barh",
             "title": "Emisiones por subsector",
             "descr": "El corte más fino del inventario para el año elegido. El ranking "
                      "ordena las categorías que emiten: una que termine el año "
                      "capturando más carbono del que emite —«4A. Tierras forestales» "
                      "en varios años— no aparece acá, aunque sí está restada en el "
                      "total y en el gráfico por sector. El volumen capturado se mira "
                      "con la medida «Absorciones» del primer gráfico.",
             "x": "categoria", "seriesBy": None, "metrica": "emisiones_tco2e",
             "fixed": {"apertura": "subsector"},
             "controls": [{"dim": "anio", "label": "Año", "kind": "year"}],
             "sort": "desc", "unidad": "toneladas de CO2e"},
            {"id": "gei-gas", "type": "stacked-area",
             "title": "Emisiones por gas",
             "descr": "En CO2 equivalente, que es lo único sumable entre gases. El dióxido de "
                      "carbono viene del desmonte y de la quema de combustible; el metano, "
                      "sobre todo de la fermentación entérica del ganado.",
             "x": "anio", "seriesBy": "categoria", "metrica": "emisiones_tco2e",
             "fixed": {"apertura": "gas"}, "stack": True,
             "unidad": "toneladas de CO2e"},
            {"id": "gei-ranking", "type": "barh",
             "title": "Jurisdicciones del país (ranking)",
             "descr": "Las 24 jurisdicciones más «Jurisdicción sin determinar», que son las "
                      "emisiones del estado nacional y las que no pudieron asignarse a una "
                      "provincia: en 2022 son el 12 % del total del país y por eso aparece "
                      "segunda. Salta queda 9.ª contando el uso de la tierra y 12.ª sin él.",
             "x": "categoria", "seriesBy": None, "metrica": "emisiones_tco2e",
             "fixed": {"apertura": "ranking"},
             "controls": [
                 {"dim": "anio", "label": "Año", "kind": "year"},
                 {"kind": "metric", "label": "Medida",
                  "options": ["emisiones_tco2e", "emisiones_sin_uso_tierra_tco2e"]},
             ],
             "sort": "desc", "unidad": "toneladas de CO2e"},
        ],
    },
    # ======================================================================
    {
        "id": "mercado-laboral",
        "ciiu": "",
        "area": "economico",
        "eje_pdes": "economico-productivo",
        "title": "Mercado laboral (EPH)",
        "resumen": (
            "Tasas de actividad, empleo y desocupación, asalariados sin descuento jubilatorio y "
            "ocupados por categoría ocupacional, según la Encuesta Permanente de Hogares Total "
            "Urbano. Abre los dos dominios de la provincia por separado —el aglomerado Gran "
            "Salta y el resto urbano— en los terceros trimestres de 2016 a 2025."
        ),
        "resumen_corto": "Desocupación, empleo y actividad en el Gran Salta y en el resto urbano.",
        "advertencia": (
            "Es la EPH Total Urbano, el operativo del tercer trimestre que amplía la muestra a "
            "las localidades de 2.000 habitantes o más: hay una observación por año y es el único "
            "que releva el resto urbano de la provincia. El «total provincia» es el total urbano, "
            "así que la población rural dispersa queda afuera. En 2020 la muestra del Resto Salta "
            "cae a la mitad por el relevamiento en pandemia. Y «asalariados sin descuento "
            "jubilatorio» no es la tasa de informalidad del INDEC, que mide un concepto más "
            "amplio."
        ),
        "frecuencia": "Anual (tercer trimestre)",
        "fuente": "Encuesta Permanente de Hogares — Total Urbano (INDEC)",
        "fuente_url": "https://www.indec.gob.ar/indec/web/Institucional-Indec-BasesDeDatos-6",
        "cobertura": "2016–2025",
        "keywords": [
            "mercado laboral", "trabajo", "empleo", "desocupación", "desempleo", "desocupados",
            "tasa de actividad", "tasa de empleo", "tasa de desocupación", "subocupación",
            "informalidad", "asalariados", "trabajo no registrado", "en negro", "cuenta propia",
            "patrones", "categoría ocupacional", "EPH", "Encuesta Permanente de Hogares",
            "total urbano", "Gran Salta", "resto urbano", "aglomerado", "INDEC",
        ],
        "tags": ["empleo-capacidades"],
        "kpis": [
            {"label": "Tasa de desocupación",
             "tabla_label": "Tasa de desocupación (EPH total urbano)",
             "tabla_nota": "Desocupados sobre población económicamente activa, total urbano de "
                           "la provincia, tercer trimestre. Cotejado contra las cifras "
                           "publicadas por el INDEC.",
             "metrica": "tasa_desocupacion",
             "fixed": {"dominio": "Total provincia", "universo": "Población total",
                       "categoria": "Total"},
             "year": "latest", "unidad": "%", "format": "dec1", "geo": "Provincia",
             "sentido": "menor_mejor", "grafico": "ml-desocupacion"},
            {"label": "Asalariados sin descuento jubilatorio",
             "tabla_label": "Asalariados sin descuento jubilatorio (sobre ocupados)",
             "tabla_nota": "Asalariados a los que no se les descuenta jubilación, sobre el total "
                           "de ocupados. No es la tasa de informalidad del INDEC, que mide "
                           "ocupación principal informal, un concepto más amplio.",
             "metrica": "sin_aporte_ocupados",
             "fixed": {"dominio": "Total provincia", "universo": "Población total",
                       "categoria": "Total"},
             "year": "latest", "unidad": "%", "format": "dec1", "geo": "Provincia",
             "sentido": "menor_mejor"},
            {"label": "Tasa de empleo",
             "tabla_label": "Tasa de empleo (EPH total urbano)",
             "tabla_nota": "Ocupados sobre población total, total urbano de la provincia. "
                           "Cotejado contra las cifras publicadas por el INDEC.",
             "metrica": "tasa_empleo",
             "fixed": {"dominio": "Total provincia", "universo": "Población total",
                       "categoria": "Total"},
             "year": "latest", "unidad": "%", "format": "dec1", "geo": "Provincia",
             "sentido": "mayor_mejor"},
            {"label": "Tasa de actividad",
             "tabla_label": "Tasa de actividad (EPH total urbano)",
             "tabla_nota": "Población económicamente activa sobre población total. Cotejado "
                           "contra las cifras publicadas por el INDEC.",
             "metrica": "tasa_actividad",
             "fixed": {"dominio": "Total provincia", "universo": "Población total",
                       "categoria": "Total"},
             "year": "latest", "unidad": "%", "format": "dec1", "geo": "Provincia",
             "sentido": "mayor_mejor"},
        ],
        "charts": [
            {"id": "ml-desocupacion", "type": "line",
             "title": "Tasa de desocupación",
             "descr": "Desocupados sobre población económicamente activa. La desocupación cambió "
                      "de lado: en 2016 era 11,7 % en el resto urbano contra 7,5 % en el Gran "
                      "Salta, y desde 2022 las dos convergen cerca del 5 %. El selector abre la "
                      "misma serie para mujeres, varones, jefaturas de hogar y los cortes por "
                      "edad.",
             "x": "anio", "seriesBy": "dominio", "metrica": "tasa_desocupacion",
             "fixed": {"universo": "Población total", "categoria": "Total"},
             "controls": [
                 {"dim": "universo", "label": "Universo", "kind": "select",
                  "default": "Población total"},
             ],
             "unidad": "%"},
            {"id": "ml-informalidad", "type": "line",
             "title": "Asalariados sin descuento jubilatorio",
             "descr": "Asalariados a los que no se les descuenta jubilación. **No es la tasa de "
                      "informalidad del INDEC**, que mide ocupación principal informal —un "
                      "concepto más amplio, que incluye a los cuentapropistas no registrados— y "
                      "ronda el 43 % nacional. El conmutador cambia el denominador: sobre el "
                      "total de ocupados, que es como lo calcula el CESS, o sobre el total de "
                      "asalariados, que es la lectura más literal.",
             "x": "anio", "seriesBy": "dominio", "metrica": "sin_aporte_ocupados",
             "fixed": {"universo": "Población total", "categoria": "Total"},
             "controls": [
                 {"kind": "metric", "label": "Denominador",
                  "options": ["sin_aporte_ocupados", "sin_aporte_asalariados"]},
                 {"dim": "universo", "label": "Universo", "kind": "select",
                  "default": "Población total"},
             ],
             "unidad": "%"},
            {"id": "ml-empleo", "type": "line",
             "title": "Tasa de empleo",
             "descr": "Ocupados sobre población total. Es la medida de cuánta gente efectivamente "
                      "trabaja, no de cuánta busca: a diferencia de la desocupación, no depende "
                      "de quién se declara buscando empleo.",
             "x": "anio", "seriesBy": "dominio", "metrica": "tasa_empleo",
             "fixed": {"universo": "Población total", "categoria": "Total"},
             "controls": [
                 {"dim": "universo", "label": "Universo", "kind": "select",
                  "default": "Población total"},
             ],
             "unidad": "%"},
            {"id": "ml-actividad", "type": "line",
             "title": "Tasa de actividad",
             "descr": "Población económicamente activa —ocupados más desocupados— sobre población "
                      "total. La brecha de participación entre el aglomerado y el resto urbano es "
                      "persistente: el Gran Salta está por encima los diez años, con un máximo de "
                      "7,8 puntos en 2019.",
             "x": "anio", "seriesBy": "dominio", "metrica": "tasa_actividad",
             "fixed": {"universo": "Población total", "categoria": "Total"},
             "controls": [
                 {"dim": "universo", "label": "Universo", "kind": "select",
                  "default": "Población total"},
             ],
             "unidad": "%"},
            {"id": "ml-categoria", "type": "stacked-area",
             "title": "Ocupados por categoría ocupacional",
             "descr": "Cómo se reparten los ocupados entre asalariados, cuenta propia, patrones y "
                      "trabajadores familiares sin remuneración. Las cuatro categorías suman el "
                      "total de ocupados del dominio elegido. El selector cambia de dominio: el "
                      "Gran Salta y el resto urbano tienen estructuras ocupacionales distintas.",
             "x": "anio", "seriesBy": "categoria", "metrica": "ocupados",
             "fixed": {"dominio": "Total provincia", "universo": "Población total"},
             "seriesExclude": ["Total"], "stack": True,
             "controls": [
                 {"dim": "dominio", "label": "Dominio", "kind": "select",
                  "default": "Total provincia"},
             ],
             "unidad": "personas"},
        ],
    },





    # ======================================================================
    {
        "id": "aeropuerto",
        "subeje": "Turismo",
        "area": "turismo",
        "eje_pdes": "territorio-ambiente-turismo",
        "title": "Movimiento aeroportuario",
        "resumen": (
            "Movimiento del aeropuerto Martín Miguel de Güemes según la Administración Nacional de "
            "Aviación Civil: pasajeros y vuelos que aterrizan en Salta desde 2019, abiertos por "
            "clasificación, clase de vuelo y aerolínea, y la serie histórica de pasajeros y "
            "movimientos desde 2001, con las rutas que conectan a la provincia."
        ),
        "resumen_corto": "Pasajeros y vuelos que llegan al aeropuerto de Salta.",
        "advertencia": (
            "Movimiento aeroportuario (no turismo receptivo)."
        ),
        "fuente": "Administración Nacional de Aviación Civil (ANAC)",
        "fuente_url": "https://datos.gob.ar/dataset/aterrizajes-y-despegues-procesados-por-la-administracion-nacional-de-aviacion-civil-anac",
        "cobertura": "2001–2026",
        "keywords": [
            "aeropuerto", "aviación", "vuelos", "pasajeros", "aterrizajes", "ANAC", "aéreo",
            "Martín Miguel de Güemes", "aerolíneas", "Aerolíneas Argentinas", "JetSmart",
            "Flybondi", "cabotaje", "internacional", "rutas", "conectividad aérea", "turismo",
        ],
        "tags": ["actividad-productividad"],
        "kpis": [
            {"label": "Pasajeros arribados", "metrica": "pax_arribos",
             "fixed": {"grano": "trimestral", "apertura": "total", "categoria": "Total"},
             "cmp": "quarter", "year": "latest", "unidad": "pasajeros", "format": "int",
             "geo": "Provincia"},
            {"label": "Vuelos arribados", "metrica": "vuelos_arribos",
             "fixed": {"grano": "trimestral", "apertura": "total", "categoria": "Total"},
             "cmp": "quarter", "year": "latest", "unidad": "vuelos", "format": "int",
             "geo": "Provincia"},
        ],
        "charts": [
            {"id": "aero-pax", "type": "line",
             "title": "Pasajeros que aterrizan en Salta",
             "descr": "Pasajeros desembarcados en el aeropuerto de Salta, según el vuelo sea "
                      "doméstico o internacional. Sólo arribos: no incluye a los que despegan.",
             "x": "trimestre", "seriesBy": "categoria", "metrica": "pax_arribos",
             "fixed": {"grano": "trimestral", "apertura": "clasificacion"},
             "seriesExclude": ["Total"],
             "controls": [
                 {"kind": "freq", "label": "Frecuencia", "default": "trimestral", "options": [
                     {"value": "trimestral", "label": "Trimestral", "x": "trimestre", "grano": "trimestral"},
                     {"value": "mensual", "label": "Mensual", "x": "mes", "grano": "mensual"},
                     {"value": "anual", "label": "Anual", "x": "anio", "grano": "anual"}]},
             ],
             "unidad": "pasajeros"},
            {"id": "aero-vuelos", "type": "stacked-area",
             "title": "Vuelos que aterrizan, por clase",
             "descr": "Aterrizajes según la clase de vuelo que declara la ANAC. Los regulares son "
                      "las frecuencias de línea; el resto incluye chárter, aviación privada, "
                      "vuelos escuela y vuelos oficiales.",
             "x": "trimestre", "seriesBy": "categoria", "metrica": "vuelos_arribos",
             "fixed": {"grano": "trimestral", "apertura": "clase"},
             "seriesExclude": ["Total"], "stack": True,
             "controls": [
                 {"kind": "freq", "label": "Frecuencia", "default": "trimestral", "options": [
                     {"value": "trimestral", "label": "Trimestral", "x": "trimestre", "grano": "trimestral"},
                     {"value": "mensual", "label": "Mensual", "x": "mes", "grano": "mensual"},
                     {"value": "anual", "label": "Anual", "x": "anio", "grano": "anual"}]},
             ],
             "unidad": "vuelos"},
            {"id": "aero-aerolineas", "type": "barh",
             "title": "Pasajeros por aerolínea",
             "descr": "Aerolíneas ordenadas por pasajeros desembarcados en el año seleccionado. "
                      "Se publican las diez primeras de toda la serie; el resto se agrupa en "
                      "«Otras», y «Sin informar» es aviación general sin explotador declarado.",
             "x": "categoria", "seriesBy": None, "metrica": "pax_arribos",
             "fixed": {"grano": "anual", "apertura": "aerolinea"}, "exclude": ["Total"],
             "controls": [{"dim": "anio", "label": "Año", "kind": "year"}],
             "sort": "desc", "topN": 10, "unidad": "pasajeros"},
            {"id": "aero-serie-larga", "type": "line",
             "title": "Pasajeros desde 2001 (serie histórica)",
             "descr": "Serie larga de la ANAC, que cuenta pasajeros comerciales de cabotaje e "
                      "internacionales con otra definición y otro corte horario que el tablero de "
                      "aterrizajes: no cierra con él y no se empalman.",
             "x": "trimestre", "seriesBy": "categoria", "metrica": "pax_serie",
             "fixed": {"grano": "trimestral", "apertura": "clasificacion"},
             "seriesExclude": ["Total"],
             "controls": [
                 {"kind": "freq", "label": "Frecuencia", "default": "trimestral", "options": [
                     {"value": "trimestral", "label": "Trimestral", "x": "trimestre", "grano": "trimestral"},
                     {"value": "mensual", "label": "Mensual", "x": "mes", "grano": "mensual"},
                     {"value": "anual", "label": "Anual", "x": "anio", "grano": "anual"}]},
                 {"kind": "metric", "label": "Medida", "options": ["pax_serie", "mov_serie"]},
             ],
             "unidad": "pasajeros"},
            {"id": "aero-rutas", "type": "barh",
             "title": "Pasajeros por ruta",
             "descr": "Rutas que conectan a Salta, ordenadas por pasajeros transportados en el "
                      "año seleccionado. Cuenta los dos sentidos del trayecto.",
             "x": "categoria", "seriesBy": None, "metrica": "pax_ruta",
             "fixed": {"grano": "anual", "apertura": "ruta"}, "exclude": ["Total"],
             "controls": [{"dim": "anio", "label": "Año", "kind": "year"}],
             "sort": "desc", "unidad": "pasajeros"},
        ],
    },

    # ======================================================================
    {
        "id": "supermercados",
        "ciiu": "G",
        "area": "economico",
        "eje_pdes": "economico-productivo",
        "title": "Ventas de supermercados",
        "resumen": (
            "Ventas y cantidad de operaciones de los supermercados de Salta según la Encuesta de "
            "Supermercados del INDEC, mensual desde 2017, en pesos corrientes y constantes de "
            "{base_largo}, con la participación de la provincia en el total del país y la "
            "comparación con las demás jurisdicciones."
        ),
        "resumen_corto": "Cuánto y cuántas veces se compra en los supermercados de Salta.",
        "advertencia": (
            "Las ventas de supermercados «no se deben considerar aisladamente como un indicador macroeconómico del consumo"
            "Se mide un canal comercial, no el gasto de los hogares.  Panel no probabilístico de empresas con alguna boca "
            "de al menos 200 m² de salón de ventas. No incluye almacenes, autoservicios chicos y mayoristas."
            
        ),
        "fuente": "Encuesta de Supermercados — INDEC",
        "fuente_url": "https://www.indec.gob.ar/indec/web/Nivel4-Tema-3-1-34",
        "cobertura": "2017–2026",
        "keywords": [
            "supermercados", "ventas", "consumo", "comercio", "minorista", "canasta",
            "operaciones", "tickets", "INDEC", "EMAS", "góndola", "precios corrientes",
            "precios constantes", "poder de compra", "hipermercado", "autoservicio",
        ],
        "tags": ["actividad-productividad"],
        "kpis": [
            {"label": "Ventas de supermercados (pesos constantes, {base})", "metrica": "ventas_real",
             "tabla_label": "Ventas de supermercados (pesos constantes)",
             "fixed": {"grano": "trimestral", "jurisdiccion": "Salta"},
             "cmp": "quarter", "year": "latest", "unidad": "pesos", "format": "int",
             "geo": "Provincia"},
            {"label": "Operaciones de compra", "metrica": "operaciones",
             "tabla_label": "Operaciones de compra en supermercados",
             "fixed": {"grano": "trimestral", "jurisdiccion": "Salta"},
             "cmp": "quarter", "year": "latest", "unidad": "operaciones", "format": "int",
             "geo": "Provincia"},
        ],
        "charts": [
            {"id": "sup-ventas", "type": "line",
             "title": "Ventas de supermercados en Salta",
             "descr": "Ventas totales a precios corrientes y a precios constantes, deflactadas "
                      "por el IPC Nivel General de la región NOA.",
             "x": "trimestre", "seriesBy": None, "metrica": "ventas_real",
             "fixed": {"grano": "trimestral", "jurisdiccion": "Salta"},
             "controls": [
                 {"kind": "freq", "label": "Frecuencia", "default": "trimestral", "options": [
                     {"value": "trimestral", "label": "Trimestral", "x": "trimestre", "grano": "trimestral"},
                     {"value": "mensual", "label": "Mensual", "x": "mes", "grano": "mensual"},
                     {"value": "anual", "label": "Anual", "x": "anio", "grano": "anual"}]},
                 {"kind": "mode", "label": "Valores", "default": "real", "options": [
                     {"value": "corriente", "label": "Corrientes", "metric": "ventas_corr"},
                     {"value": "real", "label": "Constantes ({base})", "metric": "ventas_real"}]},
             ],
             "unidad": "pesos"},
            {"id": "sup-operaciones", "type": "line",
             "title": "Cantidad de operaciones",
             "descr": "Operaciones de compra registradas en las cajas de los supermercados de "
                      "Salta. A diferencia de las ventas, no la afecta la inflación.",
             "x": "trimestre", "seriesBy": None, "metrica": "operaciones",
             "fixed": {"grano": "trimestral", "jurisdiccion": "Salta"},
             "controls": [
                 {"kind": "freq", "label": "Frecuencia", "default": "trimestral", "options": [
                     {"value": "trimestral", "label": "Trimestral", "x": "trimestre", "grano": "trimestral"},
                     {"value": "mensual", "label": "Mensual", "x": "mes", "grano": "mensual"},
                     {"value": "anual", "label": "Anual", "x": "anio", "grano": "anual"}]},
             ],
             "unidad": "operaciones"},
            {"id": "sup-share", "type": "line",
             "title": "Participación de Salta en el país",
             "descr": "Porcentaje de las ventas de supermercados del país que corresponde a Salta.",
             "x": "trimestre", "seriesBy": None, "metrica": "share_pais_pct",
             "fixed": {"grano": "trimestral", "jurisdiccion": "Salta"},
             "controls": [
                 {"kind": "freq", "label": "Frecuencia", "default": "trimestral", "options": [
                     {"value": "trimestral", "label": "Trimestral", "x": "trimestre", "grano": "trimestral"},
                     {"value": "mensual", "label": "Mensual", "x": "mes", "grano": "mensual"},
                     {"value": "anual", "label": "Anual", "x": "anio", "grano": "anual"}]},
             ],
             "unidad": "%"},
            {"id": "sup-ranking", "type": "barh",
             "title": "Ventas por jurisdicción (ranking)",
             "descr": "Jurisdicciones ordenadas por ventas de supermercados en el año "
                      "seleccionado. El INDEC publica Buenos Aires partida en dos.",
             "x": "jurisdiccion", "seriesBy": None, "metrica": "ventas_real",
             "fixed": {"grano": "anual"}, "exclude": ["Total del país"],
             "controls": [
                 {"dim": "anio", "label": "Año", "kind": "year"},
                 {"kind": "mode", "label": "Valores", "default": "real", "options": [
                     {"value": "corriente", "label": "Corrientes", "metric": "ventas_corr"},
                     {"value": "real", "label": "Constantes ({base})", "metric": "ventas_real"}]},
             ],
             "sort": "desc", "unidad": "pesos"},
        ],
    },

    # ======================================================================
    {
        "id": "cemento",
        "ciiu": "F",
        "area": "economico",
        "eje_pdes": "economico-productivo",
        "title": "Despachos de cemento",
        "resumen": (
            "Cemento despachado con destino a Salta según la Asociación de Fabricantes de Cemento "
            "Portland, mensual desde 2017, abierto en bolsa y granel, con la participación de la "
            "provincia en el total del país y la comparación con las demás jurisdicciones."
        ),
        "resumen_corto": "Cemento despachado a Salta, en bolsa y a granel.",
        "advertencia": (
            "La apertura por provincia está congelada en septiembre de 2025: la AFCP sigue "
            "publicando despachos nacionales, pero dejó de abrirlos por jurisdicción."
            "Despachos con destino a Salta, no producción de Salta."
        ),
        "fuente": "Asociación de Fabricantes de Cemento Portland (AFCP)",
        "fuente_url": "https://www.afcp.org.ar/copia-de-despacho-total-de-cemento",
        "cobertura": "2017–2025",
        "keywords": [
            "cemento", "despachos", "construcción", "obra", "bolsa", "granel", "AFCP",
            "portland", "hormigón", "actividad de la construcción", "insumos", "toneladas",
            "obra privada", "obra pública", "autoconstrucción",
        ],
        "tags": ["actividad-productividad", "infraestructura-logistica"],
        "kpis": [
            {"label": "Despachos de cemento", "tabla_label": "Cemento despachado a Salta",
             "metrica": "despachos_t",
             "fixed": {"grano": "trimestral", "provincia": "Salta", "envase": "Total"},
             "cmp": "quarter", "year": "latest", "unidad": "toneladas", "format": "int",
             "geo": "Provincia"},
            {"label": "Despachos a granel", "tabla_label": "Cemento despachado a granel",
             "tabla_nota": "El granel abastece sobre todo a hormigoneras y obra grande; la bolsa, "
                           "a obra chica y autoconstrucción. Es una lectura del sector, no una "
                           "definición de la AFCP.",
             "metrica": "despachos_t",
             "fixed": {"grano": "trimestral", "provincia": "Salta", "envase": "Granel"},
             "cmp": "quarter", "year": "latest", "unidad": "toneladas", "format": "int",
             "geo": "Provincia", "grafico": "cem-envase"},
        ],
        "charts": [
            {"id": "cem-envase", "type": "stacked-area",
             "title": "Despachos a Salta por envase",
             "descr": "Cemento despachado a la provincia, apilando bolsa y granel. El granel va "
                      "sobre todo a hormigoneras y obra grande; la bolsa, a obra chica.",
             "x": "trimestre", "seriesBy": "envase", "metrica": "despachos_t",
             "fixed": {"grano": "trimestral", "provincia": "Salta"},
             "seriesExclude": ["Total"], "stack": True,
             "controls": [
                 {"kind": "freq", "label": "Frecuencia", "default": "trimestral", "options": [
                     {"value": "trimestral", "label": "Trimestral", "x": "trimestre", "grano": "trimestral"},
                     {"value": "mensual", "label": "Mensual", "x": "mes", "grano": "mensual"},
                     {"value": "anual", "label": "Anual", "x": "anio", "grano": "anual"}]},
             ],
             "unidad": "toneladas"},
            {"id": "cem-total", "type": "line",
             "title": "Despachos totales a Salta",
             "descr": "Total de cemento despachado a la provincia, tal como lo publica la AFCP.",
             "x": "trimestre", "seriesBy": None, "metrica": "despachos_t",
             "fixed": {"grano": "trimestral", "provincia": "Salta", "envase": "Total"},
             "controls": [
                 {"kind": "freq", "label": "Frecuencia", "default": "trimestral", "options": [
                     {"value": "trimestral", "label": "Trimestral", "x": "trimestre", "grano": "trimestral"},
                     {"value": "mensual", "label": "Mensual", "x": "mes", "grano": "mensual"},
                     {"value": "anual", "label": "Anual", "x": "anio", "grano": "anual"}]},
             ],
             "unidad": "toneladas"},
            {"id": "cem-share", "type": "line",
             "title": "Participación de Salta en el país",
             "descr": "Porcentaje del cemento despachado en el país que tiene destino en Salta.",
             "x": "trimestre", "seriesBy": None, "metrica": "share_pais_pct",
             "fixed": {"grano": "trimestral", "provincia": "Salta", "envase": "Total"},
             "controls": [
                 {"kind": "freq", "label": "Frecuencia", "default": "trimestral", "options": [
                     {"value": "trimestral", "label": "Trimestral", "x": "trimestre", "grano": "trimestral"},
                     {"value": "mensual", "label": "Mensual", "x": "mes", "grano": "mensual"},
                     {"value": "anual", "label": "Anual", "x": "anio", "grano": "anual"}]},
             ],
             "unidad": "%"},
            {"id": "cem-ranking", "type": "barh",
             "title": "Despachos por jurisdicción (ranking)",
             "descr": "Jurisdicciones ordenadas por cemento recibido en el año seleccionado. La "
                      "AFCP publica Buenos Aires partida en tres: CABA, Gran Buenos Aires y el "
                      "resto de la provincia.",
             "x": "provincia", "seriesBy": None, "metrica": "despachos_t",
             "fixed": {"grano": "anual", "envase": "Total"}, "exclude": ["Total del país"],
             "controls": [{"dim": "anio", "label": "Año", "kind": "year"}],
             "sort": "desc", "unidad": "toneladas"},
        ],
    },
]
# ==========================================================================
# EJE SOCIOCULTURAL — planillas del PDES 2030 (J. Paz, 2026): dos períodos por indicador, por
# departamento y por las 8 regiones del PDES. Los cinco tableros comparten la misma estructura
# de datos (`adapters.PDES_FIELDS`) y los mismos tres gráficos.
# ==========================================================================
# Frecuencia + base de la variación. Cada spec despliega una con **: la frecuencia dice contra qué
# período se compara, porque la tabla de la portada no lo aclara en el encabezado.
INTERCENSAL = {"frecuencia": "Intercensal", "var": "anterior"}
# Trienios de la DEIS (se guardan con su último año) y, desde 2024, años sueltos del total
# provincial: el período previo del último dato es el año o el trienio anterior.
TRIENIOS_SALUD = {"frecuencia": "Trienios", "var": "anterior",
                  "periodos": {str(a): "%d-%s" % (a - 2, str(a)[2:])
                               for a in range(2005, 2024, 3)}}
ANUAL_SNIC = {"frecuencia": "Anual", "var": "anterior"}
ANUAL_RA = {"frecuencia": "Anual", "var": "anterior"}
# El salto de línea parte la celda de la tabla en dos renglones (la columna usa `white-space: pre`).
OPERATIVOS_APRENDER = {"frecuencia": "Operativos\n’18, ’21, ’23 y ’25", "var": "anterior"}
ENTRE_2018_2025 = {"frecuencia": "Entre 2018 y 2025", "var": "anterior"}


def _pdes_kpi(label, metrica, unidad, sentido, frecuencia, **extra):
    """Spec de KPI de los tableros del PDES: total provincial, nivel (no variación relativa) y
    apertura por departamento y región."""
    spec = {"label": label, "metrica": metrica,
            "fixed": {"nivel_geo": "Provincia", "territorio": "Salta"}, "year": "latest",
            "unidad": unidad, "format": "int", "display": "nivel", "sentido": sentido,
            "geo": "Departamento y región",
            "geo_nota": "23 departamentos y 8 regiones del PDES"}
    spec.update(frecuencia)
    spec.update(extra)
    return spec


def _pdes_graficos(pref, base, opciones, periodo_ultimo, unidad, nota_ranking="",
                   evolucion=False, cambio_descr=""):
    """Los tres gráficos de cada tablero del PDES. `opciones`: métricas que se pueden elegir.
    `evolucion`: el tablero tiene más de dos períodos, así que el segundo gráfico es una línea en
    el tiempo en vez de dos barras; `cambio_descr` explica qué se resta en el gráfico de cambio."""
    comparacion = (
        {"id": pref + "-comparacion", "type": "line",
         "title": "Evolución",
         "descr": ("El indicador en cada período, para la provincia, un departamento o una región. "
                   "Los indicadores con menos datos muestran sólo los períodos que tienen."),
         "x": "periodo", "seriesBy": None, "metrica": base, "fixed": {},
         "controls": [
             {"kind": "metric", "label": "Indicador", "options": opciones},
             {"dim": "territorio", "label": "Territorio", "kind": "select",
              "all": True, "allValue": "Salta", "allLabel": "Salta (provincia)"},
         ],
         "unidad": unidad} if evolucion else
        {"id": pref + "-comparacion", "type": "bar",
         "title": "Comparación entre los dos períodos",
         "descr": "El indicador en cada período, para la provincia, un departamento o una región.",
         "x": "periodo", "seriesBy": None, "metrica": base, "fixed": {},
         "controls": [
             {"kind": "metric", "label": "Indicador", "options": opciones},
             {"dim": "territorio", "label": "Territorio", "kind": "select",
              "all": True, "allValue": "Salta", "allLabel": "Salta (provincia)"},
         ],
         "unidad": unidad})
    return [
        {"id": pref + "-ranking", "type": "barh",
         "title": "Ranking por departamento o región",
         "descr": ("Cada departamento, o cada región del PDES, en el período elegido. "
                   + nota_ranking).strip(),
         "x": "territorio", "seriesBy": None, "metrica": base, "fixed": {},
         "exclude": ["Salta"],
         "controls": [
             {"kind": "metric", "label": "Indicador", "options": opciones},
             {"dim": "nivel_geo", "label": "Apertura", "kind": "select", "default": "Departamento"},
             {"dim": "periodo", "label": "Período", "kind": "select", "default": periodo_ultimo},
         ],
         "sort": "desc", "unidad": unidad},
        comparacion,
        {"id": pref + "-cambio", "type": "bar",
         "title": ("Cambio entre el primer y el último período" if evolucion
                   else "Cambio entre los dos períodos"),
         "descr": (cambio_descr or
                   "Último período menos el primero, por departamento o región: los porcentajes, "
                   "en puntos porcentuales. Que un indicador de privación baje es una mejora."),
         "x": "territorio", "seriesBy": None, "metrica": base + "_dif", "fixed": {},
         "exclude": ["Salta"],
         "controls": [
             {"kind": "metric", "label": "Indicador", "options": [m + "_dif" for m in opciones]},
             {"dim": "nivel_geo", "label": "Apertura", "kind": "select", "default": "Departamento"},
         ],
         "unidad": unidad},
    ]


_PDES_AVISO_REGIONES = ("Las regiones del PDES se aproximan con departamentos completos: Puna es "
                        "sólo Los Andes y Yungas sólo Orán.")

TEMAS += [
    # ======================================================================
    {
        "id": "pdes-privacion",
        "subeje": "Condiciones de vida",
        "area": "social",
        "eje_pdes": "sociocultural",
        "title": "Privación por departamento y región (censos 2010 y 2022)",
        "resumen": (
            "Personas en hogares con necesidades básicas insatisfechas, sin agua de red pública y, "
            "entre la población indígena, con NBI, según los censos 2010 y 2022, por departamento "
            "y por las 8 regiones del PDES 2030. Permite ver la variación intercensal: en la "
            "provincia, la NBI bajó de 25,5 % a 16,9 % de las personas."
        ),
        "resumen_corto": "NBI, agua de red y NBI indígena entre los censos 2010 y 2022.",
        "advertencia": (
            "2010 sale de la muestra del cuestionario ampliado y 2022 del censo completo: en los "
            "departamentos chicos la estimación de 2010 tiene error muestral. La NBI indígena "
            "cambia de pregunta entre censos (por hogar en 2010, autorreconocimiento en 2022), así "
            "que su variación no es la de una misma población. «Sin agua de red» no significa sin "
            "agua apta. " + _PDES_AVISO_REGIONES
        ),
        "fuente": PDES_FUENTE_CENSO, "fuente_url": "",
        "cobertura": "Censos 2010 y 2022",
        "keywords": ["NBI", "necesidades básicas insatisfechas", "pobreza estructural", "agua",
                     "agua de red", "indígenas", "pueblos originarios", "censo", "intercensal",
                     "regiones", "privación"],
        "tags": [],
        "kpis": [
            _pdes_kpi("Personas en hogares con NBI", "nbi_personas", "%", "menor_mejor",
                      INTERCENSAL, meta_2030=12,
                      meta_2030_nota="El PDES fija la meta de «NBI población» al Censo 2030 "
                                     "(la de NBI hogares, 10 %, está en el indicador de hogares)."),
            _pdes_kpi("Personas en hogares sin agua de red pública", "sin_agua_red", "%",
                      "menor_mejor", INTERCENSAL, meta_2030=7,
                      meta_2030_nota="El PDES fija una cobertura de agua de red del 93 % al Censo "
                                     "2030; acá se expresa como su complemento, porque el Monitor "
                                     "mide la carencia y no la cobertura."),
            _pdes_kpi("Personas indígenas en hogares con NBI", "nbi_indigena", "%", "menor_mejor",
                      INTERCENSAL,
                      tabla_nota="La pregunta cambia entre censos (por hogar en 2010, "
                                 "autorreconocimiento individual en 2022): la variación no es la "
                                 "de una misma población."),
        ],
        "charts": _pdes_graficos("pp", "nbi_personas",
                                 ["nbi_personas", "sin_agua_red", "nbi_indigena"], "2022", "%"),
    },
    # ======================================================================
    {
        "id": "pdes-salud",
        "subeje": "Salud",
        "area": "social",
        "eje_pdes": "sociocultural",
        "title": "Salud materno-infantil por departamento y región",
        "resumen": (
            "Mortalidad infantil, bajo peso al nacer, fecundidad adolescente y natalidad en siete "
            "trienios, de 2003-2005 a 2021-2023, por departamento y por las 8 regiones del PDES "
            "2030, según las estadísticas vitales de la DEIS, más los años 2024 y 2025 del total "
            "provincial. La mortalidad infantil bajó de 15,5 a 9,1 por mil nacidos vivos entre el "
            "primer y el último trienio (9,6 en 2025) y la fecundidad adolescente, de 71,2 a 34,6 "
            "por mil entre 2009-2011 y 2021-2023."
        ),
        "resumen_corto": "Mortalidad infantil, bajo peso y fecundidad adolescente, 2003-2025.",
        "advertencia": (
            "Los trienios agregan tres años de casos, pero en departamentos chicos (La Poma, Los "
            "Andes, Guachipas, La Caldera, Molinos) la mortalidad infantil sigue siendo inestable: "
            "una o dos defunciones mueven la tasa. La fecundidad adolescente no es el porcentaje de "
            "adolescentes que fueron madres y no incluye a las menores de 15. 2024 y 2025 son "
            "datos anuales sólo del total provincial, con otra base de población: el salto "
            "respecto del último trienio no es todo cambio real. " + _PDES_AVISO_REGIONES
        ),
        "fuente": PDES_FUENTE_SALUD, "fuente_url": "",
        "cobertura": "Trienios 2003-2005 a 2021-2023; provincia, 2024 y 2025",
        "keywords": ["mortalidad infantil", "TMI", "bajo peso al nacer", "fecundidad adolescente",
                     "embarazo adolescente", "natalidad", "nacidos vivos", "DEIS", "trienio",
                     "regiones", "salud materno-infantil"],
        "tags": [],
        "kpis": [
            _pdes_kpi("Tasa de mortalidad infantil", "tmi", "por mil nacidos vivos",
                      "menor_mejor", TRIENIOS_SALUD, ficha="II.8"),
            _pdes_kpi("Nacidos vivos con bajo peso al nacer", "bajo_peso", "%", "menor_mejor",
                      TRIENIOS_SALUD, ficha="II.10",
                      tabla_nota="Menos de 2.500 g, sobre los nacidos vivos con peso informado."),
            _pdes_kpi("Fecundidad adolescente (15 a 19)", "tfa_15_19", "por mil mujeres",
                      "menor_mejor", TRIENIOS_SALUD, ficha="II.18"),
        ],
        "charts": _pdes_graficos("ps", "tmi", ["tmi", "bajo_peso", "tfa_15_19", "natalidad",
                                               "nv_sin_peso"], "2021-2023",
                                 "por mil nacidos vivos", evolucion=True,
                                 cambio_descr=("Último trienio menos el primero (2021-2023 menos "
                                               "2003-2005; fecundidad adolescente, desde "
                                               "2009-2011), por departamento o región. Los "
                                               "porcentajes, en puntos porcentuales.")),
    },
    # ======================================================================
    {
        "id": "pdes-educacion",
        "subeje": "Educación",
        "area": "social",
        "eje_pdes": "sociocultural",
        "title": "Trayectorias y aprendizajes, 2011-2025",
        "resumen": (
            "Repitencia, sobreedad y secciones múltiples del Relevamiento Anual, año por año "
            "desde 2011, y desempeño en Matemática de 6.º grado en los operativos Aprender 2018, "
            "2021, 2023 y 2025, por departamento y por las 8 regiones del PDES 2030; la matrícula "
            "se compara entre 2018 y 2025. La sobreedad en secundaria bajó de 45,2 % en 2011 a "
            "29,3 % en 2025; los alumnos con desempeño satisfactorio o avanzado en Matemática, de "
            "59,9 % en 2018 a 51,0 % en 2025."
        ),
        "resumen_corto": "Repitencia y sobreedad desde 2011; Aprender Matemática, 2018-2025.",
        "advertencia": (
            "La fuente enmascara las combinaciones con pocos casos y esos alumnos entran sólo al "
            "total: la matrícula por departamento está subestimada. Aprender compara cohortes "
            "distintas, no a los mismos alumnos, y en Guachipas, La Poma y Cachi hay pocos "
            "evaluados. Matrícula, alumnos por sección, sector, ámbito y los niveles básico, "
            "satisfactorio y avanzado por separado sólo tienen 2018 y 2025. "
            + _PDES_AVISO_REGIONES
        ),
        "fuente": PDES_FUENTE_EDUCACION, "fuente_url": "",
        "cobertura": "2011–2025",
        "keywords": ["educación", "matrícula", "repitencia", "sobreedad", "Aprender",
                     "matemática", "desempeño", "jardín", "nivel inicial", "secciones múltiples",
                     "escuela rural", "regiones", "trayectorias escolares"],
        "tags": [],
        "kpis": [
            _pdes_kpi("Matrícula de primaria y secundaria", "matricula_prim_sec", "alumnos",
                      "neutro", ENTRE_2018_2025, ficha="III.1"),
            _pdes_kpi("Repitencia en secundaria", "repitencia_sec", "% de la matrícula",
                      "menor_mejor", ANUAL_RA, ficha="III.2"),
            _pdes_kpi("Aprender Matemática 6.º: satisfactorio o avanzado", "mat_satisf_avanzado",
                      "% de alumnos", "mayor_mejor", OPERATIVOS_APRENDER, ficha="III.8",
                      tabla_label="Aprender 6.º grado, Matemática: alumnos en nivel satisfactorio "
                                  "o avanzado"),
            _pdes_kpi("Repitencia en primaria", "repitencia_pri", "% de la matrícula",
                      "menor_mejor", ANUAL_RA),
            _pdes_kpi("Sobreedad en primaria", "sobreedad_pri", "% de la matrícula",
                      "menor_mejor", ANUAL_RA),
            _pdes_kpi("Sobreedad en secundaria", "sobreedad_sec", "% de la matrícula",
                      "menor_mejor", ANUAL_RA),
            _pdes_kpi("Aprender Matemática 6.º: por debajo del nivel básico", "mat_debajo_basico",
                      "% de alumnos", "menor_mejor", OPERATIVOS_APRENDER,
                      tabla_label="Aprender 6.º grado, Matemática: alumnos por debajo del nivel "
                                  "básico"),
            _pdes_kpi("Alumnos de 6.º que asistieron al jardín desde sala de 3", "jardin_sala3",
                      "% de alumnos", "mayor_mejor", OPERATIVOS_APRENDER),
        ],
        "charts": _pdes_graficos("pe", "repitencia_sec", [
            "repitencia_sec", "repitencia_pri", "sobreedad_sec", "sobreedad_pri",
            "mat_satisf_avanzado", "mat_debajo_basico", "jardin_sala3", "sin_libros",
            "madre_secundaria", "matricula_prim_sec", "matricula_inicial", "alumnos_seccion_pri",
            "alumnos_seccion_sec", "secciones_multiples", "pct_estatal", "pct_rural"], "2025",
            "% de la matrícula", evolucion=True,
            cambio_descr=("Último año menos el primero de cada indicador (repitencia, sobreedad y "
                          "secciones múltiples: 2025 menos 2011; Aprender, matrícula y los demás: "
                          "2025 menos 2018), por departamento o región. Los porcentajes, en puntos "
                          "porcentuales.")),
    },
    # ======================================================================
    {
        "id": "pdes-asistencia",
        "subeje": "Educación",
        "area": "social",
        "eje_pdes": "sociocultural",
        "title": "Asistencia escolar por departamento y región (censos 2010 y 2022)",
        "resumen": (
            "Asistencia escolar de la población de 3 a 17 años y de la población indígena de 4 a "
            "17 años según los censos 2010 y 2022, por departamento y por las 8 regiones del PDES "
            "2030. La asistencia de 3 a 17 años subió de 85,8 % a 90,4 %; la de la población "
            "indígena de 4 a 17, de 85,6 % a 88,6 %."
        ),
        "resumen_corto": "Asistencia escolar de 3 a 17 años y de la población indígena entre censos.",
        "advertencia": (
            "Sólo se publican los años censales: los intermedios de la fuente son interpolados. "
            "2010 sale de la muestra del cuestionario ampliado y 2022 del censo completo: en los "
            "departamentos chicos la estimación de 2010 tiene error muestral. La pregunta "
            "indígena cambia entre censos (cuestionario ampliado en 2010, autorreconocimiento en "
            "2022) y donde hay pocos indígenas los valores son inestables. "
            + _PDES_AVISO_REGIONES
        ),
        "fuente": PDES_FUENTE_CENSO, "fuente_url": "",
        "cobertura": "Censos 2010 y 2022",
        "keywords": ["educación", "asistencia escolar", "escolarización", "indígenas",
                     "pueblos originarios", "niñez", "adolescencia", "censo", "intercensal",
                     "regiones"],
        "tags": [],
        "kpis": [
            _pdes_kpi("Tasa de asistencia escolar, 3 a 17 años", "asistencia_3_17", "%",
                      "mayor_mejor", INTERCENSAL,
                      tabla_nota="Población de 3 a 17 años que asiste a un establecimiento "
                                 "educativo."),
            _pdes_kpi("Tasa de asistencia escolar de la población indígena, 4 a 17 años",
                      "asistencia_indigena_4_17", "%", "mayor_mejor", INTERCENSAL,
                      tabla_nota="La pregunta indígena cambia entre censos."),
        ],
        "charts": _pdes_graficos("pa", "asistencia_3_17", [
            "asistencia_3_17", "asistencia_indigena_4_17"], "2022", "%",
            nota_ranking="En los departamentos con pocos indígenas la tasa indígena es inestable."),
    },
    # ======================================================================
    {
        "id": "pdes-trabajo",
        "subeje": "Trabajo",
        "area": "social",
        "eje_pdes": "sociocultural",
        "title": "Trabajo por departamento y región (censos 2010 y 2022)",
        "resumen": (
            "Empleo, desocupación, informalidad y participación laboral de varones y mujeres "
            "según los censos 2010 y 2022, por departamento y por las 8 regiones del PDES 2030. "
            "La tasa de empleo de 18 a 64 años subió de 64,1 % a 66,9 %. La "
            "informalidad bajó de 49,3 % a 45,6 % de los ocupados y la brecha de participación "
            "entre varones y mujeres se achicó de 26,4 a 17,5 puntos."
        ),
        "resumen_corto": "Empleo, desocupación, informalidad y brecha de participación entre censos.",
        "advertencia": (
            "2010 sale de la muestra del cuestionario ampliado y 2022 del censo completo: en los "
            "departamentos chicos la estimación de 2010 tiene error muestral. La informalidad mide "
            "sólo la falta de protección contributiva (ocupados sin descuento ni aporte "
            "jubilatorio), y la desocupación se lee junto con la participación. "
            + _PDES_AVISO_REGIONES
        ),
        "fuente": PDES_FUENTE_CENSO, "fuente_url": "",
        "cobertura": "Censos 2010 y 2022",
        "keywords": ["trabajo", "empleo", "tasa de empleo", "desocupación", "desempleo", "informalidad",
                     "trabajo no registrado", "participación laboral", "tasa de actividad",
                     "brecha de género", "mujeres", "censo", "intercensal", "regiones"],
        "tags": [],
        "kpis": [
            _pdes_kpi("Tasa de empleo, 18 a 64 años", "empleo", "%", "mayor_mejor", INTERCENSAL,
                      tabla_nota="Ocupados sobre la población de 18 a 64 años con condición de "
                                 "actividad conocida."),
            _pdes_kpi("Tasa de desocupación, 18 años y más", "desocupacion", "%", "menor_mejor",
                      INTERCENSAL),
            _pdes_kpi("Informalidad laboral, ocupados de 18 a 64 años", "informalidad", "%",
                      "menor_mejor", INTERCENSAL,
                      tabla_nota="Ocupados sin descuento ni aporte jubilatorio."),
            _pdes_kpi("Brecha de participación varones-mujeres, 18 a 64 años",
                      "brecha_participacion", "p.p.", "menor_mejor", INTERCENSAL,
                      tabla_nota="Tasa de actividad de varones menos la de mujeres."),
            _pdes_kpi("Tasa de actividad de mujeres, 18 a 64 años", "actividad_mujeres", "%",
                      "mayor_mejor", INTERCENSAL),
            _pdes_kpi("Tasa de actividad de varones, 18 a 64 años", "actividad_varones", "%",
                      "neutro", INTERCENSAL),
        ],
        "charts": _pdes_graficos("pt", "empleo", [
            "empleo", "informalidad", "desocupacion", "brecha_participacion", "actividad_mujeres",
            "actividad_varones", "informalidad_mujeres", "informalidad_varones"], "2022", "%"),
    },
    # ======================================================================
    {
        "id": "pdes-delitos",
        "subeje": "Seguridad",
        "area": "social",
        "eje_pdes": "sociocultural",
        "title": "Delitos registrados por departamento y región",
        "resumen": (
            "Tasas anuales de víctimas de homicidio doloso, robos, lesiones dolosas y abusos "
            "sexuales con acceso carnal registrados por el SNIC entre 2013 y 2025, por "
            "departamento y por las 8 regiones del PDES 2030. La tasa de homicidios promedió 5,8 "
            "por cien mil habitantes en 2013-2015 y 4,0 en 2023-2025; en 2025 fue de 3,2."
        ),
        "resumen_corto": "Homicidios, robos, lesiones y abusos sexuales registrados, 2013-2025.",
        "advertencia": (
            "Son delitos registrados, por lugar del hecho: dependen de cuánto se denuncia y de la "
            "presencia policial, y las tasas bajas de Puna, Pre-Puna y Valles Calchaquíes pueden "
            "deberse en parte a subregistro. El homicidio es el indicador más comparable. En los "
            "departamentos chicos un hecho más o menos mueve mucho la tasa de un año, por eso el "
            "cambio se mide entre promedios de tres años. Los departamentos sin casos no aparecen "
            "en el ranking. " + _PDES_AVISO_REGIONES
        ),
        "fuente": PDES_FUENTE_SNIC, "fuente_url": "",
        "cobertura": "2013–2025",
        "keywords": ["delitos", "homicidios", "robos", "lesiones", "abuso sexual", "violencia",
                     "inseguridad", "SNIC", "criminalidad", "regiones"],
        "tags": [],
        "kpis": [
            _pdes_kpi("Víctimas de homicidio doloso", "homicidio", "por cien mil hab.",
                      "menor_mejor", ANUAL_SNIC),
            _pdes_kpi("Robos y tentativas de robo", "robos", "por cien mil hab.", "menor_mejor",
                      ANUAL_SNIC),
            _pdes_kpi("Lesiones dolosas", "lesiones", "por cien mil hab.", "menor_mejor",
                      ANUAL_SNIC),
            _pdes_kpi("Abusos sexuales con acceso carnal", "abusos", "por cien mil hab.",
                      "menor_mejor", ANUAL_SNIC,
                      tabla_nota="Hechos registrados, no víctimas mujeres: entre un tercio y la "
                                 "mitad de las víctimas no tiene sexo registrado."),
        ],
        "charts": _pdes_graficos("pd", "homicidio", ["homicidio", "robos", "lesiones", "abusos"],
                                 "2025", "por cien mil hab.", evolucion=True,
                                 cambio_descr=("Promedio 2023-2025 menos promedio 2013-2015, por "
                                               "departamento o región: con tres años se suaviza "
                                               "el salto de un hecho más o menos en los "
                                               "departamentos chicos.")),
    },
]


def tema_by_id(tid):
    for t in TEMAS:
        if t["id"] == tid:
            return t
    raise KeyError(tid)
