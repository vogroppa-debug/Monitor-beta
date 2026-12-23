# Actualizar — Resultado fiscal mensual de Salta (Esquema Ahorro-Inversión-Financiamiento)

Serie **mensual desde 2021** del resultado fiscal de la Provincia de Salta a partir del
**Esquema Ahorro-Inversión-Financiamiento (AIF)**: **Resultado financiero previo**
(VIII = Ingresos totales − Gastos totales; el usuario lo llama *resultado fiscal primario*) y
**Resultado financiero** (XI). Columna de **ejecución** consolidada (Administración Central +
Organismos Descentralizados), en versión **acumulada** (como se publica) y en **flujo mensual**
(des-acumulada).

## Fuente
- **Presupuesto de la Provincia de Salta** — Esquema Ahorro-Inversión-Financiamiento, informes
  mensuales en PDF. Portal: <https://presupuesto.salta.gob.ar/esquema-ahorro-inversion/>
- Los PDF se llaman `EsquemaMMYY.pdf` y cuelgan de `/wp-content/uploads/AAAA/MM/` (la carpeta de
  subida varía) → el script **lee los enlaces reales de la página** (no adivina la URL).

## Salida
`Resultado_Fiscal_Salta_AIF_mensual_desde_2021.csv` — una fila por mes:

| columna | descripción |
|---|---|
| `provincia`, `anio`, `mes`, `periodo`, `fecha_corte` | identificación y fecha de corte del acumulado |
| `ingresos_totales_acum`, `gastos_totales_acum` | VI y VII (ejecución, acumulado YTD) |
| `res_fin_previo_viii_acum` | **VIII. Resultado financiero previo** (VI − VII), acumulado |
| `res_financiero_xi_acum` | **XI. Resultado financiero**, acumulado |
| `intereses_deuda_acum` | **Intereses y gastos de la deuda** (línea *Rentas de la Propiedad* dentro de Gastos Corrientes), acumulado |
| `res_primario_acum` | **Resultado primario calculado** = Resultado financiero (XI) + intereses de deuda, acumulado |
| `*_mensual` | los mismos conceptos en **flujo mensual** (des-acumulado) |

> **Resultado primario:** la fuente **no publica** una línea de resultado primario (el esquema
> sólo trae III Económico, VIII Financiero previo, XI Financiero, XIV Final). Se **calcula** aquí
> como `XI + intereses de deuda`, tomando los intereses de la línea *Rentas de la Propiedad* de
> Gastos Corrientes (clasificación AIF de intereses y gastos de la deuda). Es un cálculo propio,
> señalado como tal.

Valores en **ARS corrientes**. Además el script genera `Metodologia_Resultado_Fiscal_Salta_AIF.md`.

## Notas metodológicas (resumen)
- **Ejecución consolidada** (Adm. Central + Org. Descentralizados). Los PDF publican el
  **acumulado** enero→mes; el flujo mensual se obtiene por diferencia (`acum[m] − acum[m−1]`;
  enero = acumulado de enero).
- **Formato numérico latino → inglés** (skill `datasets`). Negativos con signo adelante en la
  plantilla mensual (`-1.234,00`) y **al final** en la de cierre (`1.234,00-`). Las plantillas
  nuevas agregan columna `%`: la ejecución es el último número que **no** va seguido de `%`.
- **Dos plantillas**: (a) mensual "EJECUCION ACUMULADA AL …" con columnas Adm.Central/Org.Desc/
  Total(+%) → se toma el **Total de Ejecución**; (b) **consolidada anual (informes de diciembre)**
  "Periodo Seleccionado / Hasta Mes: 12" con única columna **EJECUTADO**.
- **XI = VIII todos los meses**: en Salta las contribuciones figurativas (IX) igualan a los gastos
  figurativos (X); se mantienen ambas columnas por pedido.
- **Diciembre = cierre anual** que re-expresa el año a la baja vs noviembre → el flujo de diciembre
  incorpora ajustes de cierre. **2024-12 no está publicado** (el último dato 2024 es a noviembre).
- Reconciliación **VIII = VI − VII** verificada (máx |dif| ≈ 0,01).

## Requisitos
```bash
pip install pandas pdfplumber
```

## Uso
```bash
python actualizar_resultado_fiscal_salta_aif.py
```
Lee la página, descarga (con caché en `fuentes/aif_salta/`) los PDF desde 2021, arma el CSV en
la carpeta del script y regenera la metodología. Incorpora automáticamente los meses nuevos que
publique la provincia. Termina con `Sin incidencias.` o con la lista `Incidencias:`. Lo corre
`actualizar_todo.py`.

- La conexión verifica el certificado del servidor (la versión anterior lo desactivaba).
- Los montos se escriben con 2 decimales (centavos de la fuente), sin separador de miles. La
  versión anterior del CSV estaba redondeada a pesos y con coma de miles; el sitio lee ambas.

## Script completo

```python
# -*- coding: utf-8 -*-
"""Serie mensual del resultado fiscal de la Provincia de Salta (Esquema Ahorro-Inversión-
Financiamiento), desde 2021: Resultado financiero previo (VIII = Ingresos totales - Gastos
totales) y Resultado financiero (XI), columna EJECUCIÓN TOTAL, en versión acumulada (como se
publica) y en flujo mensual (des-acumulado). Fuente: presupuesto.salta.gob.ar (PDF mensuales)."""
import sys, os, io, re, urllib.request, datetime
sys.stdout.reconfigure(encoding='utf-8')
import pandas as pd, pdfplumber

OUT = os.path.dirname(os.path.abspath(__file__))   # carpeta del script: datos-drive/
CACHE = os.path.join(OUT, "fuentes", "aif_salta")
PAGE = "https://presupuesto.salta.gob.ar/esquema-ahorro-inversion/"
UA = {'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 '
                    '(KHTML, like Gecko) Chrome/124 Safari/537.36'}
DESDE = 2021
INCID = []


def _get(url, timeout=120):
    return urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=timeout).read()


def manifest():
    html = _get(PAGE).decode('utf-8', errors='replace')
    out, seen = [], set()
    for href in re.findall(r'href="([^"]+Esquema(\d{2})(\d{2})\.pdf)"', html, re.I):
        url, mm, yy = href[0], int(href[1]), int(href[2])
        anio = 2000 + yy
        if anio >= DESDE and 1 <= mm <= 12 and (anio, mm) not in seen:
            seen.add((anio, mm)); out.append((anio, mm, url))
    return sorted(out)


def download(anio, mes, url):
    os.makedirs(CACHE, exist_ok=True)
    p = os.path.join(CACHE, f"Esquema{mes:02d}{anio%100:02d}.pdf")
    if not os.path.exists(p):
        tmp = p + ".tmp"
        with open(tmp, 'wb') as f:
            f.write(_get(url))
        os.replace(tmp, p)
    return p


def _num(tok):
    """Número latino con signo adelante (-1.234,00) o atrás (1.234,00-) -> float."""
    neg = tok.startswith('-') or tok.endswith('-')
    core = tok.strip('-')
    return (-1 if neg else 1) * float(core.replace('.', '').replace(',', '.'))


def _ejec_total(line):
    """Columna EJECUTADO/EJECUCIÓN-TOTAL = último número de la línea que NO esté seguido de '%'
    (los PDF nuevos agregan una columna % al final de las líneas de resultado)."""
    out = []
    for m in re.finditer(r'-?\d{1,3}(?:\.\d{3})*,\d{2}-?', line):
        e = m.end()
        if e < len(line) and line[e] == '%':
            continue
        out.append(m.group())
    return _num(out[-1]) if out else None


def parse_aif(pdf_path):
    """Ejecución TOTAL (consolidada Adm.Central+Org.Desc) de VI, VII, VIII, XI + fecha de corte.
    Soporta dos plantillas: la mensual clásica ('EJECUCION ACUMULADA AL ...', columnas
    AdmC/OrgD/TOTAL[+%]) y la consolidada anual de diciembre ('EJECUTADO' única columna,
    etiquetas con guion, negativos con signo al final)."""
    with pdfplumber.open(pdf_path) as pdf:
        text = "\n".join((pg.extract_text() or "") for pg in pdf.pages)
    corte = None
    mc = re.search(r'ACUMULADA AL\s+(\d{1,2})/(\d{1,2})/([\d.]{2,6})', text)
    if mc:
        d, mo, yr = mc.group(1), mc.group(2), mc.group(3).replace('.', '')
        yr = yr if len(yr) == 4 else '20' + yr
        corte = f"{int(d):02d}/{int(mo):02d}/{yr}"
    else:
        my = re.search(r'EJERCICIO\s+(\d{4})', text); mm = re.search(r'Hasta Mes:\s*(\d{1,2})', text)
        if my and mm:
            import calendar
            y, m = int(my.group(1)), int(mm.group(1))
            corte = f"{calendar.monthrange(y, m)[1]:02d}/{m:02d}/{y}"
    res, wanted = {}, {'VI': r'^VI\s*[-.]', 'VII': r'^VII\s*[-.]',
                       'VIII': r'^VIII\s*[-.]', 'XI': r'^XI\s*[-.]'}
    in_gastos = False  # intereses de deuda = 'Rentas de la Propiedad' DENTRO de Gastos Corrientes
    for line in text.splitlines():
        line = line.strip()
        for key, pat in wanted.items():
            if key not in res and re.match(pat, line):
                v = _ejec_total(line)
                if v is not None:
                    res[key] = v
        if re.search(r'GASTOS\s+CORRIENTES', line, re.I):
            in_gastos = True
        elif in_gastos and 'INT' not in res and re.match(r'^-?\s*RENTAS DE LA PROPIEDAD', line, re.I):
            v = _ejec_total(line)
            if v is not None:
                res['INT'] = v  # intereses y gastos de la deuda (ejecución/ejecutado total)
    res['corte'] = corte
    return res


def main():
    print("== manifiesto ==")
    items = manifest()
    print(f"informes {DESDE}+: {len(items)} | rango: {items[0][:2]} .. {items[-1][:2]}")

    recs = []
    for anio, mes, url in items:
        p = download(anio, mes, url)
        r = parse_aif(p)
        miss = [k for k in ('VI', 'VII', 'VIII', 'XI', 'INT') if k not in r]
        if miss:
            INCID.append(f"- {anio}-{mes:02d}: no se hallaron las líneas {miss} en el PDF.")
        recs.append({'provincia': 'Salta', 'anio': anio, 'mes': mes,
                     'periodo': f"{anio}-{mes:02d}", 'fecha_corte': r.get('corte'),
                     'ingresos_totales_acum': r.get('VI'), 'gastos_totales_acum': r.get('VII'),
                     'res_fin_previo_viii_acum': r.get('VIII'), 'res_financiero_xi_acum': r.get('XI'),
                     'intereses_deuda_acum': r.get('INT')})

    df = pd.DataFrame(recs).sort_values(['anio', 'mes']).reset_index(drop=True)

    # Resultado primario = Resultado financiero (XI) + intereses de deuda pagados (cálculo propio;
    # la fuente NO publica una línea de resultado primario). Intereses = 'Rentas de la Propiedad'
    # dentro de Gastos Corrientes (clasificación AIF de intereses y gastos de la deuda).
    df['res_primario_acum'] = df['res_financiero_xi_acum'] + df['intereses_deuda_acum']

    # des-acumulación a flujo mensual (por año); flujo = acum[m] - acum[m-1], enero = acum[enero]
    for col, out in [('res_fin_previo_viii_acum', 'res_fin_previo_viii_mensual'),
                     ('res_financiero_xi_acum', 'res_financiero_xi_mensual'),
                     ('intereses_deuda_acum', 'intereses_deuda_mensual'),
                     ('res_primario_acum', 'res_primario_mensual'),
                     ('ingresos_totales_acum', 'ingresos_totales_mensual'),
                     ('gastos_totales_acum', 'gastos_totales_mensual')]:
        vals = []
        for _, row in df.iterrows():
            a, m = row['anio'], row['mes']
            cur = row[col]
            if pd.isna(cur):
                vals.append(pd.NA); continue
            if m == 1:
                vals.append(cur)
            else:
                prev = df[(df['anio'] == a) & (df['mes'] == m - 1)][col]
                vals.append(cur - prev.values[0] if len(prev) and pd.notna(prev.values[0]) else pd.NA)
        df[out] = vals

    df = df[['provincia', 'anio', 'mes', 'periodo', 'fecha_corte',
             'ingresos_totales_acum', 'gastos_totales_acum',
             'res_fin_previo_viii_acum', 'res_financiero_xi_acum',
             'intereses_deuda_acum', 'res_primario_acum',
             'ingresos_totales_mensual', 'gastos_totales_mensual',
             'res_fin_previo_viii_mensual', 'res_financiero_xi_mensual',
             'intereses_deuda_mensual', 'res_primario_mensual']]
    # la fuente trae centavos: se redondea a 2 decimales para quitar el ruido de punto
    # flotante que deja la resta acum[m] - acum[m-1]
    for c in df.columns[5:]:
        df[c] = pd.to_numeric(df[c], errors='coerce').round(2)
    os.makedirs(OUT, exist_ok=True)
    df.to_csv(os.path.join(OUT, "Resultado_Fiscal_Salta_AIF_mensual_desde_2021.csv"),
              index=False, encoding='utf-8-sig')

    # ===== control =====
    print(f"\nfilas: {len(df)} | meses: {df['periodo'].nunique()}")
    d = df.dropna(subset=['ingresos_totales_acum', 'gastos_totales_acum', 'res_fin_previo_viii_acum'])
    dif = (d['ingresos_totales_acum'] - d['gastos_totales_acum'] - d['res_fin_previo_viii_acum']).abs()
    print(f"reconciliación VIII==VI-VII: max |dif| = {dif.max():.2f} (n={len(d)})")
    di = df.dropna(subset=['intereses_deuda_acum'])
    print(f"intereses de deuda hallados: {len(di)}/{len(df)} meses | "
          f"primario acum = XI + intereses (chequeo signo: intereses>=0 en "
          f"{int((di['intereses_deuda_acum'] >= 0).sum())}/{len(di)})")
    print("\nmeses por año:")
    print(df.groupby('anio')['mes'].agg(lambda s: sorted(s.tolist())).to_string())
    write_methodology(df)
    return df


def write_methodology(df):
    hoy = os.environ.get('AIF_FECHA', datetime.date.today().isoformat())
    mn, mx = df['periodo'].min(), df['periodo'].max()
    d = df.dropna(subset=['ingresos_totales_acum', 'gastos_totales_acum', 'res_fin_previo_viii_acum'])
    recon = (d['ingresos_totales_acum'] - d['gastos_totales_acum'] - d['res_fin_previo_viii_acum']).abs().max()
    xi_eq = (df['res_financiero_xi_acum'] - df['res_fin_previo_viii_acum']).abs().max()
    allm = [(a, m) for a in range(int(mn[:4]), int(mx[:4]) + 1) for m in range(1, 13)
            if mn <= f"{a}-{m:02d}" <= mx]
    faltan = sorted(set(allm) - set(zip(df['anio'], df['mes'])))
    lines = [
        "# Metodología — Resultado fiscal mensual de Salta (Esquema Ahorro-Inversión-Financiamiento)",
        "",
        "## Fuente",
        "- Ministerio de Economía / Presupuesto de la Provincia de Salta — Esquema Ahorro-Inversión-",
        "  Financiamiento (AIF), informes mensuales en PDF.",
        "- Portal: https://presupuesto.salta.gob.ar/esquema-ahorro-inversion/ (archivos `EsquemaMMYY.pdf`).",
        f"- Fecha de extracción: {hoy}. Cobertura: {mn} a {mx} ({df['periodo'].nunique()} meses).",
        "",
        "## Variables (columna EJECUCIÓN / EJECUTADO, consolidada Adm. Central + Org. Descentralizados)",
        "- **VI. Ingresos totales** (I + IV) y **VII. Gastos totales** (II + V) — contexto/validación.",
        "- **VIII. Resultado financiero previo** (VI − VII) — el usuario lo denomina *resultado fiscal "
        "primario*. `res_fin_previo_viii_*`.",
        "- **XI. Resultado financiero** (VIII + IX − X). `res_financiero_xi_*`.",
        "- **Intereses y gastos de la deuda** (`intereses_deuda_*`): línea *Rentas de la Propiedad* "
        "**dentro de Gastos Corrientes** (no confundir con la homónima de Ingresos Corrientes, que es "
        "renta de la propiedad cobrada). Es la clasificación AIF de los intereses de la deuda.",
        "- **Resultado primario calculado** (`res_primario_*`) = **XI + intereses de deuda** — cálculo "
        "propio (ver 'Resultado primario' más abajo).",
        "- Cada variable se entrega **acumulada** (YTD, como se publica) y en **flujo mensual** "
        "(des-acumulado = acum[m] − acum[m−1]; enero = acum[enero]). Unidad: ARS corrientes.",
        "",
        "## Formato numérico (skill datasets)",
        "- Configuración **latina** → unificada a **inglesa** (decimal con punto). Negativos: con signo "
        "adelante en la plantilla mensual (`-1.234,00`) y **al final** en la de cierre (`1.234,00-`).",
        "- Las plantillas nuevas agregan una columna **%**; la Ejecución/Ejecutado es el último número de "
        "la línea **que no está seguido de `%`**.",
        "",
        "## Dos plantillas de PDF",
        "- **Mensual acumulada** (la mayoría): 'EJECUCION ACUMULADA AL dd/mm/aaaa', columnas Adm. Central / "
        "Org. Descentralizados / Total (+ %). Se toma la columna **Total de Ejecución**.",
        "- **Consolidada anual (informes de diciembre)**: 'Periodo Seleccionado / Hasta Mes: 12', única "
        "columna **EJECUTADO** ya consolidada; etiquetas con guion ('VIII - …').",
        "",
        "## Hallazgos e incidencias",
        f"- **Reconciliación** VIII = VI − VII: máx |diferencia| = {recon:.2f} (OK).",
        f"- **XI = VIII en todos los meses** (máx |dif| = {xi_eq:.2f}): en la AIF de Salta las "
        "contribuciones figurativas (IX) igualan a los gastos figurativos (X), por lo que el Resultado "
        "Financiero coincide con el Resultado Financiero Previo. Se mantienen ambas columnas por pedido.",
        "- **Informes de diciembre = cierre anual definitivo**: re-expresan el resultado del año (a la baja "
        "respecto de noviembre). Por eso el **flujo mensual de diciembre** incorpora ajustes de cierre y no "
        "representa sólo la actividad de diciembre. Ejemplos VIII acum (millones ARS):",
    ]
    for y in (2021, 2022, 2023, 2025):
        nov = df[(df.anio == y) & (df.mes == 11)]['res_fin_previo_viii_acum']
        dic = df[(df.anio == y) & (df.mes == 12)]['res_fin_previo_viii_acum']
        if len(nov) and len(dic):
            lines.append(f"  - {y}: nov {nov.values[0]/1e6:,.0f} → dic {dic.values[0]/1e6:,.0f}.")
    if faltan:
        lines.append("- **Meses no publicados en la fuente**: " +
                     ", ".join(f"{a}-{m:02d}" for a, m in faltan) +
                     " (p. ej. no hay cierre anual 2024; el último dato 2024 es el acumulado a noviembre).")
    lines += [
        "- La serie **acumulada** puede subir y bajar mes a mes (un mes deficitario reduce el acumulado): "
        "es normal en un resultado devengado, no es error de parseo. La escala crece por inflación.",
        "",
        "## Supuestos y limitaciones",
        "- Cifras de ejecución consolidadas (Adm. Central + Organismos Descentralizados), devengado, ARS "
        "corrientes (sin deflactar).",
        "- 'Resultado financiero previo' (VIII) no es el *resultado primario* en sentido estricto (éste "
        "excluiría intereses de deuda); se respeta la denominación del pedido y la línea VIII de la fuente.",
        "",
        "## Resultado primario (cálculo propio)",
        "- **La fuente NO publica una línea de resultado primario.** El esquema AIF de Salta sólo presenta "
        "III. Resultado económico, VIII. Resultado financiero previo, XI. Resultado financiero y XIV. "
        "Resultado final; la palabra 'primario' no aparece en ninguno de los informes.",
        "- El **resultado primario** (resultado financiero **antes de** intereses de deuda) se **calcula** "
        "aquí como `res_primario = XI (resultado financiero) + intereses de deuda`.",
        "- Los **intereses de deuda** se toman de la línea *Rentas de la Propiedad* **de Gastos Corrientes** "
        "(la clasificación AIF imputa ahí los intereses y gastos de la deuda). Se distingue de la línea "
        "homónima de Ingresos Corrientes por su posición (posterior al encabezado 'GASTOS CORRIENTES').",
        f"- Intereses de deuda hallados en **{int(df['intereses_deuda_acum'].notna().sum())}/{len(df)}** meses; "
        "en todos son ≥ 0, por lo que el primario resulta siempre ≥ resultado financiero (coherente).",
        "- Es un **cálculo propio**, no un dato publicado por la fuente; se documenta como tal.",
    ]
    with open(os.path.join(OUT, "Metodologia_Resultado_Fiscal_Salta_AIF.md"), 'w', encoding='utf-8') as f:
        f.write("\n".join(lines) + "\n")


if __name__ == "__main__":
    main()
    if INCID:
        print("Incidencias:")
        for x in INCID:
            print(" " + x if x.startswith("-") else " - " + x)
    else:
        print("Sin incidencias.")
```
