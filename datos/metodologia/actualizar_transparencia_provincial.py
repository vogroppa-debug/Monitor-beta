# -*- coding: utf-8 -*-
"""
Transparencia del Gobierno provincial (Poder Ejecutivo) - RELEVAMIENTO PROPIO del CESS sobre
canales oficiales. Mismos 10 criterios y misma formula que el relevamiento municipal, para que
ambos indices sean comparables.

Lee la planilla de relevamiento (una fila por provincia x criterio x fecha, cargada a mano
siguiendo las reglas de decision de la metodologia), la valida y calcula el indice.

    transparencia = promedio de 10 criterios (si = 1, parcial = 0,5, no = 0, no_verificado = 0) x 100

`no_verificado` (canal oficial existente pero ilegible en la fecha) puntua 0, pero se cuenta
aparte y se informa el puntaje sobre lo verificado.

La planilla es acumulativa: cada relevamiento agrega su bloque con otra `fecha_verificacion`.
Para sumar provincias basta agregarlas a PROVINCIAS y cargar sus filas.
"""
import io
import os
import sys
import csv

for _s in (sys.stdout, sys.stderr):
    if hasattr(_s, 'reconfigure'):
        _s.reconfigure(encoding='utf-8')

HERE = os.path.dirname(os.path.abspath(__file__))
PLANILLA = os.path.join(HERE, 'Relevamiento_Transparencia_Provincial_planilla.csv')
SALIDA = os.path.join(HERE, 'Transparencia_Provincial_RelevamientoPropio.csv')

PROVINCIAS = ['Salta']          # provincias que debe traer cada relevamiento
PODER = 'Ejecutivo'
CRITERIOS = ['presupuesto_vigente', 'ejecucion_presupuestaria', 'planta_personal_sueldos',
             'compras_contrataciones', 'declaraciones_juradas', 'boletin_oficial',
             'canal_acceso_informacion', 'datos_abiertos', 'publica_adjudicaciones',
             'declara_empleados']
PUNTOS = {'si': 1.0, 'parcial': 0.5, 'no': 0.0, 'no_verificado': 0.0}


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
        clave = (r['fecha_verificacion'].strip(), r['provincia'].strip())
        if clave[1] not in PROVINCIAS:
            errores.append('fila %d: provincia %r no figura en PROVINCIAS' % (i, clave[1]))
            continue
        b = bloques.setdefault(clave, {'sitio': '', 'crit': {}})
        c = r['criterio'].strip()
        if c == '(sitio)':
            b['sitio'] = r['url_evidencia'].strip()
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
    for (fecha, prov), b in bloques.items():
        faltan = [c for c in CRITERIOS if c not in b['crit']]
        if faltan:
            errores.append('%s %s: faltan criterios %s' % (fecha, prov, ', '.join(faltan)))
    for fecha in sorted({k[0] for k in bloques}):
        ausentes = [p for p in PROVINCIAS if (fecha, p) not in bloques]
        if ausentes:
            errores.append('%s: faltan provincias %s' % (fecha, ', '.join(ausentes)))
    if errores:
        raise SystemExit('ERROR en la planilla (%d):\n  ' % len(errores) + '\n  '.join(errores[:30]))
    return bloques


def main():
    bloques = leer_planilla()
    filas = []
    for (fecha, prov), b in sorted(bloques.items()):
        vals = [b['crit'][c][0] for c in CRITERIOS]
        pts = sum(PUNTOS[v] for v in vals)
        n_nv = vals.count('no_verificado')
        verif = 10 - n_nv
        fila = {
            'fecha_verificacion': fecha, 'provincia': prov, 'poder': PODER, 'sitio_oficial': b['sitio'],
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

    cols = (['fecha_verificacion', 'provincia', 'poder', 'sitio_oficial',
             'transparencia', 'transparencia_sobre_verificado', 'criterios_no_verificados',
             'n_si', 'n_parcial', 'n_no']
            + ['crit_' + c for c in CRITERIOS] + ['crit_%s_url' % c for c in CRITERIOS])
    with open(SALIDA, 'w', encoding='utf-8-sig', newline='') as f:
        w = csv.DictWriter(f, fieldnames=cols)
        w.writeheader()
        w.writerows(filas)

    print('escrito: %s' % SALIDA)
    for f in filas:
        print('\n  %s | %s (%s) | transparencia %.1f | sobre verificado %s | si %d, parcial %d, no %d, no verif. %d'
              % (f['fecha_verificacion'], f['provincia'], f['poder'], f['transparencia'],
                 f['transparencia_sobre_verificado'], f['n_si'], f['n_parcial'], f['n_no'],
                 f['criterios_no_verificados']))
        for c in CRITERIOS:
            print('    %-28s %s' % (c, f['crit_' + c]))


if __name__ == '__main__':
    main()
