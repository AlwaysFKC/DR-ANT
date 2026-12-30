"""Figures for the 4-page proposal (proposal/figs/fig1.png, fig2.png)."""
from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.patches import Rectangle, Circle, RegularPolygon, FancyArrowPatch

sys.path.insert(0, str(Path(__file__).parent))
import isac_scene as sc  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / 'archivo' / 'v0.2_2.4GHz' / 'proposal' / 'figs'   # v0.2 (2.4 GHz); las figuras vigentes: sim/final_5g5/figuras_propuesta.py
OUT.mkdir(parents=True, exist_ok=True)
plt.rcParams.update({'font.family': 'serif', 'font.serif': ['Times New Roman', 'DejaVu Serif'],
                     'font.size': 8, 'axes.titlesize': 8, 'legend.fontsize': 6.5})


def closed(phi_deg, g):
    return np.deg2rad(np.append(phi_deg, phi_deg[0] + 360)), np.append(g, g[0])


def fig1(ant, book):
    fig = plt.figure(figsize=(7.0, 2.6))
    # (a) geometry sketch
    ax = fig.add_axes([0.0, 0.05, 0.36, 0.86])
    ax.set_aspect('equal')
    ax.axis('off')
    # side view
    ax.add_patch(Rectangle((-61, -1.6), 122, 1.6, color='#b87333'))
    ax.add_patch(Rectangle((-61, -31), 1.2, 30, color='#b87333'))
    ax.add_patch(Rectangle((59.8, -31), 1.2, 30, color='#b87333'))
    for x, c in ((-30.7, '0.35'), (0, 'k'), (30.7, '0.35'), (-15.3, '0.6'), (15.3, '0.6')):
        ax.add_patch(Rectangle((x - 1, 0), 2, 28.8, color=c))
    ax.annotate('', xy=(-30.7, 34), xytext=(0, 34), arrowprops=dict(arrowstyle='<->', lw=0.6))
    ax.text(-15, 36, '30.7', ha='center')
    ax.annotate('', xy=(36, 0), xytext=(36, 28.8), arrowprops=dict(arrowstyle='<->', lw=0.6))
    ax.text(38, 13, '28.8', ha='left')
    ax.annotate('', xy=(66, -1.6), xytext=(66, -31), arrowprops=dict(arrowstyle='<->', lw=0.6))
    ax.text(68, -18, 'skirt\n30.7', ha='left')
    ax.text(0, -40, 'ground disk \u00d8122.8 mm (FR4 + Cu)', ha='center')
    ax.text(3, 21, 'fed', ha='left', fontsize=6.5)
    # top view
    cx, cy = 0, 78
    ax.add_patch(Circle((cx, cy), 30, fill=False, lw=0.8, color='#b87333'))
    for k in range(6):
        a = np.deg2rad(60 * k)
        x, y = cx + 15 * np.cos(a), cy + 15 * np.sin(a)
        ax.add_patch(Circle((x, y), 1.6, color='0.35'))
        ax.text(cx + 21 * np.cos(a), cy + 21 * np.sin(a), f'{k+1}', ha='center', va='center', fontsize=6)
    ax.add_patch(Circle((cx, cy), 1.8, color='k'))
    ax.text(cx + 36, cy + 10, 'top view (scaled 1:2)\neach parasitic: SP4T to\nshort | 4.7 nH | 1.0 pF | off', fontsize=6.5, va='center')
    ax.set_xlim(-70, 110)
    ax.set_ylim(-45, 112)
    ax.set_title('(a) 7-element ESPAR, mm', fontsize=8)

    # (b) six beams + omni
    ax2 = fig.add_axes([0.39, 0.10, 0.24, 0.72], projection='polar')
    for b in [b for b in book if b['null'] is None and b['beam'] % 60 == 0]:
        k = ant.index(b['config'])
        g = 20 * np.log10(np.abs(ant.g[k]))
        th, gg = closed(np.arange(0, 360, 5.0), np.maximum(g, -25))
        ax2.plot(th, gg, lw=0.9)
    k0 = ant.index([3] * 6)
    th, gg = closed(np.arange(0, 360, 5.0), 20 * np.log10(np.abs(ant.g[k0])))
    ax2.plot(th, gg, 'k--', lw=0.8, label='all off')
    ax2.set_rlim(-25, 8)
    ax2.set_rticks([-20, -10, 0])
    ax2.set_thetagrids([0, 90, 180, 270])
    ax2.set_rlabel_position(100)
    ax2.legend(loc='upper left', bbox_to_anchor=(-0.36, 1.14))
    ax2.set_title('(b) six beams, gain (dBi)', fontsize=8, pad=14)

    # (c) beam 0, null 120 across the band
    d = np.load(sc.OUT / 'espar_design.npz')
    ax3 = fig.add_axes([0.715, 0.10, 0.24, 0.72], projection='polar')
    ex = max((b for b in book if b['beam'] == 0 and b['null'] == 120), key=lambda b: b['contrast_band_min'])
    for fi, ls in ((0, '-'), (1, '--'), (2, ':')):
        a = sc.Antenna(fi=fi)
        k = a.index(ex['config'])
        g = 20 * np.log10(np.maximum(np.abs(a.g[k]), 1e-4))
        th, gg = closed(np.arange(0, 360, 5.0), np.maximum(g, -25))
        ax3.plot(th, gg, ls, lw=0.9, label=f'{a.f/1e9:.3f} GHz')
    ax3.plot([np.deg2rad(120)] * 2, [-25, 8], 'r', lw=0.6)
    ax3.set_rlim(-25, 8)
    ax3.set_rticks([-20, -10, 0])
    ax3.set_thetagrids([0, 90, 180, 270])
    ax3.set_rlabel_position(100)
    ax3.legend(loc='upper left', bbox_to_anchor=(-0.40, 1.18))
    ax3.set_title('(c) beam 0\u00b0 / null 120\u00b0', fontsize=8, pad=14)
    fig.savefig(OUT / 'fig1.png', dpi=300)


def fig2(ant):
    sir, sens = sc.pareto(ant)
    ok = ant.ok
    fr = sc.front(sir, sens, ok)
    k_omni = ant.index([3] * 6)
    k_comm, k_sens = fr[0], fr[-1]
    fig = plt.figure(figsize=(7.0, 2.3))
    # (a) setup
    ax = fig.add_axes([0.0, 0.08, 0.27, 0.84])
    ax.set_aspect('equal')
    x0, x1, y0, y1 = sc.ROOM
    ax.add_patch(Rectangle((x0, y0), x1 - x0, y1 - y0, fill=False, lw=0.8))
    ax.plot(0, 0, 'k^', ms=6)
    ax.text(0.15, -0.45, 'DR-ANT', fontsize=6.5)
    ax.plot(*sc.TXA, 'bs', ms=5)
    ax.text(sc.TXA[0] - 0.9, sc.TXA[1] - 0.55, 'router A', fontsize=6.5, color='b')
    ax.plot(*sc.TXB, 'rs', ms=5)
    ax.text(sc.TXB[0] - 0.6, sc.TXB[1] + 0.25, 'hotspot B', fontsize=6.5, color='r')
    ax.plot(*sc.TGT, 'g*', ms=8)
    ax.text(sc.TGT[0] + 0.15, sc.TGT[1] + 0.15, 'rotor', fontsize=6.5, color='g')
    ax.plot(-1.2, -1.6, 'mo', ms=5)
    ax.text(-1.05, -1.95, 'walker', fontsize=6.5, color='m')
    ax.annotate('', xy=(-0.4, -1.6), xytext=(-1.1, -1.6), arrowprops=dict(arrowstyle='->', color='m', lw=0.7))
    for p in (sc.TXA, sc.TXB):
        ax.plot([0, p[0]], [0, p[1]], ':', color='0.5', lw=0.6)
    ax.plot([sc.TXA[0], sc.TGT[0], 0], [sc.TXA[1], sc.TGT[1], 0], '--', color='g', lw=0.6)
    ax.set_xlim(x0 - 0.2, x1 + 0.2)
    ax.set_ylim(y0 - 0.2, y1 + 0.2)
    ax.axis('off')
    ax.set_title('(a) demo scene, 6 m \u00d7 5 m', fontsize=8)

    # (b) Pareto
    ax2 = fig.add_axes([0.335, 0.2, 0.3, 0.68])
    ax2.scatter(sir[ok], sens[ok], s=1.5, c='0.75')
    ax2.plot(sir[fr], sens[fr], 'b.-', lw=0.8, ms=3, label='Pareto front')
    ax2.plot(sir[k_omni], sens[k_omni], 'ks', ms=4, label='all off')
    ax2.plot(sir[k_comm], sens[k_comm], 'r^', ms=5, label='comm. state')
    ax2.plot(sir[k_sens], sens[k_sens], 'gv', ms=5, label='sensing state')
    ax2.set_xlabel('SIR, router A over hotspot B (dB)')
    ax2.set_ylabel('echo / direct (dB re 1 m$^2$)')
    ax2.grid(alpha=0.3)
    ax2.legend(loc='upper right', framealpha=0.9)
    ax2.set_title('(b) ISAC trade-off, 963 matched states', fontsize=8)

    # (c) rotor spectrum
    ax3 = fig.add_axes([0.71, 0.2, 0.28, 0.68])
    for k, lab, c in ((k_omni, 'all off', '0.55'), (k_sens, 'sensing state', 'g')):
        sc.RNG = np.random.default_rng(11)
        t, x = sc.rotor_series(ant, k, 500, 2.0, 1e-3, 2400, agc='lock')
        snr, f0, f, p = sc.comb_snr(t, x)
        ax3.plot(f, 10 * np.log10(p / np.median(p)), color=c, lw=0.5, label=f'{lab}: {snr:.1f} dB')
    for h in range(1, 5):
        ax3.axvline(80 * h, color='r', lw=0.4, ls=':')
    ax3.set_xlim(0, 400)
    ax3.set_xlabel('frequency (Hz)')
    ax3.set_ylabel('periodogram (dB re median)')
    ax3.legend(loc='upper right', framealpha=0.9)
    ax3.grid(alpha=0.3)
    ax3.set_title('(c) 10" rotor, 2400 rpm, $-$30 dBsm', fontsize=8)
    fig.savefig(OUT / 'fig2.png', dpi=300)


def main():
    ant = sc.Antenna()
    book = json.loads((sc.OUT / 'codebook.json').read_text())
    fig1(ant, book)
    fig2(ant)
    print('figures written to', OUT)


if __name__ == '__main__':
    main()

