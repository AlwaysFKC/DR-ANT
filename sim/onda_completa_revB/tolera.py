"""Malla fina, errores de corte de varilla y FR4 distinto, con los resultados ya simulados.
  python tolera.py [carpeta_resultados]"""
import sys
from pathlib import Path

from ciclo import Brazo, Global, nota

R = Path(sys.argv[1] if len(sys.argv) > 1 else 'resultados')
LU = -.292                                       # union de los dos modelos, de ajusta.py
CASOS = {'12.0 mm malla media': ('12.0', ''), '12.0 mm malla fina': ('f12.0', ''), '11.7 mm': ('11.7', ''), '12.3 mm': ('12.3', ''), '12.4 mm': ('12.4', ''),
         '12.8 mm': ('12.8', ''), '12.0 mm, permitividad 4.1': ('e4.1', 'e4.1'), '12.0 mm, permitividad 4.7': ('e4.7', 'e4.7')}
print('caso; L nH; C pF; nota; y por frecuencia (5.18, 5.50, 5.825 GHz): estados bajo -6 dB, bajo -10 dB, haz mas debil dBi, diferencia a 90 y 180 grados dB')
for n, (a, b) in CASOS.items():
    A, B = Global(R / f'{a}_0.npz', R / f'{a}_1.npz'), Brazo(R / f'b{b}.npz', R / f'c{b}.npz')
    assert A.rec < .06 and B.rec < .02 and max(A.sv, B.sv) < 1.03, 'simulacion poco fiable: ' + n
    for l, c in ((1.8, .7), (2.2, 1.)):
        no, x = nota(A, B, l, c, LU)
        print(f'{n}; {l}; {c}; {no:.2f};', ' | '.join(' '.join(str(y.get(k, '-')) for k in ('estados', 'menos10', 'ganancia_min', 'contraste_90', 'contraste_180')) for y in x), flush=True)
