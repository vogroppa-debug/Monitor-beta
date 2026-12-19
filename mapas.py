"""Mapas de indicadores que se muestran al pie de cada tablero.

Los mapas son páginas HTML autocontenidas (Plotly, con la librería y el GeoJSON de las regiones
del PDES embebidos: no cargan nada de internet). Los arma el equipo del Monitor y están en la
carpeta «Mapas» del Drive compartido del CESS
(https://drive.google.com/drive/folders/1guVsYSQ571F4M8tjnp8bEajK8gXN9NqQ). Se copian a
`sitio-indicadores/mapas/` con nombres sin espacios ni tildes, para que sus direcciones sean
estables, y el tablero los muestra en un recuadro «Mapas» con un selector.

Para reemplazar un mapa: copiar la versión nueva a `mapas/` con el MISMO nombre de archivo de la
lista de abajo y volver a correr `build.py`. Antes de copiar un archivo nuevo, revisar que no cargue
nada de afuera (`<script src=…>`, `fetch`, formularios): el iframe lo aísla, pero se publica tal cual.

Para agregar un mapa: copiarlo a `mapas/` y sumar la tupla (código, título, archivo) al tablero que
corresponda en `MAPAS` (la clave es el `id` del tema en `catalog.py`). Un archivo que no exista o un
tablero que no esté en el catálogo cortan el build.
"""

import os

AQUI = os.path.dirname(os.path.abspath(__file__))
CARPETA = os.path.join(AQUI, "mapas")

MAPAS = {
    "produccion-energia": [
        ("C11", "Producción de gas natural", "C11-produccion-de-gas-natural.html"),
        ("C12", "Producción de petróleo", "C12-produccion-de-petroleo.html"),
    ],
    "energia-electrica": [
        ("C13", "Generación de energía eléctrica", "C13-generacion-de-energia-electrica.html"),
        ("C15", "Potencia instalada", "C15-potencia-instalada.html"),
    ],
    "energia-renovable": [
        ("C14", "Participación de renovables en la generación",
         "C14-participacion-de-renovables-en-la-generacion.html"),
        ("D5.3", "Generación anual de energía renovable",
         "D5.3-generacion-anual-de-energia-renovable.html"),
    ],
    "agricultura": [
        ("C30", "Superficie sembrada", "C30-superficie-sembrada.html"),
        ("C31.1", "Rendimiento de soja", "C31.1-rendimiento-de-soja.html"),
        ("C31.2", "Rendimiento de maíz", "C31.2-rendimiento-de-maiz.html"),
        ("C31.3", "Rendimiento de poroto", "C31.3-rendimiento-de-poroto.html"),
    ],
    "ganaderia": [
        ("C32", "Existencias de ganado bovino", "C32-existencias-de-ganado-bovino.html"),
    ],
    "gestion-municipal": [
        ("D1.7", "Municipios con plan urbano aprobado (PIDUA, PDUA, PEDUA)",
         "D1.7-municipios-con-plan-urbano-aprobado.html"),
        ("D1.8", "Municipios con código de ordenamiento vigente (CPUA, COT)",
         "D1.8-municipios-con-codigo-de-ordenamiento-vigente.html"),
        ("D1.9", "Municipios con Carta Orgánica vigente",
         "D1.9-municipios-con-carta-organica-vigente.html"),
        ("D1.10", "Municipios con Plan Estratégico Territorial elaborado",
         "D1.10-municipios-con-pet-elaborado.html"),
        ("D1.11", "Índice compuesto de capacidades municipales",
         "D1.11-indice-compuesto-de-capacidades-municipales.html"),
    ],
    "bosques": [
        ("D1.4.1", "Superficie de áreas protegidas", "D1.4.1-superficie-de-areas-protegidas.html"),
        ("D1.4.2", "Superficie con designación internacional",
         "D1.4.2-superficie-con-designacion-internacional.html"),
    ],
    "condiciones-vida": [
        ("D2.2", "Hogares con hacinamiento crítico", "D2.2-hogares-con-hacinamiento-critico.html"),
    ],
    "pdes-privacion": [
        ("P1", "Personas en hogares con necesidades básicas insatisfechas",
         "P1-personas-en-hogares-con-nbi.html"),
        ("P2", "Personas en hogares con agua de red pública",
         "P2-personas-en-hogares-con-agua-de-red-publica.html"),
        ("P3", "Población indígena en hogares con NBI",
         "P3-poblacion-indigena-en-hogares-con-nbi.html"),
    ],
    "pdes-salud": [
        ("P4", "Tasa de mortalidad infantil", "P4-tasa-de-mortalidad-infantil.html"),
        ("P5", "Nacidos vivos con bajo peso", "P5-nacidos-vivos-con-bajo-peso.html"),
        ("P6", "Fecundidad adolescente", "P6-fecundidad-adolescente.html"),
    ],
    "pdes-asistencia": [
        ("P7", "Tasa de asistencia escolar de 3 a 17 años",
         "P7-tasa-de-asistencia-escolar-de-3-a-17-anios.html"),
        ("P10", "Tasa de asistencia escolar de la población indígena de 4 a 17 años",
         "P10-tasa-de-asistencia-escolar-de-la-poblacion-indigena-de-4-a-17-anios.html"),
    ],
    "pdes-trabajo": [
        ("P11", "Tasa de empleo de 18 a 64 años", "P11-tasa-de-empleo-de-18-a-64-anios.html"),
        ("P12", "Tasa de desocupación de 18 años y más",
         "P12-tasa-de-desocupacion-de-18-anios-y-mas.html"),
        ("P13", "Tasa de informalidad del empleo de 18 a 64 años",
         "P13-tasa-de-informalidad-del-empleo-de-18-a-64-anios.html"),
        ("P14", "Brecha de participación", "P14-brecha-de-participacion.html"),
    ],
}


def validar(ids_temas):
    """Corta el build si un tablero no existe o falta un archivo; avisa los archivos de
    `mapas/` que no están en la lista (no se publican)."""
    errores = []
    for tema, lista in MAPAS.items():
        if tema not in ids_temas:
            errores.append("mapas.py: el tablero %r no está en el catálogo" % tema)
        for codigo, _, archivo in lista:
            if not os.path.isfile(os.path.join(CARPETA, archivo)):
                errores.append("mapas.py: falta mapas/%s (%s)" % (archivo, codigo))
    if errores:
        raise SystemExit("\n".join(errores))
    usados = {a for lista in MAPAS.values() for _, _, a in lista}
    sobran = sorted(f for f in os.listdir(CARPETA) if f.endswith(".html") and f not in usados) \
        if os.path.isdir(CARPETA) else []
    return sobran


def mapas_de(tema_id):
    return [{"codigo": c, "titulo": t, "archivo": a} for c, t, a in MAPAS.get(tema_id, [])]
