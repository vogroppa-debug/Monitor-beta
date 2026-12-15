# Actualización — Hábitat e infraestructura básica (Salta): cloacas e IPV

Script reproducible en Python que arma los indicadores D2.6 (hogares con desagüe a red cloacal) y D2.8 (viviendas entregadas por el IPV) del área Territorio, Ambiente y Turismo, a partir de la planilla del equipo TAT. **No descarga nada**: la planilla trae los datos ya transcriptos de los censos del INDEC y del Anuario de la DGE Salta. Para actualizar se reemplaza la planilla y se vuelve a correr el script.

Definiciones, controles e incidencias: `Metodologia_Habitat_Salta.md`.

## Qué genera

- **`Habitat_Salta_cloacas_censos.csv`** — tidy: `anio, nivel, region, departamento, pct_hogares_cloaca`. Censos 2010 y 2022: provincia (`departamento` = Salta), 23 departamentos y 8 regiones del PDES.
- **`Habitat_Salta_EPH_hogares_3T.csv`** — una fila por año: `anio, hogares, hogares_cloaca, pct_cloaca, hogares_agua, pct_agua, hogares_hacinados, pct_hacinamiento`. EPH, Salta Total Urbano, 3.er trimestre, desde 2021. Los porcentajes se recalculan desde los hogares expandidos.
- **`Habitat_Salta_IPV_departamento.csv`** — `anio, departamento, region, viviendas, soluciones`. IPV por departamento desde 2017, con «Sin asignar» para la categoría «Varios» de la fuente. Un guion de la fuente queda vacío, no en cero.

Los tres CSV los lee el tablero **Hábitat e infraestructura básica** del sitio (eje Territorio, ambiente y turismo › Territorio). `actualizar_todo.py` los copia a `sitio-indicadores/datos/`.

## Cada cuánto

- **IPV y EPH:** una vez por año, cuando la DGE publica el Anuario (cuadros 3.4.1 y 3.4.2.1).
- **Cloacas por departamento:** con cada censo.

En los tres casos hace falta que el equipo TAT actualice su planilla, o cargar el dato nuevo en ella siguiendo el formato de cada hoja.

## Qué tiene que tener la planilla

Archivo `datos-drive/fuentes/Territorio, Ambiente y Turismo Iris.xlsx` (se busca con el patrón `*Territorio, Ambiente y Turismo*.xlsx`). Bajado del Drive del equipo TAT el 2026-12-15. Hojas que usa, ubicadas por el comienzo del nombre:

| Hoja | Tabla que lee | Encabezado de la tabla |
|---|---|---|
| `06 D2.6 …` | Provincia, departamentos y regiones, censos 2010 y 2022 | `Ámbito`, `Departamento`, `Región PDES` |
| `22 EPH …` | Hogares expandidos y porcentajes, 3.er trimestre | `Año` |
| `18 D2.8 …` | Serie provincial del IPV (total de control) | `Año` |
| `20 IPV …` | IPV por departamento y año | `Año`, `Departamento` |

Para sumar un año se agrega la fila en las hojas 18, 20 (los 23 departamentos más «Varios») y 22. El script se adapta solo: no hay años fijos en el código.

## Cómo correrlo

```bash
pip install pandas openpyxl
```

Desde la carpeta `datos-drive`:

```powershell
python actualizar_habitat_salta.py
```

También lo corre `actualizar_todo.py` (clave `habitat`). Si falta la planilla en `fuentes/`, queda **pendiente** sin correr. Si se edita el script, hay que copiar el cambio en este runbook: el orquestador avisa cuando los dos difieren.

Salida con los datos del 2026-12-15:

```text
  Habitat_Salta_cloacas_censos.csv            64 filas
  Habitat_Salta_EPH_hogares_3T.csv             5 filas
  Habitat_Salta_IPV_departamento.csv         216 filas

Cloacas (censos), provincia: 2010 62.09 %, 2022 69.25 %
EPH 2025 (Total Urbano): cloaca 86.37 %, agua 99.59 %, hacinamiento 1.33 %
IPV: 2017 1662 viv. / 1683 sol., … 2024 48 viv. / 10 sol., 2025 315 viv. / 90 sol.

Valores extremos verificados como reales:
  - viviendas 2024 = 48 (mediana 703): …
  - soluciones 2024 = 10 (mediana 452): …

Sin incidencias.
```

Si la planilla cambia de forma (falta una hoja o una tabla), el script se detiene y dice qué no encontró. Los problemas de los datos se listan como incidencias:
- suma de departamentos distinta del total provincial;
- región o departamento desconocido;
- porcentaje fuera de rango;
- salto de orden de magnitud no verificado.

## Script completo

```python
# -*- coding: utf-8 -*-
"""actualizar_habitat_salta.py — Hábitat e infraestructura básica de Salta (D2.6 y D2.8).

Lee la planilla del equipo de Territorio, Ambiente y Turismo («Territorio, Ambiente y Turismo
Iris.xlsx», en fuentes/) y escribe tres CSV tidy para el tablero «Hábitat e infraestructura
básica» del sitio:

- Habitat_Salta_cloacas_censos.csv: % de hogares con desagüe del inodoro a red pública
  (cloaca), censos 2010 y 2022, provincia, 23 departamentos y 8 regiones del PDES (hoja «06 D2.6»).
- Habitat_Salta_EPH_hogares_3T.csv: Salta Total Urbano, EPH 3.er trimestre: hogares con
  cloaca, con agua de red y con hacinamiento crítico (hoja «22 EPH»).
- Habitat_Salta_IPV_departamento.csv: viviendas y soluciones habitacionales del IPV por
  departamento y año (hoja «20 IPV», contrastada con el total provincial de la hoja «18 D2.8»).

Uso:  python actualizar_habitat_salta.py
No descarga nada: para actualizar se reemplaza la planilla en fuentes/ y se vuelve a correr.
Metodología: Metodologia_Habitat_Salta.md.
"""
import glob
import math
import os
import re
import statistics
import sys

import openpyxl
import pandas as pd

AQUI = os.path.dirname(os.path.abspath(__file__))
FUENTES = os.path.join(AQUI, "fuentes")
PATRON = "*Territorio, Ambiente y Turismo*.xlsx"

SAL_CLOACAS = "Habitat_Salta_cloacas_censos.csv"
SAL_EPH = "Habitat_Salta_EPH_hogares_3T.csv"
SAL_IPV = "Habitat_Salta_IPV_departamento.csv"

# Hojas, por prefijo del nombre (la planilla las numera; el resto del nombre puede cambiar).
HOJA_CLOACAS = "06 D2.6"
HOJA_EPH = "22 EPH"
HOJA_IPV_PROV = "18 D2.8"
HOJA_IPV_DEPTO = "20 IPV"

REGIONES = ["Puna", "Pre-Puna", "Valles Calchaquíes", "AMVL", "Valles de Lerma",
            "Valles Centrales", "Chaco", "Yungas"]
N_DEPTOS = 23
SIN_ASIGNAR = "Sin asignar"          # «Varios» de la fuente: intervenciones sin departamento

# Valores que se apartan más de 10 veces de la mediana de su serie y que se verificaron como
# reales (no son errores de transcripción ni de formato). Se informan como verificados.
VERIFICADOS = {
    ("IPV", "viviendas", 2024): "DGE Salta, cuadro 3.4.1: 48 viviendas en 2024 (piso de la serie).",
    ("IPV", "soluciones", 2024): "DGE Salta, cuadro 3.4.1: 10 soluciones en 2024 (piso de la serie).",
}

incidencias = []


def aviso(msg):
    incidencias.append(msg)


# ------------------------------------------------------------------ formato numérico
def configuracion(textos):
    """Configuración numérica de una columna a partir de sus valores en texto: 'inglesa',
    'latina' o 'sin separadores'. Se decide con toda la columna, no valor por valor."""
    lat = ing = 0
    for t in textos:
        s = re.sub(r"[\s $%]", "", t)
        if "," in s and "." in s:                       # regla del último separador
            if s.rfind(",") > s.rfind("."):
                lat += 1
            else:
                ing += 1
        elif "," in s:
            if re.fullmatch(r"-?\d{1,3}(,\d{3})+", s):
                ing += 1                                # coma de miles
            else:
                lat += 1                                # coma decimal
        elif "." in s:
            if re.fullmatch(r"-?\d{1,3}(\.\d{3}){2,}", s):
                lat += 1                                # punto de miles (2 o más grupos)
            else:
                ing += 1
    if lat and ing:
        return "mixta"
    return "latina" if lat else ("inglesa" if ing else "sin separadores")


def a_numeros(valores, columna):
    """Convierte una columna a float (None si vacía). Las celdas numéricas del xlsx pasan tal
    cual; las de texto se normalizan según la configuración de la columna. Un guion o una
    celda vacía es dato ausente, no cero."""
    textos = [str(v).strip() for v in valores
              if isinstance(v, str) and str(v).strip() not in ("", "-", "–", "—")]
    conf = configuracion(textos)
    if conf == "mixta":
        aviso("%s: la columna mezcla configuración inglesa y latina; revisar a mano." % columna)
    out = []
    for v in valores:
        if v is None or (isinstance(v, float) and math.isnan(v)):
            out.append(None)
            continue
        if isinstance(v, (int, float)):
            out.append(float(v))
            continue
        s = re.sub(r"[\s $%]", "", str(v))
        if s in ("", "-", "–", "—"):
            out.append(None)
            continue
        if conf == "latina":
            s = s.replace(".", "").replace(",", ".")
        else:
            s = s.replace(",", "")
        try:
            out.append(float(s))
        except ValueError:
            aviso("%s: valor que no se pudo leer como número: %r" % (columna, v))
            out.append(None)
    return out, conf


# ------------------------------------------------------------------ lectura de la planilla
def planilla():
    rutas = sorted(glob.glob(os.path.join(FUENTES, PATRON)))
    if not rutas:
        sys.exit("No está la planilla en fuentes/ (%s)." % PATRON)
    if len(rutas) > 1:
        aviso("Hay %d planillas que coinciden con %s; se usa %s."
              % (len(rutas), PATRON, os.path.basename(rutas[-1])))
    return rutas[-1]


def hoja(wb, prefijo):
    nombres = [n for n in wb.sheetnames if n.startswith(prefijo)]
    if not nombres:
        sys.exit("La planilla no tiene la hoja que empieza con %r. Hojas: %s"
                 % (prefijo, wb.sheetnames))
    filas = []
    for r in wb[nombres[0]].iter_rows(values_only=True):
        r = list(r)
        while r and r[-1] is None:
            r.pop()
        filas.append(r)
    return nombres[0], filas


def txt(v):
    return " ".join(str(v).split()) if v is not None else ""


def bloque(filas, primera, desde=0):
    """(índice del encabezado, encabezado, filas de datos) de la primera tabla cuyo
    encabezado empieza con `primera`. Termina en la primera fila con la columna 0 vacía."""
    i = next((k for k in range(desde, len(filas))
              if filas[k] and txt(filas[k][0]) == primera), None)
    if i is None:
        raise ValueError("No se encontró la tabla con encabezado %r" % primera)
    enc = [txt(c) for c in filas[i]]
    datos = []
    for f in filas[i + 1:]:
        if not f or f[0] is None or txt(f[0]) == "":
            break
        datos.append(f + [None] * (len(enc) - len(f)))
    return i, enc, datos


def col(enc, *candidatos):
    for c in candidatos:
        for j, e in enumerate(enc):
            if e == c or e.startswith(c):
                return j
    raise ValueError("Falta la columna %s; encabezado: %s" % (candidatos, enc))


def anio_de(v):
    m = re.search(r"(19|20)\d{2}", txt(v).replace(",", "").replace(".0", ""))
    return int(m.group(0)) if m else None


# ------------------------------------------------------------------ cloacas (censos)
def cloacas(wb):
    nombre, filas = hoja(wb, HOJA_CLOACAS)
    out = []
    # Provincia: tabla «Ámbito | 2010 | 2022 | ...»
    _, enc, datos = bloque(filas, "Ámbito")
    anios = [(j, anio_de(e)) for j, e in enumerate(enc) if anio_de(e)]
    prov = [d for d in datos if txt(d[0]).startswith("Salta")]
    if len(prov) != 1:
        raise ValueError("%s: no se encontró la fila provincial" % nombre)
    for j, a in anios:
        v, _ = a_numeros([prov[0][j]], "cloacas provincia %d" % a)
        out.append([a, "Provincia", "", "Salta", v[0]])
    # Departamentos
    _, enc, datos = bloque(filas, "Departamento")
    jr = col(enc, "Región PDES")
    anios = [(j, anio_de(e)) for j, e in enumerate(enc) if anio_de(e)]
    deptos = {}
    for j, a in anios:
        vals, conf = a_numeros([d[j] for d in datos], "cloacas departamentos %d" % a)
        for d, v in zip(datos, vals):
            region = txt(d[jr])
            if region not in REGIONES:
                aviso("%s: región desconocida %r (departamento %s)" % (nombre, region, d[0]))
            deptos[txt(d[0])] = region
            out.append([a, "Departamento", region, txt(d[0]), v])
    if len(deptos) != N_DEPTOS:
        aviso("%s: %d departamentos (se esperaban %d)" % (nombre, len(deptos), N_DEPTOS))
    # Regiones
    _, enc, datos = bloque(filas, "Región PDES")
    anios = [(j, anio_de(e)) for j, e in enumerate(enc) if anio_de(e)]
    for j, a in anios:
        vals, _ = a_numeros([d[j] for d in datos], "cloacas regiones %d" % a)
        for d, v in zip(datos, vals):
            region = txt(d[0])
            if region not in REGIONES:
                aviso("%s: región desconocida %r" % (nombre, region))
            out.append([a, "Región", region, "", v])
    df = pd.DataFrame(out, columns=["anio", "nivel", "region", "departamento",
                                    "pct_hogares_cloaca"])
    # Controles
    for _, r in df.iterrows():
        v = r["pct_hogares_cloaca"]
        if v is None or pd.isna(v):
            aviso("cloacas: valor vacío en %s %s %s" % (r["anio"], r["nivel"],
                                                       r["departamento"] or r["region"]))
        elif not 0 <= v <= 100:
            aviso("cloacas: porcentaje fuera de rango (%s) en %s %s" % (v, r["anio"],
                                                                       r["departamento"]))
    regiones_vistas = set(df.loc[df["nivel"] == "Región", "region"])
    if regiones_vistas != set(REGIONES):
        aviso("cloacas: regiones distintas de las 8 del PDES: %s" % sorted(regiones_vistas))
    # La nota de la hoja trae los conteos provinciales: el % publicado debe salir de ellos.
    nota = " ".join(txt(c) for f in filas for c in f if isinstance(c, str))
    for a, num, den in re.findall(r"Total provincial (\d{4}): ([\d\.]+) de ([\d\.]+) hogares?",
                                  nota):
        pct = 100.0 * float(num.replace(".", "")) / float(den.replace(".", ""))
        pub = df[(df["nivel"] == "Provincia") & (df["anio"] == int(a))]["pct_hogares_cloaca"]
        if len(pub) and abs(pub.iloc[0] - pct) > 0.01:
            aviso("cloacas: el %% provincial %s publicado (%.2f) no coincide con %s/%s (%.2f)"
                  % (a, pub.iloc[0], num, den, pct))
    return df, deptos


# ------------------------------------------------------------------ EPH 3.er trimestre
EPH_COLS = {                                  # salida -> encabezado en la hoja
    "hogares": "Total hogares expandidos",
    "hogares_cloaca": "Hogares con cloacas",
    "pct_cloaca_publicado": "Cobertura cloaca (%)",
    "hogares_agua": "Hogares con agua",
    "pct_agua_publicado": "Cobertura agua (%)",
    "hogares_hacinados": "Hogares hacinados",
    "pct_hacinamiento_publicado": "Hacinamiento crítico (%)",
}


def eph(wb):
    nombre, filas = hoja(wb, HOJA_EPH)
    _, enc, datos = bloque(filas, "Año")
    datos = [d for d in datos if anio_de(d[0])]
    rec = {"anio": [anio_de(d[0]) for d in datos]}
    for salida, encabezado in EPH_COLS.items():
        j = col(enc, encabezado)
        rec[salida], _ = a_numeros([d[j] for d in datos], "EPH " + encabezado)
    df = pd.DataFrame(rec)
    for cuenta, pct in (("hogares_cloaca", "pct_cloaca"), ("hogares_agua", "pct_agua"),
                        ("hogares_hacinados", "pct_hacinamiento")):
        df[pct] = (100.0 * df[cuenta] / df["hogares"]).round(2)
        dif = (df[pct] - df[pct + "_publicado"]).abs()
        # 2024 viene publicado con un decimal: la tolerancia cubre ese redondeo.
        for a, d in zip(df["anio"], dif):
            if d > 0.06:
                aviso("EPH %d: %s calculado y publicado difieren en %.2f p.p." % (a, pct, d))
    df = df[["anio", "hogares", "hogares_cloaca", "pct_cloaca", "hogares_agua", "pct_agua",
             "hogares_hacinados", "pct_hacinamiento"]]
    for c in ("hogares", "hogares_cloaca", "hogares_agua", "hogares_hacinados"):
        df[c] = df[c].astype("int64")
    if df["anio"].duplicated().any():
        aviso("EPH: años repetidos")
    return df


# ------------------------------------------------------------------ IPV
def ipv(wb, regiones_censo):
    nombre_p, filas = hoja(wb, HOJA_IPV_PROV)
    _, enc, datos = bloque(filas, "Año")
    jv, js = col(enc, "Viviendas"), col(enc, "Soluciones habitacionales")
    datos = [d for d in datos if anio_de(d[0])]
    viv, _ = a_numeros([d[jv] for d in datos], "IPV provincia viviendas")
    sol, _ = a_numeros([d[js] for d in datos], "IPV provincia soluciones")
    prov = {anio_de(d[0]): (v, s) for d, v, s in zip(datos, viv, sol)}

    nombre_d, filas = hoja(wb, HOJA_IPV_DEPTO)
    _, enc, datos = bloque(filas, "Año")
    jd, jr = col(enc, "Departamento"), col(enc, "Región PDES")
    jv, js = col(enc, "Viviendas IPV"), col(enc, "Soluciones IPV")
    datos = [d for d in datos if anio_de(d[0])]
    viv, cv = a_numeros([d[jv] for d in datos], "IPV departamentos viviendas")
    sol, cs = a_numeros([d[js] for d in datos], "IPV departamentos soluciones")
    out = []
    for d, v, s in zip(datos, viv, sol):
        depto, region = txt(d[jd]), txt(d[jr])
        if depto == "Varios":
            depto, region = SIN_ASIGNAR, SIN_ASIGNAR
        elif depto not in regiones_censo:
            aviso("IPV: departamento %r que no está en la hoja de cloacas" % depto)
        elif regiones_censo[depto] != region:
            aviso("IPV: %s figura en la región %r y en cloacas en %r"
                  % (depto, region, regiones_censo[depto]))
        out.append([anio_de(d[0]), depto, region, v, s])
    df = pd.DataFrame(out, columns=["anio", "departamento", "region", "viviendas", "soluciones"])
    # Controles: cada año, 23 departamentos + «Sin asignar»; suma = total provincial publicado.
    for a, g in df.groupby("anio"):
        if len(g) != N_DEPTOS + 1 or g["departamento"].duplicated().any():
            aviso("IPV %d: %d filas de departamento (se esperaban %d)" % (a, len(g), N_DEPTOS + 1))
        if a not in prov:
            aviso("IPV %d: el año no está en la serie provincial" % a)
            continue
        for k, c in ((0, "viviendas"), (1, "soluciones")):
            suma = g[c].fillna(0).sum()
            if prov[a][k] is None or abs(suma - prov[a][k]) > 0.5:
                aviso("IPV %d: la suma de departamentos de %s (%g) no da el total provincial (%s)"
                      % (a, c, suma, prov[a][k]))
    faltan = set(prov) - set(df["anio"])
    if faltan:
        aviso("IPV: años de la serie provincial sin detalle por departamento: %s" % sorted(faltan))
    # Saltos de orden de magnitud en la serie provincial
    verificados = []
    for k, c in ((0, "viviendas"), (1, "soluciones")):
        serie = {a: t[k] for a, t in prov.items() if t[k]}
        med = statistics.median(serie.values())
        for a, v in sorted(serie.items()):
            if abs(math.log10(v / med)) >= 1:
                clave = ("IPV", c, a)
                if clave in VERIFICADOS:
                    verificados.append("%s %d = %g (mediana %g): %s"
                                       % (c, a, v, med, VERIFICADOS[clave]))
                else:
                    aviso("IPV: %s %d = %g se aparta 10 veces o más de la mediana (%g); "
                          "verificar contra el cuadro 3.4.1" % (c, a, v, med))
    for c in ("viviendas", "soluciones"):
        df[c] = df[c].astype("Int64")
    return df, prov, verificados, (cv, cs)


# ------------------------------------------------------------------ main
def escribir(df, nombre):
    ruta = os.path.join(AQUI, nombre)
    df.to_csv(ruta, index=False, encoding="utf-8-sig", lineterminator="\n")
    print("  %-40s %5d filas" % (nombre, len(df)))


def main():
    ruta = planilla()
    print("Planilla: %s" % os.path.relpath(ruta, AQUI))
    wb = openpyxl.load_workbook(ruta, read_only=True, data_only=True)
    df_c, regiones = cloacas(wb)
    df_e = eph(wb)
    df_i, prov, verificados, confs = ipv(wb, regiones)

    print("Salidas:")
    escribir(df_c, SAL_CLOACAS)
    escribir(df_e, SAL_EPH)
    escribir(df_i, SAL_IPV)

    p = df_c[df_c["nivel"] == "Provincia"].set_index("anio")["pct_hogares_cloaca"]
    print("\nCloacas (censos), provincia: " +
          ", ".join("%d %.2f %%" % (a, v) for a, v in p.items()))
    u = df_e.iloc[-1]
    print("EPH %d (Total Urbano): cloaca %.2f %%, agua %.2f %%, hacinamiento %.2f %%"
          % (u["anio"], u["pct_cloaca"], u["pct_agua"], u["pct_hacinamiento"]))
    print("IPV: " + ", ".join("%d %g viv. / %g sol." % (a, v, s)
                              for a, (v, s) in sorted(prov.items())))
    print("Formato numérico de las columnas de texto del IPV: viviendas %s, soluciones %s"
          % confs)
    if verificados:
        print("\nValores extremos verificados como reales:")
        for v in verificados:
            print("  - " + v)
    if incidencias:
        print("\nIncidencias (%d):" % len(incidencias))
        for i in incidencias:
            print("  - " + i)
    else:
        print("\nSin incidencias.")


if __name__ == "__main__":
    main()
```
