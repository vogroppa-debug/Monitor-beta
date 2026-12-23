# -*- coding: utf-8 -*-
"""Baja una lista de PDFs (con cache) y busca patrones por criterio en su texto.
Uso: python buscar_en_pdfs.py <clave> <archivo_lista.json>
lista = [{"titulo":..., "url":...}, ...]. Reporta paginas, si tiene texto (o es escaneado) y hallazgos."""
import os, re, sys, json, hashlib, urllib.request
import pypdfium2 as pdfium

if hasattr(sys.stdout, 'reconfigure'):
    sys.stdout.reconfigure(encoding='utf-8')
HERE = os.path.dirname(os.path.abspath(__file__))
UA = 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 Chrome/126.0 Safari/537.36'
PAT = {
    'presupuesto': r'(?i)presupuesto\s+(general|anual|de\s+gastos)|c[aá]lculo de recursos|ordenanza\s+presupuestaria',
    'ejecucion': r'(?i)ejecuci[oó]n\s+presupuestaria|estado de ejecuci[oó]n|cuenta general del ejercicio',
    'compras': r'(?i)licitaci[oó]n|concurso de precios|contrataci[oó]n directa|adjudicaci[oó]n simple|llamado a',
    'adjudica': r'(?i)\badjudica(r|se|ndo)?\b|ADJUD[IÍ]QUESE|adjud[ií]case',
    'planta': r'(?i)planta (de )?personal|n[oó]mina de (personal|agentes)|escala salarial|cargos',
    'ddjj': r'(?i)declaraci[oó]n(es)? jurada(s)? patrimonial',
    'acceso': r'(?i)acceso a la informaci[oó]n',
}


def texto(url, carpeta):
    os.makedirs(carpeta, exist_ok=True)
    f = os.path.join(carpeta, hashlib.md5(url.encode()).hexdigest() + '.pdf')
    if not os.path.exists(f):
        data = urllib.request.urlopen(urllib.request.Request(url, headers={'User-Agent': UA}), timeout=120).read()
        open(f + '.tmp', 'wb').write(data); os.replace(f + '.tmp', f)
    pdf = pdfium.PdfDocument(f)
    return len(pdf), [re.sub(r'\s+', ' ', pdf[i].get_textpage().get_text_range()) for i in range(len(pdf))]


def main():
    clave, lista = sys.argv[1], json.load(open(sys.argv[2], encoding='utf-8'))
    carpeta = os.path.join(HERE, 'fuentes', 'pdfs', clave)
    out = []
    for it in lista:
        try:
            n, pags = texto(it['url'], carpeta)
        except Exception as e:
            print('ERROR', it['titulo'][:60], type(e).__name__, str(e)[:80]); continue
        chars = sum(len(p.strip()) for p in pags)
        hall = {}
        for k, p in PAT.items():
            hs = [(i + 1, m.start()) for i, t in enumerate(pags) for m in re.finditer(p, t)]
            if hs:
                i, s = hs[0]
                hall[k] = {'n': len(hs), 'pag': i, 'ctx': pags[i - 1][max(0, s - 140):s + 220]}
        out.append({'titulo': it['titulo'], 'url': it['url'], 'paginas': n, 'chars': chars, 'hallazgos': hall})
        print('%-58s pags %3d %s %s' % (it['titulo'][:58], n, 'ESCANEADO' if chars < 50 * n else 'texto   ',
                                       ' '.join('%s:%d' % (k, v['n']) for k, v in hall.items())))
    json.dump(out, open(os.path.join(HERE, 'pdfs_%s.json' % clave), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)


if __name__ == '__main__':
    main()
