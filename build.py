# -*- coding: utf-8 -*-
"""
build.py — Construye el sitio estático del Monitor de Indicadores CESS.

Pasos:
  1. Por cada tema: corre su adapter -> datos canónicos largos.
  2. Control de calidad numérico (skill `datasets`): formato inglés + saltos de magnitud.
  3. Resuelve años ('latest' / 'latest_complete') y completa los controles de filtro.
  4. Escribe data/<id>.json (datos + specs) y data/catalog.json (manifiesto liviano).
  5. Renderiza index.html y tema/<id>.html con Jinja2.
  6. Escribe BUILD_NOTES.md (metodología del build).

Uso:  python build.py
Requisitos:  pip install pandas jinja2
"""
import os
import json
import math
import time
import statistics
from collections import defaultdict

from jinja2 import Environment, FileSystemLoader, select_autoescape

import catalog
import indicadores
import indice_sintetico
import indice_excel
import adapters
import programas_pdes
import priorizados
import estrategicos
import mapas

HERE = os.path.dirname(os.path.abspath(__file__))
DATA_OUT = os.path.join(HERE, "data")
TEMA_OUT = os.path.join(HERE, "tema")
TEMPLATES = os.path.join(HERE, "templates")


# --------------------------------------------------------------------------
# Control de calidad numérico (skill datasets): saltos de orden de magnitud.
# Los CSV de origen ya están en formato inglés (decimal `.`); acá verificamos.
# --------------------------------------------------------------------------
def qc_saltos(fields, rows):
    mi, mv = fields.index("metrica"), fields.index("valor")
    por_metrica = defaultdict(list)
    for r in rows:
        por_metrica[r[mi]].append(r[mv])
    incidencias = []
    for met, vals in por_metrica.items():
        positivos = [v for v in vals if isinstance(v, (int, float)) and v > 0]
        if len(positivos) < 5:
            continue
        med = statistics.median(positivos)
        if med <= 0:
            continue
        raros = [v for v in positivos if v / med > 1000 or v / med < 0.001]
        if raros:
            incidencias.append(f"{met}: {len(raros)} valor(es) a >1000× de la mediana "
                               f"(mediana={med:g}); revisar posible artefacto de parseo.")
    return incidencias


def qc_corr_real(fields, rows):
    """Períodos que publican el valor corriente pero no el constante.

    Pasa cuando un período tiene dato pero el IPC todavía no llegó a ese mes. La serie nominal se
    publica igual, así que el gráfico en modo Constantes queda más corto que en Corrientes sin
    decir por qué, y el selector de año de los gráficos que tienen la métrica real como base
    (`_years_for_metric`) pierde ese año en AMBOS modos. Es raro —el IPC suele ir por delante del
    dato— pero desde que la base sale del propio CSV del IPC, ese archivo tiene su propio ritmo de
    actualización y el desfase deja de ser hipotético."""
    mi, vi = fields.index("metrica"), fields.index("valor")
    otros = [i for i in range(len(fields)) if i not in (mi, vi)]
    pares = {}
    for m in {r[mi] for r in rows}:
        if m.endswith("_corr") and m[:-5] + "_real" in {r[mi] for r in rows}:
            pares[m] = m[:-5] + "_real"
    incidencias = []
    for corr, real in sorted(pares.items()):
        claves = {tuple(r[i] for i in otros) for r in rows if r[mi] == corr}
        claves -= {tuple(r[i] for i in otros) for r in rows if r[mi] == real}
        if claves:
            incidencias.append(f"{corr} tiene {len(claves)} período(s) sin su par {real} "
                               f"(el IPC no llega a ese período); en modo Constantes no se dibujan.")
    return incidencias


def qc_fichas(tabla_ind, tags_meta, subeje_num=None):
    """Controla los códigos de ficha de la tabla maestra («III.5») contra las notas técnicas.

    El código se carga a mano en `catalog.py` e `indicadores.py` porque la fuente del documento
    —`../notas-tecnicas-fuente/fichas.js`— vive fuera del repo y el build no puede leerla. Sin un
    control acá, un código repetido o con el romano equivocado pasaría inadvertido y rompería el
    orden de la tabla, que desde ahora se apoya en ese número.

    Aborta el build ante un código repetido o un romano que no es el del subeje en el que la fila
    cae: son errores de carga, no estados transitorios. Los huecos en la secuencia y los
    indicadores sin ficha sólo se avisan: un indicador nuevo puede existir legítimamente antes de
    que se le escriba la ficha. Devuelve esos avisos para el BUILD_NOTES.md.

    Cada eje del PDES tiene su propio documento de notas técnicas (económico-productivo y
    sociales), con numeración propia: el código es único DENTRO del eje. `subeje_num` declara el
    romano de los subejes que no son tags (los sociales).
    """
    romano = dict(subeje_num or {})
    for v in tags_meta.values():
        if v.get("num"):
            romano[v["label"]] = v["num"]
            if v.get("corto"):
                romano[v["corto"]] = v["num"]

    vistos, nums, sin_num, sin_ficha = {}, {}, set(), []
    for g in tabla_ind:
        for sg in g["subgrupos"]:
            for f in sg["filas"]:
                cod = f.get("ficha") or ""
                if not cod:
                    sin_ficha.append(f["indicador"])
                    continue
                if (g["id"], cod) in vistos:
                    raise SystemExit(f"FICHA DUPLICADA {cod}: la llevan '{vistos[(g['id'], cod)]}' y "
                                     f"'{f['indicador']}'. Cada código identifica UNA ficha.")
                vistos[(g["id"], cod)] = f["indicador"]
                esperado = romano.get(sg["label"])
                if esperado is None:
                    sin_num.add(sg["label"])
                elif cod.split(".")[0] != esperado:
                    raise SystemExit(f"FICHA {cod} en el subeje '{sg['label']}', que es "
                                     f"{esperado}: el romano del código y el del subeje no "
                                     f"coinciden. Revisar el `ficha` del indicador "
                                     f"'{f['indicador']}' o el subeje del tablero.")
                nums.setdefault(sg["label"], []).append(int(cod.split(".")[1]))

    notas = []
    for label, vs in sorted(nums.items()):
        faltan = sorted(set(range(1, max(vs) + 1)) - set(vs))
        if faltan:
            falta_txt = ", ".join(f"{romano.get(label, '?')}.{n}" for n in faltan)
            notas.append(f"subeje «{label}»: la numeración de fichas tiene huecos ({falta_txt}). "
                         f"La tabla los saltea; revisar si falta cargar un `ficha`.")
    for label in sorted(sin_num):
        notas.append(f"subeje «{label}»: tiene indicadores con ficha pero no declara `num`, así "
                     f"que no se pudo verificar el romano del código.")
    if sin_ficha:
        notas.append(f"{len(sin_ficha)} indicadores todavía sin ficha en las notas técnicas "
                     f"(muestran «—» y van al final de su subeje): {', '.join(sin_ficha)}.")
    return notas


def stamp_base(obj, corto, largo):
    """Resuelve los marcadores {base} / {base_largo} del catálogo con el período base real.

    El catálogo es un spec estático que no puede leer el CSV del IPC (vive fuera del repo), así que
    escribe el marcador y la base se resuelve acá, en un único lugar. Se usa `replace` y no
    `format`: los textos del catálogo tienen llaves y porcentajes que `format` rompería. El
    marcador largo va primero, o `{base}` se comería su prefijo."""
    if isinstance(obj, str):
        return obj.replace("{base_largo}", largo).replace("{base}", corto)
    if isinstance(obj, list):
        return [stamp_base(v, corto, largo) for v in obj]
    if isinstance(obj, dict):
        return {k: stamp_base(v, corto, largo) for k, v in obj.items()}
    return obj


def anio_latest(dims):
    return max(dims["anio"])


GEO_DIMS = ("departamento", "municipio", "unidad_geografica", "localidad")


def geo_values(dims):
    """Valores geográficos (departamentos/municipios/localidades) con datos, para el buscador."""
    vals, seen = [], set()
    excl = adapters.NON_GEO | adapters.PROVINCIAL_TOKENS | adapters.NON_DEPT
    for dim in GEO_DIMS:
        for v in dims.get(dim, []):
            if v in excl or v in seen:
                continue
            seen.add(v)
            vals.append(v)
    return sorted(vals)


def anio_latest_complete(fields, rows):
    """Último año completo (12 meses mensuales o 4 trimestres) para no mostrar años parciales."""
    if "mes" in fields and "grano" in fields:
        gi, ai, mi = fields.index("grano"), fields.index("anio"), fields.index("mes")
        meses = defaultdict(set)
        for r in rows:
            if r[gi] == "mensual":
                meses[r[ai]].add(r[mi])
        completos = [a for a, ms in meses.items() if len(ms) >= 12]
        if completos:
            return max(completos)
    if "trimestre" in fields:
        ti, ai = fields.index("trimestre"), fields.index("anio")
        trims = defaultdict(set)
        for r in rows:
            if r[ti]:
                trims[r[ai]].add(r[ti])
        completos = [a for a, ts in trims.items() if len(ts) >= 4]
        if completos:
            return max(completos)
    return None


# --------------------------------------------------------------------------
# Resolución de specs: años + valores de controles resueltos para el front.
# --------------------------------------------------------------------------
def resolver_anio(spec_year, dims, fields, rows):
    if isinstance(spec_year, int):
        return spec_year
    if spec_year == "latest_complete":
        ac = anio_latest_complete(fields, rows)
        if ac is not None:
            return ac
    return anio_latest(dims)


def resolver_kpi_cmp(k, dims, fields, rows, trims_completos):
    """Devuelve {"dim","now","prev"} para la variación interanual del KPI.
    cmp=='quarter': último trimestre completo vs el mismo trimestre del año anterior.
    default: último año con dato vs el año anterior con dato (variación anual)."""
    if k.get("cmp") == "quarter" and trims_completos:
        now = trims_completos[-1]
        y, q = now.split("-T")
        prev = f"{int(y) - 1}-T{q}"
        if prev not in trims_completos:
            prev = None
        return {"dim": "trimestre", "now": now, "prev": prev}

    # Variación anual (por defecto)
    mi, ai = fields.index("metrica"), fields.index("anio")
    fx = [(fields.index(d), v) for d, v in k.get("fixed", {}).items() if d in fields and d != "anio"]
    anios = set()
    for row in rows:
        if row[mi] != k["metrica"]:
            continue
        if all(str(row[i]) == str(v) for i, v in fx):
            anios.add(row[ai])
    anios = sorted(anios)

    if isinstance(k["year"], int):
        anio = k["year"]
    elif not anios:
        anio = anio_latest(dims)
    elif k["year"] == "latest_complete":
        lc = anio_latest_complete(fields, rows)
        anio = lc if lc in anios else anios[-1]
    else:
        anio = anios[-1]

    previos = [a for a in anios if a < anio]
    anio_prev = previos[-1] if previos else None
    return {"dim": "anio", "now": anio, "prev": anio_prev}


def _years_for_metric(chart, fields, rows):
    """Años con dato para la métrica base del gráfico (evita defaults en años sin datos).
    Si el gráfico fija `grano` (p. ej. un ranking anual), sólo cuentan los años con datos
    en ese grano — así el selector no ofrece un año que en ese grano quedaría vacío."""
    if not (fields and rows) or "anio" not in fields or "metrica" not in fields:
        return None
    mi, ai = fields.index("metrica"), fields.index("anio")
    met = chart.get("metrica")
    gi = fields.index("grano") if "grano" in fields else None
    grano_fijo = chart.get("fixed", {}).get("grano")
    ys = sorted({row[ai] for row in rows if row[mi] == met
                 and (gi is None or grano_fijo is None or row[gi] == grano_fijo)})
    return ys or None


def preparar_controles(chart, dims, metricas, anio_default, fields=None, rows=None):
    yrs_metric = _years_for_metric(chart, fields, rows)
    for c in chart.get("controls", []):
        kind = c.get("kind")
        if kind == "year":
            yrs = yrs_metric or dims["anio"]
            c["values"] = yrs
            c["default"] = anio_default if anio_default in yrs else yrs[-1]
        elif kind == "select":
            c["values"] = dims.get(c["dim"], [])
        elif kind == "metric":
            c["labels"] = {m: metricas.get(m, {}).get("label", m) for m in c["options"]}
            c["unidades"] = {m: metricas.get(m, {}).get("unidad", "") for m in c["options"]}
    return chart


def construir_tema(tmeta):
    data = adapters.ADAPTERS[tmeta["id"]]()
    fields, rows, dims, metricas = data["fields"], data["rows"], data["dims"], data["metricas"]
    trims_completos = data.get("trims_completos", [])
    notas = list(data.get("notas", []))
    notas += qc_saltos(fields, rows)
    notas += qc_corr_real(fields, rows)

    a_latest = anio_latest(dims)
    # Un adaptador puede fijar el último año completo cuando suma series con otra cobertura.
    a_complete = data.get("anio_completo") or anio_latest_complete(fields, rows) or a_latest

    # KPIs: la comparación interanual del último dato se calcula en el navegador
    # (charts.js renderKpis), ligada a la frecuencia del gráfico conductor.
    kpis = []
    for k in tmeta["kpis"]:
        met = metricas.get(k["metrica"], {})
        kpis.append({**k,
                     "agg": met.get("agg", "sum"),
                     "metrica_label": met.get("label", k["metrica"])})

    # Charts: resolver controles
    charts = []
    for ch in tmeta["charts"]:
        ch = json.loads(json.dumps(ch))  # copia profunda
        # Marcadores {clave} del texto del gráfico que resuelve el adaptador con el último dato
        # (`textos`), para que la descripción no quede vieja en cada actualización.
        for k, v in data.get("textos", {}).items():
            ch["descr"] = ch.get("descr", "").replace("{%s}" % k, v)
        anio_def = a_complete if ch.get("grano") == "anual" or "grano" in ch.get("fixed", {}) else a_latest
        if ch.get("grano") == "mensual" or ch.get("fixed", {}).get("grano") == "mensual":
            anio_def = a_latest
        preparar_controles(ch, dims, metricas,
                           anio_def if ch.get("fixed", {}).get("grano") != "anual" else a_complete,
                           fields=fields, rows=rows)
        if ch.get("x") in ("departamento", "municipio", "unidad_geografica", "localidad"):
            ch["exclude"] = sorted(adapters.NON_GEO | adapters.PROVINCIAL_TOKENS)
        # Fuente efectiva: propia del gráfico o heredada del tema.
        ch["fuente"] = ch.get("fuente") or tmeta["fuente"]
        ch["fuente_url"] = ch.get("fuente_url") or tmeta.get("fuente_url", "")
        charts.append(ch)

    area = catalog.AREAS[tmeta["area"]]
    payload = {
        "id": tmeta["id"], "title": tmeta["title"], "area": tmeta["area"],
        "eje_pdes": tmeta.get("eje_pdes"),
        "area_label": area["label"], "resumen": tmeta["resumen"],
        "resumen_corto": tmeta.get("resumen_corto", tmeta["resumen"]),
        "fuente": tmeta["fuente"], "fuente_url": tmeta["fuente_url"],
        "fuente_links": [list(x) for x in tmeta.get("fuente_links", [])],
        "cobertura": tmeta["cobertura"], "keywords": tmeta["keywords"],
        "tags": tmeta.get("tags", []),
        "subeje": tmeta.get("subeje", ""),
        "advertencia": tmeta.get("advertencia", ""),
        "frecuencia": tmeta.get("frecuencia", ""),
        "ciiu": tmeta.get("ciiu", ""),
        "dims": dims, "metricas": metricas,
        "fields": fields, "rows": rows,
        "kpis": kpis, "charts": charts,
    }
    # Un solo punto de resolución: alcanza etiquetas de métrica, botones Corrientes/Constantes,
    # etiquetas de KPI (que la portada reusa en la tabla maestra), descripciones y resúmenes.
    corto, largo = adapters.base_txt()
    payload = stamp_base(payload, corto, largo)
    notas = [stamp_base(n, corto, largo) for n in notas]
    return payload, notas


def escribir_json(path, obj):
    with open(path, "w", encoding="utf-8") as f:
        json.dump(obj, f, ensure_ascii=False, separators=(",", ":"))


def main():
    for d in (DATA_OUT, TEMA_OUT):
        os.makedirs(d, exist_ok=True)

    env = Environment(loader=FileSystemLoader(TEMPLATES),
                      autoescape=select_autoescape(["html", "xml"]))
    asset_ver = str(int(time.time()))   # cache-busting de CSS/JS locales por build

    catalogo = []
    todas_notas = {}
    resumen_build = []
    payloads = {}          # se retienen para armar la tabla maestra de indicadores

    for tmeta in catalog.TEMAS:
        payload, notas = construir_tema(tmeta)
        payloads[payload["id"]] = payload
        escribir_json(os.path.join(DATA_OUT, f"{payload['id']}.json"), payload)
        todas_notas[payload["id"]] = notas
        resumen_build.append((payload["id"], len(payload["rows"]), payload["cobertura"]))

        # Documento liviano para landing + buscador (sin filas de datos)
        tags = payload["tags"]
        catalogo.append({
            "id": payload["id"], "title": payload["title"], "area": payload["area"],
            "eje_pdes": payload["eje_pdes"],
            "eje_pdes_label": catalog.EJES_PDES.get(payload["eje_pdes"], {}).get("label", ""),
            "area_label": payload["area_label"], "resumen": payload["resumen"],
            "resumen_corto": payload["resumen_corto"],
            "fuente": payload["fuente"], "fuente_url": payload["fuente_url"],
            "fuente_links": payload.get("fuente_links", []),
            "cobertura": payload["cobertura"], "keywords": payload["keywords"],
            "tags": tags,
            "subeje": payload.get("subeje", ""),
            "advertencia": payload.get("advertencia", ""),
            "ciiu": payload.get("ciiu", ""),
            # CIIU representativa del tablero para ordenar dentro del subeje: la del tema o, si
            # el tema mezcla sectores por KPI (uva=A / vino=C), la menor letra de sus KPIs.
            "ciiu_orden": payload.get("ciiu") or min(
                [k["ciiu"] for k in payload["kpis"] if k.get("ciiu")] or [""]),
            "tags_labels": [catalog.TAGS[t]["label"] for t in tags if t in catalog.TAGS],
            "departamentos": geo_values(payload["dims"]),
            "metricas": [m["label"] for m in payload["metricas"].values()],
            "charts": [{"id": c["id"], "title": c["title"], "descr": c["descr"],
                        "fuente": c["fuente"], "fuente_url": c["fuente_url"]} for c in payload["charts"]],
        })

    # Ordenar catálogo por área y título
    catalogo.sort(key=lambda t: (catalog.AREAS[t["area"]]["orden"], t["title"]))

    # `orden`: rango de cada tablero en el orden del tablero (eje del PDES → subeje → título),
    # para que el buscador muestre los resultados en el MISMO orden que la portada.
    _orden_sub = {}
    for v in catalog.TAGS.values():
        _orden_sub[v["label"]] = v["orden"]
        if v.get("corto"):
            _orden_sub[v["corto"]] = v["orden"]
    _orden_sub.update(catalog.SUBEJE_ORDEN)

    def _subeje_primario(t):
        if t.get("subeje"):
            return t["subeje"]
        for tg in t.get("tags", []):
            if tg in catalog.TAGS:
                return catalog.TAGS[tg].get("corto") or catalog.TAGS[tg]["label"]
        return ""

    def _clave_tablero(t):
        # Dentro de cada subeje, los tableros se ordenan por su letra CIIU (los sin letra, al final).
        return (catalog.EJES_PDES.get(t.get("eje_pdes"), {}).get("orden", 99),
                _orden_sub.get(_subeje_primario(t), 99),
                t.get("ciiu_orden") or "￿", t["title"])

    for i, t in enumerate(sorted(catalogo, key=_clave_tablero)):
        t["orden"] = i

    escribir_json(os.path.join(DATA_OUT, "catalog.json"),
                  {"site": catalog.SITE, "areas": catalog.AREAS,
                   "tags": catalog.TAGS, "ejes_pdes": catalog.EJES_PDES,
                   "temas": catalogo})

    # Tabla maestra de indicadores (portada). Espeja renderKpis de charts.js: ver indicadores.py.
    # Las filas sin tarjeta (`indicadores.EXTRA`) también pueden llevar el marcador {base}.
    indicadores.EXTRA = stamp_base(indicadores.EXTRA, *adapters.base_txt())
    tabla_ind = indicadores.tabla(payloads, catalogo, catalog.EJES_PDES,
                                  catalog.TAGS, catalog.SUBEJE_ORDEN, catalog.CIIU_SECCIONES,
                                  umbrales=catalog.SEMAFORO_UMBRALES,
                                  fuentes_cortas=catalog.FUENTE_CORTA,
                                  base_anio=catalog.BASE_ANIO if catalog.MOSTRAR_LINEA_BASE else None)
    # Programas del PDES (programas_pdes.py): una clave que no coincide con ningún indicador es
    # un nombre que cambió en catalog.py; se corta para que la asignación no se pierda en silencio.
    huerfanas = programas_pdes.claves_huerfanas()
    if huerfanas:
        raise RuntimeError("programas_pdes.PROGRAMA_INDICADOR tiene claves sin indicador: %s"
                           % "; ".join("%s / %s" % k for k in huerfanas))
    sin_prog = ["%s (%s)" % (f["indicador"], f["tema_id"])
                for g in tabla_ind for f in g["filas"] if not f["programa"]]
    n_prop = sum(1 for g in tabla_ind for f in g["filas"] if f["programa_origen"] == "propuesta")
    todas_notas["programas del PDES"] = (
        ["%d indicadores con programa a confirmar (origen «propuesta» en programas_pdes.py)." % n_prop]
        + (["%d indicadores sin programa: %s." % (len(sin_prog), "; ".join(sin_prog))]
           if sin_prog else []))
    # Indicadores priorizados por el CESS (priorizados.py): marca las filas de la tabla que
    # cubren cada uno de los 61 de la grilla y arma el listado de los que faltan.
    prior = priorizados.marcar(priorizados.cargar(adapters._src(priorizados.ARCHIVO)), tabla_ind)
    # Indicadores estratégicos (estrategicos.py): primer botón del filtro de la tabla.
    # Dos planillas: la matriz económico-productiva y la Tabla 1 del área sociocultural.
    estr = estrategicos.marcar(
        estrategicos.cargar(adapters._src(estrategicos.ARCHIVO))
        + estrategicos.cargar_socio(adapters._src(estrategicos.ARCHIVO_SOCIO)), tabla_ind)
    todas_notas["indicadores estratégicos"] = [
        "%d estratégicos (matrices de las áreas económico-productiva y sociocultural): %d en el sitio (%d aproximados, con "
        "nota) en %d filas de la tabla; %d faltan." % (estr["n"], estr["en_sitio"], estr["aproximados"],
                                                      estr["n_filas"], estr["faltan"])]
    todas_notas["indicadores priorizados"] = [
        "%d priorizados: %d en el sitio (%d aproximados, con nota) en %d filas de la tabla; "
        "%d faltan: %s." % (prior["n"], prior["en_sitio"], prior["aproximados"], prior["n_filas"],
                             prior["faltan"], "; ".join(i["indicador"] for a in prior["faltan_por_area"]
                                                         for i in a["indicadores"]))]
    sem = (indicadores.semaforo(tabla_ind, catalog.SEMAFORO_UMBRALES, catalog.SEMAFORO_TOP)
           if catalog.MOSTRAR_SEMAFORO else None)
    # Índice sintético «¿Cómo va el plan?». Sin la planilla de selección la sección no se muestra: no es
    # motivo para frenar el build del resto del sitio.
    indice = None
    sel_indice = os.path.join(HERE, "datos", catalog.INDICE_SELECCION)
    if catalog.MOSTRAR_INDICE_SINTETICO and os.path.exists(sel_indice):
        indice = indice_sintetico.resumen_portada(payloads, tabla_ind, sel_indice)
        indice["ponderacion"] = indice_sintetico.PONDERACION
        # La planilla del índice, descargable desde el vínculo «Metodología» del subtítulo. Se
        # reescribe sólo si cambió su contenido (ver indice_excel._guardar_si_cambia).
        xlsx = os.path.join(HERE, "descargas", "indice-sintetico.xlsx")
        escrita = indice_excel.generar(payloads, tabla_ind, sel_indice, xlsx)[-1]
        indice["descarga"] = {"href": "descargas/indice-sintetico.xlsx",
                              "kb": int(round(os.path.getsize(xlsx) / 1024.0))}
        todas_notas["índice sintético"] = (
            ["%d indicadores en el índice provincial." % indice["n_indicadores"],
             "%d indicadores en el departamental; %d departamentos en el tablero, %s." % (
                 indice["n_indicadores_dept"], len(indice["tablero"]["departamental"]),
                 ", ".join("%s con %d ejes" % (d["depto"], d["n_ejes"])
                           for d in indice["tablero"]["departamental"] if d["n_ejes"] < 3)
                 or "todos con los 3 ejes")]
            + ["Planilla descargas/indice-sintetico.xlsx: %s." % ("escrita" if escrita else "sin cambios")]
            + ["Fuera del índice — %s" % x for x in indice["excluidos"]])
    n_ind = sum(len(g["filas"]) for g in tabla_ind)
    todas_notas["tabla de indicadores"] = qc_fichas(tabla_ind, catalog.TAGS, catalog.SUBEJE_NUM)
    # La clase de cada indicador se declara sólo en los de oferta (el resto es de resultado por
    # defecto), así que acá se deja la lista entera a la vista para poder revisarla.
    _oferta = [(g["label"], f["subeje"], f["indicador"])
               for g in tabla_ind for f in g["filas"] if f["tipo"] == "oferta"]
    _sin_corta = sorted({f["fuente"] for g in tabla_ind for f in g["filas"]
                         if f["fuente"] not in catalog.FUENTE_CORTA})
    if _sin_corta:
        todas_notas["fuente en la tabla de indicadores"] = [
            "Fuente sin forma corta en catalog.FUENTE_CORTA (la tabla la muestra completa): %s" % x
            for x in _sin_corta]
    todas_notas["clase de los indicadores"] = [
        "%d de %d indicadores están clasificados como «De oferta o proceso»; los demás, como "
        "«De resultados» (`tipo` en el spec, ver catalog.py)." % (len(_oferta), n_ind)
    ] + ["De oferta o proceso — %s / %s: %s" % o for o in _oferta]

    # Agrupar en DOS NIVELES: eje del PDES (nivel 1) y subeje (nivel 2). La unidad es el
    # INDICADOR, no el tablero: así la cuenta de las pills coincide con la tabla maestra
    # (un tablero publica varios indicadores). `temas` se conserva porque tema.html arma con
    # eso la sección "Otros temas". Sólo se muestran ejes con indicadores.
    explorar = {e["id"]: e for e in indicadores.explorar(tabla_ind, catalog.TAGS,
                                                        catalog.SUBEJE_ORDEN)}
    ejes_pdes = []
    for eje_id, eje in sorted(catalog.EJES_PDES.items(), key=lambda kv: kv[1]["orden"]):
        ex = explorar.get(eje_id)
        if not ex:
            continue
        ejes_pdes.append({"id": eje_id, "label": eje["label"], "descr": eje.get("descr", ""),
                          "temas": [t for t in catalogo if t.get("eje_pdes") == eje_id],
                          "n_indicadores": ex["n"], "subgrupos": ex["subgrupos"]})

    # index.html
    tpl_index = env.get_template("index.html")
    with open(os.path.join(HERE, "index.html"), "w", encoding="utf-8") as f:
        f.write(tpl_index.render(site=catalog.SITE, ejes=ejes_pdes, base=".",
                                 asset_ver=asset_ver, tabla=tabla_ind, n_indicadores=n_ind,
                                 mostrar_metas=catalog.MOSTRAR_METAS,
                                 mostrar_meta_2030=catalog.MOSTRAR_META_2030,
                                 mostrar_ciiu=catalog.MOSTRAR_CIIU,
                                 mostrar_linea_base=catalog.MOSTRAR_LINEA_BASE,
                                 base_anio=catalog.BASE_ANIO,
                                 meta_2030_titulo=catalog.META_2030_TITULO,
                                 semaforo=sem, indice=indice, priorizados=prior,
                                 estrategicos=estr))

    # tema/<id>.html
    tpl_tema = env.get_template("tema.html")
    # Mapas al pie de cada tablero (mapas.py): corta el build si falta un archivo.
    sin_usar = mapas.validar({t["id"] for t in catalog.TEMAS})
    n_mapas = sum(len(v) for v in mapas.MAPAS.values())
    print(f"  mapas: {n_mapas} en {len(mapas.MAPAS)} tableros"
          + (f" | sin asignar en mapas/: {', '.join(sin_usar)}" if sin_usar else ""))
    for t in catalogo:
        with open(os.path.join(TEMA_OUT, f"{t['id']}.html"), "w", encoding="utf-8") as f:
            f.write(tpl_tema.render(site=catalog.SITE, ejes=ejes_pdes, tema=t, base="..", asset_ver=asset_ver,
                                    mapas=mapas.mapas_de(t["id"])))

    # BUILD_NOTES.md
    escribir_build_notes(todas_notas, resumen_build)

    print("BUILD OK")
    for tid, n, cob in resumen_build:
        print(f"  {tid:22s} {n:6d} filas  {cob}")
    print(f"  {len(catalogo)} temas | {n_ind} indicadores en la tabla maestra"
          f" | index.html + {len(catalogo)} páginas de tema")
    if indice:
        print("  índice sintético: general %s (base %d: %s), %d indicadores" % (
            indice["tarjetas"][0]["actual"], indice_sintetico.ANIO_BASE, indice["tarjetas"][0]["base"],
            indice["n_indicadores"]))
    if sem:
        print("  semáforo: avance calculado en %d de %d indicadores (%s)" % (
            sem["calculados"], sem["n"],
            ", ".join("%s %d" % (e["label"].lower(), e["n"]) for e in sem["estados"])))


def escribir_build_notes(todas_notas, resumen_build):
    lines = [
        "# Metodología del build — Monitor de Indicadores CESS",
        "",
        "Generado por `build.py`. Convierte los CSV tidy de los indicadores en JSON para el sitio.",
        "",
        "## Formato numérico",
        "Los CSV de origen (`Actualizar_*` / scripts) ya están en **formato inglés** "
        "(decimal `.`, sin separador de miles), UTF-8-sig. El build los lee como numéricos y "
        "**no** aplica conversión de separadores. Se verifica ausencia de saltos de orden de "
        "magnitud espurios por métrica.",
        "",
        "## Transformaciones por tema",
        "- **educacion**: normalización de nombres de departamento a Title Case con acentos; "
        "se excluyen `Enmascarado`/`Sin datos` de los rankings por departamento.",
        "- **vitivinicultura**: sin transformación de valores (ya tidy).",
        "- **produccion-energia**: `melt` de las 10 medidas físicas a `metrica`/`valor`; se "
        "descartan `iny_gas`, `iny_co2`, `vida_util` (todos 0 en Salta). La serie temporal se "
        "agrega por **trimestre** (suma de meses, por tipo de recurso); el ranking usa el total "
        "anual oficial.",
        "- **empleo**: empleo por rubro/departamento y remuneración real, agregados por "
        "**trimestre** y por **año** (media de los meses del período). La remuneración es un "
        "**índice de salario real** deflactado por el **IPC NOA** (serie "
        "`145.3_INGNOANOA_DICI_M_10` de datos.gob.ar, base dic-2016), rebasado a **dic-2023 = 100** "
        "por serie; la provincial es media ponderada por empleo (Σ empleo·salario / Σ empleo). Se "
        "incluyen períodos parciales (2025); el KPI compara el último trimestre completo contra el "
        "mismo trimestre del año anterior.",
        "",
        "## Números de ficha de la tabla de indicadores",
        "Los códigos `I.1`…`V.4` de la Tabla de indicadores son los de las **notas técnicas "
        "de indicadores económico-productivos**, generadas desde "
        "`../notas-tecnicas-fuente/fichas.js`. Ese archivo vive **fuera del repo**, así que el "
        "código se carga a mano en el spec del indicador (`catalog.py`, y `EXTRA` en "
        "`indicadores.py`) y `qc_fichas()` lo verifica en cada build: aborta ante un código "
        "repetido o con el romano cambiado, y avisa acá abajo de los huecos. El número "
        "**ordena** la tabla dentro de cada subeje. En el eje sociocultural los códigos `I.1`…`IV.10` "
        "son los de las **Notas técnicas integradas de indicadores sociales** (Dimensiones I a IV, "
        "PDF en la carpeta de Drive de los xlsx); la numeración es propia de cada eje, así que el "
        "control de duplicados es por eje. Turismo, ambiente y los tableros sociales previos "
        "(educación por departamento, salud) no tienen ficha y muestran «—».",
        "",
        "## Fuentes externas materializadas",
        "- `ipc_noa_mensual.csv` — IPC Nivel General región NOA (INDEC), vía "
        "`https://apis.datos.gob.ar/series/api/series?ids=145.3_INGNOANOA_DICI_M_10&format=csv`. "
        "Refrescar volviendo a descargar ese CSV.",
        "- **Base de los pesos constantes: %s** (último mes publicado de ese CSV). No es un año "
        "fijo: se recalcula en cada build, es la misma para todos los tableros y se mueve sola "
        "cuando se actualiza el IPC. Las variaciones porcentuales no dependen de la base; los "
        "niveles en pesos, sí. El índice de salario real (base dic-2023 = 100) y la inversión en "
        "I+D (pesos de 2017, ya deflactada por la fuente) NO usan esta base." % adapters.base_txt()[1],
        "",
        "## Incidencias detectadas",
    ]
    hubo = False
    for tid, notas in todas_notas.items():
        if notas:
            hubo = True
            lines.append(f"### {tid}")
            for n in notas:
                lines.append(f"- {n}")
    if not hubo:
        lines.append("- Sin incidencias detectadas (formato numérico consistente; sin saltos de magnitud espurios).")
    lines += ["", "## Control (filas por tema)"]
    for tid, n, cob in resumen_build:
        lines.append(f"- `{tid}`: {n} filas, cobertura {cob}.")
    lines.append("")
    with open(os.path.join(HERE, "BUILD_NOTES.md"), "w", encoding="utf-8") as f:
        f.write("\n".join(lines))


if __name__ == "__main__":
    main()
