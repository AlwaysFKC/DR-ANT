"""Design point of the DR-ANT ESPAR (NEC-2): band behaviour, codebook and figures.

Chosen geometry (from sim/espar_nec.py study): ground disk radius 0.5 lambda with a
0.25 lambda skirt, 7 monopoles of 0.235 lambda on a 0.25 lambda ring, SP4T aperture
switch per parasitic with states {via short, L, C, all-off}.

Outputs (sim/out/):
  espar_design.npz        Y matrices and embedded patterns at 3 frequencies
  codebook.json           best configuration per (beam, null) pair, 30 deg grid
  espar_design.json       summary numbers quoted in the docs
  espar_design.png        figure for the proposal
"""
from __future__ import annotations

import itertools
import json
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).parent))
from espar_nec import (Geometry, characterise, solve, gains, full_gain, power_matrix,  # noqa: E402
                       termination_set, TH, PH)

FREQS = (2.412e9, 2.442e9, 2.472e9)   # Wi-Fi channels 1, 7, 13 (approx.)
TERM = 'sp4t:4.7:1.0'
FLOOR = -25.0  # dBi, a null is never counted deeper than this


def all_configs(char, g, f, term, th_deg=90):
    Y, Et, Ep = char[f]
    M = power_matrix(Et, Ep)
    zs = termination_set(term, f)
    combos = np.array(list(itertools.product(range(len(zs)), repeat=6)))
    loads = np.array(zs)[combos]
    V, I, zin = solve(Y, loads)
    ti = int(np.argmin(np.abs(TH - th_deg)))
    G, gam, eff = gains(V, I, zin, loads, Et, Ep, M, ti)
    return combos, np.maximum(G, FLOOR), gam, V, I, zin


def main(out: Path):
    out.mkdir(parents=True, exist_ok=True)
    g = Geometry(ground_lambda=0.5, skirt_lambda=0.25)
    char = characterise(g, FREQS)
    np.savez_compressed(out / 'espar_design.npz',
                        freqs=np.array(FREQS), TH=TH, PH=PH,
                        **{f'Y_{i}': char[f][0] for i, f in enumerate(FREQS)},
                        **{f'Et_{i}': char[f][1] for i, f in enumerate(FREQS)},
                        **{f'Ep_{i}': char[f][2] for i, f in enumerate(FREQS)})

    per_f = {f: all_configs(char, g, f, TERM) for f in FREQS}
    combos = per_f[FREQS[1]][0]
    gam_all = np.stack([per_f[f][2] for f in FREQS])          # (3, n)
    G_all = np.stack([per_f[f][1] for f in FREQS])            # (3, n, 72)
    ok_band = np.all(gam_all < 0.5, axis=0)                   # RL > 6 dB on ch 1, 7, 13
    Gc = G_all[1]
    summary = {'geometry': {'ground_radius_mm': 0.5 * g.lam * 1e3, 'skirt_mm': 0.25 * g.lam * 1e3,
                            'ring_radius_mm': 0.25 * g.lam * 1e3, 'height_mm': g.height_lambda * g.lam * 1e3,
                            'termination': TERM},
               'n_configs': int(len(combos)), 'n_ok_band': int(ok_band.sum())}

    # codebook: beam at pb, null at pn (30 deg grid). Keep the beam within 3 dB of the
    # best achievable beam gain at pb, maximise the contrast, require band match.
    book = []
    best_beam = {pb: float(Gc[ok_band][:, pb // 5].max()) for pb in range(0, 360, 30)}
    for pb in range(0, 360, 30):
        ib = pb // 5
        book.append({'beam': pb, 'null': None, 'config': combos[ok_band][np.argmax(Gc[ok_band][:, ib])].tolist(),
                     'g_beam': best_beam[pb]})
        for pn in range(0, 360, 30):
            if pn == pb:
                continue
            ineq = abs((pn - pb + 180) % 360 - 180)
            if ineq < 60:
                continue
            inull = pn // 5
            cand = ok_band & (Gc[:, ib] >= best_beam[pb] - 3.0)
            if not cand.any():
                continue
            # worst-case contrast over the band (robust to channel choice)
            contrast = np.min(G_all[:, :, ib] - G_all[:, :, inull], axis=0)
            contrast = np.where(cand, contrast, -99)
            k = int(np.argmax(contrast))
            book.append({'beam': pb, 'null': pn, 'config': combos[k].tolist(),
                         'g_beam': float(Gc[k, ib]), 'g_null': float(Gc[k, inull]),
                         'contrast_band_min': float(contrast[k]),
                         'rl_db_min': float(-20 * np.log10(gam_all[:, k].max()))})
    (out / 'codebook.json').write_text(json.dumps(book, indent=0))
    nulls = [b for b in book if b['null'] is not None]
    by_sep = {}
    for b in nulls:
        sep = abs((b['null'] - b['beam'] + 180) % 360 - 180)
        by_sep.setdefault(sep, []).append(b['contrast_band_min'])
    summary['beam_gain_dbi'] = [min(best_beam.values()), max(best_beam.values())]
    summary['contrast_band_min_by_sep'] = {str(k): [float(np.min(v)), float(np.median(v)), float(np.max(v))]
                                           for k, v in sorted(by_sep.items())}

    # omni reference (all off) and beam shape at the design frequency
    Y, Et, Ep = char[FREQS[1]]
    zs = termination_set(TERM, FREQS[1])
    off = np.full((1, 6), zs[3])
    V, I, zin = solve(Y, off)
    G3o = full_gain(V[0], I[0], zin[0], Et, Ep)
    summary['omni_all_off'] = {'zin': [float(zin[0].real), float(zin[0].imag)],
                               'horizon_dbi': float(G3o[TH == 90].mean()),
                               'peak_theta_deg': float(TH[np.unravel_index(np.argmax(G3o), G3o.shape)[0]])}
    b0 = next(b for b in book if b['beam'] == 0 and b['null'] is None)
    k0 = int(np.where((combos == b0['config']).all(axis=1))[0][0])
    Gb = Gc[k0]
    half = Gb[0] - 3
    lo = hi = 0
    while Gb[(hi + 1) % 72] >= half and hi < 36:
        hi += 1
    while Gb[(-lo - 1) % 72] >= half and lo < 36:
        lo += 1
    summary['beam0'] = {'config': b0['config'], 'hpbw_deg': (lo + hi + 1) * 5,
                        'front_back_db': float(Gb[0] - Gb[36]),
                        'rl_db_ch1_7_13': [float(-20 * np.log10(gam_all[i, k0])) for i in range(3)]}
    (out / 'espar_design.json').write_text(json.dumps(summary, indent=1))
    print(json.dumps(summary, indent=1))

    import matplotlib
    matplotlib.use('Agg')
    import matplotlib.pyplot as plt
    fig = plt.figure(figsize=(12, 4))
    ax = fig.add_subplot(1, 3, 1, projection='polar')
    for b in [b for b in book if b['null'] is None and b['beam'] % 60 == 0]:
        k = int(np.where((combos == b['config']).all(axis=1))[0][0])
        ax.plot(np.deg2rad(PH), Gc[k], lw=1)
    ax.plot(np.deg2rad(PH), np.full(72, G3o[TH == 90].mean()), 'k--', lw=0.8)
    ax.set_rlim(-25, 10)
    ax.set_title('(a) six beams, horizon cut', fontsize=9)
    ax2 = fig.add_subplot(1, 3, 2, projection='polar')
    ex = max((b for b in nulls if b['beam'] == 0 and b['null'] == 120), key=lambda b: b['contrast_band_min'])
    k = int(np.where((combos == ex['config']).all(axis=1))[0][0])
    for i, f in enumerate(FREQS):
        ax2.plot(np.deg2rad(PH), G_all[i, k], lw=1, label=f'{f/1e9:.3f} GHz')
    ax2.axvline(np.deg2rad(120), color='r', ls=':', lw=0.8)
    ax2.set_rlim(-25, 10)
    ax2.legend(fontsize=6, loc='lower left')
    ax2.set_title('(b) beam 0 deg, null 120 deg', fontsize=9)
    ax3 = fig.add_subplot(1, 3, 3, projection='polar')
    cut = np.concatenate([G3o[:, 0], G3o[::-1, PH == 180][:, 0]])
    ang = np.deg2rad(np.concatenate([90 - TH, 90 + TH[::-1]]))
    ax3.plot(ang, np.maximum(cut, -25), 'k--', lw=0.8, label='all off')
    G3b = full_gain(per_f[FREQS[1]][3][k0], per_f[FREQS[1]][4][k0], per_f[FREQS[1]][5][k0], Et, Ep)
    cut = np.concatenate([G3b[:, 0], G3b[::-1, PH == 180][:, 0]])
    ax3.plot(ang, np.maximum(cut, -25), lw=1, label='beam 0 deg')
    ax3.set_rlim(-25, 10)
    ax3.legend(fontsize=6, loc='lower left')
    ax3.set_title('(c) elevation cut (0 deg = horizon)', fontsize=9)
    fig.tight_layout()
    fig.savefig(out / 'espar_design.png', dpi=150)


if __name__ == '__main__':
    main(Path(sys.argv[1]) if len(sys.argv) > 1 else Path(__file__).parent / 'out')
