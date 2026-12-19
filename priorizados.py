# -*- coding: utf-8 -*-
"""priorizados.py — Grilla de 61 indicadores priorizados por el CESS y su cruce con la tabla.

La grilla vive en `datos/Grilla_61_indicadores_priorizados.xlsx` (copia de «Grilla 61
indicadores OG.xlsx», hoja «61 indicadores», columnas Área / Sector / Indicador / Fuente).
`GRILLA` repite esos 61 indicadores EN EL MISMO ORDEN y dice qué filas de la tabla maestra
los cubren:

- `filas`: claves (tema_id, nombre) con el mismo formato que `programas_pdes.PROGRAMA_INDICADOR`
  —el `tabla_label` o, si no hay, el `label` del KPI, con «(pesos constantes …)» sin período—.
  Vacía = el indicador todavía no está en el sitio y va al listado de faltantes.
- `nota`: sólo para los equivalentes aproximados; aclara en qué difiere la fila del sitio.

Controles (cortan el build):
- `cargar`: la planilla y `GRILLA` deben coincidir fila por fila. Si alguien agrega, quita o
  renombra un indicador en el Excel, hay que reflejarlo acá.
- `marcar`: cada clave de `filas` tiene que existir en la tabla. Si se renombra un KPI en
  `catalog.py`, hay que actualizar la clave acá.

Para pasar un indicador de «falta» a «en el sitio»: cargar su dato (KPI o `EXTRA`) y escribir
su clave en `filas`.
"""
import openpyxl

from programas_pdes import nombre_clave

ARCHIVO = "Grilla_61_indicadores_priorizados.xlsx"
HOJA = "61 indicadores"

_SUBRUBROS = ("Se resume en la participación de los 5 principales rubros; el detalle año por "
              "año está en el ranking de productos del tablero.")


def _g(indicador, filas=(), nota=""):
    return {"indicador": indicador, "filas": list(filas), "nota": nota}


GRILLA = [
    # --- Económico-Productiva · Comercio Exterior
    _g("Valor de las exportaciones de bienes", [("exportaciones", "Exportaciones totales")]),
    _g("Composición de exportaciones por gran rubro",
       [("exportaciones", "Exportaciones MOA (% del total)"),
        ("exportaciones", "Exportaciones MOI (% del total)")]),
    _g("Volumen exportado y valor unitario", [("exportaciones", "Volumen exportado")],
       "La tabla publica el volumen; el valor unitario no se calcula todavía."),
    _g("Diversificación de mercados de destino",
       [("exportaciones", "Destinos equivalentes de las exportaciones")]),
    _g("Principales subrubros exportados",
       [("exportaciones", "Participación de los 5 principales rubros exportados (%)")], _SUBRUBROS),
    # --- Economía del Conocimiento
    _g("Accesos a internet fijo cada 100 hogares",
       [("conectividad", "Accesos a internet fijo cada 100 hogares")]),
    _g("Velocidad media de bajada de internet", [("conectividad", "Velocidad media de bajada")]),
    _g("Participación de fibra óptica en los accesos",
       [("conectividad", "Participación de la fibra óptica en los accesos a internet fijo")]),
    _g("Empleo y empresas en informática", [("empleo", "Empleo registrado en informática"),
                                          ("empleo", "Empresas de informática")]),
    _g("Personal e inversión en I+D",
       [("id-innovacion", "Inversión en I+D (millones de $ de 2017)"),
        ("id-innovacion", "Investigadores/as y becarios/as")]),
    # --- Energía
    _g("Producción de gas natural", [("produccion-energia", "Producción de gas")]),
    _g("Producción de petróleo", [("produccion-energia", "Producción de petróleo")]),
    _g("Generación de energía eléctrica", [("energia-electrica", "Generación eléctrica total")]),
    _g("Participación de renovables en la generación",
       [("energia-renovable", "Participación renovable en la generación")]),
    _g("Potencia instalada", [("energia-electrica", "Potencia instalada")]),
    _g("Usuarios de gas natural por redes", [("gas-natural", "Usuarios de gas natural por redes")]),
    # --- Minería
    _g("Empleo registrado en minas y canteras", [("empleo", "Empleo registrado en minas y canteras")]),
    _g("Empleo minero por rubro", [("mineria", "Empleo minero")],
       "La tabla muestra el total; la apertura por rubro está en el tablero de Minería."),
    _g("VAB de minas y canteras",
       [("pbg", "VAB de minas y canteras"),
        ("pbg", "Participación de minas y canteras en el VAB")]),
    _g("Exportaciones de origen minero (aprox.)", [("mineria", "Exportaciones mineras")]),
    # --- Comercio e Industria
    _g("Empleo registrado en industria manufacturera",
       [("empleo", "Empleo registrado en la industria manufacturera")]),
    _g("Empleo registrado en el comercio", [("empleo", "Empleo registrado en el comercio")]),
    _g("Participación de industria y comercio en VAB",
       [("pbg", "Participación de industria y comercio en el VAB")],
       "Calculada sobre el VAB a precios de 2004, como en el documento PBG."),
    _g("Empresas industriales y comerciales", [("empleo", "Empresas industriales"),
                                             ("empleo", "Empresas comerciales")]),
    # --- Economía y Finanzas
    _g("Resultado fiscal APNF",
       [("resultado-fiscal", "Resultado financiero, en % del gasto primario"),
        ("resultado-fiscal", "Resultado primario, en % del gasto primario")]),
    _g("Gasto en personal sobre gasto primario",
       [("gobierno", "Gasto en personal (% del gasto primario)")]),
    _g("Inversión real directa sobre gasto primario",
       [("gobierno", "Inversión real directa (% del gasto primario)")]),
    _g("Recursos tributarios propios / ingresos",
       [("gobierno", "Recursos tributarios propios (% de ingresos totales)")]),
    _g("Préstamos al sector privado",
       [("financiero", "Préstamos al sector privado (pesos constantes)")]),
    # --- Agroganadero y Forestal
    _g("Superficie sembrada principales cultivos", [("agricultura", "Superficie sembrada")]),
    _g("Rendimiento principales cultivos",
       [("agricultura", "Rendimiento de " + c) for c in ("soja", "maíz", "poroto", "trigo")]),
    _g("Existencias de ganado bovino", [("ganaderia", "Stock bovino total")]),
    _g("Empleo registrado agro/ganadero/silvícola",
       [("empleo", "Empleo registrado en agricultura, ganadería y pesca")]),
    _g("Préstamos al sector agropecuario",
       [("financiero", "Préstamos al sector agropecuario (pesos constantes)"),
        ("financiero", "Participación del agro en los préstamos de Salta")]),
    # --- Territorio, Ambiente y Turismo · Territorio
    _g("Superficie de bosque nativo por categoría OTBN", [("bosques", "Superficie de bosque nativo")],
       "La tabla muestra la superficie total de bosque nativo, sin abrir por categoría del OTBN."),
    _g("Superficie de áreas protegidas", [("areas-protegidas", "Superficie de áreas protegidas")]),
    _g("Municipios con PET aprobado por Ordenanza",
       [("gestion-municipal", "D1.10 Municipios con Plan Estratégico Territorial elaborado (de 60)")]),
    _g("Municipios con PIDUA/PDUA/PEDUA aprobado por Ordenanza",
       [("gestion-municipal", "D1.7 Municipios con plan urbano aprobado (de 60)")]),
    _g("Municipios con CPUA/COT/Código de Ordenamiento vigente",
       [("gestion-municipal",
         "D1.8 Municipios con código urbano, de ordenamiento o de edificación (de 60)")]),
    _g("Municipios con Carta Orgánica vigente",
       [("gestion-municipal", "D1.9 Municipios con Carta Orgánica vigente (de 29 habilitados)")]),
    _g("Índice compuesto de capacidades municipales",
       [("gestion-municipal", "D1.11 Índice de capacidades municipales (0-100, promedio de los 60)")]),
    _g("Hogares con hacinamiento crítico",
       [("condiciones-vida", "Hogares con hacinamiento crítico")]),
    _g("Hogares con agua de red pública",
       [("condiciones-vida", "Hogares sin agua por cañería en la vivienda")],
       "La tabla publica el complemento (hogares SIN agua) y mide la cañería dentro de la "
       "vivienda, no la conexión a la red pública."),
    _g("Hogares con desagüe a red cloacal",
       [("habitat", "D2.6 Hogares con desagüe a red cloacal")],
       "Dato censal (2022); la serie anual urbana de la EPH está en el tablero de Hábitat."),
    _g("Viviendas entregadas por IPV",
       [("habitat", "D2.8 Viviendas entregadas por el IPV")]),
    # --- Ambiente y Turismo
    _g("Generación anual de energía renovable",
       [("energia-renovable", "Generación de energía renovable")]),
    _g("Arribos turísticos anuales", [("turismo", "Viajeros")],
       "Viajeros alojados en establecimientos hoteleros y parahoteleros según la Encuesta de "
       "Ocupación Hotelera del INDEC."),
    # --- Sociocultural · Desarrollo sociocultural
    _g("Porcentaje de población en hogares con NBI",
       [("pdes-privacion", "Personas en hogares con NBI")]),
    _g("Porcentaje de personas en hogares con acceso a agua de red",
       [("pdes-privacion", "Personas en hogares sin agua de red pública")],
       "La tabla publica el complemento: personas en hogares SIN agua de red pública."),
    _g("Porcentaje de población indígena/originaria en hogares con NBI",
       [("pdes-privacion", "Personas indígenas en hogares con NBI")]),
    # --- Salud
    _g("Tasa de mortalidad infantil por 1.000 nacidos vivos",
       [("pdes-salud", "Tasa de mortalidad infantil")]),
    _g("Porcentaje de nacidos vivos con bajo peso al nacer",
       [("pdes-salud", "Nacidos vivos con bajo peso al nacer")]),
    _g("Tasa de fecundidad adolescente (15-19 años) por 1.000 mujeres",
       [("pdes-salud", "Fecundidad adolescente (15 a 19)")]),
    # --- Educación
    _g("Tasa de asistencia escolar de 3 a 17 años",
       [("pdes-asistencia", "Tasa de asistencia escolar, 3 a 17 años")]),
    _g("Porcentaje de estudiantes con desempeño satisfactorio/avanzado en Matemática",
       [("pdes-educacion",
         "Aprender 6.º grado, Matemática: alumnos en nivel satisfactorio o avanzado")]),
    _g("Porcentaje de estudiantes con desempeño satisfactorio/avanzado en Lengua",
       [("educacion-aprendizajes",
         "Aprender 6.º grado, Lengua: alumnos en nivel satisfactorio o avanzado")]),
    _g("Tasa de asistencia escolar de población indígena de 4 a 17 años",
       [("pdes-asistencia",
         "Tasa de asistencia escolar de la población indígena, 4 a 17 años")]),
    # --- Trabajo
    _g("Tasa de empleo de población de 18 a 64 años",
       [("pdes-trabajo", "Tasa de empleo, 18 a 64 años")]),
    _g("Tasa de desocupación de 18 años y más",
       [("pdes-trabajo", "Tasa de desocupación, 18 años y más")]),
    _g("Tasa de informalidad del empleo asalariado 18-64",
       [("pdes-trabajo", "Informalidad laboral, ocupados de 18 a 64 años")]),
    _g("Brecha de participación (actividad varones – mujeres 18-64)",
       [("pdes-trabajo", "Brecha de participación varones-mujeres, 18 a 64 años")]),
]


def _txt(v):
    return " ".join(str(v or "").split())


def cargar(xlsx_path):
    """Lee la planilla y la completa con `GRILLA`. Corta si no coinciden fila por fila."""
    ws = openpyxl.load_workbook(xlsx_path, read_only=True, data_only=True)[HOJA]
    filas = [r for r in ws.iter_rows(min_row=2, values_only=True) if any(r)]
    nombres = [_txt(r[2]) for r in filas]
    esperados = [g["indicador"] for g in GRILLA]
    if nombres != esperados:
        dif = [(i + 2, a, b) for i, (a, b) in enumerate(zip(nombres, esperados)) if a != b]
        raise RuntimeError(
            "La grilla de priorizados (%s) no coincide con priorizados.GRILLA: %d filas en el "
            "Excel, %d en GRILLA. Primeras diferencias (fila, Excel, GRILLA): %s"
            % (ARCHIVO, len(nombres), len(esperados), dif[:5]))
    return [dict(g, area=_txt(r[0]), sector=_txt(r[1]), fuente=_txt(r[3]))
            for g, r in zip(GRILLA, filas)]


def marcar(grilla, tabla):
    """Pone `priorizado` y `prior_nota` en las filas de la tabla (lista de grupos por eje).
    Devuelve el resumen para la portada."""
    por_clave = {}
    for g in tabla:
        for f in g["filas"]:
            f["priorizado"], f["prior_nota"], f["prior_ind"] = False, "", ""
            por_clave[f["clave"]] = f
    sin_fila = []
    for item in grilla:
        for clave in item["filas"]:
            clave = (clave[0], nombre_clave(clave[1]))
            f = por_clave.get(clave)
            if f is None:
                sin_fila.append(clave)
                continue
            f["priorizado"], f["prior_ind"] = True, item["indicador"]
            if item["nota"]:
                f["prior_nota"] = item["nota"]
    if sin_fila:
        raise RuntimeError("priorizados.GRILLA apunta a filas que no están en la tabla: %s. "
                           "Revisar el nombre en catalog.py / EXTRA." % sin_fila)
    faltan, areas = [i for i in grilla if not i["filas"]], []
    for i in faltan:
        if not areas or areas[-1]["area"] != i["area"]:
            areas.append({"area": i["area"], "indicadores": []})
        areas[-1]["indicadores"].append(i)
    n_filas = sum(1 for g in tabla for f in g["filas"] if f["priorizado"])
    return {
        "n": len(grilla),
        "en_sitio": len(grilla) - len(faltan),
        "aproximados": sum(1 for i in grilla if i["filas"] and i["nota"]),
        "n_filas": n_filas,
        "faltan": len(faltan),
        "faltan_por_area": areas,
    }
