# -*- coding: utf-8 -*-
"""estrategicos.py — Indicadores estratégicos del eje económico-productivo y su cruce con la tabla.

La matriz vive en `datos/Matriz_indicadores_estrategicos.xlsx` (copia de «Matriz_indicadores
09 12.xlsx» del Drive, carpeta Datasets; hoja «Indicadores»). Son estratégicos los indicadores
con un 1 en la columna F («estratégicos»). `MATRIZ` repite esas filas EN EL MISMO ORDEN (N° e
indicador original) y dice qué filas de la tabla maestra los cubren, con el mismo formato de
clave que `priorizados.GRILLA`. `nota` marca los equivalentes aproximados («≈» en la tabla).

Se suman los del área sociocultural: `datos/Tabla_1_estrategicos_sociocultural.xlsx` (copia de
«Tabla 1.xlsx» del Drive, carpeta Monitor/09 10; Hoja1). Ahí son estratégicos TODOS los indicadores
de la columna F («Indicador»), en orden; `MATRIZ_SOCIO` los repite con sus filas de la tabla.

Es el primer botón del filtro de la portada («Indicadores estratégicos»); el segundo, «Base
diagnóstica», son los 61 de `priorizados.py`.

Controles (cortan el build):
- `cargar`: las filas marcadas en el Excel y `MATRIZ` deben coincidir (N° e indicador original).
  Si alguien marca o desmarca un indicador, hay que reflejarlo acá.
- `cargar_socio`: los textos de la columna F de la Tabla 1 y `MATRIZ_SOCIO` deben coincidir.
- `marcar`: cada clave de `filas` tiene que existir en la tabla.
"""
import openpyxl

from priorizados import _txt
from programas_pdes import nombre_clave

ARCHIVO = "Matriz_indicadores_estrategicos.xlsx"
HOJA = "Indicadores"
COL_ESTRATEGICO = 5          # columna F

ARCHIVO_SOCIO = "Tabla_1_estrategicos_sociocultural.xlsx"
HOJA_SOCIO = "Hoja1"
COL_SOCIO_INDICADOR = 5      # columna F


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


# Área sociocultural (Tabla 1): `n` es el orden en la planilla y `original`, el texto de la columna F.
MATRIZ_SOCIO = [
    # --- Desarrollo sociocultural
    _e(1, "Porcentaje de población en hogares con necesidades básicas insatisfechas (NBI).",
       [("pdes-privacion", "Personas en hogares con NBI")]),
    _e(2, "Porcentaje de personas en hogares con acceso a agua de red.",
       [("pdes-privacion", "Personas en hogares sin agua de red pública")],
       "La matriz propone el porcentaje de personas en hogares CON acceso a agua de red; la tabla "
       "muestra el complemento, las personas en hogares sin agua de red pública."),
    _e(3, "Porcentaje de población indígena u originaria que reside en hogares con NBI.",
       [("pdes-privacion", "Personas indígenas en hogares con NBI")]),
    # --- Salud (DEIS, trienios)
    _e(4, "Tasa de mortalidad infantil por 1.000 nacidos vivos.",
       [("pdes-salud", "Tasa de mortalidad infantil")]),
    _e(5, "Porcentaje de nacidos vivos con bajo peso al nacer (<2.500 g).",
       [("pdes-salud", "Nacidos vivos con bajo peso al nacer")]),
    _e(6, "Tasa de fecundidad de mujeres de 15 a 19 años por 1.000 mujeres de esa edad.",
       [("pdes-salud", "Fecundidad adolescente (15 a 19)")]),
    # --- Educación
    _e(7, "Tasa de asistencia escolar de la población de 3 a 17 años.",
       [("pdes-asistencia", "Tasa de asistencia escolar, 3 a 17 años")]),
    _e(8, "Porcentaje de estudiantes con desempeño satisfactorio o avanzado en Matemática.",
       [("pdes-educacion", "Aprender 6.º grado, Matemática: alumnos en nivel satisfactorio o avanzado")]),
    _e(9, "Porcentaje de estudiantes con desempeño satisfactorio o avanzado en Lengua.",
       [("educacion-aprendizajes", "Aprender 6.º grado, Lengua: alumnos en nivel satisfactorio o avanzado")]),
    _e(10, "Tasa de asistencia escolar de población indígena de 4 a 17 años.",
       [("pdes-asistencia", "Tasa de asistencia escolar de la población indígena, 4 a 17 años")]),
    # --- Trabajo
    _e(11, "Tasa de empleo de la población de 18 a 64 años.",
       [("pdes-trabajo", "Tasa de empleo, 18 a 64 años")]),
    _e(12, "Tasa de desocupación de la población de 18 años y más.",
       [("pdes-trabajo", "Tasa de desocupación, 18 años y más")]),
    _e(13, "Tasa de informalidad de personas ocupadas entre 18 y 64 años de edad",
       [("pdes-trabajo", "Informalidad laboral, ocupados de 18 a 64 años")]),
    _e(14, "Brecha de participación: tasa de actividad de varones de 18 a 64 años menos la de "
           "mujeres, en puntos porcentuales. Se incluyen las tasas por sexo y la informalidad por "
           "sexo como indicadores complementarios.",
       [("pdes-trabajo", "Brecha de participación varones-mujeres, 18 a 64 años"),
        ("pdes-trabajo", "Tasa de actividad de mujeres, 18 a 64 años"),
        ("pdes-trabajo", "Tasa de actividad de varones, 18 a 64 años")],
       "La matriz suma como complementarias las tasas de actividad por sexo (en la tabla) y la "
       "informalidad por sexo, que todavía no está en el sitio."),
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


def cargar_socio(xlsx_path):
    """Lee la Tabla 1 (área sociocultural): todos los indicadores de la columna F son estratégicos.
    El sector (columna A) viene en celdas combinadas: se arrastra hacia abajo. Corta si no coincide
    con `MATRIZ_SOCIO`."""
    ws = openpyxl.load_workbook(xlsx_path, read_only=True, data_only=True)[HOJA_SOCIO]
    filas, sector, en_datos = [], "", False
    for r in ws.iter_rows(values_only=True):
        if not r or len(r) <= COL_SOCIO_INDICADOR:
            continue
        if not en_datos:            # los datos empiezan debajo del encabezado «Indicador»
            en_datos = _txt(r[COL_SOCIO_INDICADOR]) == "Indicador"
            continue
        if _txt(r[0]):
            sector = _txt(r[0])
        if _txt(r[COL_SOCIO_INDICADOR]):
            filas.append((sector, _txt(r[COL_SOCIO_INDICADOR])))
    leidos = [ind for _, ind in filas]
    esperados = [_txt(e["original"]) for e in MATRIZ_SOCIO]
    if leidos != esperados:
        dif = sorted(set(leidos) ^ set(esperados))
        raise RuntimeError(
            "La Tabla 1 de estratégicos socioculturales (%s) no coincide con "
            "estrategicos.MATRIZ_SOCIO: %d indicadores en el Excel, %d en MATRIZ_SOCIO. "
            "Diferencias: %s" % (ARCHIVO_SOCIO, len(leidos), len(esperados), dif[:6]))
    return [dict(e, sector=sector, propuesto="") for e, (sector, _) in zip(MATRIZ_SOCIO, filas)]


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
