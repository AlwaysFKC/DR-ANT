"""Conceptual prototype figure of DR-ANT for the proposal: (a) 3-D view of the antenna as it will be
built, (b) block diagram of the whole receive-only system.

Dimensions are read from sim/out/espar_design.json (NEC-2 design). Placement of the switches, shift
registers, connector and receiver are design choices (continuidad/contexto.md 5.7), not simulation results.

Dimensions of the earlier 2.4-GHz version. Current 5.5-GHz model: hardware/antenna_3d/.

Run:  .venv\\Scripts\\python.exe sim\\prototype_concept.py
Output: sim/out/prototype_concept.png (300 dpi)
"""
from __future__ import annotations

import json
from pathlib import Path

import numpy as np
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch, FancyArrowPatch

OUT = Path(__file__).parent / 'out'
G = json.loads((OUT / 'espar_design.json').read_text())['geometry']
RG, SK, RR, H = G['ground_radius_mm'], G['skirt_mm'], G['ring_radius_mm'], G['height_mm']
T_FR4 = 1.6
R_ROD = 1.0
Z_BOT = -T_FR4 - SK          # lower edge of the skirt

C_CU = '#c8963e'
C_FR4 = '#2e7d32'
C_SW = '#111111'
C_REG = '#37474f'
C_CTL = '#1565c0'


def cylinder(ax, x0, y0, z0, r, h, color, alpha=1.0, n=28, th0=0.0, th1=2 * np.pi, cap=True):
    th = np.linspace(th0, th1, n)
    T, Z = np.meshgrid(th, np.array([z0, z0 + h]))
    ax.plot_surface(x0 + r * np.cos(T), y0 + r * np.sin(T), Z, color=color, alpha=alpha, linewidth=0, shade=True)
    if cap:
        Rr, Tt = np.meshgrid(np.array([0, r]), th)
        ax.plot_surface(x0 + Rr * np.cos(Tt), y0 + Rr * np.sin(Tt), np.full_like(Rr, z0 + h), color=color,
                        alpha=alpha, linewidth=0, shade=True)


def box(ax, xc, yc, zc, dx, dy, dz, color):
    x = np.array([-1, 1]) * dx / 2 + xc
    y = np.array([-1, 1]) * dy / 2 + yc
    z = np.array([-1, 1]) * dz / 2 + zc
    X, Y = np.meshgrid(x, y)
    for zz in z:
        ax.plot_surface(X, Y, np.full_like(X, zz), color=color, linewidth=0)
    X, Z = np.meshgrid(x, z)
    for yy in y:
        ax.plot_surface(X, np.full_like(X, yy), Z, color=color, linewidth=0)
    Y, Z = np.meshgrid(y, z)
    for xx in x:
        ax.plot_surface(np.full_like(Y, xx), Y, Z, color=color, linewidth=0)


def callout(ax, n, p, q):
    """Number n in a circle at 3-D point q, with a thin leader line to the part at p."""
    ax.plot([p[0], q[0]], [p[1], q[1]], [p[2], q[2]], color='0.25', lw=0.5)
    ax.text(*q, str(n), fontsize=6.5, ha='center', va='center', weight='bold',
            bbox=dict(boxstyle='circle,pad=0.18', fc='white', ec='0.25', lw=0.6))


def antenna_3d(ax):
    cylinder(ax, 0, 0, -T_FR4, RG, T_FR4, C_FR4, alpha=0.30, n=72)                       # ground disk
    cylinder(ax, 0, 0, Z_BOT, RG, SK, C_CU, alpha=0.40, n=60, th0=np.deg2rad(-20),         # skirt, cut away
             th1=np.deg2rad(250), cap=False)
    cylinder(ax, 0, 0, 0, R_ROD, H, '#d32f2f')                                             # fed monopole
    ang = np.deg2rad(np.arange(6) * 60)
    for a in ang:
        cylinder(ax, RR * np.cos(a), RR * np.sin(a), 0, R_ROD, H, C_CU)                    # parasitics
        box(ax, RR * np.cos(a), RR * np.sin(a), -T_FR4 - 1.0, 5, 5, 1.6, C_SW)             # SP4T underside
    regs = [(48 * np.cos(np.deg2rad(t)), 48 * np.sin(np.deg2rad(t))) for t in (258, 272, 286)]
    for x, y in regs:
        box(ax, x, y, -T_FR4 - 1.2, 7, 7, 2.0, C_REG)                                      # 3 x 74HC595
    cylinder(ax, 0, 0, -T_FR4 - 12, 3.2, 12, '#9e9e9e')                                    # SMA
    zr = np.linspace(-T_FR4 - 2, Z_BOT - 16, 2)
    ax.plot([regs[1][0]] * 2, [regs[1][1]] * 2, zr, color=C_CTL, lw=2.0)                   # control ribbon
    ax.plot([0, 0], [0, 0], [-T_FR4 - 12, Z_BOT - 16], color='#616161', lw=2.4)            # coax
    cylinder(ax, 0, 0, Z_BOT - 40, 7, 22, '#9e9e9e', alpha=0.55, cap=False)                # mast stub

    a2 = ang[1]
    sw = (RR * np.cos(ang[5]), RR * np.sin(ang[5]), -T_FR4 - 1.5)
    callout(ax, 1, (0, 0, H), (-14, 14, H + 12))
    callout(ax, 2, (RR * np.cos(a2), RR * np.sin(a2), H), (RR * np.cos(a2) + 8, RR * np.sin(a2) + 8, H + 12))
    callout(ax, 3, (RG * np.cos(np.deg2rad(20)), RG * np.sin(np.deg2rad(20)), 0), (RG + 14, 30, 6))
    callout(ax, 4, (RG * np.cos(np.deg2rad(-15)), RG * np.sin(np.deg2rad(-15)), Z_BOT + 8), (RG + 16, -30, Z_BOT + 4))
    callout(ax, 5, sw, (sw[0] + 34, sw[1] - 34, sw[2] + 2))
    callout(ax, 6, (regs[0][0], regs[0][1], -T_FR4 - 2), (regs[0][0] - 44, regs[0][1] + 4, -T_FR4 - 2))
    callout(ax, 7, (0, 0, -T_FR4 - 8), (34, 26, Z_BOT - 10))
    callout(ax, 8, (regs[1][0], regs[1][1], Z_BOT - 12), (regs[1][0] - 24, regs[1][1] - 6, Z_BOT - 18))
    callout(ax, 9, (0, 0, Z_BOT - 34), (20, -14, Z_BOT - 38))

    lim = RG * 1.15
    ax.set_xlim(-lim, lim); ax.set_ylim(-lim, lim); ax.set_zlim(Z_BOT - 42, H + 16)
    ax.set_box_aspect((2 * lim, 2 * lim, H + 16 - Z_BOT + 42), zoom=1.3)
    ax.view_init(elev=20, azim=-62)
    ax.set_axis_off()


LEGEND = [
    f'1  fed monopole {H:.1f} mm, \u00d82 mm brass',
    f'2  6 parasitics on a {RR:.1f} mm ring',
    f'3  ground disk \u00d8{2 * RG:.1f} mm FR4',
    f'4  skirt {SK:.1f} mm (front cut away)',
    '5  SP4T + 4 loads per parasitic',
    '6  3 \u00d7 74HC595 (24-bit word)',
    '7  centre SMA, coax to ESP32-S3',
    '8  5-wire control ribbon',
    '9  30 cm mast, receiver at base',
]


def block(ax, x, y, w, h, title, body='', fc='white'):
    ax.add_patch(FancyBboxPatch((x, y), w, h, boxstyle='round,pad=0.006,rounding_size=0.012', fc=fc, ec='k', lw=0.8))
    if body:
        ax.text(x + w / 2, y + h - 0.02, title, ha='center', va='top', fontsize=6.6, weight='bold')
        ax.text(x + w / 2, y + h - 0.068, body, ha='center', va='top', fontsize=5.6, linespacing=1.15)
    else:
        ax.text(x + w / 2, y + h / 2, title, ha='center', va='center', fontsize=6.6, weight='bold')


def arrow(ax, p0, p1, color='k', ls='-', style='-|>', rad=0.0):
    ax.add_patch(FancyArrowPatch(p0, p1, arrowstyle=style, mutation_scale=8, color=color, lw=0.9, ls=ls,
                                 connectionstyle=f'arc3,rad={rad}', shrinkA=0, shrinkB=0))


def label(ax, x, y, s, color='k', **kw):
    ax.text(x, y, s, fontsize=5.8, color=color, ha='center', va='center', **kw)


def block_diagram(ax):
    ax.set_xlim(0, 1); ax.set_ylim(0, 1); ax.axis('off')
    tx = '#fff3e0'
    # column 1: COTS transmitters and targets (not built by us)
    block(ax, 0.04, 0.78, 0.22, 0.15, 'Router A', 'desired link\nand illuminator', tx)
    block(ax, 0.04, 0.62, 0.22, 0.12, 'Interferer B', 'hotspot or router', tx)
    block(ax, 0.04, 0.45, 0.22, 0.12, 'BLE beacon', 'advertising', tx)
    block(ax, 0.04, 0.27, 0.22, 0.13, 'Rotor, person', 'echo only, no RF', '#f3e5f5')
    label(ax, 0.15, 0.97, 'COTS sources and targets', style='italic')
    # column 2: antenna
    block(ax, 0.37, 0.56, 0.24, 0.30, 'ESPAR antenna', '1 fed + 6 parasitic\nmonopoles, skirt\n6 \u00d7 SP4T loads\n4096 states', '#e8f5e9')
    block(ax, 0.37, 0.30, 0.24, 0.14, '3 \u00d7 74HC595', '24-bit control word', '#eceff1')
    # column 3: receiver and laptop
    block(ax, 0.72, 0.60, 0.26, 0.26, 'ESP32-S3', 'receive only\npromiscuous CSI\npassive BLE scan', '#e3f2fd')
    block(ax, 0.72, 0.20, 0.26, 0.26, 'Laptop', 'beam/null control\nsensing, rotor comb\nISAC supervisor\nreal-time dashboard', '#fffde7')

    # RF paths into the antenna
    for y in (0.855, 0.68, 0.51):
        arrow(ax, (0.26, y), (0.37, 0.74), color='#e65100')
    arrow(ax, (0.26, 0.335), (0.37, 0.62), color='#6a1b9a', ls='--')
    label(ax, 0.315, 0.43, 'echo', color='#6a1b9a', rotation=68)
    label(ax, 0.335, 0.86, 'RF', color='#e65100')
    # antenna -> receiver
    arrow(ax, (0.61, 0.74), (0.72, 0.74), color='#424242')
    label(ax, 0.665, 0.775, 'coax')
    # receiver -> registers -> switches
    arrow(ax, (0.72, 0.63), (0.61, 0.40), color=C_CTL)
    label(ax, 0.69, 0.50, 'SPI', color=C_CTL)
    arrow(ax, (0.49, 0.44), (0.49, 0.56), color=C_CTL)
    label(ax, 0.535, 0.50, 'switch\nstates', color=C_CTL)
    # receiver <-> laptop
    arrow(ax, (0.85, 0.60), (0.85, 0.46), style='<|-|>')
    label(ax, 0.905, 0.53, 'USB')
    # Ethernet traffic so the routers transmit (laptop not on the air)
    eth = '#757575'
    ax.plot([0.85, 0.85, 0.015, 0.015], [0.20, 0.13, 0.13, 0.855], color=eth, lw=0.9, ls=':')
    arrow(ax, (0.015, 0.855), (0.04, 0.855), color=eth, ls=':')
    label(ax, 0.43, 0.095, 'Ethernet: laptop creates traffic so router A transmits', color=eth)


def main():
    fig = plt.figure(figsize=(7.0, 3.0))
    ax3 = fig.add_axes([-0.02, 0.15, 0.49, 0.87], projection='3d')
    antenna_3d(ax3)
    fig.text(0.215, 0.975, '(a) Antenna as it will be built', ha='center', va='top', fontsize=8)
    for i, s in enumerate(LEGEND):
        col, row = divmod(i, 3)
        fig.text(0.02 + 0.33 * col, 0.125 - 0.04 * row, s, fontsize=5.6, va='top')
    axb = fig.add_axes([0.47, 0.14, 0.53, 0.80])
    block_diagram(axb)
    fig.text(0.735, 0.975, '(b) Receive-only system', ha='center', va='top', fontsize=8)
    OUT.mkdir(exist_ok=True)
    fig.savefig(OUT / 'prototype_concept.png', dpi=300)
    print('saved', OUT / 'prototype_concept.png')


if __name__ == '__main__':
    main()
