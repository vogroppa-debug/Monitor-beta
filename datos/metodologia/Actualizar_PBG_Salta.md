# Actualización — Producto Bruto Geográfico de Salta: VAB por rama

Script reproducible en Python que arma la serie del Valor Agregado Bruto (VAB) de Salta por rama de actividad, a precios constantes de 2004, y la participación de cada rama y de cada sector. La fuente es la transcripción de los cuadros del documento «Producto Bruto Geográfico» del CESS: **no descarga nada**. Para actualizar se reemplaza la planilla y se vuelve a correr el script.

Definiciones, controles y discrepancias de la fuente: `Metodologia_PBG_Salta.md`.

## Qué genera

**`PBG_Salta_VAB_rama.csv`**, con las columnas `anio, nivel, letra, rama, vab_const_2004, part_pct_calculada, part_pct_publicada`:
- `nivel` = `Rama`: las 15 ramas del documento, con su letra (CIIU rev. 3, la del PBG). VAB en pesos de 2004 (Cuadros 100 a 102), participación calculada con ese VAB y participación publicada (Cuadro 103).
- `nivel` = `Sector`: primario (A, C), secundario (D, E, F) y terciario (resto). VAB y participación calculados como suma de sus ramas, más la participación publicada (Cuadro 102b).

El CSV lo lee el tablero **Producto Bruto Geográfico** del sitio (eje Económico-productivo). Ahí están el VAB de minas y canteras y la participación de la industria y el comercio. `actualizar_todo.py` lo copia a `sitio-indicadores/datos/`.

## Cada cuánto

Cuando el CESS publique una nueva edición del documento PBG con un año más. Hay que transcribir sus cuadros a la planilla con la misma estructura.

## Qué tiene que tener la planilla

Archivo `datos-drive/fuentes/Cuadros_PBG_Salta.xlsx`. Se busca con el patrón `Cuadros_PBG_Salta*.xlsx`. Es la versión del 2026-12-07, bajada del Drive el 2026-12-15.

| Hoja | Contenido | Encabezado |
|---|---|---|
| `Cuadro 100`, `Cuadro 101`, `Cuadro 102` | VAB a precios de 2004, un tramo de años cada una (2004-10, 2011-17, 2018-23) | `Rama Actividad` y los años |
| `Cuadro 103` | Participación de cada rama en el VAB (%) | `Rama Actividad` y los años |
| `Cuadro 102b` | Participación de cada sector (%) | `Sector Económico` y los años |

Detalles de la lectura:
- Los años se leen del encabezado y las columnas vacías intermedias se descartan.
- Las ramas se reconocen por el comienzo del nombre, sin importar tildes ni «n.c.p.» / «ncp».
- Una fila que empiece con «TOTAL» se usa como control.
- La copia de julio de 2026 (`Cuadros_PGB_Salta.xlsx`, en la carpeta `Indicadores`) tiene el encabezado del Cuadro 103 corrido una columna. Con ese archivo el script se detiene y avisa.

Para sumar un año, se agrega la columna en el cuadro de VAB correspondiente (o una hoja nueva, que hay que sumar a `HOJAS_VAB`) y en los Cuadros 103 y 102b.

## Cómo correrlo

```bash
pip install pandas openpyxl
```

Desde la carpeta `datos-drive`:

```powershell
python actualizar_pbg_salta.py
```

También lo corre `actualizar_todo.py` (clave `pbg`). Si falta la planilla en `fuentes/`, queda **pendiente** sin correr. Si se edita el script, hay que copiar el cambio en este runbook.

Salida con los datos del 2026-12-15:

```text
Salida: PBG_Salta_VAB_rama.csv (360 filas, 2004-2023)
Formato numérico de las columnas leídas: latina 3, sin separadores 46
2023: VAB total 13522 millones de $ de 2004; minas 8.0 %, industria 13.3 %, comercio 13.1 % (publicado)
2023 (calculado con el Cuadro 100): minas 7.99 %, industria + comercio 26.44 %

Discrepancias conocidas del documento PBG (14; ver la metodología):
  - …

Sin incidencias.
```

Las **discrepancias conocidas** son inconsistencias internas del documento PBG, documentadas en la metodología. No son errores de lectura y el script no las corrige. Una discrepancia nueva, un valor que no se puede leer o una rama no reconocida salen como **incidencias**.

## Script completo

```python
# -*- coding: utf-8 -*-
"""actualizar_pbg_salta.py — Valor Agregado Bruto de Salta por rama de actividad, 2004-AAAA.

Lee la transcripción de los cuadros del documento «Producto Bruto Geográfico» del CESS
(«Cuadros_PBG_Salta.xlsx», en fuentes/) y escribe un CSV tidy para el tablero «Producto Bruto
Geográfico» del sitio:

- PBG_Salta_VAB_rama.csv: `anio, nivel (Rama/Sector), letra, rama, vab_const_2004,
  part_pct_calculada, part_pct_publicada`.
    * Rama: las 15 ramas del documento (letras de la CIIU rev. 3, las del PBG). VAB a precios
      constantes de 2004, en pesos (Cuadros 100, 101 y 102), y participación en el VAB total
      (Cuadro 103).
    * Sector: primario (A, C), secundario (D, E, F) y terciario (el resto): VAB y participación
      calculados como suma de sus ramas, más la participación publicada (Cuadro 102b), que en
      algunos años no coincide con sus ramas (ver la metodología).

Uso:  python actualizar_pbg_salta.py
No descarga nada: para actualizar se reemplaza la planilla en fuentes/ y se vuelve a correr.
Metodología: Metodologia_PBG_Salta.md.
"""
import glob
import math
import os
import re
import sys
import unicodedata

import openpyxl
import pandas as pd

AQUI = os.path.dirname(os.path.abspath(__file__))
FUENTES = os.path.join(AQUI, "fuentes")
PATRON = "Cuadros_PBG_Salta*.xlsx"
SALIDA = "PBG_Salta_VAB_rama.csv"

HOJAS_VAB = ["Cuadro 100", "Cuadro 101", "Cuadro 102"]     # VAB a precios de 2004 (por años)
HOJA_PART = "Cuadro 103"                                    # participación de cada rama
HOJA_SECTOR = "Cuadro 102b"                                 # participación por sector

# Letra (CIIU rev. 3, la del documento PBG) y nombre canónico de cada rama. La clave es el
# comienzo del nombre en la fuente, sin tildes y en minúsculas: tolera «n.c.p.» / «ncp».
RAMAS = [
    ("agricultura", "A", "Agricultura, ganadería, caza y silvicultura"),
    ("explotacion de minas", "C", "Explotación de minas y canteras"),
    ("industria manufacturera", "D", "Industria manufacturera"),
    ("electricidad", "E", "Electricidad, gas y agua"),
    ("construccion", "F", "Construcción"),
    ("comercio", "G", "Comercio"),
    ("servicios de hoteleria", "H", "Hotelería y restaurantes"),
    ("servicios de transporte", "I", "Transporte, almacenamiento y comunicaciones"),
    ("intermediacion financiera", "J", "Intermediación financiera"),
    ("servicios inmobiliarios", "K", "Servicios inmobiliarios, empresariales y de alquiler"),
    ("administracion publica", "L", "Administración pública y defensa"),
    ("ensenanza", "M", "Enseñanza"),
    ("servicios sociales y de salud", "N", "Servicios sociales y de salud"),
    ("servicios comunitarios", "O", "Servicios comunitarios, sociales y personales"),
    ("servicios de hogares", "P", "Hogares con servicio doméstico"),
]
SECTORES = {"sector primario": "Primario", "sector secundario": "Secundario",
            "sector terciario": "Terciario"}
SECTOR_DE = {"A": "Primario", "C": "Primario", "D": "Secundario", "E": "Secundario",
             "F": "Secundario"}                              # el resto, terciario
TOL_PART = 0.1          # p.p.: el Cuadro 103 publica un decimal

# Discrepancias internas del documento PBG, presentes igual en la transcripción de julio y en
# la de diciembre de 2026 (no son errores de lectura). Están documentadas en
# Metodologia_PBG_Salta.md; si aparece una nueva, se informa como incidencia.
CONOCIDAS = {
    ("total", a) for a in range(2018, 2024)                  # total publicado < suma de ramas
} | {
    ("part", "A", 2004), ("part", "A", 2008), ("part", "A", 2009),   # Cuadro 103 vs VAB
    ("sector", "Primario", 2004), ("sector", "Primario", 2008), ("sector", "Primario", 2009),
    ("sector", "Terciario", 2008), ("sector", "Terciario", 2009),    # Cuadro 102b vs 103
}

incidencias = []
conocidas = []


def aviso(msg, clave_conocida=None):
    (conocidas if clave_conocida in CONOCIDAS else incidencias).append(msg)


def clave(s):
    s = unicodedata.normalize("NFKD", str(s)).encode("ascii", "ignore").decode()
    return " ".join(s.lower().split())


def rama_de(nombre):
    k = clave(nombre)
    for pref, letra, canon in RAMAS:
        if k.startswith(pref):
            return letra, canon
    return None


# ------------------------------------------------------------------ formato numérico
def configuracion(textos):
    """'inglesa', 'latina', 'sin separadores' o 'mixta', decidida con toda la columna."""
    lat = ing = 0
    for t in textos:
        s = re.sub(r"[\s $%]", "", t)
        if "," in s and "." in s:                       # regla del último separador
            lat, ing = (lat + 1, ing) if s.rfind(",") > s.rfind(".") else (lat, ing + 1)
        elif "," in s:
            lat, ing = (lat, ing + 1) if re.fullmatch(r"-?\d{1,3}(,\d{3})+", s) else (lat + 1, ing)
        elif "." in s:
            lat, ing = (lat + 1, ing) if re.fullmatch(r"-?\d{1,3}(\.\d{3})+", s) else (lat, ing + 1)
    if lat and ing:
        return "mixta"
    return "latina" if lat else ("inglesa" if ing else "sin separadores")


def a_numeros(valores, columna):
    """Lista de float/None. Celdas numéricas del xlsx pasan tal cual; las de texto se
    normalizan según la configuración de la columna (`$`, espacios y `%` se quitan)."""
    textos = [v for v in valores if isinstance(v, str) and v.strip() not in ("", "-", "—")]
    conf = configuracion(textos)
    if conf == "mixta":
        aviso("%s: la columna mezcla configuración inglesa y latina; revisar a mano." % columna)
    out = []
    for v in valores:
        if v is None:
            out.append(None)
        elif isinstance(v, (int, float)):
            out.append(float(v))
        else:
            s = re.sub(r"[\s $%]", "", v)
            if s in ("", "-", "—"):
                out.append(None)
                continue
            s = s.replace(".", "").replace(",", ".") if conf == "latina" else s.replace(",", "")
            try:
                out.append(float(s))
            except ValueError:
                aviso("%s: valor que no se pudo leer: %r" % (columna, v))
                out.append(None)
    return out, conf


# ------------------------------------------------------------------ lectura
def planilla():
    rutas = sorted(glob.glob(os.path.join(FUENTES, PATRON)))
    if not rutas:
        sys.exit("No está la planilla en fuentes/ (%s)." % PATRON)
    if len(rutas) > 1:
        aviso("Hay %d planillas que coinciden con %s; se usa %s."
              % (len(rutas), PATRON, os.path.basename(rutas[-1])))
    return rutas[-1]


def tabla(wb, hoja):
    """(años, {etiqueta de fila: [valores crudos por año]}) de un cuadro. El encabezado es la
    fila cuya primera celda es «Rama Actividad» o «Sector Económico»; las columnas sin año
    (separadores) se descartan."""
    if hoja not in wb.sheetnames:
        sys.exit("La planilla no tiene la hoja %r." % hoja)
    filas = [list(r) for r in wb[hoja].iter_rows(values_only=True)]
    i = next((k for k, f in enumerate(filas) if f and f[0] is not None
              and clave(f[0]) in ("rama actividad", "sector economico")), None)
    if i is None:
        sys.exit("%s: no se encontró el encabezado de la tabla." % hoja)
    cols = []
    for j, c in enumerate(filas[i]):
        m = re.fullmatch(r"(19|20)\d{2}", str(c).strip().replace(".0", "")) if c is not None else None
        if m:
            cols.append((j, int(m.group(0))))
    datos = {}
    for f in filas[i + 1:]:
        if not f or all(c is None for c in f):
            if datos:
                break
            continue
        etiqueta = f[0] if f[0] is not None else "(sin rótulo)"
        datos[str(etiqueta).strip()] = [f[j] if j < len(f) else None for j, _ in cols]
    return [a for _, a in cols], datos


def main():
    ruta = planilla()
    print("Planilla: %s" % os.path.relpath(ruta, AQUI))
    wb = openpyxl.load_workbook(ruta, read_only=True, data_only=True)

    # --- VAB a precios de 2004 (tres hojas, cada una con un tramo de años)
    vab, totales, confs = {}, {}, {}
    for hoja in HOJAS_VAB:
        anios, datos = tabla(wb, hoja)
        for etiqueta, crudos in datos.items():
            vals, conf = a_numeros(crudos, "%s / %s" % (hoja, etiqueta))
            confs[conf] = confs.get(conf, 0) + 1
            if clave(etiqueta).startswith("total"):
                totales.update({a: v for a, v in zip(anios, vals) if v is not None})
                continue
            r = rama_de(etiqueta)
            if r is None:
                aviso("%s: fila no reconocida como rama: %r" % (hoja, etiqueta))
                continue
            for a, v in zip(anios, vals):
                if (r[0], a) in vab:
                    aviso("%s: el año %d de %s aparece en más de un cuadro" % (hoja, a, r[1]))
                vab[(r[0], a)] = v

    # --- participación publicada por rama
    anios_p, datos = tabla(wb, HOJA_PART)
    part = {}
    for etiqueta, crudos in datos.items():
        vals, conf = a_numeros(crudos, "%s / %s" % (HOJA_PART, etiqueta))
        r = rama_de(etiqueta)
        if r is None:
            continue                                  # fila de suma de control (sin rótulo)
        part.update({(r[0], a): v for a, v in zip(anios_p, vals)})

    # --- participación por sector
    anios_s, datos = tabla(wb, HOJA_SECTOR)
    sector = {}
    for etiqueta, crudos in datos.items():
        vals, conf = a_numeros(crudos, "%s / %s" % (HOJA_SECTOR, etiqueta))
        confs[conf] = confs.get(conf, 0) + 1
        s = SECTORES.get(clave(etiqueta))
        if s is None:
            aviso("%s: fila no reconocida como sector: %r" % (HOJA_SECTOR, etiqueta))
            continue
        sector.update({(s, a): v for a, v in zip(anios_s, vals)})

    # --- armado y controles
    anios = sorted({a for _, a in vab})
    letras = [l for _, l, _ in RAMAS]
    canon = {l: c for _, l, c in RAMAS}
    faltan = [(l, a) for l in letras for a in anios if vab.get((l, a)) is None]
    if faltan:
        aviso("VAB: faltan %d celdas rama-año, p. ej. %s" % (len(faltan), faltan[:5]))
    filas = []
    for a in anios:
        total = sum(vab.get((l, a)) or 0 for l in letras)
        if a in totales and abs(total - totales[a]) > 1:
            aviso("VAB %d: la suma de ramas (%.0f) no da el total publicado (%.0f)"
                  % (a, total, totales[a]), ("total", a))
        suma_pub = 0.0
        for l in letras:
            v = vab.get((l, a))
            calc = round(100.0 * v / total, 2) if v is not None and total else None
            pub = part.get((l, a))
            if pub is None:
                aviso("Cuadro 103: falta la participación de %s en %d" % (canon[l], a))
            else:
                suma_pub += pub
                if calc is not None and abs(calc - pub) > TOL_PART + 0.05:
                    aviso("%d %s: participación calculada %.2f %% y publicada %.1f %% "
                          "(dif. %.2f p.p.)" % (a, canon[l], calc, pub, calc - pub),
                          ("part", l, a))
            if v is not None and v <= 0:
                aviso("VAB %d %s: valor no positivo (%s)" % (a, canon[l], v))
            filas.append([a, "Rama", l, canon[l], v, calc, pub])
        if abs(suma_pub - 100) > 0.6:
            aviso("Cuadro 103 %d: las ramas suman %.1f %%" % (a, suma_pub))
        sp = [sector.get((s, a)) for s in SECTORES.values()]
        if None in sp:
            aviso("Cuadro 102b: falta algún sector en %d" % a)
        else:
            if abs(sum(sp) - 100) > 0.3:
                aviso("Cuadro 102b %d: los sectores suman %.1f %%" % (a, sum(sp)))
            for s, v in zip(SECTORES.values(), sp):
                # Control: el sector publicado contra la suma de sus ramas publicadas. El VAB
                # y la participación calculada del sector salen de sus ramas, para que el
                # tablero sea coherente con el Cuadro 100.
                ramas_s = [l for l in letras if SECTOR_DE.get(l, "Terciario") == s]
                suma_r = sum(part.get((l, a)) or 0 for l in ramas_s)
                if abs(suma_r - v) > 0.6:
                    aviso("%d sector %s: publicado %.1f %%, suma de sus ramas %.1f %%"
                          % (a, s, v, suma_r), ("sector", s, a))
                vab_s = sum(vab.get((l, a)) or 0 for l in ramas_s)
                filas.append([a, "Sector", "", s, vab_s,
                              round(100.0 * vab_s / total, 2) if total else None, v])

    # Saltos de orden de magnitud en el VAB de cada rama (firma de un separador mal leído)
    for l in letras:
        serie = [(a, vab.get((l, a))) for a in anios if vab.get((l, a))]
        for (a0, v0), (a1, v1) in zip(serie, serie[1:]):
            if abs(math.log10(v1 / v0)) >= 1:
                aviso("VAB %s: salto de 10 veces o más entre %d (%.0f) y %d (%.0f)"
                      % (canon[l], a0, v0, a1, v1))

    df = pd.DataFrame(filas, columns=["anio", "nivel", "letra", "rama", "vab_const_2004",
                                      "part_pct_calculada", "part_pct_publicada"])
    df["vab_const_2004"] = df["vab_const_2004"].round(0).astype("Int64")
    df.to_csv(os.path.join(AQUI, SALIDA), index=False, encoding="utf-8-sig", lineterminator="\n")

    print("Salida: %s (%d filas, %d-%d)" % (SALIDA, len(df), anios[0], anios[-1]))
    print("Formato numérico de las columnas leídas: %s"
          % ", ".join("%s %d" % kv for kv in sorted(confs.items())))
    u = anios[-1]
    ult = df[(df["anio"] == u) & (df["nivel"] == "Rama")].set_index("letra")
    print("%d: VAB total %.0f millones de $ de 2004; minas %.1f %%, industria %.1f %%, "
          "comercio %.1f %% (publicado)"
          % (u, ult["vab_const_2004"].sum() / 1e6, ult.loc["C", "part_pct_publicada"],
             ult.loc["D", "part_pct_publicada"], ult.loc["G", "part_pct_publicada"]))
    print("%d (calculado con el Cuadro 100): minas %.2f %%, industria + comercio %.2f %%"
          % (u, ult.loc["C", "part_pct_calculada"],
             ult.loc["D", "part_pct_calculada"] + ult.loc["G", "part_pct_calculada"]))
    if conocidas:
        print("\nDiscrepancias conocidas del documento PBG (%d; ver la metodología):"
              % len(conocidas))
        for i in conocidas:
            print("  - " + i)
    if incidencias:
        print("\nIncidencias (%d):" % len(incidencias))
        for i in incidencias:
            print("  - " + i)
    else:
        print("\nSin incidencias.")


if __name__ == "__main__":
    main()
```
