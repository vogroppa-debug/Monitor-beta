"""Índice compuesto de conectividad (ICC) de Salta, desde los datos abiertos de ENACOM.

Genera, en la carpeta indicada con --salida (por defecto, la del script; conviene apuntar a la
carpeta `datos/` del repositorio, donde está el CSV de departamentos ya acumulado):
  ENACOM_ICC_Salta_trimestral.csv     serie provincial desde 2014-T1 (satelital dentro de «otros», peso 0)
  ENACOM_ICC_Salta_departamentos.csv  último trimestre por departamento (satelital 0,45) + total «Salta»;
                                      se ACUMULA: cada corrida agrega el trimestre nuevo sin borrar los previos.

Uso:  python actualizar_enacom_icc_salta.py --refrescar --salida RUTA/AL/REPO/datos
Metodología: Metodologia_ENACOM_ICC_Salta.md
"""
import argparse
import io
import sys
import urllib.request
from pathlib import Path

import numpy as np
import pandas as pd

BASE = "https://indicadores.enacom.gob.ar/DatosAbiertos/Internet/"
PAGINAS = {
    "vel_prov": "accesos-velocidad-rango-provincias.aspx",
    "tec_prov": "accesos-tecnologias-provincias.aspx",
    "vel_loc": "accesos-velocidad-localidades.aspx",
    "tec_loc": "accesos-tecnologias-localidades.aspx",
}

# Pesos por rango de velocidad (columnas de la tabla provincial de ENACOM). El mismo corte se aplica
# a los Mbps de la tabla por localidad (límite superior incluido en el rango).
RANGOS = [  # (columna provincial, tope en Mbps, peso)
    ("Hasta 512 kbps", 0.512, 0.00),
    ("+ 512 Kbps - 1 Mbps", 1, 0.00),
    ("+ 1 Mbps - 6 Mbps", 6, 0.25),
    ("+ 6 Mbps - 10 Mbps", 10, 0.25),
    ("+ 10 Mbps - 20 Mbps", 20, 0.60),
    ("+ 20 Mbps - 30 Mbps", 30, 0.60),
    ("+ 30 Mbps", np.inf, 1.00),
]
# Tecnología. En la tabla provincial el satelital va dentro de «Otros» (peso 0).
PESOS_TEC_PROV = {"Fibra Optica": 1.00, "Cablemodem": 0.75, "Wireless": 0.45, "ADSL": 0.15, "Otros": 0.00}
# Por localidad sí está separado: satelital 0,45 (decisión del CESS, 22/12/2026); el resto, 0.
PESOS_TEC_LOC = {"FIBRA OPTICA": 1.00, "CABLEMODEM": 0.75, "WIRELESS": 0.45, "SATELITAL": 0.45, "ADSL": 0.15}
W_VEL, W_TEC = 0.5, 0.5

errores, avisos = [], []


def control(ok, texto):
    print(f"  Control {texto}: {'OK' if ok else 'FALLA'}")
    if not ok:
        errores.append(texto)


def bajar(nombre, cache, refrescar):
    f = cache / PAGINAS[nombre].replace(".aspx", ".html")
    if refrescar or not f.exists():
        print(f"Descargando {BASE + PAGINAS[nombre]}")
        req = urllib.request.Request(BASE + PAGINAS[nombre], headers={"User-Agent": "Mozilla/5.0"})
        with urllib.request.urlopen(req, timeout=120) as r:
            f.write_bytes(r.read())
    t = pd.read_html(io.StringIO(f.read_text(encoding="utf-8")), thousands=".", decimal=",")[0]
    t.columns = [str(c).strip() for c in t.columns]
    return t[t["Provincia"].astype(str).str.strip().str.upper() == "SALTA"].copy()


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--refrescar", action="store_true", help="volver a bajar las páginas de ENACOM")
    ap.add_argument("--salida", default=str(Path(__file__).resolve().parent))
    a = ap.parse_args()
    salida = Path(a.salida)
    cache = Path(__file__).resolve().parent / "cache_enacom"   # la caché queda junto al script
    cache.mkdir(parents=True, exist_ok=True)

    vel = bajar("vel_prov", cache, a.refrescar)
    tec = bajar("tec_prov", cache, a.refrescar)
    vloc = bajar("vel_loc", cache, a.refrescar)
    tloc = bajar("tec_loc", cache, a.refrescar)

    # ---------- Serie provincial ----------
    for df in (vel, tec):
        df.rename(columns={"Año": "anio", "Trimestre": "trimestre"}, inplace=True)
    cols_v = [c for c, _, _ in RANGOS]
    faltan = [c for c in cols_v + ["Otros", "Total"] if c not in vel.columns] + \
             [c for c in list(PESOS_TEC_PROV) + ["Total"] if c not in tec.columns]
    if faltan:
        sys.exit(f"ENACOM cambió las columnas; faltan: {faltan}")
    vel["IV"] = 100 * sum(vel[c] * w for c, _, w in RANGOS) / vel["Total"]
    tec["IT"] = 100 * sum(tec[c] * w for c, w in PESOS_TEC_PROV.items()) / tec["Total"]
    s = vel[["anio", "trimestre", "Total", "IV"]].rename(columns={"Total": "accesos_vel"}).merge(
        tec[["anio", "trimestre", "Total", "IT"]].rename(columns={"Total": "accesos_tec"}),
        on=["anio", "trimestre"], how="outer").sort_values(["anio", "trimestre"])
    s["ICC"] = W_VEL * s["IV"] + W_TEC * s["IT"]
    s["periodo"] = s["anio"].astype(str) + "-T" + s["trimestre"].astype(str)
    for c in ("IV", "IT", "ICC"):
        s[c] = s[c].round(2)
    s = s[["anio", "trimestre", "periodo", "accesos_vel", "accesos_tec", "IV", "IT", "ICC"]]
    print(f"Serie provincial: {s.periodo.iloc[0]} – {s.periodo.iloc[-1]} ({len(s)} trimestres)")
    control(s[["IV", "IT"]].notna().all().all(), "velocidad y tecnología en todos los trimestres")

    # Trimestres de velocidad idénticos (ENACOM repitió 2023-T4 en 2024-T3)
    firma = vel[cols_v + ["Otros", "Total"]].astype(str).agg("|".join, axis=1)
    dup = vel.assign(f=firma)[firma.duplicated(keep=False)]
    if len(dup):
        avisos.append("trimestres de velocidad idénticos: " + ", ".join(
            f"{r.anio}-T{r.trimestre}" for r in dup.itertuples()))

    f_serie = salida / "ENACOM_ICC_Salta_trimestral.csv"
    if f_serie.exists():
        prev = pd.read_csv(f_serie, encoding="utf-8-sig")
        m = prev.merge(s, on="periodo", suffixes=("_ant", ""))
        cambio = m[(m["ICC_ant"] - m["ICC"]).abs() > 0.005]
        if len(cambio):
            avisos.append("ENACOM revisó trimestres ya publicados: " + ", ".join(cambio["periodo"]))

    # ---------- Último trimestre por departamento ----------
    # El departamento sale del nombre del partido: las filas «Otros» (accesos sin localidad, casi
    # todos satelitales) traen LinkIndec 0. El código es el de las demás localidades del partido; el
    # partido «OTROS» (sin departamento) queda como 66000.
    codigos = {}
    for df in (vloc, tloc):
        df["Partido"] = df["Partido"].astype(str).str.strip()
        cod = df["LinkIndec"].astype(str).str.zfill(8).str[:5]
        for p, c in zip(df["Partido"], cod):
            if c.startswith("66") and c != "66000":
                codigos.setdefault(p, c)
    for df in (vloc, tloc):
        df["depto_cod"] = df["Partido"].map(codigos).fillna("66000")
    sin_cod = sorted(p for p in set(vloc.Partido) | set(tloc.Partido) if p not in codigos)
    if sin_cod:
        print(f"  Partidos sin código de departamento (van como 66000): {sin_cod}")
    ult = s.iloc[-1]
    anio, trim = int(ult["anio"]), int(ult["trimestre"])
    print(f"Por localidad: se toma como {anio}-T{trim} (último trimestre de la serie provincial)")
    control(vloc["Accesos"].sum() == ult["accesos_vel"],
            f"accesos por localidad (velocidad) = total provincial ({vloc['Accesos'].sum():,} / {int(ult['accesos_vel']):,})")
    control(tloc["Accesos"].sum() == ult["accesos_tec"],
            f"accesos por localidad (tecnología) = total provincial ({tloc['Accesos'].sum():,} / {int(ult['accesos_tec']):,})")

    bins = [-np.inf] + [t for _, t, _ in RANGOS]
    vloc["peso"] = pd.cut(vloc["Velocidad"].astype(float), bins, labels=False).map(
        dict(enumerate(w for _, _, w in RANGOS)))
    tloc["tec"] = tloc["Tecnologia"].astype(str).str.strip().str.upper()
    tloc["peso"] = tloc["tec"].map(PESOS_TEC_LOC).fillna(0.0)
    tloc["peso0"] = tloc["tec"].map({**PESOS_TEC_LOC, "SATELITAL": 0.0}).fillna(0.0)

    def indice(df, col):
        return 100 * (df[col] * df["Accesos"]).sum() / df["Accesos"].sum()

    iv_loc, it0_loc = indice(vloc, "peso"), indice(tloc, "peso0")
    control(abs(iv_loc - ult["IV"]) <= 0.1, f"velocidad desde localidades = provincial ({iv_loc:.2f} / {ult['IV']:.2f})")
    control(abs(it0_loc - ult["IT"]) <= 0.1,
            f"tecnología desde localidades con satelital 0 = provincial ({it0_loc:.2f} / {ult['IT']:.2f})")
    otros_loc = tloc.loc[~tloc["tec"].isin(["FIBRA OPTICA", "CABLEMODEM", "WIRELESS", "ADSL"]), "Accesos"].sum()
    otros_prov = int(tec.iloc[-1]["Otros"]) if (int(tec.iloc[-1]["anio"]), int(tec.iloc[-1]["trimestre"])) == (anio, trim) else None
    control(otros_loc == otros_prov, f"satelital + celular + otros de localidades = «Otros» provincial ({otros_loc:,} / {otros_prov})")

    filas = []
    grupos = [("66", "Salta", vloc, tloc)] + [
        (cod, tloc.loc[tloc.depto_cod == cod, "Partido"].iloc[0] if (tloc.depto_cod == cod).any()
         else vloc.loc[vloc.depto_cod == cod, "Partido"].iloc[0],
         vloc[vloc.depto_cod == cod], tloc[tloc.depto_cod == cod])
        for cod in sorted(set(vloc.depto_cod) | set(tloc.depto_cod))]
    for cod, nombre, v, t in grupos:
        iv = indice(v, "peso") if v["Accesos"].sum() > 0 else np.nan
        it = indice(t, "peso") if t["Accesos"].sum() > 0 else np.nan
        filas.append({"anio": anio, "trimestre": trim, "depto_cod": cod, "departamento": nombre,
                      "accesos": int(t["Accesos"].sum()), "IV": round(iv, 2), "IT": round(it, 2),
                      "ICC": round(W_VEL * iv + W_TEC * it, 2)})
    dep = pd.DataFrame(filas)
    dep.loc[dep.depto_cod == "66000", "departamento"] = "Departamento no identificado"

    f_dep = salida / "ENACOM_ICC_Salta_departamentos.csv"
    if f_dep.exists():
        prev = pd.read_csv(f_dep, encoding="utf-8-sig", dtype={"depto_cod": str})
        prev = prev[~((prev.anio == anio) & (prev.trimestre == trim))]
        dep = pd.concat([prev, dep], ignore_index=True)
    dep = dep.sort_values(["anio", "trimestre", "depto_cod"])

    if errores:
        sys.exit("\nNo se escribió nada: fallaron los controles " + "; ".join(errores))
    s.to_csv(f_serie, index=False, encoding="utf-8-sig")
    dep.to_csv(f_dep, index=False, encoding="utf-8-sig")
    print(f"Escrito {f_serie.name}: {len(s)} filas")
    print(f"Escrito {f_dep.name}: {len(dep)} filas ({dep.groupby(['anio', 'trimestre']).ngroups} trimestres)")
    for x in avisos:
        print("  AVISO:", x)
    tot = dep[(dep.anio == anio) & (dep.trimestre == trim) & (dep.depto_cod == "66")].iloc[0]
    print("\n" + "=" * 62)
    print(f" ÚLTIMO TRIMESTRE: {trim}° trimestre de {anio}")
    print(f"   ICC Salta (serie histórica, satelital 0): {ult['ICC']:.2f}"
          f"  (velocidad {ult['IV']:.2f}, tecnología {ult['IT']:.2f})")
    print(f"   ICC Salta desde localidades (satelital 0,45): {tot['ICC']:.2f}"
          f"  (velocidad {tot['IV']:.2f}, tecnología {tot['IT']:.2f})")
    print("=" * 62)


if __name__ == "__main__":
    main()
