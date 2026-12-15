---
confidencial: true
---

# Actualización — Indicadores de gestión municipal (Salta)

Script reproducible en Python que arma las series D1.6 a D1.11 a partir de la matriz de capacidades de gestión municipal. La fuente es un relevamiento propio: **no se descarga**. Para actualizar se edita la matriz y se vuelve a correr el script.

Definiciones, incidencias y límites: `Metodologia_Gestion_Municipal_Salta.md`.

## Qué genera

- **`Gestion_Municipal_Salta_municipio_1985-2026.csv`** — tidy: `anio, cod_indec, municipio, departamento, region_pdes, metrica, valor`.
- **`Gestion_Municipal_Salta_region_1985-2026.csv`** — tidy: `anio, region_pdes, n_municipios, metrica, valor`.
- **`Gestion_Municipal_Salta_provincia_1985-2026.csv`** — tidy: `anio, n_municipios, metrica, valor`.
- **`Gestion_Municipal_Salta_instrumentos.csv`** — listado de respaldo.
- **`Síntesis de indicadores de gestión municipal.xlsx`** — los mismos datos, para lectura.

Los CSV provincial, regional y municipal los lee el tablero **Planificación y capacidades de gestión municipal** del sitio (eje Territorio, ambiente y turismo). `actualizar_todo.py` los copia a `sitio-indicadores/datos/`.

## Cada cuánto

Una vez por año, o cuando se apruebe un instrumento. En 2026 conviene seguir el Boletín Oficial todos los meses, porque la Carta Orgánica de Rivadavia Banda Norte está sancionada y falta su publicación. La lista oficial está en <https://boletinoficialsalta.gob.ar/Cartas_Organicas.php>.

## Cómo cargar una novedad

En `fuentes/2026-12 Matriz de capacidades de gestión municipal (v08).xlsx`:

| Novedad | Dónde | Qué completar |
|---|---|---|
| Plan, código u ordenanza | Hoja «Instrumentos verificados», fila nueva | Tipo, Nivel = `municipal`, Municipio, Año documental, Año aprobación, norma y Estado formal |
| Se aprueba un plan ya cargado | Misma hoja, su fila | Año aprobación, y Estado formal que empiece con `APROBADO` |
| Se verifica un PET | Misma hoja, su fila | Estado formal: reemplazar `SIN VERIFICAR…` por `técnico sin aprobación` |
| Carta Orgánica nueva | Hoja «Base municipios» | CO estado que empiece con `vigente`, CO Ley y CO Año (el de sanción). Si está sancionada sin publicar: `sancionada_sin_publicar_AAAA` y el expediente en CO Ley |
| POT provincial | Hoja «Series temporales», columna «POT provincial» | 1 desde el año de sanción |

**El script reconoce el estado por cómo empieza el texto** de «Estado formal» y «CO estado». Un tipo de código que no esté en la lista `CODIGOS` del script no se cuenta: hay que agregarlo.

Para sumar un año: cambiar `HASTA` en el script y agregar la fila del año en «Series temporales».

El índice (D1.11) no se recalcula solo. Se actualiza en la hoja «Base municipios», con las reglas de la hoja «Metodología».

## Cómo correrlo

```bash
pip install pandas openpyxl
```

El script está en `datos-drive/actualizar_gestion_municipal_salta.py` (idéntico al bloque de
abajo). Necesita en `datos-drive/fuentes/` la matriz (`… Matriz de capacidades de gestión
municipal (vXX).xlsx`) y `puente_municipios.csv`. Desde `datos-drive`:

```powershell
cd G:\Documents\CESS\Indicadores\datos-drive
python actualizar_gestion_municipal_salta.py
```

También lo corre `actualizar_todo.py` (clave `gestion_municipal`). Si faltan la matriz o el puente
en `fuentes/`, queda **pendiente** sin correr. Si se edita el script, hay que copiar el cambio en
este runbook: el orquestador avisa cuando los dos difieren.

Al terminar informa las filas de cada archivo y los valores provinciales. Con los datos del 2026-12-15:

```text
Filas: municipio 12660 | región 1688 | provincia 253 | instrumentos 70
```

Si un control falla, el script se detiene y dice cuál. **No usar los CSV de una corrida interrumpida.**

## Script completo

```python
# -*- coding: utf-8 -*-
"""Series de los indicadores de gestión municipal de Salta (D1.6 a D1.11), 1985-2026.
Lee la matriz de capacidades de gestión municipal y la tabla municipio -> región, y escribe 4 CSV y una planilla de síntesis.
Uso:  python gestion_municipal.py [carpeta]      (la carpeta tiene adentro fuentes/; por defecto, la actual)
"""
import sys
from pathlib import Path

import pandas as pd
from openpyxl import Workbook
from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
from openpyxl.utils import get_column_letter as L

DIR = Path(sys.argv[1] if len(sys.argv) > 1 else '.')
DESDE, HASTA = 1985, 2026                # HASTA: año del relevamiento
AÑOS = range(DESDE, HASTA + 1)
REGIONES = ['AMVL', 'Valle de Lerma', 'Valles Centrales', 'Valles Calchaquíes', 'Puna', 'Pre-Puna', 'Yungas', 'Chaco']
ALIAS = {'San Lorenzo (Villa S.L.)': 'San Lorenzo'}
PLANES = {'PIDUA', 'PDUA', 'PEDUA', 'PUA'}
CODIGOS = {'CPUA', 'CPUA actualizado', 'COT', 'Ord. Planeamiento Urbano', 'Código Edificación',
           'Código Urbano Ambiental y de Edificación'}
METRICAS = {                             # métrica: (código, nombre)
    'plan_urbano_aprobado': ('D1.7', 'Municipios con PIDUA / PDUA / PEDUA aprobado'),
    'codigo_vigente': ('D1.8', 'Municipios con código urbano, de ordenamiento o de edificación vigente'),
    'carta_organica_vigente': ('D1.9', 'Municipios con Carta Orgánica vigente'),
    'pet_elaborado': ('D1.10', 'Municipios con PET elaborado'),
    'pet_verificado': ('D1.10', '   de ellos, verificados con el documento'),
}


def fuente(f):
    """Describe la fuente por su tipo. Nivel 1: documento o norma; 2: sitio oficial o fuente secundaria; 3: publicación académica."""
    f = str(f)
    if f.startswith(('NotebookLM', 'agente vault')):
        return 'Documento del instrumento (fichaje propio)'
    if 'Perplexity' in f and f.startswith('BO'):
        return f.split(' + ')[0]
    if f.startswith('Mininterior'):
        return 'Ministerio del Interior (2012); norma sin cotejar con el texto'
    if f.startswith('citado'):
        return 'Citado en otros instrumentos del AMVL'
    if f.startswith('sitio Mun. Salta'):
        return 'Sitio de la Municipalidad de Salta; norma sin cotejar con el texto'
    if f.startswith('relevamiento previo'):
        return 'Fuente secundaria; norma sin cotejar con el texto'
    return f


limpio = lambda s: s.astype(str).str.split().str.join(' ')


def leer():
    xls = next((DIR / 'fuentes').glob('*atriz*gestión municipal*.xlsx'))
    b = pd.read_excel(xls, sheet_name='Base municipios')
    b['municipio'] = limpio(b['Nombre'])
    p = pd.read_csv(DIR / 'fuentes' / 'puente_municipios.csv')
    b = b.merge(p[['municipio', 'region_pdes']], on='municipio', how='left', validate='1:1')
    assert len(b) == 60 and b.region_pdes.notna().all(), 'Municipios sin región o faltantes'
    assert set(b.region_pdes) == set(REGIONES)
    i = pd.read_excel(xls, sheet_name='Instrumentos verificados')
    i['municipio'] = limpio(i['Municipio / Unidad territorial']).replace(ALIAS)
    m = i[i['Nivel'] == 'municipal']
    falta = set(m.municipio) - set(b.municipio)
    assert not falta, f'Instrumentos con municipio que no está en la hoja base: {falta}'
    s = pd.read_excel(xls, sheet_name='Series temporales').set_index('Año')
    return b, i, m, s


def años_de_alta(b, m):
    """{métrica: {municipio: primer año}}"""
    est = m['Estado formal'].astype(str).str.upper()
    firme = est.str.startswith('APROBADO') | est.str.startswith('VIGENTE')
    sin_ver = est.str.startswith('SIN VERIFICAR')
    primero = lambda d, col: d.groupby('municipio')[col].min().astype(int).to_dict()
    co = b[b['CO estado'].astype(str).str.startswith('vigente')]
    assert co['CO Año'].notna().all(), 'Carta vigente sin año'
    return {
        'plan_urbano_aprobado': primero(m[m.Tipo.isin(PLANES) & firme], 'Año aprobación'),
        'codigo_vigente': primero(m[m.Tipo.isin(CODIGOS) & firme], 'Año aprobación'),
        'carta_organica_vigente': dict(zip(co.municipio, co['CO Año'].astype(int))),
        'pet_elaborado': primero(m[m.Tipo == 'PET'], 'Año documental'),
        'pet_verificado': primero(m[(m.Tipo == 'PET') & ~sin_ver], 'Año documental'),
    }


def construir(b, alta, s):
    base = b.rename(columns={'Cod. INDEC': 'cod_indec', 'Departamento': 'departamento'})[
        ['cod_indec', 'municipio', 'departamento', 'region_pdes']].assign(habilitado_carta=(b['Habilitado CO (>10k)'] == 'SÍ').astype(int))
    assert set(alta['carta_organica_vigente']) <= set(base[base.habilitado_carta == 1].municipio), 'Carta en un municipio no habilitado'
    hab = base.groupby('region_pdes').habilitado_carta.sum()
    partes = [base.assign(anio=a, metrica=k, valor=base.municipio.map(lambda x: float(x in d and d[x] <= a)))
              for k, d in alta.items() for a in AÑOS]
    ind = base.assign(anio=HASTA, metrica='indice_capacidades', valor=pd.to_numeric(b['Índice horizonte']).values)
    mun = pd.concat(partes + [ind], ignore_index=True)[
        ['anio', 'cod_indec', 'municipio', 'departamento', 'region_pdes', 'habilitado_carta', 'metrica', 'valor']]
    conteo = mun[mun.metrica != 'indice_capacidades']; idx = mun[mun.metrica == 'indice_capacidades']

    def agregar(claves, n):
        c = conteo.groupby(['anio'] + claves + ['metrica'], as_index=False).valor.sum()
        x = idx.groupby(['anio'] + claves + ['metrica'], as_index=False).valor.mean().round(4)
        t = pd.concat([c, x], ignore_index=True)
        t.insert(len(t.columns) - 2, 'n_municipios', n(t))
        return t
    reg = agregar(['region_pdes'], lambda t: t.region_pdes.map(base.region_pdes.value_counts()))
    reg.insert(len(reg.columns) - 2, 'n_habilitados_carta', reg.region_pdes.map(hab))
    prov = agregar([], lambda t: 60)
    pot = pd.DataFrame(dict(anio=list(AÑOS), n_municipios=60, metrica='pot_provincial_vigente',
                            valor=[float(s.loc[a, 'POT provincial']) for a in AÑOS]))
    prov = pd.concat([prov, pot], ignore_index=True)
    prov.insert(len(prov.columns) - 2, 'n_habilitados_carta', int(hab.sum()))
    return (mun.sort_values(['metrica', 'anio', 'municipio']), reg.sort_values(['metrica', 'anio', 'region_pdes']),
            prov.sort_values(['metrica', 'anio']))


def listado(b, i):
    co = b[b['CO estado'].astype(str) != 'sin CO']
    cartas = pd.DataFrame(dict(tipo='Carta Orgánica', nivel='municipal', municipio=co.municipio, anio_documento=pd.NA, anio_aprobacion=co['CO Año'],
                               norma=co['CO Ley'].map(lambda x: str(x) if str(x).startswith('Expte.') else f'Ley prov. {x}'),
                               estado=co['CO estado'].str.replace('_', ' ').replace({'sancionada sin publicar 2026': 'sancionada 2026, pendiente de publicación'}), elaboracion=pd.NA,
                               fuente=co['CO Ley'].map(lambda x: 'Legislatura de Salta (expediente)' if str(x).startswith('Expte.') else 'Boletín Oficial / Digesto Jurídico de Salta'),
                               nivel_fuente=co['CO Ley'].map(lambda x: 2 if str(x).startswith('Expte.') else 1)))
    o = pd.DataFrame(dict(tipo=i['Tipo'], nivel=i['Nivel'], municipio=i.municipio, anio_documento=i['Año documental'], anio_aprobacion=i['Año aprobación'],
                          norma=i['Ordenanza/Ley/Decreto'].replace('vigente', 'sin número consignado'), estado=i['Estado formal'],
                          elaboracion=i['Elaborador / Autoría'], fuente=i['Fuente verificación'].map(fuente),
                          nivel_fuente=i['Nivel conf.']))
    t = pd.concat([cartas, o], ignore_index=True)
    t[['anio_documento', 'anio_aprobacion']] = t[['anio_documento', 'anio_aprobacion']].apply(pd.to_numeric).astype('Int64')
    t['nivel_fuente'] = pd.to_numeric(t.nivel_fuente).astype('Int64')
    t['_a'] = t.anio_aprobacion.fillna(t.anio_documento).fillna(9999)
    return t.sort_values(['tipo', '_a', 'municipio']).drop(columns='_a').reset_index(drop=True)


def verificar(mun, reg, prov):
    assert not mun.duplicated(['anio', 'municipio', 'metrica']).any()
    assert len(mun) == 60 * (len(METRICAS) * len(AÑOS) + 1)
    c = lambda t: t[t.metrica.isin(METRICAS)].groupby(['anio', 'metrica']).valor.sum()
    assert c(mun).equals(c(reg)) and c(reg).equals(c(prov)), 'Municipios, regiones y provincia no suman igual'
    piv = prov[prov.metrica.isin(METRICAS)].pivot(index='anio', columns='metrica', values='valor')
    assert (piv.diff().dropna() >= 0).all().all(), 'Una serie acumulada baja'
    assert (piv.pet_verificado <= piv.pet_elaborado).all()
    return piv


# ------------------------------------------------------------------ planilla de síntesis
AZUL = '1F4E6F'
CAB, PAR = PatternFill('solid', fgColor=AZUL), PatternFill('solid', fgColor='EEF3F7')
LIN = Border(bottom=Side(style='thin', color='C9D3DB'))


def hoja(wb, nombre, titulo, sub, cab, filas, anchos, fmt=None, congelar=None):
    ws = wb.create_sheet(nombre); ws.sheet_view.showGridLines = False
    ws['A1'] = titulo; ws['A1'].font = Font(name='Arial', size=14, bold=True, color=AZUL)
    ws['A2'] = sub; ws['A2'].font = Font(name='Arial', size=10, color='555555')
    for j, t in enumerate(cab, 1):
        c = ws.cell(4, j, t); c.font = Font(name='Arial', size=10, bold=True, color='FFFFFF'); c.fill = CAB
        c.alignment = Alignment(horizontal='left' if j == 1 else 'center', vertical='center', wrap_text=True)
    for k, f in enumerate(filas):
        for j, v in enumerate(f, 1):
            num = isinstance(v, (int, float)) and not isinstance(v, bool)
            c = ws.cell(5 + k, j, None if v is None or v is pd.NA or (isinstance(v, float) and pd.isna(v)) else v)
            c.font = Font(name='Arial', size=10, bold=j == 1); c.border = LIN
            c.alignment = Alignment(horizontal='center' if num else 'left', vertical='center', wrap_text=True)
            if num and fmt and j in fmt: c.number_format = fmt[j]
            if k % 2: c.fill = PAR
    for j, w in enumerate(anchos, 1):
        ws.column_dimensions[L(j)].width = w
    ws.row_dimensions[4].height = 32; ws.freeze_panes = congelar or 'B5'
    ws.page_setup.orientation = 'landscape'; ws.page_setup.paperSize = 9; ws.page_setup.fitToWidth = 1; ws.page_setup.fitToHeight = 0
    ws.sheet_properties.pageSetUpPr.fitToPage = True; ws.print_title_rows = '4:4'
    return ws


def planilla(b, alta, reg, prov, piv, lista, salida):
    wb = Workbook(); wb.remove(wb.active)
    hitos = [1990, 2000, 2010, 2018, HASTA]; sub = 'Monitor del PDES Salta 2050 · uso interno, confidencial'
    filas = [['D1.6', 'Plan de Ordenamiento Territorial provincial vigente (0 = no, 1 = sí)'] +
             [int(prov[(prov.metrica == 'pot_provincial_vigente') & (prov.anio == a)].valor.iloc[0]) for a in hitos] + ['—', 'Nunca se sancionó.']]
    nota = {'plan_urbano_aprobado': 'Salta y La Caldera. Otros seis municipios tienen un plan elaborado, sin aprobación.',
            'codigo_vigente': 'Salta, La Caldera, San Lorenzo, Coronel Moldes y General Güemes (sin ordenanza localizada).',
            'carta_organica_vigente': f"Solo pueden dictarla los 29 municipios de más de 10.000 habitantes: la tiene el {piv.loc[HASTA, 'carta_organica_vigente'] / 29:.0%}".replace('%', ' %') + ' de ellos.',
            'pet_elaborado': 'Todos de 2018. Ninguno tiene ordenanza de aprobación registrada.',
            'pet_verificado': 'Los otros 13 figuran en la biblioteca de la DNPET.'}
    for k, (cod, nom) in METRICAS.items():
        filas.append([cod, nom] + [int(piv.loc[a, k]) for a in hitos] + [f"{piv.loc[HASTA, k] / 60:.0%}".replace('%', ' %'), nota[k]])
    ind = prov[prov.metrica == 'indice_capacidades'].valor.iloc[0]
    filas.append(['D1.11', 'Índice de capacidades municipales (0 a 1, promedio de los 60)'] + ['s/d'] * 4 + [float(ind), '—', 'Una sola medición (2026): no tiene serie.'])
    hoja(wb, 'Síntesis', 'Indicadores de gestión municipal · Salta, 1985–2026', sub + '. Cantidad de municipios con el instrumento, acumulada a cada año.',
         ['Cód.', 'Indicador'] + hitos + ['% de los 60', 'Lectura'], [], [8, 52] + [11] * 5 + [12, 60], congelar='C5')
    ws = wb['Síntesis']
    for k, f in enumerate(filas):
        for j, v in enumerate(f, 1):
            c = ws.cell(5 + k, j, v); c.font = Font(name='Arial', size=10, bold=j in (1, 7)); c.border = LIN
            c.alignment = Alignment(horizontal='left' if j in (1, 2, 9) else 'center', vertical='center', wrap_text=True)
            if j == 7 and f[0] == 'D1.11': c.number_format = '0.00'
            if k % 2: c.fill = PAR
    r0 = 5 + len(filas) + 2
    ws.cell(r0, 1, f'Por región, {HASTA}').font = Font(name='Arial', size=12, bold=True, color=AZUL)
    cab = ['', 'Región', 'Municipios', 'D1.7', 'D1.8', 'D1.9', 'D1.10', 'D1.10 verif.', 'D1.11 (índice)', 'Habilitados a dictar Carta (D1.9)']
    for j, t in enumerate(cab, 1):
        c = ws.cell(r0 + 1, j, t); c.font = Font(name='Arial', size=10, bold=True, color='FFFFFF'); c.fill = CAB
        c.alignment = Alignment(horizontal='left' if j < 3 else 'center', vertical='center', wrap_text=True)
    u = reg[reg.anio == HASTA].pivot(index='region_pdes', columns='metrica', values='valor').loc[REGIONES]
    n = b.region_pdes.value_counts(); h = (b['Habilitado CO (>10k)'] == 'SÍ').groupby(b.region_pdes).sum()
    for k, r in enumerate(REGIONES + ['Provincia']):
        tot = r == 'Provincia'
        v = ['', r, 60 if tot else int(n[r])] + [int(u[m].sum() if tot else u.loc[r, m]) for m in METRICAS] + [float(ind if tot else u.loc[r, 'indice_capacidades'])]
        v.append(int(h.sum() if tot else h[r]))
        for j, x in enumerate(v, 1):
            c = ws.cell(r0 + 2 + k, j, x); c.font = Font(name='Arial', size=10, bold=tot); c.border = LIN
            c.alignment = Alignment(horizontal='left' if j < 3 else 'center')
            if j == 9: c.number_format = '0.00'
            if k % 2: c.fill = PAR
    # series
    cab = ['Año'] + [f'{c} · {x.strip()}' for c, x in METRICAS.values()] + ['D1.6 · POT provincial vigente']
    pot = prov[prov.metrica == 'pot_provincial_vigente'].set_index('anio').valor
    ws = hoja(wb, 'Provincia por año', 'Serie provincial', 'Cantidad de municipios con el instrumento, acumulada. D1.6: 0 = no hay, 1 = hay.', cab,
              [[a] + [int(piv.loc[a, k]) for k in METRICAS] + [int(pot[a])] for a in AÑOS], [9] + [24] * 6)
    ws.row_dimensions[4].height = 58
    filas = []
    for k, (cod, nom) in METRICAS.items():
        q = reg[reg.metrica == k].pivot(index='region_pdes', columns='anio', values='valor')
        filas += [[cod, nom.strip(), r, int(n[r])] + [int(q.loc[r, a]) for a in AÑOS] for r in REGIONES]
    hoja(wb, 'Región por año', 'Serie por región', 'Regiones del PDES 2030. Cada municipio va entero a la región donde vive la mayoría de su población.',
         ['Cód.', 'Indicador', 'Región', 'Municipios'] + list(AÑOS), [], [8, 66, 20, 11] + [6] * len(AÑOS), congelar='E5')
    ws = wb['Región por año']
    for k, f in enumerate(filas):
        for j, v in enumerate(f, 1):
            c = ws.cell(5 + k, j, v); c.font = Font(name='Arial', size=10, bold=j == 3); c.border = LIN
            c.alignment = Alignment(horizontal='left' if j < 4 else 'center', vertical='center')
            if (k // 8) % 2: c.fill = PAR
    g = lambda k, m: alta[k].get(m)
    orden = b.assign(_r=b.region_pdes.map(REGIONES.index)).sort_values(['_r', 'municipio'])
    hoja(wb, 'Municipios', 'Los 60 municipios', 'Año desde el que cuenta con cada instrumento. Vacío: sin instrumento registrado.',
         ['Municipio', 'Departamento', 'Región', 'Población 2022', 'Carta Orgánica', 'Plan urbano aprobado', 'Código vigente', 'PET', '¿PET verificado?', 'Índice 2026', 'Categoría', '¿Habilitado a dictar Carta?'],
         [[r.municipio, r.Departamento, r.region_pdes, int(r['Población 2022']), g('carta_organica_vigente', r.municipio), g('plan_urbano_aprobado', r.municipio),
           g('codigo_vigente', r.municipio), g('pet_elaborado', r.municipio),
           ('sí' if r.municipio in alta['pet_verificado'] else 'no') if r.municipio in alta['pet_elaborado'] else None,
           float(r['Índice horizonte']), r['Categoría'], 'sí' if r['Habilitado CO (>10k)'] == 'SÍ' else 'no'] for _, r in orden.iterrows()],
         [28, 26, 20, 13, 12, 14, 12, 9, 13, 11, 13, 14], fmt={4: '#,##0', 10: '0.00'})
    nom = ['Tipo', 'Alcance', 'Municipio o ámbito', 'Año del documento', 'Año de aprobación', 'Norma', 'Estado', 'Elaboración', 'Fuente', 'Nivel de fuente']
    hoja(wb, 'Instrumentos', 'Listado de instrumentos', 'Respaldo de las series. Incluye los elaborados sin aprobación y los de alcance mayor al municipal, que no se cuentan.', nom,
         [[None if pd.isna(x) else (int(x) if isinstance(x, (int, float)) else x) for x in f] for f in lista.itertuples(index=False)],
         [26, 16, 32, 12, 12, 26, 44, 36, 46, 10])
    crit = [('Qué cuenta cada serie', 'Municipios con el instrumento a ese año, no instrumentos. Es acumulada: un municipio entra en el año del primer instrumento y queda.'),
            ('D1.7 Plan urbano', 'PIDUA, PDUA, PEDUA o PUA aprobado por ordenanza. Año: el de la aprobación.'),
            ('D1.8 Código', 'Código urbano, de ordenamiento o de edificación, u ordenanza de planeamiento, aprobado o vigente.'),
            ('D1.9 Carta Orgánica', 'Primera Carta del municipio. Año: el de sanción de la ley. Las reformas no suman. Rivadavia Banda Norte, sancionada y pendiente de publicación, no se cuenta.'),
            ('D1.10 PET', 'Elaborados, tengan o no ordenanza. 9 cotejados con el documento; 13 figuran por título en la biblioteca de la DNPET.'),
            ('D1.11 Índice', 'Grado de cumplimiento según lo que le corresponde al municipio por tamaño y rol. Región y provincia: promedio simple. No suma el código de General Güemes ni los PET sin verificar.'),
            ('Cartas Orgánicas', '26, igual que la lista oficial del Boletín Oficial al 15/12/2026. Cuando se publique la de Rivadavia Banda Norte serán 27.'),
            ('A verificar: códigos', 'General Güemes (2008): vigente según ISUT-UCaSal 2022, sin ordenanza localizada.'),
            ('A verificar: planes', 'Cerrillos y La Merced (PDUA 2015): si se confirma la aprobación, D1.7 pasa de 2 a 4.'),
            ('A verificar: Salta', 'PIDUA I y II, CPUA 2009 y su actualización 2025: número y año de la ordenanza tomados de fuentes secundarias; falta cotejarlos con el texto.'),
            ('Nivel de fuente', '1: documento o norma. 2: sitio oficial o fuente secundaria. 3: publicación académica. 4: prensa.'),
            ('A verificar: PET', 'Los 13 sin documento; el más dudoso es Tartagal. La Caldera no se cuenta: solo la menciona ISUT-UCaSal.'),
            ('Detalle completo', 'Metodologia_Gestion_Municipal_Salta.md')]
    hoja(wb, 'Criterios', 'Criterios y puntos a verificar', sub, ['Tema', 'Criterio'], [list(x) for x in crit], [26, 110])
    wb.save(salida)


def main():
    b, i, m, s = leer(); alta = años_de_alta(b, m)
    mun, reg, prov = construir(b, alta, s); piv = verificar(mun, reg, prov); lista = listado(b, i)
    op = dict(index=False, encoding='utf-8-sig')
    mun.to_csv(DIR / f'Gestion_Municipal_Salta_municipio_{DESDE}-{HASTA}.csv', **op)
    reg.to_csv(DIR / f'Gestion_Municipal_Salta_region_{DESDE}-{HASTA}.csv', **op)
    prov.to_csv(DIR / f'Gestion_Municipal_Salta_provincia_{DESDE}-{HASTA}.csv', **op)
    lista.to_csv(DIR / 'Gestion_Municipal_Salta_instrumentos.csv', **op)
    planilla(b, alta, reg, prov, piv, lista, DIR / 'Síntesis de indicadores de gestión municipal.xlsx')
    print('Filas: municipio', len(mun), '| región', len(reg), '| provincia', len(prov), '| instrumentos', len(lista))
    print(piv.loc[[1990, 2000, 2010, 2018, HASTA]].astype(int).to_string())


if __name__ == '__main__':
    main()
```
