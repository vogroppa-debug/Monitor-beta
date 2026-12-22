"""Programas estratégicos del PDES 2030 y su asignación a los indicadores de la tabla.

Fuente: Informe Final «Actualización del Plan Estratégico de Desarrollo Salta 2030» (2018),
página 12 (Figura 3, «Áreas / Sectores / Ejes Estratégicos / Programas Estratégicos»). La figura es
una imagen; los nombres se transcribieron a mano.

Jerarquía: área → sector (letra) → eje (`B.3`) → programa (`B.3.a`). En Territorio hay además
programas integrados que combinan ejes (`A.3+B.1+C.2`). Las letras se repiten entre áreas (`A.1.a`
existe en las tres), así que todo código se resuelve junto con su área.

Para asignar o cambiar el programa de un indicador:
  - editar `PROGRAMA_INDICADOR` (clave: id del tablero + nombre del indicador tal como figura en
    `catalog.py` o en `indicadores.EXTRA`, `tabla_label` si lo tiene, si no `label`); o
  - poner `"programa": "B.3.a"` (y, si el programa es de otra área, `"programa_area"`) en el propio
    KPI. El campo del KPI manda sobre este diccionario.
Un código que no exista en la figura, o una clave de `PROGRAMA_INDICADOR` que ya no corresponda a
ningún indicador, cortan el build.
"""

import re

SOC, ECO, TER = "sociocultural", "economico-productivo", "territorio-ambiente-turismo"

# Por área: sectores, ejes, programas e integrados (código → nombre).
FIGURA = {
    SOC: {
        "sectores": {"A": "Desarrollo sociocultural", "B": "Educación", "C": "Salud", "D": "Trabajo"},
        "ejes": {
            "A.1": "Equidad, inclusión y diversidad sociocultural",
            "A.2": "Condiciones socioeconómicas básicas",
            "A.3": "Promoción del capital social y humano",
            "A.4": "Planificación y gestión del desarrollo sociocultural",
            "B.1": "Inclusión, permanencia y equidad",
            "B.2": "Pertinencia de la formación",
            "B.3": "Calidad de los aprendizajes",
            "B.4": "Calidad de la docencia",
            "B.5": "Gobierno de la educación",
            "C.1": "Carácter universal y enfoque de derechos",
            "C.2": "Equidad y calidad de las prestaciones de salud",
            "C.3": "Política y gestión para la salud",
            "D.1": "Articulación, educación y formación profesional",
            "D.2": "Promoción y generación de trabajo decente",
            "D.3": "Planificación y gestión",
        },
        "programas": {
            "A.1.a": "Diversidad social y cultural",
            "A.1.b": "Acceso a bienes y servicios socioculturales (deporte, recreación y cultura)",
            "A.2.a": "Pobreza y vulnerabilidad",
            "A.2.b": "Vivienda, saneamiento básico y ambiente",
            "A.3.a": "Participación social (capital social y humano)",
            "A.3.b": "Pueblos originarios y pequeños productores",
            "A.3.c": "Protección social universal y solidaria a lo largo de la vida",
            "A.3.d": "Prevención de la violencia de género",
            "A.3.e": "Control y prevención de abuso de sustancias adictivas",
            "A.3.f": "Capacidades artísticas y patrimonio cultural",
            "A.4.a": "Planificación y gestión",
            "A.4.b": "Investigación, capacitación y comunicación",
            "B.1.a": "Inclusión y equidad",
            "B.1.b": "Escuela y sociedad",
            "B.2.a": "Educación técnica",
            "B.2.b": "Educación no formal",
            "B.3.a": "Calidad educativa",
            "B.3.b": "Educación pluricultural",
            "B.4.a": "Formación y capacitación docente, equipos técnicos y directivos",
            "B.5.a": "Planificación general, gestión y administración",
            "B.5.b": "Investigación e información para la gestión",
            "B.5.c": "Ciencia y técnica",
            "B.5.d": "Infraestructura, equipamiento y tecnología",
            "C.1.a": "Cobertura sanitaria universal en todo el territorio provincial",
            "C.2.a": "Accesibilidad, equidad e inclusión del sistema de salud",
            "C.2.b": "Prevención, promoción y atención de la salud",
            "C.3.a": "Planificación y gestión",
            "C.3.b": "Coordinación y regulación público-privado",
            "C.3.c": "Gestión de la información e investigación",
            "C.3.d": "Formación, capacitación y gestión del personal sanitario y efectores de salud",
            "C.3.e": "Gestión de infraestructura, equipamiento y tecnología",
            "D.1.a": "Educación, formación y aprendizaje para el trabajo",
            "D.1.b": "Articulación y participación social",
            "D.1.c": "Desafíos del futuro del trabajo",
            "D.2.a": "Promoción del trabajo decente",
            "D.2.b": "Micro, pequeña y mediana empresa",
            "D.2.c": "Economía social",
            "D.3.a": "Planificación y gestión",
        },
        "integrados": {},
    },
    ECO: {
        "sectores": {"A": "Comercio exterior", "B": "Tecnología y comunicaciones", "C": "Energía",
                     "D": "Minería", "E": "Industria", "F": "Comercio", "G": "Economía y finanzas",
                     "H": "Agroganadero y forestal"},
        "ejes": {
            "A.1": "Industrialización", "A.2": "Promoción", "A.3": "Logística-infraestructura",
            "A.4": "Capacitación",
            "B.1": "Bioeconomía", "B.2": "TIC", "B.3": "Energías renovables",
            "C.1": "Infraestructura", "C.2": "Normativa y marco regulatorio", "C.3": "Capacitación",
            "D.1": "Infraestructura", "D.2": "Mano de obra",
            "D.3": "Confiabilidad hacia la comunidad y controles",
            "D.4": "Estabilidad jurídica y tributaciones", "D.5": "Valor agregado",
            "E.1": "Competitividad", "E.2": "Normativa y marco regulatorio",
            "E.3": "Fuentes de financiamiento", "E.4": "Apoyo a las PyMEs", "E.5": "Información",
            "F.1": "Competitividad", "F.2": "Normativa y marco regulatorio",
            "F.3": "Fuentes de financiamiento", "F.4": "Apoyo a las PyMEs", "F.5": "Información",
            "G.1": "Crecimiento económico", "G.2": "Captación de inversiones",
            "G.3": "Régimen crediticio", "G.4": "Régimen tributario",
            "H.1": "Financiamiento", "H.2": "Infraestructura",
            "H.3": "Capacitación y transferencia tecnológica", "H.4": "Sanidad y calidad",
            "H.5": "Industrialización, promoción y comercio",
        },
        "programas": {
            "A.1.a": "Tecnología e industrialización",
            "A.2.a": "Programas / instrumentos de financiamiento",
            "A.2.b": "Fomento y apoyo a empresas",
            "A.3.a": "Desarrollo de la logística e infraestructura productiva",
            "A.4.a": "Concientización y formación en empresas y recursos humanos",
            "A.4.b": "Información",
            "B.1.a": "Biomasa",
            "B.1.b": "Fomento y apoyo a empresas",
            "B.1.c": "Medio ambiente",
            "B.2.a": "Emprendimientos e iniciativas tecnológicas",
            "B.2.b": "Conocimiento y uso de las tecnologías",
            "B.3.a": "Promoción, difusión y concientización",
            "B.3.b": "Regulación",
            "C.1.a": "Producción, generación y valor agregado energético",
            "C.1.b": "Transporte y distribución",
            "C.1.c": "Sustentabilidad energética",
            "C.2.a": "Regulación energética",
            "C.3.a": "Formación / capacitación de la sociedad y del sector",
            "D.1.a": "Infraestructura vial y ferroviaria",
            "D.1.b": "Infraestructura en energía, comunicaciones y asistencia a la actividad minera",
            "D.2.a": "Educación y capacitación",
            "D.3.a": "Sustentabilidad de la actividad, control participativo y comunicación",
            "D.4.a": "Estabilidad jurídica",
            "D.4.b": "Régimen tributario transparente",
            "D.5.a": "Generación de valor agregado",
            "E.1.a": "Fortalecimiento de la actividad industrial",
            "E.2.a": "Régimen tributario e industrial",
            "E.3.a": "Instrumentos de financiamiento",
            "E.4.a": "Fortalecimiento de la pequeña y mediana empresa industrial",
            "E.5.a": "Sistema estadístico de información industrial",
            "F.1.a": "Fortalecimiento de la actividad comercial",
            "F.2.a": "Régimen tributario y comercial",
            "F.3.a": "Instrumentos de financiamiento",
            "F.4.a": "Fortalecimiento de la pequeña y mediana empresa comercial",
            "F.5.a": "Sistema estadístico de información industrial",
            "G.1.a": "Crecimiento elevado de la productividad",
            "G.2.a": "Seguridad jurídica, simplificación administrativa e incentivos fiscales",
            "G.3.a": "Marco regulatorio para el otorgamiento de créditos a empresas locales "
                     "(fondos provinciales)",
            "G.4.a": "Reforma tributaria integral",
            "H.1.a": "Líneas de crédito y financiamiento",
            "H.1.b": "Marcos normativos",
            "H.2.a": "Mejoramiento, ampliación y mantenimiento de rutas y caminos rurales",
            "H.2.b": "Reactivación del ferrocarril",
            "H.2.c": "Infraestructura productiva",
            "H.3.a": "Programas de formación, capacitación y desarrollo",
            "H.3.b": "Articulación público-privada en la generación de sistemas de información, "
                     "investigación y capacitación",
            "H.4.a": "Sistemas de calidad, trazabilidad y prevención de enfermedades",
            "H.5.a": "Incorporación de valor en origen",
            "H.5.b": "Comercialización, promoción y políticas de apertura de nuevos mercados",
        },
        "integrados": {},
    },
    TER: {
        "sectores": {"A": "Urbano territorial", "B": "Ambiental", "C": "Turístico"},
        "ejes": {
            "A.1": "Coordinación para el ordenamiento territorial y el desarrollo sustentable",
            "A.2": "Arraigo y calidad de vida",
            "A.3": "Transferencia para la gestión estratégica del territorio",
            "B.1": "Política y gestión ambiental",
            "B.2": "Gobernanza ambiental",
            "B.3": "Normativa y justicia ambiental",
            "C.1": "Política y gestión del turismo sustentable",
            "C.2": "Recursos turísticos e infraestructura",
            "C.3": "Normativa y marco regulatorio turístico",
            "C.4": "Capacitación turística",
        },
        "programas": {
            "A.1.a": "Transformación de interfases críticas",
            "A.1.b": "Multifocalidad y arraigo poblacional",
            "A.2.a": "Tierra y vivienda",
            "A.2.b": "Equipamiento comunitario",
            "B.1.a": "Ordenamiento ambiental integral",
            "B.1.b": "Gestión, control y monitoreo del ambiente",
            "B.1.c": "Manejo integral de las cuencas hídricas",
            "B.1.d": "Gestión integral de los RSU y peligrosos",
            "B.1.e": "Energías renovables",
            "B.2.a": "Fortalecimiento institucional ambiental",
            "B.3.a": "Normativa y justicia ambiental",
            "C.1.a": "Estructura y gestión institucional del turismo",
            "C.1.b": "Desarrollo turístico en el interior de la provincia",
            "C.1.c": "Gestión ambiental y de calidad turística",
            "C.1.d": "Marketing y comercialización turística",
            "C.1.e": "Inversión en turismo",
            "C.2.a": "Planta y servicios turísticos",
            "C.3.a": "Regulación de la actividad turística",
            "C.4.a": "Educación y comunicación en turismo",
        },
        # En la figura, A.1+B.1+C.2 nombra tres programas distintos.
        "integrados": {
            "A.1+B.2+B.3+C.1": "Planificación y gestión interjurisdiccional del territorio",
            "A.1+B.1+C.2": "Uso sustentable del suelo y el ambiente; Sistema territorial de espacios "
                           "abiertos urbanos y suburbanos; Patrimonio territorial (cultural y natural)",
            "B.1+C.1": "Sistema de áreas protegidas",
            "A.1+B.1": "Gestión de riesgos y catástrofes",
            "A.2+C.2": "Conectividad e infraestructuras de servicios",
            "A.2+B.1+C.2": "Movilidad urbana e interurbana",
            "A.3+B.2+C.1": "Participación pública para la gestión del territorio",
            "A.3+B.1+C.2": "I+D territorial, urbanística y ambiental",
            "A.3+B.2+C.4": "Educación y comunicación territorial, urbanística y ambiental",
        },
    },
}


def titulo(area, codigo, area_label):
    """Texto del tooltip: «Área · Sector · eje · programa». None si el código no existe."""
    fig = FIGURA.get(area)
    if not fig:
        return None
    if codigo in fig["integrados"]:
        return "%s · Programa integrado %s: %s" % (area_label, codigo, fig["integrados"][codigo])
    partes = codigo.split(".")
    sector = fig["sectores"].get(partes[0])
    if not sector:
        return None
    eje = ".".join(partes[:2])
    if eje not in fig["ejes"]:
        return None
    txt = "%s · %s · %s %s" % (area_label, sector, eje, fig["ejes"][eje])
    if len(partes) == 2:
        return txt + " (eje, sin programa específico)"
    if codigo not in fig["programas"]:
        return None
    return "%s · %s %s" % (txt, codigo, fig["programas"][codigo])


# Asignación por indicador: (tablero, nombre) → código, o (código, área) si el programa es de
# otra área que la del tablero. Nombres en pesos constantes sin el período base.
# Origen de cada asignación: «usuario» = definida por el CESS (14-12-2026); «propuesta» = a
# confirmar. Los indicadores que no figuran quedan sin programa («—» en la tabla).
_U, _P = "usuario", "propuesta"
PROGRAMA_INDICADOR = {
    # --- Sociocultural ---
    ("educacion", "Matrícula total"): ("B.1.a", _P),
    ("educacion", "Egresados de secundaria"): ("B.1.a", _P),
    ("educacion", "Cargos docentes"): ("B.4.a", _P),
    ("salud", "Nacidos vivos"): ("C.2.b", _U),
    ("salud", "Defunciones"): ("C.2.b", _P),
    ("salud", "Tasa de mortalidad infantil (por mil nacidos vivos)"): ("C.2.b", _P),
    ("salud", "Consultas médicas por habitante"): ("C.2.a", _P),
    ("salud", "Ocupación de camas en establecimientos públicos"): ("C.2.a", _P),
    ("salud", "Tasa de natalidad"): ("C.2.b", _U),
    ("salud", "Tasa de mortalidad general"): ("C.2.b", _P),
    ("salud", "Tasa de mortalidad materna"): ("C.2.b", _P),
    ("salud", "Egresos hospitalarios"): ("C.2.a", _P),
    ("salud", "Camas disponibles"): ("C.3.e", _P),
    ("condiciones-vida", "Hogares con NBI"): ("A.2.a", _P),
    ("condiciones-vida", "Hogares con hacinamiento crítico"): ("A.2.b", _P),
    ("condiciones-vida", "Hogares sin agua por cañería en la vivienda"): ("A.2.b", _P),
    ("condiciones-vida", "Hogares sin internet en la vivienda"): (("B.2.b", ECO), _U),
    ("condiciones-vida", "Hogares con clima educativo bajo o muy bajo"): ("A.2.a", _P),
    ("condiciones-vida", "Hogares: condiciones sanitarias, NBI (%)"): ("A.2.b", _P),
    ("condiciones-vida", "Hogares: capacidad de subsistencia, NBI (%)"): ("A.2.a", _P),
    ("condiciones-vida", "Hogares: sin inodoro con descarga de agua"): ("A.2.b", _P),
    ("condiciones-vida", "Hogares: no propietarios de la vivienda"): ("A.2.b", _P),
    ("condiciones-vida", "Hogares: sin computadora ni tablet"): (("B.2.b", ECO), _U),
    ("condiciones-vida", "Hogares: sin celular con internet"): (("B.2.b", ECO), _U),
    ("salud-reproduccion", "Esperanza de vida al nacer"): ("C.2.b", _U),
    ("salud-reproduccion", "Esperanza de vida al nacer (años). Mujeres"): ("C.2.b", _U),
    ("salud-reproduccion", "Esperanza de vida al nacer (años). Varones"): ("C.2.b", _U),
    ("salud-reproduccion", "Mortalidad materna"): ("C.2.b", _P),
    ("salud-reproduccion", "Mortalidad prematura (30 a 69 años)"): ("C.2.b", _P),
    ("salud-reproduccion", "Tasa bruta de mortalidad"): ("C.2.b", _P),
    ("salud-reproduccion", "Tasa de mortalidad ajustada por edad"): ("C.2.b", _P),
    ("salud-reproduccion", "Dispersión territorial de la mortalidad ajustada "
                           "(coeficiente de variación)"): ("C.2.a", _P),
    ("salud-reproduccion", "Años potenciales de vida perdidos"): ("C.2.b", _P),
    ("salud-reproduccion", "Mortalidad de menores de 5 años"): ("C.2.b", _P),
    ("salud-reproduccion", "Mortalidad cardiovascular"): ("C.2.b", _P),
    ("salud-reproduccion", "Mortalidad por cáncer"): ("C.2.b", _P),
    ("salud-reproduccion", "Mortalidad por diabetes"): ("C.2.b", _P),
    ("salud-reproduccion", "Tasa global de fecundidad"): ("C.2.b", _P),
    ("salud-reproduccion", "Tasa general de fecundidad"): ("C.2.b", _P),
    ("salud-reproduccion", "Tasa específica de fecundidad, 25 a 29 años"): ("C.2.b", _P),
    ("salud-reproduccion", "Fecundidad de niñas de 10 a 14 años"): ("C.2.b", _P),
    ("salud-reproduccion", "Nacimientos de madres menores de 20 años"): ("C.2.b", _P),
    ("salud-reproduccion", "Edad media de la maternidad"): ("C.2.b", _P),
    ("educacion-aprendizajes", "Tasa de egreso aparente de secundaria"): ("B.1.a", _P),
    ("educacion-aprendizajes", "Aprender 6.º grado, Lengua: alumnos en nivel satisfactorio "
                               "o avanzado"): ("B.3.a", _U),
    ("educacion-aprendizajes", "Alumnos por establecimiento. Secundaria"): ("B.5.d", _P),
    ("educacion-aprendizajes", "Alumnos por cargo docente. Secundaria"): ("B.4.a", _P),
    ("educacion-aprendizajes", "Alumnos extranjeros (% de la matrícula). Secundaria"): ("B.1.a", _P),
    ("educacion-aprendizajes", "Alumnos de 6.º grado sin sobreedad"): ("B.1.a", _P),
    ("educacion-aprendizajes", "Alumnos de 6.º grado en el quintil socioeconómico más bajo"):
        ("B.1.a", _P),
    ("seguridad", "Tasa de suicidio (por cien mil habitantes)"): ("C.2.b", _U),
    ("seguridad", "Tasa de suicidio adolescente (10 a 19)"): ("C.2.b", _U),
    ("seguridad", "Razón de suicidio varones / mujeres"): ("C.2.b", _U),
    ("seguridad", "Tasa de suicidio, media 2021-2023"): ("C.2.b", _U),
    ("seguridad", "Tasa de suicidio, media 2017-2024"): ("C.2.b", _U),
    ("seguridad", "Tasa de suicidio de varones, media 2017-2024"): ("C.2.b", _U),
    ("seguridad", "Suicidios de adolescentes sobre el total"): ("C.2.b", _U),
    ("seguridad", "Suicidios por ahorcamiento"): ("C.2.b", _U),
    ("seguridad", "Suicidios en domicilio particular"): ("C.2.b", _U),
    ("pdes-privacion", "Personas en hogares con NBI"): ("A.2.a", _P),
    ("pdes-privacion", "Personas en hogares sin agua de red pública"): ("A.2.b", _P),
    ("pdes-privacion", "Personas indígenas en hogares con NBI"): ("A.3.b", _P),
    ("pdes-salud", "Tasa de mortalidad infantil"): ("C.2.b", _P),
    ("pdes-salud", "Nacidos vivos con bajo peso al nacer"): ("C.2.b", _P),
    ("pdes-salud", "Fecundidad adolescente (15 a 19)"): ("C.2.b", _P),
    ("pdes-educacion", "Matrícula de primaria y secundaria"): ("B.1.a", _P),
    ("pdes-educacion", "Repitencia en secundaria"): ("B.1.a", _P),
    ("pdes-educacion", "Aprender 6.º grado, Matemática: alumnos en nivel satisfactorio "
                       "o avanzado"): ("B.3.a", _U),
    ("pdes-educacion", "Repitencia en primaria"): ("B.1.a", _P),
    ("pdes-educacion", "Sobreedad en primaria"): ("B.1.a", _P),
    ("pdes-educacion", "Sobreedad en secundaria"): ("B.1.a", _P),
    ("pdes-educacion", "Aprender 6.º grado, Matemática: alumnos por debajo del nivel básico"):
        ("B.3.a", _U),
    ("pdes-educacion", "Alumnos de 6.º que asistieron al jardín desde sala de 3"): ("B.1.a", _P),
    ("pdes-asistencia", "Tasa de asistencia escolar, 3 a 17 años"): ("B.1.a", _P),
    ("pdes-asistencia", "Tasa de asistencia escolar de la población indígena, 4 a 17 años"):
        ("B.1.a", _P),
    ("pdes-trabajo", "Tasa de empleo, 18 a 64 años"): ("D.2.a", _P),
    ("pdes-trabajo", "Tasa de desocupación, 18 años y más"): ("D.2.a", _P),
    ("pdes-trabajo", "Informalidad laboral, ocupados de 18 a 64 años"): ("D.2.a", _P),
    ("pdes-trabajo", "Brecha de participación varones-mujeres, 18 a 64 años"): ("D.2.a", _P),
    ("pdes-trabajo", "Tasa de actividad de mujeres, 18 a 64 años"): ("D.2.a", _P),
    ("pdes-trabajo", "Tasa de actividad de varones, 18 a 64 años"): ("D.2.a", _P),

    # --- Económico-productivo ---
    ("vitivinicultura", "Producción de uva"): ("G.1.a", _P),
    ("vitivinicultura", "Elaboración de vino y mosto"): ("H.5.a", _P),
    ("vitivinicultura", "Exportaciones de vino, valor FOB (miles US$)"): ("H.5.b", _P),
    ("vitivinicultura", "Exportaciones de vino, volumen (hectolitros)"): ("H.5.b", _P),
    ("produccion-energia", "Producción de gas"): ("C.1.a", _P),
    ("produccion-energia", "Producción de petróleo"): ("C.1.a", _P),
    ("produccion-energia", "Pozos en producción"): ("C.1.a", _P),
    ("empleo", "Empleo registrado"): (("D.2.a", SOC), _U),
    ("empleo", "Empleo registrado en agricultura, ganadería y pesca"): (("D.2.a", SOC), _U),
    ("empleo", "Empleo registrado en minas y canteras"): (("D.2.a", SOC), _U),
    ("empleo", "Empleo registrado en la industria manufacturera"): (("D.2.a", SOC), _U),
    ("empleo", "Empleo registrado en el comercio"): (("D.2.a", SOC), _U),
    ("agricultura", "Producción agrícola total"): ("G.1.a", _U),
    ("agricultura", "Superficie sembrada"): ("G.1.a", _U),
    ("agricultura", "Rendimiento de soja"): ("G.1.a", _U),
    ("agricultura", "Rendimiento de maíz"): ("G.1.a", _U),
    ("agricultura", "Rendimiento de poroto"): ("G.1.a", _U),
    ("agricultura", "Rendimiento de trigo"): ("G.1.a", _U),
    ("ganaderia", "Stock bovino total"): ("G.1.a", _U),
    ("ganaderia", "Stock de vacas"): ("G.1.a", _U),
    ("gobierno", "Inversión real directa (% del gasto primario)"): ("H.2", _U),
    ("gobierno", "Recursos tributarios propios (% de ingresos totales)"): ("G.4.a", _P),
    ("resultado-fiscal", "Ingresos totales (pesos constantes)"): ("G.4.a", _U),
    ("resultado-fiscal", "Gastos totales (pesos constantes)"): ("G.4.a", _U),
    ("resultado-fiscal", "Resultado financiero, en % del gasto primario"): ("G.4.a", _U),
    ("resultado-fiscal", "Resultado primario, en % del gasto primario"): ("G.4.a", _U),
    ("recaudacion", "Recaudación de Ingresos Brutos (pesos constantes)"): ("G.4.a", _P),
    ("recaudacion", "Recaudación de la industria manufacturera (pesos constantes)"): ("G.4.a", _P),
    ("mineria", "Empleo minero"): ("D.5.a", _U),
    ("mineria", "Recaudación del sector minero"): ("D.4.b", _U),
    ("mineria", "Exportaciones mineras"): ("D.5.a", _P),
    ("mineria", "Exportaciones de litio"): ("D.5.a", _P),
    ("mineria", "Producción de boratos"): ("D.5.a", _P),
    ("pbg", "VAB de minas y canteras"): ("D.5.a", _P),
    ("pbg", "Participación de minas y canteras en el VAB"): ("D.5.a", _P),
    ("pbg", "Participación de industria y comercio en el VAB"): ("D.5.a", _P),
    ("habitat", "D2.6 Hogares con desagüe a red cloacal"): ("A.2.b", _P),
    ("habitat", "D2.8 Viviendas entregadas por el IPV"): ("A.2.b", _P),
    ("financiero", "Préstamos al sector privado (pesos constantes)"): ("G.3.a", _P),
    ("financiero", "Depósitos del sector privado (pesos constantes)"): ("G.3.a", _P),
    ("financiero", "Puntos de acceso al sistema financiero sin agentes"): ("G.3.a", _P),
    ("conectividad", "Accesos a internet fijo cada 100 hogares"): ("B.2.b", _P),
    ("conectividad", "Accesos a internet fijo"): ("B.2.b", _P),
    ("conectividad", "Velocidad media de bajada"): ("B.2.b", _P),
    ("conectividad", "Participación de la fibra óptica en los accesos a internet fijo"): ("B.2.b", _P),
    ("conectividad-icc", "Índice compuesto de conectividad"): ("B.2.b", _P),
    ("conectividad-icc", "Subíndice de velocidad de internet fijo"): ("B.2.b", _P),
    ("conectividad-icc", "Subíndice de tecnología de internet fijo"): ("B.2.b", _P),
    ("energia-electrica", "Generación eléctrica total"): ("C.1.a", _P),
    ("energia-electrica", "Potencia instalada"): ("C.1.a", _P),
    ("exportaciones", "Exportaciones totales"): ("G.1.a", _U),
    ("exportaciones", "Volumen exportado"): ("G.1.a", _U),
    ("exportaciones", "Destinos equivalentes de las exportaciones"): ("G.1.a", _P),
    ("exportaciones", "Exportaciones MOA (% del total)"): ("A.1.a", _P),
    ("exportaciones", "Exportaciones MOI (% del total)"): ("A.1.a", _P),
    ("exportaciones", "Participación de los 5 principales rubros exportados (%)"): ("G.1.a", _P),
    ("patentamiento", "Vehículos patentados (0 km)"): ("F.1.a", _U),
    ("patentamiento", "Motos patentadas (0 km)"): ("F.1.a", _U),
    ("patentamiento", "Parque automotor (automotores)"): ("F.1.a", _U),
    ("azucar-alcohol", "Azúcar producido en Salta"): ("H.5.a", _P),
    ("azucar-alcohol", "Alcohol producido en Salta"): ("H.5.a", _P),
    ("azucar-alcohol", "Caña de azúcar molida en Salta"): ("G.1.a", _P),
    ("obras-publicas", "Obras públicas finalizadas"): (("A.3+B.1+C.2", TER), _U),
    ("obras-publicas", "Monto contratado de las obras públicas finalizadas"):
        (("A.3+B.1+C.2", TER), _U),
    ("obras-publicas", "Obras públicas finalizadas en establecimientos educativos"):
        (("A.3+B.1+C.2", TER), _U),
    ("consumo-electrico", "Consumo eléctrico no residencial"): ("C.1.b", _U),
    ("consumo-electrico", "Usuarios no residenciales del servicio eléctrico"): ("C.1.b", _U),
    ("mercado-laboral", "Tasa de desocupación (EPH total urbano)"): (("D.2.a", SOC), _P),
    ("mercado-laboral", "Asalariados sin descuento jubilatorio (sobre ocupados)"):
        (("D.2.a", SOC), _P),
    ("mercado-laboral", "Tasa de empleo (EPH total urbano)"): (("D.2.a", SOC), _P),
    ("mercado-laboral", "Tasa de actividad (EPH total urbano)"): (("D.2.a", SOC), _P),
    ("supermercados", "Ventas de supermercados (pesos constantes)"): ("F.1.a", _P),
    ("supermercados", "Operaciones de compra en supermercados"): ("F.1.a", _P),
    ("cemento", "Cemento despachado a Salta"): ("E.1.a", _P),
    ("cemento", "Cemento despachado a granel"): ("E.1.a", _P),

    # --- Territorio, ambiente y turismo ---
    ("turismo", "Ocupación de habitaciones"): ("C.2.a", _P),
    ("turismo", "Viajeros"): ("C.1.d", _P),
    ("turismo", "Pernoctaciones"): ("C.1.d", _P),
    ("turismo", "Estadía media"): ("C.1.d", _P),
    ("energia-renovable", "Participación renovable en la generación"): ("B.1.e", _P),
    ("energia-renovable", "Generación de energía renovable"): ("B.1.e", _P),
    ("bosques", "Superficie de bosque nativo"): ("B.1.b", _P),
    ("bosques", "Desmonte anual de bosque"): ("B.1.b", _P),
    ("bosques", "Regeneración de bosque"): ("B.1.b", _P),
    ("bosques", "Bosque sobre la superficie provincial"): ("B.1.b", _P),
    # Emisiones: B.1.c de Económico-productivo («Medio ambiente», sector Tecnología y
    # comunicaciones), no B.1.c de Territorio («Manejo integral de las cuencas hídricas»).
    ("emisiones-gei", "Emisiones de gases de efecto invernadero"): (("B.1.c", ECO), _U),
    ("emisiones-gei", "Emisiones de GEI sin el sector de uso de la tierra"): (("B.1.c", ECO), _U),
    ("emisiones-gei", "Participación de Salta en las emisiones de GEI del país"):
        (("B.1.c", ECO), _U),
}


def nombre_clave(nombre):
    """Nombre del indicador sin el período base de los montos en pesos constantes."""
    return re.sub(r"\(pesos constantes[^)]*\)", "(pesos constantes)", nombre or "").strip()


def asignar(spec, tema_id, tema_area, areas_label):
    """{programa, programa_titulo, programa_origen} de un indicador; vacío si no tiene.
    Marca en `_USADAS` la clave del diccionario que usó, para detectar claves huérfanas."""
    codigo, area, origen = spec.get("programa"), spec.get("programa_area"), "catálogo"
    if not codigo:
        clave = (tema_id, nombre_clave(spec.get("tabla_label") or spec.get("label")))
        val = PROGRAMA_INDICADOR.get(clave)
        if val is None:
            return {"programa": "", "programa_titulo": "", "programa_origen": ""}
        _USADAS.add(clave)
        cod, origen = val
        codigo, area = cod if isinstance(cod, tuple) else (cod, None)
    area = area or tema_area
    tit = titulo(area, codigo, areas_label.get(area, area))
    if tit is None:
        raise RuntimeError("Programa PDES inexistente en la Figura 3: %s (%s) en %s / %s. "
                           "Revisar programas_pdes.py o el KPI en catalog.py."
                           % (codigo, area, tema_id, spec.get("label")))
    return {"programa": codigo, "programa_titulo": tit, "programa_origen": origen}


_USADAS = set()


def claves_huerfanas():
    """Claves de PROGRAMA_INDICADOR que no coincidieron con ningún indicador de la tabla."""
    return sorted(k for k in PROGRAMA_INDICADOR if k not in _USADAS)
