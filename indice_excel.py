# -*- coding: utf-8 -*-
"""Planilla del índice sintético («Índice sintético.xlsx»): resumen, metodología, subejes, ramas del
PBG, indicadores, departamentos y excluidos.

La genera `build.py` como descarga de la portada (vínculo «Metodología» de «¿Cómo va el plan?») y
`Indicadores/indice_sintetico/calcular_indice.py` como copia de trabajo. Los dos llaman a `generar`,
que usa el cálculo de `indice_sintetico`: la planilla y la portada no pueden diferir.
"""
import os
import tempfile

import openpyxl
from openpyxl.styles import Alignment, Font, PatternFill
from openpyxl.utils import get_column_letter

from indice_sintetico import (
    DEPTOS, EJE_LABEL, EJE_PBG, EJES, PBG_ANIO, PONDERACION, RAMAS_PBG, agregar, calcular, item,
    pesos_efectivos, rebase)


def generar(payloads, tabla, seleccion, salida):
    """Calcula el índice y escribe la planilla en `salida` (sólo si cambió su contenido).
    Devuelve (indicadores, excluidos, (subejes, ejes, general, pesos), dept, escrita)."""
    inds, excluidos = calcular(payloads, tabla, seleccion)
    prov = [m for m in inds if m["en_a"]]
    items_p = [item(m, m["p_prov"]["n_base"], m["p_prov"]["n_ult"]) for m in prov]
    subejes, ejes, gen = agregar(items_p)
    pesos = {id(m): w for m, w in zip(prov, pesos_efectivos(items_p))}
    dept = {}
    for d in DEPTOS:
        items = [item(m, m["p_dept"][d]["n_base"], m["p_dept"][d]["n_ult"])
                 for m in inds if m["en_b"] and d in m["p_dept"]]
        s, e, g = agregar(items)
        dept[d] = (s, e, g, len(items))
    escrita = escribir(inds, excluidos, (subejes, ejes, gen, pesos), dept, salida)
    return inds, excluidos, (subejes, ejes, gen, pesos), dept, escrita


def _valores(path):
    """{hoja: [filas de valores]} de un .xlsx, para comparar contenidos sin mirar la fecha de guardado."""
    wb = openpyxl.load_workbook(path, read_only=True)
    try:
        return {ws.title: [tuple(r) for r in ws.iter_rows(values_only=True)] for ws in wb.worksheets}
    finally:
        wb.close()


def _guardar_si_cambia(wb, salida):
    """Guarda `wb` en `salida` sólo si su contenido difiere del archivo que ya está. openpyxl escribe la
    fecha de guardado, así que sin esto cada build cambiaría el binario aunque los datos sean los
    mismos. Devuelve True si escribió."""
    carpeta = os.path.dirname(salida) or "."
    os.makedirs(carpeta, exist_ok=True)
    fd, tmp = tempfile.mkstemp(suffix=".xlsx", dir=carpeta)
    os.close(fd)
    try:
        wb.save(tmp)
        if os.path.exists(salida) and _valores(tmp) == _valores(salida):
            return False
        os.replace(tmp, salida)
        return True
    finally:
        if os.path.exists(tmp):
            os.remove(tmp)


# ------------------------------------------------------------------ Excel
AZUL = PatternFill("solid", fgColor="EAF2FC")
GRIS = PatternFill("solid", fgColor="F2F2F2")
NEGRITA = Font(bold=True)
TITULO = Font(bold=True, size=13)


def hoja(wb, titulo, encabezado, filas, anchos=None, formatos=None):
    ws = wb.create_sheet(titulo)
    ws.append(encabezado)
    for c in ws[1]:
        c.font = NEGRITA
        c.fill = AZUL
        c.alignment = Alignment(wrap_text=True, vertical="top")
    for f in filas:
        ws.append(f)
    for j, w in enumerate(anchos or [], start=1):
        ws.column_dimensions[get_column_letter(j)].width = w
    for j, fmt in (formatos or {}).items():
        for fila in ws.iter_rows(min_row=2, min_col=j, max_col=j):
            for c in fila:
                if isinstance(c.value, (int, float)):
                    c.number_format = fmt
    ws.freeze_panes = "A2"
    return ws


def escribir(inds, excluidos, prov, dept, salida):
    wb = openpyxl.Workbook()
    wb.remove(wb.active)
    subejes, ejes, gen, pesos = prov

    # -- Resumen
    ws = wb.create_sheet("Resumen")
    ws["A1"] = "Índice sintético por ejes del PDES — método de postes fijos, escala 0-100"
    ws["A1"].font = TITULO
    ws["A2"] = ("Nivel 0-100: 100 es el mejor valor histórico observado y 0 el peor. «Base = 100» "
                "expresa el nivel actual relativo al del año base. Ver la hoja Metodología.")
    ws.append([])
    ws.append(["Provincia de Salta", "Nivel en el año base", "Nivel actual", "Cambio (puntos)",
               "Índice actual (base = 100)", "Subejes", "Indicadores"])
    for c in ws[4]:
        c.font = NEGRITA
        c.fill = AZUL
    for eje, lab in EJES:
        e = ejes[eje]
        ws.append([lab, e["b"], e["u"], (e["u"] - e["b"]) if e["b"] is not None else None,
                   rebase(e["b"], e["u"]), e["n_sub"], e["n_ind"]])
    ws.append(["Índice general (ejes al 33 %)", gen["b"], gen["u"], gen["u"] - gen["b"],
               rebase(gen["b"], gen["u"]), None, sum(e["n_ind"] for e in ejes.values())])
    for c in ws[ws.max_row]:
        c.font = NEGRITA
        c.fill = GRIS
    ws.append([])
    ws.append(["Departamento", "General base", "General actual", "Cambio", "Base = 100"]
              + sum([[lab + " base", lab + " actual"] for _e, lab in EJES], [])
              + ["Ejes con dato", "Indicadores"])
    fila_enc = ws.max_row
    for c in ws[fila_enc]:
        c.font = NEGRITA
        c.fill = AZUL
        c.alignment = Alignment(wrap_text=True, vertical="top")
    for d in sorted(dept, key=lambda d: -(dept[d][2]["u"] or 0)):
        _s, de, dg, n = dept[d]
        fila = [d, dg["b"], dg["u"], (dg["u"] - dg["b"]) if dg["b"] is not None else None,
                rebase(dg["b"], dg["u"])]
        for eje, _lab in EJES:
            fila += [de[eje]["b"], de[eje]["u"]]
        # Un departamento con menos de 3 ejes promedia sólo los que tiene: Los Andes, sin bosque,
        # queda sin eje Territorio y su general no es comparable con el de los demás.
        ws.append(fila + [sum(1 for e, _l in EJES if de[e]["u"] is not None), n])
    for fila in ws.iter_rows(min_row=5):
        for c in fila[1:]:
            if isinstance(c.value, float):
                c.number_format = "0.0"
    ws.column_dimensions["A"].width = 34
    for j in range(2, 14):
        ws.column_dimensions[get_column_letter(j)].width = 14

    # -- Subejes (provincial)
    hoja(wb, "Subejes", ["Eje", "Subeje", "Indicadores", "Nivel base", "Nivel actual", "Cambio",
                         "Peso del subeje en su eje"],
         [[EJE_LABEL[e], s, v["n"], v["b"], v["u"],
           (v["u"] - v["b"]) if v["b"] is not None else None, v["peso"]]
          for (e, s), v in subejes.items()],
         [30, 28, 12, 12, 12, 10, 18], {4: "0.0", 5: "0.0", 6: "0.0", 7: "0.0%"})

    # -- Indicadores (provincial)
    filas = []
    for m in inds:
        if not m["en_a"]:
            continue
        pt = m["p_prov"]
        peor, mejor = m["postes_prov"]
        filas.append([EJE_LABEL[m["eje"]], m["subeje"],
                      (m["ficha"] + " " if m["ficha"] else "") + m["nombre"],
                      ", ".join(RAMAS_PBG[r][0] for r in m["ramas"]), m["fuente"],
                      "Tasa o porcentaje" if m["tasa"] else "Total",
                      {"menor_mejor": "Menos es mejor"}.get(m["sentido"], "Más es mejor"),
                      peor, mejor, m["origen_postes"], pt["base_lab"], pt["regla"], pt["v_base"],
                      pt["n_base"], pt["ult_lab"], pt["v_ult"], pt["n_ult"], pt["n_ult"] - pt["n_base"],
                      pesos.get(id(m))])
    hoja(wb, "Indicadores", ["Eje", "Subeje", "Indicador", "Rama del PBG", "Fuente", "Tipo", "Dirección", "Peor",
                             "Mejor", "De dónde salen los postes", "Período base", "Regla del período base",
                             "Valor base", "Normalizado base", "Último período", "Valor último",
                             "Normalizado último", "Cambio (puntos)", "Peso en el índice general"],
         filas, [18, 22, 46, 30, 16, 14, 14, 13, 13, 30, 11, 26, 13, 12, 11, 13, 12, 11, 12],
         {8: "#,##0.00", 9: "#,##0.00", 13: "#,##0.00", 14: "0.0", 16: "#,##0.00", 17: "0.0",
          18: "0.0", 19: "0.00%"})

    # -- Ramas del PBG (eje económico, provincial)
    ram = ejes[EJE_PBG].get("ramas", {})
    pres = sum(RAMAS_PBG[r][1] for r in ram)
    hoja(wb, "Ramas PBG", ["Código", "Rama", "Participación en el VAB %d (%%)" % PBG_ANIO,
                           "Peso en el eje (reescalado)", "Indicadores", "Nivel base", "Nivel actual"],
         [[r, lab, sh, (sh / pres) if r in ram else None, ram[r]["n"] if r in ram else 0,
           ram[r]["b"] if r in ram else None, ram[r]["u"] if r in ram else None]
          for r, (lab, sh) in RAMAS_PBG.items()],
         [8, 50, 16, 16, 12, 12, 12], {3: "0.0", 4: "0.0%", 6: "0.0", 7: "0.0"})

    # -- Departamentos (detalle)
    filas = []
    for m in inds:
        if not m["en_b"]:
            continue
        for d, pt in sorted(m["p_dept"].items()):
            peor, mejor = m["postes_dept"][d]
            filas.append([d, EJE_LABEL[m["eje"]], m["subeje"], m["nombre"], peor, mejor,
                          pt["base_lab"], pt["v_base"], pt["n_base"], pt["ult_lab"], pt["v_ult"], pt["n_ult"]])
    hoja(wb, "Departamentos", ["Departamento", "Eje", "Subeje", "Indicador", "Peor", "Mejor",
                               "Período base", "Valor base", "Normalizado base", "Último período",
                               "Valor último", "Normalizado último"],
         filas, [24, 18, 22, 46, 13, 13, 11, 13, 12, 11, 13, 12],
         {5: "#,##0.00", 6: "#,##0.00", 8: "#,##0.00", 9: "0.0", 11: "#,##0.00", 12: "0.0"})

    # -- Metodología
    ws = wb.create_sheet("Metodología")
    texto = [
        ("Qué es", None),
        ("Índice sintético por ejes del PDES. Cada subindicador es normalizado en una escala de 0 a 100, "
         "donde 100 es el mejor valor histórico observado y 0 el peor, y se promedia.", None),
        ("Normalización", None),
        ("normalizado = (valor − peor) / (mejor − peor) × 100. Si menos es mejor (mortalidad, "
         "pobreza, desocupación), el mejor es el mínimo histórico; si más es mejor, el máximo. La "
         "dirección es la que tiene cada indicador en el Monitor.", None),
        ("Postes (mejor y peor)", None),
        ("Todas las series empiezan en 2019: se usan sus datos desde 2019 más el último anterior que "
         "sigue vigente ese año (el Censo 2010, Aprender 2018); lo anterior no entra. "
         "Tasas y porcentajes: el mínimo y el máximo de todos los valores observados desde 2019, "
         "en la provincia y en los 23 departamentos. Totales (toneladas, puestos, pesos, cabezas...): la "
         "historia de su propia serie desde 2019 —la provincial para el índice provincial y la de cada departamento "
         "para el departamental—. Mezclar escalas pondría siempre arriba al total provincial y abajo al "
         "departamento más chico.", None),
        ("Ponderación", None),
        (PONDERACION + " El peso efectivo de cada indicador está en la hoja Indicadores; el de "
         "cada rama, en Ramas PBG.", None),
        ("Período base y último dato", None),
        ('Base: 2019, año en que empiezan todas las series del índice; un trienio que contiene el año cuenta (2018-20 vale como 2019). Si la serie no tiene dato en 2019, el período anterior que sigue vigente (censo 2010; Aprender 2018); y si la serie empieza después, su primer dato, que se repite hacia atrás hasta 2019. El último dato es el último año completo: las series trimestrales y mensuales se llevan a año calendario, como en la frecuencia anual del sitio.', None),
        ("Exclusiones", None),
        ("Indicadores neutros (consultas por habitante, ocupación de camas), indicadores sin rango, y en "
         "el departamental los que no abren por departamento. Un departamento sin dato en un indicador "
         "(no produce gas, por ejemplo) no se penaliza: el indicador no entra en su promedio.", None),
        ("Advertencias", None),
        ("1. En lo social el índice se mueve poco desde 2019, debido a que en los indicadores de "
         "fuente censal, los definidos por trienio y los de un solo año tienen el mismo período como base"
         " y último dato, por lo que su cambio es cero hasta la próxima medición. El cambio lo explican "
         "sobre todo las series anuales y trimestrales.", None),
        ("2. Con postes históricos, el peor año de una serie vale 0: una serie en su mínimo (gas, "
         "petróleo, azúcar en 2025) baja su subeje aunque la caída sea moderada. Las series provinciales "
         "cortas (2020-2025) amplifican cambios chicos porque su rango es angosto.", None),
        ("3. En las tasas, un departamento chico con un valor extremo estira el rango y comprime a los "
         "demás.", None),
        ("4. El eje Territorio departamental es sólo bosques (3 indicadores). Los departamentos sin bosque "
         "(Los Andes) quedan sin ese eje y su índice general promedia sólo dos: no es comparable con el de "
         "los demás. Ver la columna «Ejes con dato» del Resumen.", None),
        ("5. En el departamental, los totales (empleo, producción, consumo eléctrico) se miden contra la "
         "historia de cada departamento: el eje económico departamental dice si un departamento está "
         "cerca de su propio mejor momento, no si produce más que otro.", None),
        ("6. Superficie autorizada a construir (INDEC) sólo releva la ciudad cabecera de cinco "
         "departamentos: Capital (Salta), General Güemes, Metán, Orán (San Ramón de la Nueva Orán) y "
         "General José de San Martín (Tartagal). En el departamental cada uno toma el dato de esa "
         "ciudad, no del departamento entero; los demás departamentos no tienen el indicador.", None),
        ("7. Consumo eléctrico no residencial y usuarios no residenciales empiezan en 2024: con dos "
         "años completos (2024 y 2025) y postes de su propia serie, quedan en 0 o en 100. Pesan poco, "
         "porque la rama Electricidad, gas y agua es el 1,3 % del VAB.", None),
    ]
    for t, _ in texto:
        ws.append([t])
        c = ws.cell(row=ws.max_row, column=1)
        c.alignment = Alignment(wrap_text=True, vertical="top")
        if len(t) < 40:
            c.font = NEGRITA
    ws.column_dimensions["A"].width = 120

    # Sin hoja de excluidos: el usuario la sacó de la planilla el 07-12-2026 (los excluidos siguen en
    # BUILD_NOTES.md, sección «índice sintético»).
    orden = ["Resumen", "Metodología", "Subejes", "Ramas PBG", "Indicadores", "Departamentos"]
    wb._sheets = [wb[t] for t in orden]
    wb.active = 0
    return _guardar_si_cambia(wb, salida)
