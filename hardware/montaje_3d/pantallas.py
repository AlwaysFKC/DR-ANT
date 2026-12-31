"""Imagen de la pantalla del receptor en el render. Es ilustrativa: no es un resultado medido ni simulado. El video del otro portatil lo saca render_montaje.py de la misma escena."""
from pathlib import Path

import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import numpy as np
from scipy.ndimage import gaussian_filter

O = Path(__file__).resolve().parent / 'texturas'
O.mkdir(exist_ok=True)
plt.rcParams.update({'font.family': 'Segoe UI', 'text.color': '#22272B', 'axes.edgecolor': '#8A9298', 'axes.linewidth': .8, 'xtick.color': '#5A6268', 'ytick.color': '#5A6268', 'font.size': 9})
f = plt.figure(figsize=(8, 5), facecolor='#F1F2F3')
b = f.add_axes([0, .94, 1, .06]); b.set_facecolor('#D9DCDE'); b.set_xticks([]); b.set_yticks([]); [s.set_visible(False) for s in b.spines.values()]
b.text(.015, .5, 'DR-ANT receiver', va='center', transform=b.transAxes)
f.text(.05, .84, 'Drone', fontsize=26, weight='bold', color='#A33A1A'); f.text(.05, .77, '25° left, no radio heard', fontsize=14)
x = f.add_axes([.05, .1, .36, .58], projection='polar', facecolor='white')
t = np.linspace(0, 2 * np.pi, 361)
x.plot(t, .15 + .85 * np.cos((t - np.radians(25)) / 2) ** 6, color='#A33A1A', lw=2)
x.set_theta_zero_location('N'); x.set_yticks([.5, 1]); x.set_yticklabels([]); x.grid(color='#C9CED2', lw=.7)
y = f.add_axes([.52, .12, .43, .72])
g = np.random.default_rng(1)
T, F = np.meshgrid(np.linspace(0, 1, 300), np.linspace(-1, 1, 220))
z = np.exp(-(F / .03) ** 2)
for k in range(3):
    z += .55 * np.exp(-((F - .7 * np.sin(2 * np.pi * (2.3 * T + k / 3))) / .05) ** 2) * (.6 + .4 * np.cos(2 * np.pi * (2.3 * T + k / 3)))
z = gaussian_filter(z, 1.5) + .30 * gaussian_filter(g.standard_normal(z.shape), 1.1) + .1
y.imshow(z, aspect='auto', cmap='viridis', origin='lower', extent=(0, 100, -3, 3), vmin=-.2, vmax=1.1); y.set_xlabel('Time (ms)'); y.set_ylabel('Doppler (kHz)')
f.savefig(O / 'panel.png', dpi=150, facecolor=f.get_facecolor())
