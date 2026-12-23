# -*- coding: utf-8 -*-
"""
Transparencia municipal de Salta - RELEVAMIENTO PROPIO del CESS sobre canales oficiales.

Lee la planilla de relevamiento (una fila por municipio x criterio x fecha, cargada a mano
siguiendo las reglas de decision de la metodologia), la valida y calcula el indice.

    transparencia = promedio de 10 criterios (si = 1, parcial = 0,5, no = 0, no_verificado = 0) x 100

`no_verificado` (canal oficial existente pero ilegible en la fecha) puntua 0 como en la formula
original, pero se cuenta aparte y se informa el puntaje sobre lo verificado, para no confundir
"no publica" con "no se pudo leer".

La planilla es acumulativa: cada relevamiento agrega su bloque con otra `fecha_verificacion`.
El CSV de salida se regenera completo desde la planilla.
"""
import io
import os
import sys
import csv
import unicodedata

for _s in (sys.stdout, sys.stderr):
    if hasattr(_s, 'reconfigure'):
        _s.reconfigure(encoding='utf-8')

HERE = os.path.dirname(os.path.abspath(__file__))
PLANILLA = os.path.join(HERE, 'Relevamiento_Transparencia_Municipal_Salta_planilla.csv')
PADRON = os.path.join(HERE, 'Salta_recursos_municipios_mensual.csv')     # Contaduria: municipio -> departamento
SALIDA = os.path.join(HERE, 'Transparencia_Municipal_Salta_RelevamientoPropio.csv')

CRITERIOS = ['presupuesto_vigente', 'ejecucion_presupuestaria', 'planta_personal_sueldos',
             'compras_contrataciones', 'declaraciones_juradas', 'boletin_oficial',
             'canal_acceso_informacion', 'datos_abiertos', 'publica_adjudicaciones',
             'declara_empleados']
PUNTOS = {'si': 1.0, 'parcial': 0.5, 'no': 0.0, 'no_verificado': 0.0}
# Nombres que difieren entre la planilla y el padron de la Contaduria
ALIAS = {'SAN JOSE DE LOS CERRILLOS': 'CERRILLOS', 'SAN JOSE DE METAN': 'METAN',
         'PROFESOR SALVADOR MAZZA': 'PROF. SALVADOR MAZZA'}

NOTAS = []


def uu(s):
    return ''.join(c for c in unicodedata.normalize('NFKD', str(s or ''))
                   if not unicodedata.combining(c)).upper().strip()


def departamentos():
    if not os.path.exists(PADRON):
        NOTAS.append('no se encontro %s: departamento queda vacio.' % os.path.basename(PADRON))
        return {}
    out = {}
    with open(PADRON, encoding='utf-8-sig', newline='') as f:
        for r in csv.DictReader(f):
            out.setdefault(uu(r['municipio']), r['departamento'])
    return out


def leer_planilla():
    if not os.path.exists(PLANILLA):
        raise SystemExit('ERROR: no se encontro la planilla %s' % os.path.basename(PLANILLA))
    with open(PLANILLA, encoding='utf-8-sig', newline='') as f:
        texto = f.read()
    # Excel en español guarda los CSV separados por ';': se aceptan los dos separadores.
    cab = texto.split('\n', 1)[0]
    sep = ';' if cab.count(';') > cab.count(',') else ','
    filas = list(csv.DictReader(io.StringIO(texto, newline=''), delimiter=sep))
    errores, bloques = [], {}
    for i, r in enumerate(filas, start=2):
        clave = (r['fecha_verificacion'].strip(), r['municipio'].strip())
        b = bloques.setdefault(clave, {'sitio': '', 'nota_sitio': '', 'crit': {}})
        c = r['criterio'].strip()
        if c == '(sitio)':
            b['sitio'], b['nota_sitio'] = r['url_evidencia'].strip(), r['nota'].strip()
            continue
        v = r['valor'].strip()
        if c not in CRITERIOS:
            errores.append('fila %d: criterio desconocido %r' % (i, c))
        elif v not in PUNTOS:
            errores.append('fila %d: valor invalido %r (%s, %s)' % (i, v, clave[1], c))
        elif c in b['crit']:
            errores.append('fila %d: criterio repetido %s para %s %s' % (i, c, clave[1], clave[0]))
        else:
            if v in ('si', 'parcial') and not r['url_evidencia'].strip():
                errores.append('fila %d: %s %s es %r sin URL de evidencia' % (i, clave[1], c, v))
            if not r['nota'].strip():
                errores.append('fila %d: %s %s sin nota' % (i, clave[1], c))
            b['crit'][c] = (v, r['url_evidencia'].strip())
    for (fecha, muni), b in bloques.items():
        faltan = [c for c in CRITERIOS if c not in b['crit']]
        if faltan:
            errores.append('%s %s: faltan criterios %s' % (fecha, muni, ', '.join(faltan)))
    if errores:
        raise SystemExit('ERROR en la planilla (%d):\n  ' % len(errores) + '\n  '.join(errores[:30]))
    return bloques


def main():
    bloques = leer_planilla()
    dep = departamentos()
    filas = []
    for (fecha, muni), b in sorted(bloques.items()):
        vals = [b['crit'][c][0] for c in CRITERIOS]
        pts = sum(PUNTOS[v] for v in vals)
        n_nv = vals.count('no_verificado')
        verif = 10 - n_nv
        d = dep.get(ALIAS.get(uu(muni), uu(muni)), '')
        if not d:
            NOTAS.append('%s: sin departamento en el padron de la Contaduria.' % muni)
        fila = {
            'fecha_verificacion': fecha, 'provincia': 'Salta', 'municipio': muni, 'departamento': d,
            'sitio_oficial': b['sitio'],
            'transparencia': round(pts / 10 * 100, 1),
            'transparencia_sobre_verificado': round(pts / verif * 100, 1) if verif else '',
            'criterios_no_verificados': n_nv,
            'n_si': vals.count('si'), 'n_parcial': vals.count('parcial'), 'n_no': vals.count('no'),
        }
        for c in CRITERIOS:
            fila['crit_' + c] = b['crit'][c][0]
        for c in CRITERIOS:
            fila['crit_%s_url' % c] = b['crit'][c][1]
        filas.append(fila)

    cols = (['fecha_verificacion', 'provincia', 'municipio', 'departamento', 'sitio_oficial',
             'transparencia', 'transparencia_sobre_verificado', 'criterios_no_verificados',
             'n_si', 'n_parcial', 'n_no']
            + ['crit_' + c for c in CRITERIOS] + ['crit_%s_url' % c for c in CRITERIOS])
    with open(SALIDA, 'w', encoding='utf-8-sig', newline='') as f:
        w = csv.DictWriter(f, fieldnames=cols)
        w.writeheader()
        w.writerows(filas)

    print('escrito: %s' % SALIDA)
    for fecha in sorted({f['fecha_verificacion'] for f in filas}):
        sub = [f for f in filas if f['fecha_verificacion'] == fecha]
        prom = sum(f['transparencia'] for f in sub) / len(sub)
        print('\n  relevamiento %s: %d municipios | promedio %.1f | en cero %d | con criterios no verificados %d'
              % (fecha, len(sub), prom, sum(1 for f in sub if f['transparencia'] == 0),
                 sum(1 for f in sub if f['criterios_no_verificados'])))
        for f in sorted(sub, key=lambda x: -x['transparencia']):
            print('    %-28s %-26s %5.1f  (si %d, parcial %d, no %d, no verif. %d)'
                  % (f['municipio'], f['departamento'], f['transparencia'], f['n_si'],
                     f['n_parcial'], f['n_no'], f['criterios_no_verificados']))
        print('\n    %-28s %4s %8s %4s %8s' % ('criterio', 'si', 'parcial', 'no', 'no verif'))
        for c in CRITERIOS:
            v = [f['crit_' + c] for f in sub]
            print('    %-28s %4d %8d %4d %8d' % (c, v.count('si'), v.count('parcial'), v.count('no'),
                                               v.count('no_verificado')))
    print('\nIncidencias:')
    for n in NOTAS or ['ninguna.']:
        print('  -', n)


if __name__ == '__main__':
    main()
