# Actualizar — Recaudación AAEE (Convenio Multilateral) por letra de actividad · Salta

Serie **mensual desde 2021** de la recaudación del **Impuesto a las Actividades Económicas**,
régimen **Convenio Multilateral**, desglosada por **letra de rama de actividad** (nomenclador
CIIU rev.3, A–Q + "SIN CODIGO"), para la Provincia de Salta.

## Fuente
- **Dirección General de Rentas de la Provincia de Salta** — informes mensuales de recaudación en PDF.
- Portal: <https://www.dgrsalta.gov.ar/Inicio/OtrasGestiones/Estadisticas>
- El sitio es una SPA (Angular) tras el WAF Incapsula. El listado de archivos por mes se obtiene
  del backend vía API Loopback, y cada PDF se descarga del mismo backend:
  - **Manifiesto**: `GET https://api-test2.dgrsalta.gov.ar/contenidos-dinamicos-portales?filter={"where":{"descripcion":"estadisticas"}}`
    → campo `json` → `years[].items[].archivo` (p. ej. `/est_2021/Recaudacion01-2021.pdf`).
  - **Descarga**: `GET https://api-test2.dgrsalta.gov.ar/descargar-archivos/archivos/{F}`, donde
    `F = urlencode(archivo sin la barra inicial)` (todo el path como **un único segmento**; la barra
    interna viaja como `%2F`).

## Salida
`Recaudacion_AAEE_ConvenioMultilateral_Salta_por_letra_desde_2021.csv` — tidy long, una fila por
`(mes, letra)`:

| columna | descripción |
|---|---|
| `provincia` | "Salta" (constante) |
| `impuesto` | "Impuesto a las Actividades Económicas" (constante) |
| `regimen` | "Convenio Multilateral" (constante) |
| `anio`, `mes`, `periodo` | año, mes (1–12) y `YYYY-MM` |
| `letra` | letra de rama de actividad (A–Q) o `SIN CODIGO` |
| `actividad` | descripción de la rama |
| `recaudacion_ars` | recaudación en pesos argentinos **corrientes** (formato inglés: decimal con punto) |

Además, el script escribe `Metodologia_Recaudacion_AAEE_CM_Salta.md` (aplicando la skill `datasets`).

## Notas metodológicas (resumen)
- **Formato numérico**: los PDF traen configuración **latina** (`26.407.439,55`); se **unifica a
  inglés** y se convierte a numérico. Unidad: ARS corrientes (sin deflactar).
- **Selección de la tabla**: se toma sólo la sección *"Recaudación por Actividad – Convenio
  Multilateral"* (se descartan la sección Jurisdiccional A–U y la página del gráfico).
- **Desfase de rótulo**: en varios informes la tabla CM está rotulada con el **mes anterior** al
  del informe, aunque los datos corresponden al mes del informe (verificado: el valor rotulado
  "mar-26" en el informe de abril coincide con el "abr-26" del informe de mayo). Por eso el
  **período se toma del nombre de archivo** (mes del informe), no del rótulo interno. Cuando el
  informe expone dos meses, se toma el bloque del mes del informe.
- **Números partidos en dos renglones**: algunos PDF (p. ej. `*.docx.pdf`) parten montos grandes
  en dos líneas alrededor de la fila; el parser los reensambla.
- **Anomalía de fuente**: feb-2023, letra N = `677,36` (vs. ~28 M en meses contiguos). Es el valor
  **literal del PDF** (no un error de parseo); se conserva y se documenta.

## Requisitos
```bash
pip install pandas pdfplumber
```

## Uso
```bash
python actualizar_recaudacion_aaee_cm_salta.py
```
Descarga (con caché en `fuentes/dgr/`) todos los informes desde 2021, arma el CSV en la carpeta
del script y regenera la metodología. Al ejecutarse en meses futuros incorpora automáticamente
los nuevos informes del manifiesto. Termina con `Sin incidencias.` o con la lista `Incidencias:`
(rótulos de mes desfasados, informes sin bloque CM). Lo corre `actualizar_todo.py`.

- La conexión verifica el certificado del servidor (la versión anterior lo desactivaba).
- El rótulo del mes puede venir con 3 o 4 letras (`sep-26`, `sept-26`); el desfase entre rótulo
  y mes del informe se detecta comparando mes y año, no el texto.

## Script completo

```python
# -*- coding: utf-8 -*-
"""Serie mensual de recaudación del Impuesto a las Actividades Económicas (Convenio
Multilateral) por letra de rama de actividad — Provincia de Salta, desde 2021.
Fuente: informes mensuales en PDF de la DGR Salta (dgrsalta.gov.ar)."""
import sys, os, io, re, json, urllib.request, urllib.parse, datetime
sys.stdout.reconfigure(encoding='utf-8')
import pandas as pd, pdfplumber

OUT = os.path.dirname(os.path.abspath(__file__))   # carpeta del script: datos-drive/
CACHE = os.path.join(OUT, "fuentes", "dgr")
ROOT = "https://api-test2.dgrsalta.gov.ar"
MANIFEST = ROOT + '/contenidos-dinamicos-portales?filter=' + urllib.parse.quote(
    json.dumps({"where": {"descripcion": "estadisticas"}}))
DLBASE = ROOT + "/descargar-archivos/archivos/"
UA = {'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 '
                    '(KHTML, like Gecko) Chrome/124 Safari/537.36',
      'Referer': 'https://www.dgrsalta.gov.ar/'}
DESDE = 2021
CSV_NAME = "Recaudacion_AAEE_ConvenioMultilateral_Salta_por_letra_desde_2021.csv"
MET_NAME = "Metodologia_Recaudacion_AAEE_CM_Salta.md"

MES = {'ene': 1, 'feb': 2, 'mar': 3, 'abr': 4, 'may': 5, 'jun': 6,
       'jul': 7, 'ago': 8, 'sep': 9, 'set': 9, 'oct': 10, 'nov': 11, 'dic': 12}
# Nomenclador CIIU rev.3 (Convenio Multilateral) — referencia canónica letra->actividad
CM_ACT = {
    'A': 'AGRICULTURA, GANADERIA, CAZA Y SILVICULTURA', 'B': 'PESCA Y SERVICIOS CONEXOS',
    'C': 'EXPLOTACION DE MINAS Y CANTERAS', 'D': 'INDUSTRIA MANUFACTURERA',
    'E': 'ELECTRICIDAD, GAS Y AGUA', 'F': 'CONSTRUCCION',
    'G': 'COMERCIO AL POR MAYOR Y AL POR MENOR', 'H': 'SERVICIOS DE HOTELERIA Y RESTAURANTES',
    'I': 'SERVICIOS DE TRANSPORTE', 'J': 'INTERMEDIACION FINANCIERA',
    'K': 'SERVICIOS INMOBILIARIOS,EMPRESARIALES Y DE ALQUILER', 'L': 'ADMINISTRACION PUBLICA',
    'M': 'ENSEÑANZA', 'N': 'SERVICIOS SOCIALES Y DE SALUD',
    'O': 'SERVICIOS COMUNITARIOS, SOCIALES Y PERSONALES N.C.P.',
    'P': 'SERVICIOS DE HOGARES PRIVADOS QUE CONTRATAN SERVICIO DOMESTICO',
    'Q': 'SERVICIOS DE ORGANIZACIONES EXTRATERRITORIALES',
    'SIN CODIGO': 'SIN CODIGO DE ACTIVIDAD',
}
INCID = []  # incidencias para la metodología


def _get(url, timeout=120):
    return urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=timeout).read()


def manifest():
    rec = json.loads(_get(MANIFEST).decode())[0]
    data = json.loads(rec['json'])
    items = []
    for y in data.get('years', []):
        for it in y.get('items', []):
            arch = it.get('archivo') or ''
            m = re.search(r'(\d{2})-(\d{4})', arch)
            if not m:
                continue
            mes, anio = int(m.group(1)), int(m.group(2))
            if anio >= DESDE and 1 <= mes <= 12:
                items.append((anio, mes, arch))
    seen, out = set(), []
    for a, me, ar in sorted(items):
        if (a, me) in seen:
            continue
        seen.add((a, me)); out.append((a, me, ar))
    return out


def download(arch):
    os.makedirs(CACHE, exist_ok=True)
    safe = re.sub(r'[^A-Za-z0-9._-]', '_', arch.lstrip('/'))
    p = os.path.join(CACHE, safe)
    if not os.path.exists(p):
        url = DLBASE + urllib.parse.quote(arch.lstrip('/'), safe='')
        tmp = p + ".tmp"
        with open(tmp, 'wb') as f:
            f.write(_get(url))
        os.replace(tmp, p)
    return p


def _num(s):
    """Latino ('1.234.567,89') -> float. Devuelve None si no parsea."""
    s = s.strip()
    if not re.fullmatch(r'[\d.]+,\d{2}', s):
        return None
    return float(s.replace('.', '').replace(',', '.'))


def _norm(s):
    """Normaliza texto para comparar descripciones (ignora espacios/puntuación/mayúsculas)."""
    return re.sub(r'[^a-z0-9]', '', (s or '').lower())


def _parse_block(block):
    rows = {}
    L = [x.strip() for x in block.splitlines()]
    for i, line in enumerate(L):
        m = re.match(r'^(SIN\s+CODIGO.*?)\s+([\d.]+,\d{2})$', line, re.I)
        if m:
            rows['SIN CODIGO'] = ('SIN CODIGO DE ACTIVIDAD', _num(m.group(2))); continue
        m = re.match(r'^([A-Q])\s+(.+?)\s+([\d.]+,\d{2})$', line)   # letra + desc + monto
        if m:
            rows[m.group(1)] = (m.group(2).strip(), _num(m.group(3))); continue
        m = re.match(r'^([A-Q])\s+([\d.]+,\d{2})$', line)           # letra + monto (desc envuelta)
        if m:
            rows.setdefault(m.group(1), (None, _num(m.group(2)))); continue
        m = re.match(r'^([A-Q])\s+([A-Za-zÁÉÍÓÚÑ].*)$', line)       # letra + desc SIN monto (monto partido en 2 renglones)
        if m and m.group(1) not in rows:
            prev = L[i - 1] if i > 0 else ''
            nxt = L[i + 1] if i + 1 < len(L) else ''
            mp = re.match(r'^([\d.]+,\d*)$', prev)                  # parte alta (int + coma + 0/1 decimal)
            mn = re.match(r'^(\d+)$', nxt)                          # decimales restantes en el renglón siguiente
            if mp and mn:
                v = _num(mp.group(1) + mn.group(1))
                if v is not None:
                    rows[m.group(1)] = (m.group(2).strip(), v)
    return rows


def parse_cm(pdf_path, target_anio, target_mes):
    """(rows, etiqueta_mes_usada). Ubica la sección Convenio Multilateral por su encabezado;
    dentro de ella toma el bloque del mes objetivo o, si no existe (la DGR a veces rotula la
    tabla CM con un mes distinto al del informe), el último bloque, que se asigna al mes del informe."""
    with pdfplumber.open(pdf_path) as pdf:
        text = "\n".join((pg.extract_text() or "") for pg in pdf.pages)
    mh = re.search(r'por\s+Actividad[^\n]{0,4}Convenio\s+Multilateral', text, re.I)
    if not mh:
        return None
    region = text[mh.end():]
    # el mes puede venir abreviado con 3 o 4 letras ('sep-26', 'sept-26')
    headers = list(re.finditer(r'ACTIVIDAD\s+([A-Za-z]{3})[A-Za-z]?\.?[-\s]?(\d{2})', region))
    if not headers:
        return None
    blocks = []
    for j, h in enumerate(headers):
        mm = MES.get(h.group(1).lower()); yy = 2000 + int(h.group(2))
        end = headers[j + 1].start() if j + 1 < len(headers) else len(region)
        blocks.append((mm, yy, h.group(0), region[h.end():end]))
    for mm, yy, lbl, blk in blocks:
        if mm == target_mes and yy == target_anio:
            return _parse_block(blk), lbl, mm, yy
    mm, yy, lbl, blk = blocks[-1]
    return _parse_block(blk), lbl, mm, yy


def main():
    print("== manifiesto ==")
    items = manifest()
    print(f"informes {DESDE}+: {len(items)} | rango: {items[0][:2]} .. {items[-1][:2]}")

    recs, faltantes = [], []
    for anio, mes, arch in items:
        p = download(arch)
        res = parse_cm(p, anio, mes)
        if not res or not res[0]:
            faltantes.append((anio, mes, arch))
            INCID.append(f"- {anio}-{mes:02d}: no se encontró el bloque CM en `{arch}`.")
            continue
        rows, lbl, mm_lbl, yy_lbl = res
        if (mm_lbl, yy_lbl) != (mes, anio):
            INCID.append(f"- {anio}-{mes:02d}: la tabla CM del informe está rotulada '{lbl}' "
                         f"(≠ mes del informe); se asignó al mes del informe.")
        for letra, (desc, val) in rows.items():
            act = CM_ACT.get(letra) or (desc or '')   # descripción canónica por letra (dato limpio)
            if desc and letra in CM_ACT and _norm(desc) != _norm(CM_ACT[letra]):
                INCID.append(f"- {anio}-{mes:02d} letra {letra}: la descripción de fuente "
                             f"'{desc}' difiere de la canónica '{CM_ACT[letra]}' (se usa la canónica).")
            if val is None:
                INCID.append(f"- {anio}-{mes:02d} letra {letra}: monto no parseable.")
            recs.append({'provincia': 'Salta',
                         'impuesto': 'Impuesto a las Actividades Económicas',
                         'regimen': 'Convenio Multilateral',
                         'anio': anio, 'mes': mes, 'periodo': f"{anio}-{mes:02d}",
                         'letra': letra, 'actividad': act, 'recaudacion_ars': val})

    df = pd.DataFrame(recs)
    ordkey = {**{c: i for i, c in enumerate('ABCDEFGHIJKLMNOPQRSTU')}, 'SIN CODIGO': 99}
    df['_k'] = df['letra'].map(lambda x: ordkey.get(x, 98))
    df = df.sort_values(['anio', 'mes', '_k']).drop(columns='_k').reset_index(drop=True)

    os.makedirs(OUT, exist_ok=True)
    df.to_csv(os.path.join(OUT, CSV_NAME), index=False, encoding='utf-8-sig')

    # ===== control + detección de saltos de magnitud que revierten (posible mal parseo) =====
    saltos = []
    for letra, g in df.dropna(subset=['recaudacion_ars']).groupby('letra'):
        s = g.sort_values(['anio', 'mes'])['recaudacion_ars'].reset_index(drop=True)
        for i in range(1, len(s) - 1):
            a, b, c = s[i - 1], s[i], s[i + 1]
            if a > 0 and b > 0 and c > 0:
                if (b / a > 50 and c / b < 0.1) or (b / a < 0.02 and c / b > 10):
                    saltos.append((letra, i, a, b, c))
    print(f"filas: {len(df)} | meses: {df['periodo'].nunique()} | letras: {df['letra'].nunique()}")
    print(f"faltantes: {faltantes} | saltos sospechosos: {len(saltos)}")

    write_methodology(df, faltantes, saltos)
    return df


def write_methodology(df, faltantes, saltos):
    hoy = os.environ.get('DGR_FECHA', datetime.date.today().isoformat())
    mn, mx = df['periodo'].min(), df['periodo'].max()
    lines = [
        "# Metodología — Recaudación AAEE (Convenio Multilateral) por letra de actividad · Salta",
        "",
        "## Fuente",
        "- Dirección General de Rentas de la Provincia de Salta — informes mensuales de recaudación en PDF.",
        "- Portal: https://www.dgrsalta.gov.ar/Inicio/OtrasGestiones/Estadisticas",
        '- Manifiesto (API): `GET https://api-test2.dgrsalta.gov.ar/contenidos-dinamicos-portales?filter={"where":{"descripcion":"estadisticas"}}`',
        "- Descarga de cada PDF: `…/descargar-archivos/archivos/{archivo url-encoded}`.",
        f"- Fecha de extracción: {hoy}. Cobertura: {mn} a {mx} ({df['periodo'].nunique()} meses).",
        "",
        "## Alcance",
        "- Impuesto a las Actividades Económicas, **régimen Convenio Multilateral**, por **letra de rama de "
        "actividad** (nomenclador CIIU rev.3, A–Q, más 'SIN CODIGO DE ACTIVIDAD').",
        "- Se toma sólo la sección 'Recaudación por Actividad – Convenio Multilateral' (se descarta la "
        "sección Jurisdiccional A–U y la página de gráfico).",
        "- El **período se toma del nombre de archivo** del informe. La tabla CD a veces está rotulada con "
        "el mes anterior (desfase de la fuente); los datos corresponden al mes del informe (verificado).",
        "",
        "## Formato numérico (skill datasets)",
        "- Montos en **configuración latina** (miles con punto, decimal con coma; p. ej. `26.407.439,55`).",
        "- Se **unificaron a configuración inglesa** (decimal con punto, sin separador de miles) y se "
        "convirtieron a numérico. Unidad: **pesos argentinos (ARS) corrientes** (sin deflactar).",
        "- Algunos PDF parten montos grandes en dos renglones; el parser los reensambla.",
        "",
        "## Verificación de saltos de orden de magnitud",
        "- La serie **crece ~15× entre 2021 y 2025 por inflación** (crecimiento monótono real, NO error).",
        "- Se marca como sospechoso **sólo** un pico que **revierte** dentro de una misma letra "
        "(firma de un separador mal parseado).",
        f"- Picos sospechosos detectados: **{len(saltos)}**.",
    ]
    for x in saltos:
        lines.append(f"  - letra {x[0]} (idx {x[1]}): {x[2]:.2f} → {x[3]:.2f} → {x[4]:.2f}")
    if saltos:
        lines.append("  - Nota: feb-2023 letra N = 677,36 es el **valor literal del PDF** de la fuente "
                     "(anomalía de origen), no un error de parseo; se conserva.")
    lines += ["", "## Incidencias"]
    if faltantes:
        for a, m, ar in faltantes:
            lines.append(f"- Mes sin bloque CM detectado: {a}-{m:02d} (`{ar}`).")
    lines += INCID if INCID else []
    if not faltantes and not INCID:
        lines.append("- Sin incidencias detectadas.")
    lines += [
        "",
        "## Supuestos y limitaciones",
        "- Fuente primaria provincial (declaración mensual de la DGR). Montos corrientes, sin deflactar.",
        "- El nomenclador CIIU rev.3 del Convenio Multilateral difiere del esquema Jurisdiccional (A–U).",
        "- Los nombres de archivo son irregulares; se resuelven leyendo el manifiesto de la API (no se hardcodean).",
    ]
    with open(os.path.join(OUT, MET_NAME), 'w', encoding='utf-8') as f:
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
