"""
Construye la base de demanda electrica de SALTA a partir de la base del
Informe de Sintesis Mensual de CAMMESA.

Descarga el ZIP oficial (acumulativo desde 2023-01), lee los .xlsx desde el ZIP
sin extraerlo y devuelve/graba tres tablas:

  agente_tarifa       mes x agente x categorias x tarifa x tipo demanda  (maxima desagregacion)
  agente_mensual      mes x agente  (+ potencias, maximo real, factor de carga)
  provincial_mensual  mes          (total provincial, pico horario, apertura por tipo de demanda)

Uso:
    python build_salta_electricidad.py [--periodo 2026-06] [--zip RUTA]
                                       [--outdir DIR] [--cachedir DIR] [--force]

    from build_salta_electricidad import build
    dfs = build()          # dict con los tres DataFrames

Requisitos: pip install requests pandas openpyxl
Fuente: https://cammesaweb.cammesa.com/informe-sintesis-mensual/
"""
import argparse
import io
import os
import re
import sys
import unicodedata
import zipfile
from datetime import date

import pandas as pd
import requests

PAGINA = 'https://cammesaweb.cammesa.com/informe-sintesis-mensual/'
ZIP_URL = ('https://microfe.cammesa.com/static-content/CammesaWeb/download-manager-files/'
           'Sintesis%20Mensual/BASE_INFORME_MENSUAL_{periodo}.zip')
UA = {'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64)'}

# actualizar_generacion_cammesa_salta.py importa sus funciones; actualizar_todo.py no lo corre
# solo. La ruta de abajo es la de la máquina original: para correrlo en otra computadora,
# pasar --outdir (y --cachedir).
RAIZ = r'S:\Mi unidad\CESS'
PROVINCIA = 'SALTA'


# --------------------------------------------------------------------------- #
# utilidades de texto
# --------------------------------------------------------------------------- #
def _norm(s):
    """minusculas, sin acentos, sin caracteres de reemplazo, espacios colapsados."""
    s = str(s).replace('\ufffd', '').replace('\n', ' ')
    s = unicodedata.normalize('NFKD', s)
    s = ''.join(c for c in s if not unicodedata.combining(c))
    return re.sub(r'\s+', ' ', s).strip().lower()


def _fix_mojibake(s):
    """Los xlsx de CAMMESA traen texto UTF-8 leido como cp1252 ('Quequ\u00c3\u00a9n')."""
    if not isinstance(s, str) or not any(ch in s for ch in 'ÃÂ'):
        return s
    try:
        return s.encode('cp1252').decode('utf-8')
    except (UnicodeEncodeError, UnicodeDecodeError):
        return s


COLS = {
    'ano': 'anio', 'anio': 'anio', 'a o': 'anio',
    'mes': 'mes',
    'agente nemo': 'agente_nemo',
    'agente descripcion': 'agente_descripcion',
    'tipo agente': 'tipo_agente',
    'region': 'region',
    'provincia': 'provincia',
    'categoria area': 'categoria_area',
    'categoria demanda': 'categoria_demanda',
    'categoria tarifa': 'categoria_tarifa',
    'tarifa': 'tarifa',
    'tipo demanda': 'tipo_demanda',
    'demanda [mwh]': 'demanda_mwh',
    'demanda media [mw]': 'demanda_media_mw',
    'potencia declarada [mw]': 'potencia_declarada_mw',
    'maximo real [mw]': 'maximo_real_mw',
    'potencia phmd [mw]': 'potencia_phmd_mw',
    'requerimiento maximo [mw] (transaccional)': 'req_max_transaccional_mw',
    'n mes': 'n_mes', 'n dia': 'n_dia', 'tipo dia': 'tipo_dia',
    'dia': 'dia', 'fecha': 'fecha', 'hora': 'hora',
}


def _rename(cols):
    out, vistos = [], {}
    for c in cols:
        n = _norm(c)
        if n.startswith('factor de carga'):
            nombre = 'factor_carga'
        else:
            nombre = COLS.get(n, re.sub(r'[^a-z0-9]+', '_', n).strip('_'))
        vistos[nombre] = vistos.get(nombre, 0) + 1
        out.append(nombre if vistos[nombre] == 1 else f'{nombre}_{vistos[nombre]}')
    return out


# --------------------------------------------------------------------------- #
# descarga
# --------------------------------------------------------------------------- #
def ultimo_periodo():
    """Ultimo BASE_INFORME_MENSUAL publicado ('YYYY-MM')."""
    try:
        html = requests.get(PAGINA, headers=UA, timeout=60).text
        per = re.findall(r'base_informe_mensual_(\d{4}-\d{2})', html, re.I)
        if per:
            return max(per)
    except requests.RequestException as e:
        print(f'  aviso: no se pudo leer la pagina de CAMMESA ({e}); pruebo por URL.')

    y, m = date.today().year, date.today().month
    for _ in range(8):
        m -= 1
        if m == 0:
            y, m = y - 1, 12
        p = f'{y}-{m:02d}'
        r = requests.get(ZIP_URL.format(periodo=p), headers={**UA, 'Range': 'bytes=0-0'},
                         timeout=60)
        if r.status_code in (200, 206):
            return p
    raise SystemExit('No se pudo determinar el ultimo periodo publicado.')


def descargar(periodo, cachedir, force=False):
    os.makedirs(cachedir, exist_ok=True)
    destino = os.path.join(cachedir, f'BASE_INFORME_MENSUAL_{periodo}.zip')
    url = ZIP_URL.format(periodo=periodo)

    with requests.get(url, headers=UA, timeout=120, stream=True) as r:
        r.raise_for_status()
        remoto = int(r.headers.get('Content-Length') or 0)
        if not force and os.path.exists(destino) and os.path.getsize(destino) == remoto:
            print(f'  cache: {destino} ({remoto/2**20:.1f} MB)')
            return destino
        print(f'  descargando {url} ({remoto/2**20:.1f} MB)...')
        with open(destino, 'wb') as fh:
            for chunk in r.iter_content(2**20):
                fh.write(chunk)
    return destino


# --------------------------------------------------------------------------- #
# lectura del ZIP
# --------------------------------------------------------------------------- #
def _miembro(zf, *tokens):
    for n in zf.namelist():
        if n.endswith('/'):
            continue
        base = _norm(os.path.basename(n))
        if base.endswith('.xlsx') and not base.startswith('~$') and all(t in base for t in tokens):
            return n
    raise SystemExit(f'No se encontro en el ZIP un .xlsx con {tokens}')


def _hoja_cruda(zf, *tokens):
    nombre = _miembro(zf, *tokens)
    return pd.read_excel(io.BytesIO(zf.read(nombre)), sheet_name=0, header=None)


def _tabla(raw, requeridos):
    """Localiza la fila de encabezado por contenido y devuelve el bloque como DataFrame."""
    req = {_norm(t) for t in requeridos}
    for i in range(min(len(raw), 200)):
        fila = {_norm(v) for v in raw.iloc[i].tolist() if pd.notna(v)}
        if req <= fila:
            df = raw.iloc[i + 1:].copy()
            df.columns = _rename(raw.iloc[i].tolist())
            df = df.loc[:, [c for c in df.columns if not c.startswith('nan')]]
            return df.dropna(how='all').reset_index(drop=True)
    raise SystemExit(f'No se encontro el encabezado con {sorted(req)}')


def _limpiar(df, texto, numeros):
    for c in texto:
        df[c] = df[c].map(_fix_mojibake).astype('string').str.strip()
    for c in numeros:
        df[c] = pd.to_numeric(df[c], errors='coerce')
    df['mes'] = pd.to_datetime(df['mes'], errors='coerce')
    df['anio'] = pd.to_numeric(df['anio'], errors='coerce').astype('Int64')
    return df[df['mes'].notna()]


# --------------------------------------------------------------------------- #
# construccion
# --------------------------------------------------------------------------- #
def build(periodo=None, zip_path=None, cachedir=None, force=False):
    if zip_path:
        periodo = periodo or (re.search(r'(\d{4}-\d{2})', os.path.basename(zip_path))
                              or re.match('', '')).group(1)
    else:
        periodo = periodo or ultimo_periodo()
        zip_path = descargar(periodo, cachedir or os.path.join(RAIZ, 'Bases_CAMMESA'), force)
    print(f'  base: BASE_INFORME_MENSUAL_{periodo}')

    with zipfile.ZipFile(zip_path) as zf:
        raw_det = _hoja_cruda(zf, 'demanda mensual')
        raw_req = _hoja_cruda(zf, 'demanda', 'req')
        raw_hor = _hoja_cruda(zf, 'horaria', 'provincia')

    # --- bloque DETALLE DEMANDA (maxima desagregacion) ---
    det = _tabla(raw_det, ['AÑO', 'MES', 'AGENTE NEMO', 'TARIFA', 'DEMANDA [MWh]'])
    det = _limpiar(det, ['agente_nemo', 'agente_descripcion', 'tipo_agente', 'region',
                         'provincia', 'categoria_area', 'categoria_demanda',
                         'categoria_tarifa', 'tarifa', 'tipo_demanda'], ['demanda_mwh'])
    agente_tarifa = det[det['provincia'].str.upper() == PROVINCIA].copy()
    agente_tarifa['periodo_base'] = periodo
    agente_tarifa = agente_tarifa.sort_values(['mes', 'agente_nemo', 'tarifa'])
    agente_tarifa = agente_tarifa.reset_index(drop=True)

    # --- requerimiento maximo por agente-mes (potencias) ---
    req = _tabla(raw_req, ['AÑO', 'MES', 'AGENTE NEMO', 'MAXIMO REAL [MW]'])
    req = _limpiar(req, ['agente_nemo', 'agente_descripcion', 'tipo_agente', 'region',
                         'provincia'],
                   ['demanda_mwh', 'demanda_media_mw', 'potencia_declarada_mw',
                    'maximo_real_mw', 'potencia_phmd_mw', 'req_max_transaccional_mw',
                    'factor_carga'])
    req = req[req['provincia'].str.upper() == PROVINCIA]

    agente_mensual = (agente_tarifa
                      .groupby(['anio', 'mes', 'agente_nemo', 'agente_descripcion',
                                'tipo_agente', 'region', 'provincia'], as_index=False,
                               observed=True)['demanda_mwh'].sum()
                      .merge(req[['mes', 'agente_nemo', 'demanda_media_mw',
                                  'potencia_declarada_mw', 'maximo_real_mw',
                                  'potencia_phmd_mw', 'req_max_transaccional_mw',
                                  'factor_carga']],
                             on=['mes', 'agente_nemo'], how='left'))
    agente_mensual['periodo_base'] = periodo
    agente_mensual = agente_mensual.sort_values(['mes', 'agente_nemo']).reset_index(drop=True)

    # --- demanda fisica provincial horaria -> mensual ---
    hor = _tabla(raw_hor, ['AÑO', 'MES', 'HORA', 'SALTA', 'TOTAL'])
    hor['mes'] = pd.to_datetime(hor['mes'], errors='coerce')
    hor['salta'] = pd.to_numeric(hor['salta'], errors='coerce')
    hor = hor[hor['mes'].notna() & hor['salta'].notna()]
    prov = hor.groupby('mes', as_index=False).agg(demanda_mwh_horaria=('salta', 'sum'),
                                                  pico_mw=('salta', 'max'),
                                                  horas=('salta', 'size'))
    idx = hor.groupby('mes')['salta'].idxmax()
    prov = prov.merge(hor.loc[idx, ['mes', 'fecha', 'hora']]
                      .rename(columns={'fecha': 'fecha_pico', 'hora': 'hora_pico'}), on='mes')

    tipos = (agente_tarifa.pivot_table(index='mes', columns='tipo_demanda',
                                       values='demanda_mwh', aggfunc='sum', observed=True)
             .reset_index())
    tipos.columns = ['mes'] + [re.sub(r'[^a-z0-9]+', '_', _norm(c)).strip('_')
                               for c in tipos.columns[1:]]

    provincial_mensual = (agente_tarifa.groupby('mes', as_index=False)['demanda_mwh'].sum()
                          .rename(columns={'demanda_mwh': 'demanda_mwh_agentes'})
                          .merge(prov, on='mes', how='outer')
                          .merge(tipos, on='mes', how='left'))
    provincial_mensual['anio'] = provincial_mensual['mes'].dt.year
    provincial_mensual['factor_carga_prov'] = (provincial_mensual['demanda_mwh_horaria']
                                               / provincial_mensual['horas']
                                               / provincial_mensual['pico_mw'])
    provincial_mensual['desvio_pct'] = ((provincial_mensual['demanda_mwh_agentes']
                                         - provincial_mensual['demanda_mwh_horaria'])
                                        / provincial_mensual['demanda_mwh_horaria'] * 100)
    provincial_mensual['periodo_base'] = periodo
    cols = ['anio', 'mes', 'demanda_mwh_agentes', 'demanda_mwh_horaria', 'desvio_pct',
            'pico_mw', 'fecha_pico', 'hora_pico', 'horas', 'factor_carga_prov']
    provincial_mensual = provincial_mensual[cols + [c for c in provincial_mensual.columns
                                                    if c not in cols]]
    provincial_mensual = provincial_mensual.sort_values('mes').reset_index(drop=True)

    _validar(agente_tarifa, agente_mensual, provincial_mensual, req)
    return {'agente_tarifa': agente_tarifa, 'agente_mensual': agente_mensual,
            'provincial_mensual': provincial_mensual}


def _validar(at, am, pm, req):
    meses = at['mes'].drop_duplicates().sort_values()
    esperados = pd.date_range(meses.min(), meses.max(), freq='MS')
    print(f'  periodo   : {meses.min():%Y-%m} a {meses.max():%Y-%m}  ({len(meses)} meses)')
    faltan = sorted(set(esperados) - set(meses))
    if faltan:
        print(f'  AVISO: faltan {len(faltan)} meses: '
              f'{", ".join(m.strftime("%Y-%m") for m in faltan[:6])}')
    print(f'  agentes   : {at["agente_nemo"].nunique()} '
          f'({", ".join(sorted(at["agente_nemo"].unique()))})')
    print(f'  filas     : agente_tarifa={len(at)}  agente_mensual={len(am)}  provincial={len(pm)}')
    print(f'  demanda    : {at["demanda_mwh"].sum():,.1f} MWh acumulados')

    tot_req = req['demanda_mwh'].sum()
    dif = abs(at['demanda_mwh'].sum() - tot_req) / tot_req * 100 if tot_req else float('nan')
    estado = 'OK' if dif < 0.1 else 'REVISAR'
    print(f'  control   : detalle vs Req Max = {dif:.4f}% de diferencia  [{estado}]')

    sin = am['maximo_real_mw'].isna().sum()
    if sin:
        print(f'  AVISO: {sin} pares mes-agente sin datos de potencia en Req Max')

    d = pm['desvio_pct'].abs()
    print(f'  cruce fisico: |detalle - horaria| medio {d.mean():.1f}% / max {d.max():.1f}% '
          '(neteo comercial vs. demanda fisica provincial)')


def main():
    ap = argparse.ArgumentParser(description=__doc__.split('\n')[1])
    ap.add_argument('--periodo', help='YYYY-MM de la base a usar (default: ultima publicada)')
    ap.add_argument('--zip', dest='zip_path', help='usar un ZIP ya descargado')
    ap.add_argument('--outdir', default=RAIZ, help='carpeta de salida de los CSV')
    ap.add_argument('--cachedir', help='carpeta donde cachear el ZIP')
    ap.add_argument('--force', action='store_true', help='re-descargar aunque este en cache')
    a = ap.parse_args()

    dfs = build(a.periodo, a.zip_path, a.cachedir, a.force)
    os.makedirs(a.outdir, exist_ok=True)
    for clave, df in dfs.items():
        ruta = os.path.join(a.outdir, f'Salta_demanda_CAMMESA_{clave}.csv')
        df.to_csv(ruta, index=False, encoding='utf-8-sig', float_format='%.3f')
        print(f'  escrito   : {ruta}  ({len(df)} filas x {len(df.columns)} col)')
    return 0


if __name__ == '__main__':
    sys.exit(main())
