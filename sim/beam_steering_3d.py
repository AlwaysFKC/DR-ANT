"""Beam-steering capability diagram of DR-ANT (NEC-2 model, 2.442 GHz).

Style of the usual "steering over a hemisphere" figure: coordinate axes, hemisphere wireframe,
vertical cut planes at several phi, the 3-D pattern of one beam and the peak direction of every
codebook beam. Also reports, per beam: peak realized gain, peak theta, and the half-power
beamwidth in azimuth and in elevation.

DR-ANT steers in AZIMUTH (phi); the elevation of the peak is set by the ground disk and skirt,
not by the control word. The figure shows that honestly.

Run:  .venv\\Scripts\\python.exe sim\\beam_steering_3d.py
Outputs: sim/out/beam_steering_3d.png, sim/out/beam_steering_3d.json
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).parent))
from espar_nec import solve, full_gain, termination_set, TH, PH  # noqa: E402

OUT = Path(__file__).parent / 'out'
FI = 1                       # frequency index of espar_design.npz (centre of the band)
TERM = 'sp4t:4.7:1.0'
FLOOR_DB = 25.0              # dynamic range drawn on the 3-D surface


def hpbw(angles, g, i, circular):
    """Half-power (3 dB) width in degrees around index i of a 1-D cut g (dB), linear interpolation."""
    n = len(g)
    step = angles[1] - angles[0]
    thr = g[i] - 3.0

    def walk(direction):
        k, d = i, 0.0
        for _ in range(n):
            nk = k + direction
            if circular:
                nk %= n
            elif nk < 0 or nk >= n:
                return d + step * 0.0, False
            if g[nk] < thr:
                frac = (g[k] - thr) / (g[k] - g[nk])
                return d + frac * step, True
            d += step
            k = nk
        return d, False

    a, ok1 = walk(+1)
    b, ok2 = walk(-1)
    return (a + b) if (ok1 and ok2) else float('nan')


def main():
    d = np.load(OUT / 'espar_design.npz')
    f = float(d['freqs'][FI])
    Y, Et, Ep = d[f'Y_{FI}'], d[f'Et_{FI}'], d[f'Ep_{FI}']
    zs = np.array(termination_set(TERM, f))
    cb = json.loads((OUT / 'codebook.json').read_text())
    beams = sorted([e for e in cb if e['null'] is None], key=lambda e: e['beam'])

    G = {}
    rows = []
    for e in beams:
        loads = zs[list(e['config'])][None, :]
        V, I, zin = solve(Y, loads)
        g = full_gain(V[0], I[0], zin[0], Et, Ep)      # (37 theta, 72 phi) dBi
        G[e['beam']] = g
        up = g.copy()
        up[TH > 90] = -99                               # monopole on ground: upper hemisphere only
        it, ip = np.unravel_index(np.argmax(up), up.shape)
        rows.append(dict(
            beam=e['beam'], peak_dbi=float(up[it, ip]), peak_theta=float(TH[it]), peak_phi=float(PH[ip]),
            hpbw_az=hpbw(PH, up[it, :], ip, True),
            hpbw_el=hpbw(TH, g[:, ip], int(it), False)))
    (OUT / 'beam_steering_3d.json').write_text(json.dumps(dict(freq_hz=f, beams=rows), indent=1))
    print(f'f = {f / 1e9:.3f} GHz')
    print(f'{"beam":>5} {"peak dBi":>9} {"theta":>6} {"phi":>6} {"HPBW az":>8} {"HPBW el":>8}')
    for r in rows:
        print(f'{r["beam"]:5.0f} {r["peak_dbi"]:9.1f} {r["peak_theta"]:6.0f} {r["peak_phi"]:6.0f} '
              f'{r["hpbw_az"]:8.0f} {r["hpbw_el"]:8.0f}')

    import matplotlib
    matplotlib.use('Agg')
    import matplotlib.pyplot as plt
    from matplotlib import cm

    fig = plt.figure(figsize=(13, 6.2))
    ax = fig.add_subplot(1, 2, 1, projection='3d')
    R = 1.0
    # hemisphere wireframe
    for ph in np.deg2rad(np.arange(0, 360, 30)):
        t = np.linspace(0, np.pi / 2, 40)
        ax.plot(R * np.sin(t) * np.cos(ph), R * np.sin(t) * np.sin(ph), R * np.cos(t), color='0.8', lw=0.6)
    for th in np.deg2rad([30, 60, 90]):
        p = np.linspace(0, 2 * np.pi, 120)
        ax.plot(R * np.sin(th) * np.cos(p), R * np.sin(th) * np.sin(p), R * np.cos(th) * np.ones_like(p),
                color='0.8', lw=0.6)
    # cut planes (half discs) at phi = 0, 45, 90, 135
    for ph_deg, col in zip((0, 45, 90, 135), ('tab:blue', 'tab:green', 'tab:orange', 'tab:red')):
        ph = np.deg2rad(ph_deg)
        t = np.linspace(0, np.pi / 2, 40)
        for sgn in (1, -1):
            ax.plot(sgn * R * np.sin(t) * np.cos(ph), sgn * R * np.sin(t) * np.sin(ph), R * np.cos(t),
                    color=col, lw=1.0, ls='--' if sgn < 0 else '-')
        ax.text(1.12 * np.cos(ph), 1.12 * np.sin(ph), 0.0, f'$\\phi$={ph_deg}$^\\circ$', color=col, fontsize=8)
    # 3-D pattern of the beam at phi = 0
    g0 = G[0].copy()
    thv = np.deg2rad(TH[TH <= 90])
    phv = np.deg2rad(np.append(PH, 360.0))
    gg = g0[TH <= 90, :]
    gg = np.concatenate([gg, gg[:, :1]], axis=1)
    rr = np.clip((gg - gg.max() + FLOOR_DB) / FLOOR_DB, 0, 1) * R
    X = rr * np.sin(thv)[:, None] * np.cos(phv)[None, :]
    Yy = rr * np.sin(thv)[:, None] * np.sin(phv)[None, :]
    Z = rr * np.cos(thv)[:, None] * np.ones_like(phv)[None, :]
    ax.plot_surface(X, Yy, Z, facecolors=cm.viridis((gg - gg.max() + FLOOR_DB) / FLOOR_DB), alpha=0.55,
                    linewidth=0, antialiased=True, shade=False)
    # peak direction of every codebook beam
    for r in rows:
        t, p = np.deg2rad(r['peak_theta']), np.deg2rad(r['peak_phi'])
        v = np.array([np.sin(t) * np.cos(p), np.sin(t) * np.sin(p), np.cos(t)])
        ax.plot([0, 1.05 * v[0]], [0, 1.05 * v[1]], [0, 1.05 * v[2]], color='k', lw=0.7)
        ax.scatter(*(1.05 * v), color='k', s=8)
    # axes
    for vec, lab in (((1.35, 0, 0), 'X'), ((0, 1.35, 0), 'Y'), ((0, 0, 1.3), 'Z')):
        ax.plot([0, vec[0]], [0, vec[1]], [0, vec[2]], color='k', lw=1.0)
        ax.text(*(1.08 * np.array(vec)), lab, fontsize=10)
    ax.set_box_aspect((1, 1, 0.5), zoom=1.35)
    ax.set_xlim(-1.2, 1.2); ax.set_ylim(-1.2, 1.2); ax.set_zlim(0, 1.2)
    ax.set_axis_off()
    ax.view_init(elev=24, azim=-58)
    ax.set_title('(a) DR-ANT beam at $\\phi$=0$^\\circ$ (surface, 25 dB range)\nand the 12 codebook beam peaks (lines), NEC-2',
                 fontsize=9)

    # right panel: elevation cut of every beam in its own phi plane + az cut
    ax2 = fig.add_subplot(1, 2, 2, projection='polar')
    ax2.set_theta_zero_location('E'); ax2.set_theta_direction(1)
    for r in rows:
        g = G[r['beam']]
        it = int(np.argmin(np.abs(TH - r['peak_theta'])))
        cut = g[it, :]
        ax2.plot(np.deg2rad(np.append(PH, 360)), np.append(cut, cut[0]), lw=0.9)
    ax2.set_rmin(-15); ax2.set_rmax(8)
    ax2.set_title('(b) Azimuth cuts at the peak elevation, 12 beams (dBi)', fontsize=9, pad=14)
    th_mean = np.mean([r['peak_theta'] for r in rows])
    gm = np.mean([r['peak_dbi'] for r in rows])
    fig.suptitle(f'DR-ANT beam steering, {f / 1e9:.3f} GHz: peak {gm:.1f} dBi at $\\theta$ about {th_mean:.0f}$^\\circ$ '
                 f'(0$^\\circ$ = zenith); steering is in azimuth', fontsize=10)
    fig.tight_layout()
    fig.savefig(OUT / 'beam_steering_3d.png', dpi=140)
    print('saved', OUT / 'beam_steering_3d.png')


if __name__ == '__main__':
    main()
