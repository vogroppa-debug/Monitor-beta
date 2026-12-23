# Actualización — Concentración de las exportaciones de Salta (índice de Herfindahl-Hirschman)

Calcula, para cada año desde **2002**, el índice de Herfindahl-Hirschman (IHH) de las
exportaciones de Salta en dos dimensiones: **país de destino** (a quién se le vende) y **rubro**
(qué se vende). El tablero **Exportaciones** grafica la de destinos.

Metodología, resultados y verificaciones: `Metodologia_Salta_exportaciones_HHI.md`.

> Antes de usarlo:
> 1. **Destinos**: se excluyen los «Indeterminado (continente)», que no son países; su peso va en
>    `fob_indeterminado_pct` (0 % hasta 2017, 3-12 % desde 2018).
> 2. **Rubros**: desde 2018 el INDEC oculta por secreto estadístico el producto de 20-46 % del
>    valor, agrupado en cuatro rubros confidenciales. La serie por rubro **no es comparable antes y
>    después de 2018**.
> 3. El rubro es el máximo detalle de producto con apertura provincial: no hay capítulos NCM por
>    provincia.

## Qué genera (en `datos-drive/`)

**`Salta_exportaciones_HHI_rubro_destino_anual.csv`**: una fila por año y dimensión (48 filas para
2002-2025). Separador `,`, decimal `.`, `utf-8-sig`.

| Columna | Contenido |
|---|---|
| `provincia`, `anio`, `dimension` | `Salta`; año; `País de destino` o `Rubro` |
| `n_categorias` | destinos o rubros con FOB > 0 ese año |
| `hhi` | Σ sᵢ², escala 0-1 |
| `hhi_normalizado`, `hhi_normalizado_base100` | (IHH − 1/n) / (1 − 1/n), en 0-1 y 0-100 |
| `hhi_10000` | IHH en escala 0-10.000 (umbrales: 1.500 moderado, 2.500 alto) |
| `n_equivalente` | 1 / IHH: cantidad de destinos iguales con la misma concentración |
| `top1_categoria`, `top1_share_pct`, `top3_share_pct` | principal categoría, su peso y el de las tres primeras |
| `fob_usd_total` | FOB total de Salta en el año |
| `fob_usd_base` | FOB sobre el que se calculan las participaciones (en destino, sin indeterminados) |
| `fob_indeterminado_pct`, `fob_confidencial_pct` | % del FOB con país oculto y con producto oculto |

## 1. Requisitos

```
pip install pandas pyxlsb
```

## 2. De dónde lee

De la base del INDEC por provincia de origen (`Datos_origen_2002_AAAA.xlsb`) que deja en
`fuentes\indec_comex\` el script de exportaciones (`Actualizar_Salta_exportaciones_INDEC.md`). Usa
sus funciones para ubicar el paquete más reciente con el último año completo; si falta un paquete,
lo baja igual que ese script. Sin ninguna base, sale con código 3 (`actualizar_todo.py` lo marca
como **pendiente**). El orden es siempre: primero exportaciones del INDEC, después éste.

## 3. Correr el script

```powershell
cd G:\Documents\CESS\Indicadores\datos-drive
python actualizar_exportaciones_hhi.py
```

Tarda medio minuto (lee las tres hojas del `.xlsb`). Imprime las dos series con el IHH, el número
equivalente y el peso de lo oculto. Termina con `Sin incidencias.` o con la lista `Incidencias:`.
Puede mostrar un **aviso** si un año tiene menos del 80 % de los destinos de sus vecinos: hoy sale
2013, que está revisado (es un dato real, ver la metodología).

## 4. Verificar antes de dar por buena la actualización

1. **Los años ya publicados no deberían moverse.** Si cambian, el INDEC revisó la base: hay que
   entender qué cambió antes de publicar. Valores de referencia (destino):

   | Año | Destinos | IHH (0-10.000) | n equivalente |
   |---|---|---|---|
   | 2002 | 114 | 1.270,0 | 7,87 |
   | 2012 | 142 | 838,8 | 11,92 |
   | 2020 | 128 | 446,7 | 22,39 |
   | 2025 | 133 | 993,6 | 10,06 |

2. El script coteja el FOB anual 2021 en adelante contra
   `Salta_exportaciones_INDEC_rubro_destino_desde_2021.csv` y lo anota como incidencia si no coincide.
3. Con un año nuevo, actualizar en la metodología la tabla del secreto estadístico y la lectura.

## Script completo

```python
# -*- coding: utf-8 -*-
"""
Indice de concentracion Herfindahl-Hirschman (IHH) de las exportaciones de Salta, por anio desde
2002, por pais de destino y por rubro.

    python actualizar_exportaciones_hhi.py                 # paquete del INDEC en cache
    python actualizar_exportaciones_hhi.py RUTA_AL_XLSB    # una base Datos_origen_*.xlsb dada

DERIVADO: lee la base anual del INDEC por provincia de origen (Datos_origen_2002_AAAA.xlsb) que
deja en fuentes/indec_comex/ el script actualizar_salta_exportaciones_indec.py (se reutilizan
sus funciones para ubicarla; si falta un paquete lo baja igual que ese script).

    IHH  = suma de s_i^2                     (s_i = participacion en el FOB del anio)
    IHH* = (IHH - 1/n) / (1 - 1/n)           (normalizado: 0 = equidistribucion, 1 = un solo destino)
    n equivalente = 1 / IHH                  (cantidad de destinos iguales con la misma concentracion)

n = categorias con FOB > 0 en ese anio (varia entre anios).
Destinos: se excluyen los "Indeterminado (continente)" (codigos x98): no son paises. Su peso se
informa en fob_indeterminado_pct.
Rubros: desde 2018 el INDEC agrupa por secreto estadistico parte del valor en cuatro rubros
"(confidencial)" (codigos x9899). Se conservan como categorias: la serie por rubro tiene un corte
en 2018 (ver fob_confidencial_pct y la metodologia).
Salida: Salta_exportaciones_HHI_rubro_destino_anual.csv (carpeta del script).
"""
import argparse
import csv
import os
import re
import sys

import pandas as pd
from pyxlsb import open_workbook

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
# lectura de la base del INDEC compartida con el script de exportaciones
from actualizar_salta_exportaciones_indec import anio_completo, candidatos, hojas_desde  # noqa: E402

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")

SALIDA = os.path.join(HERE, "Salta_exportaciones_HHI_rubro_destino_anual.csv")
CONTROL = os.path.join(HERE, "Salta_exportaciones_INDEC_rubro_destino_desde_2021.csv")
DESDE = 2002
PROVINCIA = "SA"
INDETERMINADO = re.compile(r"^\d98$")      # 198, 298, 398, 498, 598 y 998
CONFIDENCIAL = re.compile(r"9899$")        # 19899, 29899, 39899, 49899
CAIDA_DESTINOS = 0.8   # aviso si un anio tiene menos del 80 % de los destinos de sus vecinos

COLUMNAS = ["provincia", "anio", "dimension", "n_categorias", "hhi", "hhi_normalizado",
            "hhi_normalizado_base100", "hhi_10000", "n_equivalente", "top1_categoria",
            "top1_share_pct", "top3_share_pct", "fob_usd_total", "fob_usd_base",
            "fob_indeterminado_pct", "fob_confidencial_pct"]

INCIDENCIAS = []


def inc(msg):
    INCIDENCIAS.append(msg)
    print("  ! " + msg)


def cod(x):
    """Codigo como texto: pyxlsb puede devolver 212.0 en vez de '212'."""
    if isinstance(x, float) and x.is_integer():
        return str(int(x))
    return str(x).strip()


def hhi(participaciones):
    """(IHH, IHH normalizado). `participaciones` suma 1."""
    n = len(participaciones)
    if n < 2:
        raise SystemExit("ERROR: una sola categoria con FOB > 0; la normalizacion divide por "
                         "1 - 1/n = 0. Revisar la base de origen.")
    h = float((participaciones ** 2).sum())
    hn = (h - 1.0 / n) / (1.0 - 1.0 / n)
    # con categorias casi equidistribuidas el punto flotante da -1e-17: es cero
    if -1e-9 < hn < 0.0:
        hn = 0.0
    return h, hn


# ------------------------------------------------------------------ lectura

def leer(xlsb):
    """Filas de Salta desde DESDE: DataFrame anio, rubro_cod, rubro, pais_cod, pais, fob_usd."""
    filas, meses, malos = [], {}, 0
    with open_workbook(xlsb) as wb:
        hojas = hojas_desde(wb, DESDE)
        print("Hojas:", ", ".join(hojas))
        for hoja in hojas:
            with wb.get_sheet(hoja) as sh:
                for i, row in enumerate(sh.rows()):
                    if i == 0:
                        continue
                    v = [c.v for c in row]
                    if len(v) < 10 or str(v[2]).strip().upper() != PROVINCIA:
                        continue
                    anio = int(cod(v[0]))
                    if anio < DESDE:
                        continue
                    meses.setdefault(anio, set()).add(cod(v[1]))
                    try:
                        fob = float(v[8])
                    except (TypeError, ValueError):
                        malos += 1
                        continue
                    filas.append((anio, cod(v[4]), " ".join(str(v[5]).split()),
                                  cod(v[6]), " ".join(str(v[7]).split()), fob))
    df = pd.DataFrame(filas, columns=["anio", "rubro_cod", "rubro", "pais_cod", "pais", "fob_usd"])
    return df, meses, malos


def base_del_indec(ruta):
    """(DataFrame, meses, malos) de la primera base con el ultimo anio completo."""
    if ruta:
        df, meses, malos = leer(ruta)
        if df.empty or not anio_completo(meses, int(df["anio"].max())):
            raise SystemExit("La base indicada no trae el ultimo anio completo")
        return df, meses, malos
    for xlsb, _etotna in candidatos(False):
        print("Base:", xlsb)
        df, meses, malos = leer(xlsb)
        if not df.empty and anio_completo(meses, int(df["anio"].max())):
            return df, meses, malos
        print("  el ultimo anio esta incompleto: pruebo el paquete anterior")
    print("No hay una base del INDEC por provincia de origen en fuentes/indec_comex/.")
    print("Correr antes actualizar_salta_exportaciones_indec.py (Actualizar_Salta_exportaciones_INDEC.md).")
    sys.exit(3)   # actualizar_todo.py lo marca como pendiente


# ------------------------------------------------------------------ calculo

def nombres_recientes(df, c_cod, c_nom):
    """Nombre de cada codigo en su anio mas reciente (la fuente cambia grafias: Japon/Japon)."""
    ult = df.sort_values("anio").groupby(c_cod)[c_nom].last()
    return ult.to_dict()


def calcular(df):
    df = df[df["fob_usd"] > 0].copy()
    df["indeterminado"] = df["pais_cod"].str.match(INDETERMINADO)
    df["confidencial"] = df["rubro_cod"].str.contains(CONFIDENCIAL)
    raros = sorted(set(df.loc[df["indeterminado"], "pais"]) - {p for p in df["pais"]
                                                                if "ndeterminado" in p})
    if raros:
        inc("codigos x98 que no dicen 'Indeterminado': %s" % ", ".join(raros))

    tot = df.groupby("anio")["fob_usd"].sum()
    ind = df[df["indeterminado"]].groupby("anio")["fob_usd"].sum().reindex(tot.index, fill_value=0)
    conf = df[df["confidencial"]].groupby("anio")["fob_usd"].sum().reindex(tot.index, fill_value=0)

    dimensiones = [
        ("País de destino", df[~df["indeterminado"]], "pais_cod",
         nombres_recientes(df, "pais_cod", "pais")),
        ("Rubro", df, "rubro_cod", nombres_recientes(df, "rubro_cod", "rubro")),
    ]
    filas = []
    for etiqueta, sub, c_cod, nombres in dimensiones:
        for anio, g in sub.groupby("anio"):
            total = g.groupby(c_cod)["fob_usd"].sum().sort_values(ascending=False)
            base = float(total.sum())
            s = total / base
            if abs(float(s.sum()) - 1.0) > 1e-9:
                raise SystemExit("ERROR: las participaciones de %s %d suman %.12f, no 1."
                                 % (etiqueta, anio, s.sum()))
            h, hn = hhi(s)
            if not 0.0 <= hn <= 1.0:
                raise SystemExit("ERROR: IHH normalizado fuera de [0, 1] en %s %d: %.6f"
                                 % (etiqueta, anio, hn))
            filas.append({
                "provincia": "Salta",
                "anio": int(anio),
                "dimension": etiqueta,
                "n_categorias": len(total),
                "hhi": round(h, 6),
                "hhi_normalizado": round(hn, 6),
                "hhi_normalizado_base100": round(hn * 100, 4),
                "hhi_10000": round(h * 10000, 1),
                "n_equivalente": round(1.0 / h, 2),
                "top1_categoria": nombres[total.index[0]],
                "top1_share_pct": round(100.0 * float(s.iloc[0]), 1),
                "top3_share_pct": round(100.0 * float(s.iloc[:3].sum()), 1),
                "fob_usd_total": round(float(tot[anio]), 2),
                "fob_usd_base": round(base, 2),
                "fob_indeterminado_pct": round(100.0 * float(ind[anio] / tot[anio]), 2),
                "fob_confidencial_pct": round(100.0 * float(conf[anio] / tot[anio]), 2),
            })
    return filas


# ------------------------------------------------------------------ controles

def controlar(df, meses, malos, filas):
    if malos:
        inc("%d filas de Salta con FOB no numerico (descartadas)" % malos)
    anios = sorted(meses)
    faltan = sorted(set(range(DESDE, anios[-1] + 1)) - set(anios))
    if faltan:
        inc("anios sin filas de Salta: %s" % ", ".join(map(str, faltan)))
    for a in anios:
        if not anio_completo(meses, a):
            inc("%d trae CMES distinto de 12 (%s): base no anual" % (a, ", ".join(sorted(meses[a]))))
    neg = int((df["fob_usd"] < 0).sum())
    if neg:
        inc("%d filas con fob_usd negativo (no entran en las participaciones)" % neg)
    cero = int((df["fob_usd"] == 0).sum())
    if cero:
        print("  %d fila(s) con FOB 0: no aportan participacion" % cero)

    # el FOB anual tiene que coincidir con el CSV del INDEC desde 2021 (mismo archivo de origen)
    if os.path.exists(CONTROL):
        c = pd.read_csv(CONTROL, encoding="utf-8-sig", usecols=["anio", "fob_usd"])
        c = c.groupby("anio")["fob_usd"].sum()
        mio = df[df["fob_usd"] > 0].groupby("anio")["fob_usd"].sum()
        for a, v in c.items():
            if a in mio.index and abs(mio[a] - v) > 1.0:
                inc("%d: FOB %.2f distinto del de %s (%.2f)" % (a, mio[a], os.path.basename(CONTROL), v))
        print("Cotejo con %s: %d anios" % (os.path.basename(CONTROL), len(c)))

    # caida brusca en la cantidad de destinos: puede ser real, pero hay que mirarla
    n = {f["anio"]: f["n_categorias"] for f in filas if f["dimension"] == "País de destino"}
    for a in sorted(n):
        vec = [n[x] for x in (a - 1, a + 1) if x in n]
        if vec and n[a] < CAIDA_DESTINOS * min(vec):
            print("  aviso: %d tiene %d destinos (vecinos: %s); ver la metodologia"
                  % (a, n[a], ", ".join(map(str, vec))))


def escribir(filas):
    filas.sort(key=lambda f: (f["dimension"] != "País de destino", f["anio"]))
    with open(SALIDA, "w", encoding="utf-8-sig", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=COLUMNAS)
        w.writeheader()
        w.writerows(filas)
    # relectura: todo numerico y sin celdas vacias
    ctl = pd.read_csv(SALIDA, encoding="utf-8-sig")
    num = [c for c in COLUMNAS if c not in ("provincia", "dimension", "top1_categoria")]
    malas = [c for c in num if not pd.api.types.is_numeric_dtype(ctl[c])]
    if malas:
        raise SystemExit("ERROR: columnas que no releen como numero: %s" % ", ".join(malas))
    if int(ctl.isna().sum().sum()):
        raise SystemExit("ERROR: el CSV escrito tiene celdas vacias.")
    return ctl


def main():
    ap = argparse.ArgumentParser(description=__doc__.strip().split("\n")[0])
    ap.add_argument("xlsb", nargs="?", help="ruta a un Datos_origen_*.xlsb")
    args = ap.parse_args()

    df, meses, malos = base_del_indec(args.xlsb)
    filas = calcular(df)
    controlar(df, meses, malos, filas)
    ctl = escribir(filas)

    print("%d filas -> %s\n" % (len(ctl), SALIDA))
    for dim in ("País de destino", "Rubro"):
        sub = ctl[ctl["dimension"] == dim]
        print("  %s" % dim)
        print("    %-5s %4s %8s %7s %6s %6s %6s  %s"
              % ("anio", "n", "IHH", "IHH*", "n_eq", "indet", "conf", "categoria principal"))
        for r in sub.itertuples(index=False):
            print("    %-5d %4d %8.0f %7.4f %6.1f %5.1f%% %5.1f%%  %s (%.1f%%)"
                  % (r.anio, r.n_categorias, r.hhi_10000, r.hhi_normalizado, r.n_equivalente,
                     r.fob_indeterminado_pct, r.fob_confidencial_pct, r.top1_categoria,
                     r.top1_share_pct))
        print()

    if INCIDENCIAS:
        print("Incidencias:")
        for m in INCIDENCIAS:
            print(" - " + m)
    else:
        print("Sin incidencias.")


if __name__ == "__main__":
    main()
```
