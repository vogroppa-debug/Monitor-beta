# -*- coding: utf-8 -*-
"""BCRA: préstamos al sector agropecuario en Salta (Agricultura, Ganadería, Silvicultura) -> CSV.

Fuente: Banco Central de la República Argentina, «Consultas de series estadísticas en formato TXT»:
    https://www.bcra.gob.ar/consulta-de-series-estadisticas-en-formato-txt/
  - vol3_ser.txt  «Préstamos por actividad y provincia»: código;dd/mm/aaaa;valor
                  (saldos a fin de trimestre, en miles de pesos)
  - Series_estadisticas.xlsx  diccionario de códigos (cd_serie, nombre, moneda...)

Grupos (se usan SUBTOTALES del BCRA para no contar dos veces; ver la metodología):
  Agricultura   18449  «Cultivos y servicios agrícolas»                       (= 18450..18463)
  Ganadería     18464  «Cría de animales y servicios pecuarios...»             (= 18465..18476)
  Silvicultura  18479  «Silvicultura, extracción de madera y servicios conexos»
  Total de actividades  18562                                                   (participación)
Moneda extranjera: mismo código + 117 (expresada en pesos por el BCRA).

Salida (en la carpeta del script): BCRA_Prestamos_Agro_Salta_trimestral.csv
    anio, trimestre, periodo, grupo, moneda, saldo_miles      (desde 2000)
    grupo  : Agricultura, Ganadería, Silvicultura, Agropecuario (suma de los tres), Total de actividades
    moneda : Pesos, Moneda extranjera, Total

Uso:
    python actualizar_bcra_prestamos_agro_salta.py              # usa la copia en caché si existe
    python actualizar_bcra_prestamos_agro_salta.py --refrescar  # vuelve a bajar los archivos
"""
import os
import sys
import urllib.request

import pandas as pd

OUT = os.path.dirname(os.path.abspath(__file__))        # carpeta del script: datos-drive/
CACHE = os.path.join(OUT, "cache_bcra")
BASE = "https://www.bcra.gob.ar/archivos/Pdfs/PublicacionesEstadisticas/"
ARCHIVOS = {"vol3_ser.txt": BASE + "vol3_ser.txt",
            "Series_estadisticas.xlsx": BASE + "Series_estadisticas.xlsx"}
UA = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) Chrome/124 Safari/537.36"}
ANIO_DESDE = 2000
SALIDA = "BCRA_Prestamos_Agro_Salta_trimestral.csv"
DESPLAZ_ME = 117                                         # código ME = código MN + 117

# grupo -> (código MN, texto que debe aparecer en el nombre del diccionario)
GRUPOS = {
    "Agricultura": (18449, "Cultivos y servicios agrícolas"),
    "Ganadería": (18464, "Cría de animales y servicios pecuarios"),
    "Silvicultura": (18479, "Silvicultura, extracción de madera"),
    "Total de actividades": (18562, "Total de actividades económicas"),
}
# Controles de jerarquía (código MN -> hijos MN). Se aplican igual a moneda extranjera.
CONTROL_AGRO = 18448                                    # «Agricultura, ganadería, caza y silvicultura»
JERARQUIA = {
    18448: [18449, 18464, 18477],
    18449: [18450, 18454, 18462, 18463],
    18464: [18465, 18475, 18476],
}


def _get(url):
    return urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=300).read()


def descargar(refrescar=False):
    os.makedirs(CACHE, exist_ok=True)
    rutas = {}
    for nombre, url in ARCHIVOS.items():
        path = os.path.join(CACHE, nombre)
        if refrescar or not os.path.exists(path):
            print(f"Descargando {url}")
            open(path, "wb").write(_get(url))
        else:
            print(f"Usando la copia en caché: {path}")
        rutas[nombre] = path
    return rutas


def verificar_codigos(path_dic):
    """Corta si algún código no es lo que esperamos (el BCRA renumeró o cambió la serie)."""
    d = pd.read_excel(path_dic, sheet_name=0)
    d = d.set_index(d.columns[0])
    nombre, moneda = d.columns[4], d.columns[7]          # «nombre», «moneda de denominación»
    errores = []
    for grupo, (cod, texto) in GRUPOS.items():
        for c, mon in ((cod, "nacional"), (cod + DESPLAZ_ME, "extranjera")):
            if c not in d.index:
                errores.append(f"{c} ({grupo}) no está en el diccionario")
                continue
            n, m = str(d.at[c, nombre]), str(d.at[c, moneda]).lower()
            if texto.lower() not in n.lower() or "salta" not in n.lower() or mon not in m:
                errores.append(f"{c} ({grupo}, moneda {mon}): «{n[:110]}» / {m}")
    if errores:
        sys.exit("Los códigos del BCRA no coinciden con lo esperado:\n  " + "\n  ".join(errores))
    print("  Control códigos del diccionario: OK")


def leer(path_txt):
    codigos = set()
    for cod in [g[0] for g in GRUPOS.values()] + list(JERARQUIA) + sum(JERARQUIA.values(), []):
        codigos |= {cod, cod + DESPLAZ_ME}
    d = pd.read_csv(path_txt, sep=";", header=None, names=["cod", "fecha", "valor"], dtype=str)
    d["cod"] = pd.to_numeric(d["cod"], errors="coerce")
    d = d[d["cod"].isin(codigos)].copy()
    d["fecha"] = pd.to_datetime(d["fecha"], format="%d/%m/%Y")
    d["valor"] = pd.to_numeric(d["valor"], errors="coerce")
    return d.pivot_table(index="fecha", columns="cod", values="valor", aggfunc="first").sort_index()


def main():
    rutas = descargar(refrescar="--refrescar" in sys.argv)
    verificar_codigos(rutas["Series_estadisticas.xlsx"])
    w = leer(rutas["vol3_ser.txt"])
    w = w[w.index.year >= ANIO_DESDE]
    print(f"Trimestres: {w.index.min():%m/%Y} – {w.index.max():%m/%Y} ({len(w)})")

    # Controles
    esperado = pd.date_range(w.index.min(), w.index.max(), freq="QE")
    print("  Control trimestres consecutivos: "
          + ("OK" if list(esperado) == list(w.index) else "ATENCIÓN: hay huecos o fechas raras"))
    for desp, mon in ((0, "pesos"), (DESPLAZ_ME, "moneda extranjera")):
        for padre, hijos in JERARQUIA.items():
            dif = (w[padre + desp] - w[[h + desp for h in hijos]].sum(axis=1, min_count=1)).abs()
            mal = dif[dif > 5].dropna()
            print(f"  Control {padre} = suma de {hijos} ({mon}): "
                  + ("OK" if mal.empty else f"ATENCIÓN en {len(mal)} trimestres, p. ej. {mal.index[0]:%m/%Y}"))

    filas = []
    for fecha, r in w.iterrows():
        anio, q = fecha.year, (fecha.month - 1) // 3 + 1
        base = {"anio": anio, "trimestre": q, "periodo": f"{anio}-T{q}"}
        agro = {"Pesos": 0.0, "Moneda extranjera": 0.0}
        agro_ok = True
        for grupo, (cod, _) in GRUPOS.items():
            mn, me = r.get(cod), r.get(cod + DESPLAZ_ME)
            for mon, v in (("Pesos", mn), ("Moneda extranjera", me)):
                filas.append({**base, "grupo": grupo, "moneda": mon, "saldo_miles": v})
                if grupo != "Total de actividades":
                    if pd.isna(v):
                        agro_ok = False
                    else:
                        agro[mon] += v
            tot = mn + me if pd.notna(mn) and pd.notna(me) else None
            filas.append({**base, "grupo": grupo, "moneda": "Total", "saldo_miles": tot})
        for mon, v in agro.items():
            filas.append({**base, "grupo": "Agropecuario", "moneda": mon, "saldo_miles": v if agro_ok else None})
        filas.append({**base, "grupo": "Agropecuario", "moneda": "Total",
                      "saldo_miles": sum(agro.values()) if agro_ok else None})
    df = pd.DataFrame(filas)
    df["saldo_miles"] = df["saldo_miles"].round().astype("Int64")
    vac = df[df["saldo_miles"].isna()]
    if len(vac):
        print(f"  Celdas sin dato: {len(vac)} (p. ej. {vac.iloc[0].periodo} {vac.iloc[0].grupo})")
    df.to_csv(os.path.join(OUT, SALIDA), index=False, encoding="utf-8-sig")
    print(f"Escrito {SALIDA}: {len(df)} filas")

    u = df[df.moneda == "Total"].dropna(subset=["saldo_miles"])
    ult = u.periodo.iloc[-1]
    x = u[u.periodo == ult].set_index("grupo")["saldo_miles"]
    print("\n" + "=" * 64)
    print(f" ÚLTIMO TRIMESTRE CON INFORMACIÓN: {ult}  (millones de pesos corrientes)")
    for g in ["Agricultura", "Ganadería", "Silvicultura", "Agropecuario", "Total de actividades"]:
        if g in x:
            print(f"   {g:<22}{x[g] / 1000:>14,.0f}".replace(",", "."))
    if "Agropecuario" in x and "Total de actividades" in x:
        print(f"   Participación del agro: {100 * x['Agropecuario'] / x['Total de actividades']:.1f} %"
              .replace(".", ","))
    print("=" * 64)
    return df


if __name__ == "__main__":
    main()
