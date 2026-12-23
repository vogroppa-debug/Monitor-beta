"""Matriz de correlaciones entre las series del Monitor de Indicadores CESS.

Toma los indicadores de la tabla de la portada, calculados igual que el sitio (build.py +
indicadores.py), los lleva a frecuencia anual con sólo años completos, calcula la variación
anual (en % o, para indicadores que el sitio lee en puntos porcentuales, en p.p.) y correlaciona
(Pearson) cada par de series con al menos MIN_ANIOS variaciones en común.

Salida: Correlaciones_series_Monitor.xlsx con las hojas Matriz, Pares, Series y Notas. En la
matriz se marcan en rojo las correlaciones con |r| > UMBRAL.

Uso:  python correlaciones_series.py --repo /ruta/al/Monitor-beta [--salida carpeta]
"""
import argparse
import contextlib
import io
import os
import re
import sys
from datetime import date

import pandas as pd

UMBRAL = 0.30
MIN_ANIOS = 8          # variaciones anuales en común para calcular r
ANIO_ACTUAL = date.today().year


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


def cargar_repo(repo):
    sys.path.insert(0, repo)
    os.chdir(repo)
    import build, catalog, indicadores, adapters   # noqa: E401
    return build, catalog, indicadores, adapters


def series_del_sitio(build, catalog, indicadores, adapters):
    """[(meta, {anio: valor})] para cada indicador de la tabla, en frecuencia anual."""
    payloads = {}
    with contextlib.redirect_stdout(io.StringIO()):
        for t in catalog.TEMAS:
            p, _ = build.construir_tema(t)
            payloads[p["id"]] = p
    indicadores.EXTRA = build.stamp_base(indicadores.EXTRA, *adapters.base_txt())
    orden_eje = {k: v.get("orden", 99) for k, v in catalog.EJES_PDES.items()}
    out = []
    for t in sorted(catalog.TEMAS, key=lambda t: (orden_eje.get(t.get("eje_pdes"), 99), t["title"])):
        p = payloads[t["id"]]
        ix = {f: i for i, f in enumerate(p["fields"])}
        fq = indicadores._driver_freq(p)
        for s in list(p["kpis"]) + indicadores.EXTRA.get(t["id"], []):
            nativo = indicadores._calcular(p, ix, s, fq)
            f = dict(fq, value="anual") if fq and "anual" in fq["map"] else fq
            res = indicadores._calcular(p, ix, s, f) if f is not fq else nativo
            mapa = {}
            for k, v in res["mapa"].items():
                if v is not None and re.fullmatch(r"\d{4}", str(k)):
                    mapa[int(k)] = float(v)
            # Años completos: fuera el año en curso y el último año si en la frecuencia nativa
            # su último período no es T4 / diciembre.
            ult = str(nativo.get("ultimo") or "")
            m = re.fullmatch(r"(\d{4})-(T(\d)|(\d{2}))", ult)
            if m and ((m.group(3) and m.group(3) != "4") or (m.group(4) and m.group(4) != "12")):
                mapa.pop(int(m.group(1)), None)
            mapa = {a: v for a, v in mapa.items() if a < ANIO_ACTUAL}
            unidad = p["metricas"].get(s["metrica"], {}).get("unidad", "")
            out.append(({
                "eje": catalog.EJES_PDES.get(t.get("eje_pdes"), {}).get("label", ""),
                "tema": t["id"], "tablero": t["title"],
                "indicador": s.get("tabla_label") or s["label"],
                "unidad": unidad,
                # Tasas y participaciones (unidad en %): variación en p.p., como las lee el sitio.
                "pp": bool(indicadores._en_pp(s, p["metricas"]))
                      or unidad.strip().startswith(("%", "p.p.")),
            }, mapa))
    return out


def variaciones(meta, mapa):
    """{anio: variación respecto del año anterior}. p.p. si el sitio lee el indicador en p.p.;
    si no, %; diferencia absoluta cuando la base es 0 o cambia de signo."""
    out, tipo = {}, "p.p." if meta["pp"] else "%"
    for a in sorted(mapa):
        if a - 1 not in mapa:
            continue
        v0, v1 = mapa[a - 1], mapa[a]
        if meta["pp"]:
            out[a] = v1 - v0
        elif v0 == 0 or (v0 < 0) != (v1 < 0) or v0 < 0:
            out[a] = v1 - v0
            tipo = "% (dif. absoluta donde la base es 0 o negativa)"
        else:
            out[a] = 100.0 * (v1 / v0 - 1)
    return out, tipo


def escribir_excel(ruta, metas, corr, n_par, pares):
    from openpyxl import Workbook
    from openpyxl.formatting.rule import FormulaRule
    from openpyxl.styles import Alignment, Font, PatternFill
    from openpyxl.utils import get_column_letter

    rojo_f, rojo_t = PatternFill("solid", fgColor="F8CBCB"), Font(color="9C0006", bold=True)
    gris = PatternFill("solid", fgColor="D9D9D9")
    cab = Font(bold=True)
    wb = Workbook()

    ws = wb.active
    ws.title = "Matriz"
    cods = [m["codigo"] for m in metas]
    k = len(cods)
    ws.cell(1, 1, "Serie").font = cab
    ws.cell(1, 2, "Indicador").font = cab
    for j, m in enumerate(metas):
        c = ws.cell(1, j + 3, m["codigo"])
        c.font = cab
        c.alignment = Alignment(text_rotation=90, horizontal="center")
    for i, m in enumerate(metas):
        ws.cell(i + 2, 1, m["codigo"]).font = cab
        ws.cell(i + 2, 2, "%s — %s" % (m["indicador"], m["tablero"]))
        for j in range(k):
            c = ws.cell(i + 2, j + 3)
            if i == j:
                c.value = 1
                c.fill = gris
            else:
                r = corr.iat[i, j]
                if pd.notna(r):
                    c.value = float(r)
            c.number_format = "0.00"
            c.alignment = Alignment(horizontal="center")
    rango = "C2:%s%d" % (get_column_letter(k + 2), k + 1)
    ws.conditional_formatting.add(
        rango, FormulaRule(formula=["AND(ISNUMBER(C2),ROW(C2)<>COLUMN(C2)-1,ABS(C2)>%s)" % UMBRAL],
                           fill=rojo_f, font=rojo_t))
    ws.column_dimensions["A"].width = 7
    ws.column_dimensions["B"].width = 60
    for j in range(k):
        ws.column_dimensions[get_column_letter(j + 3)].width = 5.5
    ws.row_dimensions[1].height = 42
    ws.freeze_panes = "C2"

    wp = wb.create_sheet("Pares")
    enc = ["Serie A", "Indicador A", "Tablero A", "Serie B", "Indicador B", "Tablero B",
           "r", "Años en común", "Período común"]
    wp.append(enc)
    for c in wp[1]:
        c.font = cab
    for p in pares:
        wp.append(p)
        c = wp.cell(wp.max_row, 7)
        c.number_format = "0.00"
        c.fill, c.font = rojo_f, rojo_t
    for col, w in zip("ABCDEFGHI", (7, 50, 30, 7, 50, 30, 7, 10, 14)):
        wp.column_dimensions[col].width = w
    wp.freeze_panes = "A2"
    wp.auto_filter.ref = wp.dimensions

    wsr = wb.create_sheet("Series")
    wsr.append(["Serie", "Eje", "Tablero", "Indicador", "Unidad", "Variación en",
                "Primer año", "Último año", "Variaciones"])
    for c in wsr[1]:
        c.font = cab
    for m in metas:
        wsr.append([m["codigo"], m["eje"], m["tablero"], m["indicador"], m["unidad"], m["tipo"],
                    m["desde"], m["hasta"], m["n"]])
    for col, w in zip("ABCDEFGHI", (7, 28, 40, 60, 22, 22, 10, 10, 11)):
        wsr.column_dimensions[col].width = w
    wsr.freeze_panes = "A2"
    wsr.auto_filter.ref = wsr.dimensions

    wn = wb.create_sheet("Notas")
    for linea in NOTAS:
        wn.append([linea])
    wn.column_dimensions["A"].width = 130
    for f in wn.iter_rows():
        f[0].alignment = Alignment(wrap_text=True, vertical="top")
    wn["A1"].font = Font(bold=True, size=13)
    wb.save(ruta)


NOTAS = []


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--repo", default=os.environ.get("MONITOR_REPO") or
                    _carpeta_sitio(os.path.dirname(os.path.abspath(__file__))),
                    help="carpeta del sitio (o la variable MONITOR_REPO); por defecto se busca sola")
    ap.add_argument("--salida", default=os.path.dirname(os.path.abspath(__file__)))
    a = ap.parse_args()
    salida = os.path.join(os.path.abspath(a.salida), "Correlaciones_series_Monitor.xlsx")

    build, catalog, indicadores, adapters = cargar_repo(os.path.abspath(a.repo))
    todas = series_del_sitio(build, catalog, indicadores, adapters)

    metas, cols, vistos, dup = [], {}, {}, []
    for meta, mapa in todas:
        var, tipo = variaciones(meta, mapa)
        if len(var) < MIN_ANIOS:
            continue
        firma = tuple(sorted((k, round(v, 6)) for k, v in var.items()))
        if firma in vistos:
            dup.append("%s (igual a %s)" % (meta["indicador"], vistos[firma]))
            continue
        vistos[firma] = meta["indicador"]
        cod = "S%02d" % (len(metas) + 1)
        metas.append(dict(meta, codigo=cod, tipo=tipo, desde=min(var), hasta=max(var), n=len(var)))
        cols[cod] = pd.Series(var, dtype=float)

    df = pd.DataFrame(cols).sort_index()
    corr = df.corr(min_periods=MIN_ANIOS)
    presente = df.notna().astype(int)
    n_par = presente.T.dot(presente)

    pares = []
    for i in range(len(metas)):
        for j in range(i + 1, len(metas)):
            r = corr.iat[i, j]
            if pd.notna(r) and abs(r) > UMBRAL:
                a_, b_ = metas[i], metas[j]
                comunes = df[[a_["codigo"], b_["codigo"]]].dropna().index
                pares.append([a_["codigo"], a_["indicador"], a_["tablero"],
                              b_["codigo"], b_["indicador"], b_["tablero"],
                              round(float(r), 3), int(n_par.iat[i, j]),
                              "%d–%d" % (min(comunes), max(comunes))])
    pares.sort(key=lambda p: -abs(p[6]))
    con_dato = int(corr.notna().values.sum() - len(metas)) // 2

    NOTAS.extend([
        "Matriz de correlaciones entre las series del Monitor de Indicadores CESS",
        "Generada el %s a partir del repositorio del sitio (mismos cálculos que la tabla de la "
        "portada)." % date.today().strftime("%d/%m/%Y"),
        "",
        "Método",
        "• Series: los %d indicadores de la tabla de la portada, en frecuencia anual. Entran los "
        "que tienen al menos %d variaciones anuales: %d series." % (len(todas), MIN_ANIOS, len(metas)),
        "• Sólo años completos: se excluye %d y el último año de una serie cuando su último "
        "período (trimestre o mes) no cierra el año." % ANIO_ACTUAL,
        "• Se correlacionan VARIACIONES anuales, no niveles: en niveles, dos series que crecen "
        "en el tiempo se correlacionan aunque no tengan relación. Variación en %; para los "
        "indicadores que el sitio lee en puntos porcentuales, diferencia en p.p.",
        "• Coeficiente de Pearson sobre los años en común de cada par; celda vacía si hay menos "
        "de %d años en común. Pares con dato: %d." % (MIN_ANIOS, con_dato),
        "• En rojo: |r| > %.2f, positivas y negativas (%d pares, listados en la hoja Pares)."
        % (UMBRAL, len(pares)),
        "",
        "Quedan fuera",
        "• Indicadores de censos (2010 y 2022), trienios, relevamientos de un solo corte y series "
        "cortas (menos de %d variaciones): %d indicadores." % (MIN_ANIOS, len(todas) - len(metas) - len(dup)),
        "• Duplicados exactos (misma serie publicada en dos filas): %s." % ("; ".join(dup) or "ninguno"),
        "",
        "Cautelas de lectura",
        "• Con 8 a 10 años, |r| = 0,30 está lejos de ser estadísticamente significativo: al 5 % "
        "hacen falta |r| > 0,71 con 8 años y |r| > 0,63 con 10. El umbral de 0,30 sirve para "
        "explorar, no para afirmar una relación.",
        "• Correlación no es causalidad: dos series pueden moverse juntas por un tercer factor "
        "(ciclo económico, inflación, pandemia 2020).",
        "• Algunas series se correlacionan por construcción: un total y su participación, una "
        "serie en pesos corrientes y la misma en constantes, o dos aperturas del mismo total.",
        "• 2020 pesa mucho en casi todas: una caída y un rebote comunes generan correlaciones "
        "altas en series que no se relacionan en años normales.",
    ])
    escribir_excel(salida, metas, corr, n_par, pares)

    print("=" * 66)
    print(" Matriz de correlaciones: %d series, %d pares con dato" % (len(metas), con_dato))
    print(" En rojo (|r| > %.2f): %d pares" % (UMBRAL, len(pares)))
    print(" -> %s" % salida)
    print("=" * 66)


if __name__ == "__main__":
    main()
