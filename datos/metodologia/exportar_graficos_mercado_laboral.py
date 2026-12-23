# -*- coding: utf-8 -*-
"""Exporta un CSV por grafico del tablero `mercado-laboral` del Monitor del CESS.

Lee `sitio-indicadores/data/mercado-laboral.json` --que es, literalmente, lo que el
sitio dibuja-- y escribe un archivo por grafico con TODAS las combinaciones que los
selectores del tablero permiten ver, no solo la vista que abre por defecto.

Cada archivo queda en formato ancho: una fila por ano (y por cada valor de los
selectores) y una columna por serie del grafico. Es el formato en el que se lee una
serie de un vistazo en una planilla; el formato largo, para volver a procesar, esta
en `Mercado_Laboral_EPH_TotalUrbano_Salta_3T.csv`.

Los numeros NO se recalculan: salen tal cual del tablero, que a su vez sale del CSV
largo verificado contra el INDEC (25 de 25 celdas) y contra la planilla del CESS
(900 de 900). Este script solo reordena.

Convenciones del repositorio: separador `,`, decimal `.`, sin separador de miles,
UTF-8 con BOM y fin de linea CRLF.

Uso:
    python exportar_graficos_mercado_laboral.py [--json RUTA] [--salida DIR]
"""

import argparse
import csv
import io
import json
import os
import sys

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
JSON_TABLERO = os.path.join(_carpeta_sitio(RAIZ), "data", "mercado-laboral.json")
SALIDA = os.path.join(RAIZ, "graficos_mercado_laboral")

# Nombre de archivo de cada grafico. La clave es el `id` del grafico en catalog.py.
NOMBRES = {
    "ml-desocupacion": "Mercado_Laboral_tasa_desocupacion.csv",
    "ml-informalidad": "Mercado_Laboral_asalariados_sin_descuento_jubilatorio.csv",
    "ml-empleo": "Mercado_Laboral_tasa_empleo.csv",
    "ml-actividad": "Mercado_Laboral_tasa_actividad.csv",
    "ml-categoria": "Mercado_Laboral_ocupados_por_categoria.csv",
}

# Graficos a los que se les agrega una columna con el total de la dimension de
# series, que el apilado excluye pero que sirve para controlar que las partes sumen.
TOTALES = {
    "ml-categoria": ("categoria", "Total", "Total ocupados"),
}


def leer(ruta):
    with io.open(ruta, encoding="utf-8") as f:
        return json.load(f)


def indexar(tema):
    """Devuelve {(anio, dominio, universo, categoria, metrica): valor}."""
    campos = tema["fields"]
    i_valor = campos.index("valor")
    claves = campos[:i_valor]
    idx = {}
    for fila in tema["rows"]:
        idx[tuple(fila[:i_valor])] = fila[i_valor]
    return claves, idx


def fmt(valor, unidad):
    if valor is None:
        return ""
    if unidad == "personas":
        return "%d" % int(round(float(valor)))
    return "%.1f" % float(valor)


def metricas_del(grafico):
    """Las metricas que el conmutador del grafico permite elegir, en su orden."""
    for c in grafico.get("controls", []):
        if c.get("kind") == "metric":
            return list(c["options"])
    return [grafico["metrica"]]


def selectores_del(grafico):
    """Los selectores de dimension del grafico: [(dimension, [valores...]), ...]."""
    sel = []
    for c in grafico.get("controls", []):
        if c.get("kind") == "select" and c.get("dim"):
            sel.append((c["dim"], list(c["values"])))
    return sel


def exportar(tema, grafico, destino):
    claves, idx = indexar(tema)
    dims = tema["dims"]
    metricas = tema["metricas"]

    x = grafico["x"]
    serie_dim = grafico["seriesBy"]
    excluidas = set(grafico.get("seriesExclude", []))
    series = [v for v in dims[serie_dim] if v not in excluidas]
    mets = metricas_del(grafico)
    selectores = selectores_del(grafico)
    fijas = dict(grafico.get("fixed", {}))

    extra = TOTALES.get(grafico["id"])
    col_total = extra[2] if extra and extra[0] == serie_dim else None

    cab = [x]
    if len(mets) > 1:
        cab.append("indicador")
    cab += [d for d, _ in selectores]
    cab.append("unidad")
    cab += series
    if col_total:
        cab.append(col_total)

    # Producto cartesiano de los selectores, en el orden en que el tablero los ofrece.
    combos = [[]]
    for _d, valores in selectores:
        combos = [c + [v] for c in combos for v in valores]

    filas = []
    faltantes = 0
    for met in mets:
        unidad = metricas[met]["unidad"]
        for combo in combos:
            elegido = dict(fijas)
            for (d, _v), valor in zip(selectores, combo):
                elegido[d] = valor
            for xv in dims[x]:
                elegido[x] = xv
                fila = [xv]
                if len(mets) > 1:
                    fila.append(metricas[met]["label"])
                fila += list(combo)
                fila.append(unidad)
                for s in series + ([extra[1]] if col_total else []):
                    elegido[serie_dim] = s
                    clave = tuple([elegido.get(k) for k in claves[:-1]] + [met])
                    v = idx.get(clave)
                    if v is None:
                        faltantes += 1
                    fila.append(fmt(v, unidad))
                filas.append(fila)

    with io.open(destino, "w", encoding="utf-8-sig", newline="") as f:
        w = csv.writer(f, delimiter=",", lineterminator="\r\n")
        w.writerow(cab)
        w.writerows(filas)
    return cab, filas, faltantes


def controlar_suma(tema, grafico, cab, filas):
    """En el apilado, las partes tienen que sumar el total de ocupados."""
    extra = TOTALES.get(grafico["id"])
    if not extra:
        return None
    excluidas = set(grafico.get("seriesExclude", []))
    series = [v for v in tema["dims"][grafico["seriesBy"]] if v not in excluidas]
    i_tot = cab.index(extra[2])
    ids = [cab.index(s) for s in series]
    peor = 0
    for fila in filas:
        partes = sum(int(fila[i]) for i in ids if fila[i] != "")
        total = int(fila[i_tot]) if fila[i_tot] != "" else 0
        peor = max(peor, abs(partes - total))
    return peor


def main(argv=None):
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--json", default=JSON_TABLERO,
                    help="JSON del tema que genera build.py")
    ap.add_argument("--salida", default=SALIDA, help="directorio de salida")
    args = ap.parse_args(argv)

    tema = leer(args.json)
    if not os.path.isdir(args.salida):
        os.makedirs(args.salida)

    print("tablero: %s (%s)" % (tema["title"], tema["id"]))
    incidencias = 0
    for grafico in tema["charts"]:
        nombre = NOMBRES.get(grafico["id"])
        if not nombre:
            print("  AVISO: grafico sin nombre de archivo: %s" % grafico["id"])
            incidencias += 1
            continue
        destino = os.path.join(args.salida, nombre)
        cab, filas, faltantes = exportar(tema, grafico, destino)
        nota = ""
        peor = controlar_suma(tema, grafico, cab, filas)
        if peor is not None:
            nota = " | suma de las partes contra el total: %d persona(s) de desvio" % peor
            if peor != 0:
                incidencias += 1
        if faltantes:
            nota += " | %d celda(s) sin dato" % faltantes
        print("  %-52s %4d filas x %2d columnas%s" % (nombre, len(filas), len(cab), nota))

    print("Sin incidencias." if not incidencias else "INCIDENCIAS: %d" % incidencias)
    return 0 if not incidencias else 1


if __name__ == "__main__":
    sys.exit(main())
