# -*- coding: utf-8 -*-
"""estrategicos.py — Indicadores estratégicos del eje económico-productivo y su cruce con la tabla.

La matriz vive en `datos/Matriz_indicadores_estrategicos.xlsx` (copia de «Matriz_indicadores
09 12.xlsx» del Drive, carpeta Datasets; hoja «Indicadores»). Son estratégicos los indicadores
con un 1 en la columna F («estratégicos»). `MATRIZ` repite esas filas EN EL MISMO ORDEN (N° e
indicador original) y dice qué filas de la tabla maestra los cubren, con el mismo formato de
clave que `priorizados.GRILLA`. `nota` marca los equivalentes aproximados («≈» en la tabla).

Es el primer botón del filtro de la portada («Indicadores estratégicos»); el segundo, «Base
diagnóstica», son los 61 de `priorizados.py`.

Controles (cortan el build):
- `cargar`: las filas marcadas en el Excel y `MATRIZ` deben coincidir (N° e indicador original).
  Si alguien marca o desmarca un indicador, hay que reflejarlo acá.
- `marcar`: cada clave de `filas` tiene que existir en la tabla.
"""
import openpyxl

from priorizados import _txt
from programas_pdes import nombre_clave

ARCHIVO = "Matriz_indicadores_estrategicos.xlsx"
HOJA = "Indicadores"
COL_ESTRATEGICO = 5          # columna F


def _e(n, original, filas=(), nota=""):
    return {"n": n, "original": original, "filas": list(filas), "nota": nota}


MATRIZ = [
    # --- Comercio Exterior
    _e(2, "Composición de las exportaciones por gran rubro",
       [("exportaciones", "Exportaciones MOA (% del total)"),
        ("exportaciones", "Exportaciones MOI (% del total)")]),
    _e(3, "Volumen exportado y valor unitario", [("exportaciones", "Volumen exportado")],
       "La matriz propone el Índice de Sofisticación y diversificación ponderada de las "
       "exportaciones (ISDP), que todavía no se calcula; mientras tanto se usa el volumen "
       "exportado, el indicador original."),
    _e(4, "Valor de las exportaciones de bienes", [("exportaciones", "Exportaciones totales")]),
    _e(5, "Diversificación de mercados de destino",
       [("exportaciones", "Destinos equivalentes de las exportaciones")]),
    # --- Economía del Conocimiento
    _e(6, "Accesos a internet fijo cada 100 hogares",
       [("conectividad", "Accesos a internet fijo cada 100 hogares")]),
    _e(7, "Velocidad media de bajada de internet fijo",
       [("conectividad-icc", "Índice compuesto de conectividad")]),
    _e(9, "Empleo registrado y empresas en actividades de informática",
       [("empleo", "Empresas de informática")]),
    # --- Energía
    _e(11, "Producción de petróleo", [("produccion-energia", "Producción de petróleo")]),
    _e(12, "Potencia instalada", [("energia-electrica", "Potencia instalada")]),
    _e(14, "Producción de gas natural", [("produccion-energia", "Producción de gas")]),
    _e(15, "Usuarios de gas natural por redes", [("gas-natural", "Usuarios de gas natural por redes")]),
    _e(16, "Participación de las energías renovables en la generación",
       [("energia-renovable", "Participación renovable en la generación")]),
    # --- Minería
    _e(17, "Valor agregado bruto de minas y canteras", [("pbg", "VAB de minas y canteras")]),
    _e(18, "Exportaciones de origen minero", [("mineria", "Exportaciones mineras")]),
    _e(19, "Empleo registrado en explotación de minas y canteras",
       [("empleo", "Empleo registrado en minas y canteras")]),
    _e(21, "—", [("mineria", "Producción de boratos")],
       "La matriz propone el volumen anual de producción de minerales; la tabla muestra sólo los "
       "boratos. La producción de cada mineral está en el tablero de Minería."),
    # --- Comercio e Industria
    _e(22, "Empleo registrado en el comercio", [("empleo", "Empleo registrado en el comercio")]),
    _e(23, "Empleo registrado en la industria manufacturera",
       [("empleo", "Empleo registrado en la industria manufacturera")]),
    _e(24, "Empresas industriales y comerciales", [("empleo", "Empresas industriales"),
                                                  ("empleo", "Empresas comerciales")]),
    _e(25, "Participación de la industria y el comercio en el VAB",
       [("pbg", "Participación de industria y comercio en el VAB")]),
    # --- Economía y Finanzas
    _e(26, "Recursos tributarios propios sobre ingresos totales",
       [("gobierno", "Recursos tributarios propios (% de ingresos totales)")]),
    _e(27, "Préstamos al sector privado",
       [("financiero", "Préstamos al sector privado (pesos constantes)")]),
    _e(28, "Resultado fiscal",
       [("resultado-fiscal", "Resultado financiero, en % del gasto primario"),
        ("resultado-fiscal", "Resultado primario, en % del gasto primario")],
       "La matriz propone el resultado fiscal devengado en moneda constante; la tabla lo muestra "
       "en % del gasto primario. Ingresos y gastos en pesos constantes están en el tablero."),
    _e(30, "Inversión real directa sobre gasto primario",
       [("gobierno", "Inversión real directa (% del gasto primario)")]),
    # --- Agroganadero y Forestal
    _e(32, "Rendimiento de los principales cultivos",
       [("agricultura", "Rendimiento de " + c) for c in ("soja", "maíz", "poroto", "trigo")]),
    _e(33, "Superficie sembrada de los principales cultivos", [("agricultura", "Superficie sembrada")]),
    _e(34, "Existencias de ganado bovino", [("ganaderia", "Stock bovino total")]),
]


def cargar(xlsx_path):
    """Lee la matriz, toma las filas marcadas como estratégicas y las completa con `MATRIZ`.
    Corta si no coinciden."""
    ws = openpyxl.load_workbook(xlsx_path, read_only=True, data_only=True)[HOJA]
    marcadas = []
    for r in ws.iter_rows(min_row=3, values_only=True):
        if not r or not isinstance(r[0], (int, float)):
            continue
        if str(r[COL_ESTRATEGICO]).strip() in ("1", "1.0"):
            marcadas.append(r)
    leidos = [(int(r[0]), _txt(r[2])) for r in marcadas]
    esperados = [(e["n"], e["original"]) for e in MATRIZ]
    if leidos != esperados:
        dif = sorted(set(leidos) ^ set(esperados))
        raise RuntimeError(
            "La matriz de estratégicos (%s) no coincide con estrategicos.MATRIZ: %d marcados en el "
            "Excel, %d en MATRIZ. Diferencias (N°, indicador original): %s"
            % (ARCHIVO, len(leidos), len(esperados), dif[:6]))
    return [dict(e, sector=_txt(r[1]), propuesto=_txt(r[3])) for e, r in zip(MATRIZ, marcadas)]


def marcar(matriz, tabla):
    """Pone `estrategico`, `estr_nota` y `estr_ind` en las filas de la tabla. Devuelve el resumen."""
    por_clave = {}
    for g in tabla:
        for f in g["filas"]:
            f["estrategico"], f["estr_nota"], f["estr_ind"] = False, "", ""
            por_clave[f["clave"]] = f
    sin_fila = []
    for item in matriz:
        nombre = item["propuesto"] if item["propuesto"] not in ("", "—", "Renombrar?") else item["original"]
        for clave in item["filas"]:
            clave = (clave[0], nombre_clave(clave[1]))
            f = por_clave.get(clave)
            if f is None:
                sin_fila.append(clave)
                continue
            f["estrategico"], f["estr_ind"] = True, nombre
            if item["nota"]:
                f["estr_nota"] = item["nota"]
    if sin_fila:
        raise RuntimeError("estrategicos.MATRIZ apunta a filas que no están en la tabla: %s. "
                           "Revisar el nombre en catalog.py / EXTRA." % sin_fila)
    faltan, sectores = [i for i in matriz if not i["filas"]], []
    for i in faltan:
        if not sectores or sectores[-1]["area"] != i["sector"]:
            sectores.append({"area": i["sector"], "indicadores": []})
        sectores[-1]["indicadores"].append({"indicador": i["propuesto"] or i["original"],
                                            "sector": i["sector"], "fuente": "—"})
    return {
        "n": len(matriz),
        "en_sitio": len(matriz) - len(faltan),
        "aproximados": sum(1 for i in matriz if i["filas"] and i["nota"]),
        "n_filas": sum(1 for g in tabla for f in g["filas"] if f["estrategico"]),
        "faltan": len(faltan),
        "faltan_por_area": sectores,
    }
