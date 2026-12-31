"""Figura 1 de la propuesta: render del montaje con el nombre de cada equipo encima o debajo, sin flechas. Usa hardware/montaje_3d.
Uso: python figura_montaje.py [prueba.png]   (con argumento usa la vista previa y solo guarda esa imagen)"""
import json
import sys
from pathlib import Path

import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt  # noqa: E402
from PIL import Image  # noqa: E402

R = Path(__file__).resolve().parents[2]
D = R / 'hardware/montaje_3d'
PRU = sys.argv[1] if len(sys.argv) > 1 else None
plt.rcParams.update({'font.family': 'Times New Roman', 'font.size': 9, 'pdf.fonttype': 42})
p = json.load(open(D / 'rotulos.json'))
AN, AL, PIE = 3400, 1000, 82                                              # PIE: franja blanca para los nombres de adelante
f = plt.figure(figsize=(6.93, 6.93 * (AL + PIE) / AN), dpi=200)
x = f.add_axes([0, 0, 1, 1])
x.imshow(Image.open(D / ('previa.png' if PRU else 'vista_montaje.png')).convert('RGB'), extent=(0, AN, AL, 0), interpolation='lanczos')
x.set_xlim(0, AN); x.set_ylim(AL + PIE, 0); x.axis('off')
for t, u, v in (('Guarded\npropeller', 303, 372), ('Laptop and\ncamera', 690, 345), ('Router A', 1126, 270), ('Desk fan', 1552, 205),
                ('Reference\nantenna', 2160, 335), ('DR-ANT', 2456, 372), ('Microphone', 2760, 372), ('Live\ndisplay', 3080, 372)):
    x.text(u, v, t, ha='center', va='bottom', color='#15191C', linespacing=.95, weight='bold' if t == 'DR-ANT' else 'normal')
for t, u in (('Phone', 1150), ('Real drone', 1440), ('Router B and screen', 1890), ('SDR, splitter, Wi-Fi card, ESP32-S3', 2830)):
    x.text(u, AL + PIE / 2 + 8, t, ha='center', va='center', color='#15191C')
if PRU:
    f.savefig(PRU, dpi=270)
else:
    f.savefig(R / 'proposal/figs/fig1.pdf', dpi=490); f.savefig(R / 'proposal/figs/fig1.png', dpi=300)
