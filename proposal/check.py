"""Comprueba las reglas del concurso sobre el PDF: <= 4 paginas, Times New Roman 12, costo < US$1,500 y campos llenos.
Uso: python check.py [archivo.pdf]   (sin argumento: out/DR-ANT_proposal.pdf)"""
import re
import sys
from collections import Counter
from pathlib import Path

import pymupdf

HERE = Path(__file__).resolve().parent
pdf = Path(sys.argv[1]) if len(sys.argv) > 1 else HERE / 'out' / 'DR-ANT_proposal.pdf'
doc = pymupdf.open(pdf)
fails = []

if len(doc) > 4:
    fails.append(f'{len(doc)} paginas (maximo 4)')

letters = Counter()
for page in doc:
    for block in page.get_text('dict')['blocks']:
        for line in block.get('lines', []):
            for span in line['spans']:
                letters[(span['font'].split('+')[-1], round(span['size']))] += len(span['text'].strip())
total = sum(letters.values())
main = sum(v for (f, s), v in letters.items() if 'TimesNewRoman' in f and s == 12)
print(f'Times New Roman 12: {100 * main / total:.0f}% de los caracteres (el resto: rotulos de figuras, indices y simbolos)')
if main / total < 0.9:
    fails.append('menos del 90% del texto en Times New Roman 12')

tex = (HERE / 'DR-ANT_proposal.tex').read_text(encoding='utf-8')
bom = tex[tex.index('Bill of materials'):]
bom = bom[:bom.index(r'\end{tabularx}')]
num = [int(x.replace(',', '')) for x in re.findall(r'& (?:\\textbf\{)?([\d,]+)\}?(?= &|\\\\)', bom)]
parts, tot = num[:-1], num[-1]
print(f'Materiales: suma {sum(parts)}, total escrito {tot}')
if sum(parts) != tot or tot >= 1500:
    fails.append('la suma de materiales no coincide o llega a US$1,500')

text = ''.join(p.get_text() for p in doc)
if '[IEEE number]' in text:
    fails.append('falta el numero IEEE del mentor')

print('LISTA PARA ENVIAR' if not fails else 'PENDIENTE: ' + '; '.join(fails))
sys.exit(bool(fails))
