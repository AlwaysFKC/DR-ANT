"""Figura 1 de la propuesta: montaje completo con rotulos y caminos de las senales. Usa hardware/montaje_3d (vista y puntos)."""
import json
from pathlib import Path

import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt  # noqa: E402
from matplotlib.image import imread  # noqa: E402

R = Path(__file__).resolve().parents[2]
D = R / 'hardware/montaje_3d'
plt.rcParams.update({'font.family': 'Times New Roman', 'font.size': 9, 'pdf.fonttype': 42})
p = json.load(open(D / 'rotulos.json'))
im = imread(D / 'vista_montaje.png')
al, an = im.shape[:2]
ARR, ABA = 175, 20                                                        # franjas blancas para rotulos
f = plt.figure(figsize=(6.93, 6.93 * (al - 60 + ARR + ABA) / an), dpi=200)
x = f.add_axes([0, 0, 1, 1])
x.imshow(im, extent=(0, an, al, 0), interpolation='lanczos')
x.set_xlim(0, an); x.set_ylim(al - 60 + ABA, -ARR); x.axis('off')
TX, HOT, COOL, GR = '#22303C', '#C8501E', '#1F6F9C', '#5B6873'
caja = dict(fc='white', ec='none', pad=.8, alpha=.88)


def rot(t, q, xy, ha='center', va='bottom', c=TX):
    x.annotate(t, xy=p[q] if isinstance(q, str) else q, xytext=xy, ha=ha, va=va, color=c, linespacing=.95, bbox=caja,
               arrowprops=dict(arrowstyle='-', color=GR, lw=.7, shrinkA=0, shrinkB=1))


def rayo(a, b, c, ls='-', rad=0.):
    x.annotate('', xy=b, xytext=a, arrowprops=dict(arrowstyle='-|>', color=c, lw=1.5, ls=ls, shrinkA=2, shrinkB=5, mutation_scale=10, connectionstyle=f'arc3,rad={rad}'))


A, B, H, N = p['A'], p['B'], p['jaula'], p['antena']
Am = (A[0] + 100, A[1] + 20)
rayo((A[0] - 110, A[1] + 150), (H[0] - 20, H[1] - 70), HOT)
rayo((H[0], H[1] + 20), (N[0] - 25, N[1] + 12), HOT, rad=-.05)
rayo(Am, (N[0] - 25, N[1] - 8), GR, '--', -.10)
rayo((B[0] + 100, B[1] + 15), (N[0] - 22, N[1] + 30), COOL, '--')
x.text(1120, 440, 'echo', color=HOT, ha='center', bbox=caja)
x.text(1960, 75, 'direct signal', color=GR, ha='center', bbox=caja)
x.text(2230, 470, 'interference', color=COOL, ha='center', bbox=caja)
rot('Propeller in a guard,\nwired power', (335, 285), (245, 90))
rot('Laptop and camera:\nvideo source', 'portatil2', (610, -30))
rot('Router A: video\nand illuminator', A, (1120, -60))
rot('Desk fan\n(false-alarm test)', 'ventilador', (1610, -55))
rot('Reference\nantenna', 'ref', (2190, 20))
rot('DR-ANT', 'antena', (2520, 130), c=HOT)
rot('ESP32-S3\nand microphone', 'mic', (2830, 40))
rot('Laptop:\nlive display', 'portatil', (3200, 85))
rot('Router B: interferer,\nmetal screen', (B[0] - 60, B[1] + 215), (1480, 800), 'center', 'center')
rot('Phone', 'celular', (1010, 760), 'center', 'center')
rot('Splitter', 'divisor', (2440, 745), 'center', 'center')
rot('Wi-Fi\ncard', (p['wifi'][0] - 60, p['wifi'][1]), (2640, 820), 'center', 'center')
rot('Two-channel\nSDR', (p['sdr'][0] + 60, p['sdr'][1] + 40), (3080, 800), 'center', 'center')
f.savefig(R / 'proposal/figs/fig1.pdf', dpi=330)
f.savefig(R / 'proposal/figs/fig1.png', dpi=200)
