"""Rebuild the 7x7 S-matrix and the 7 embedded far fields from two openEMS runs.

The antenna has 60-degree rotational symmetry, so:
  * exciting port 0 (centre) gives column S[:, 0] and the field F_0;
  * exciting port 1 gives column S[:, 1] and F_1; for port k the field is F_1 rotated by
    (k-1) * 60 degrees in azimuth (a roll of (k-1) * 12 samples on the 5-degree grid), and
    S[j, k] = S[1 + (j - k) mod 6, 1] for j, k in 1..6, S[0, k] = S[0, 1].

Run in .venv (numpy only):  python sim/ems/assemble.py [centre.npz] [ring1.npz]
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
import waves  # noqa: E402

OUT = Path(__file__).resolve().parents[1] / 'out'


def assemble(centre_npz: Path, ring_npz: Path, out_npz: Path) -> dict:
    c, r = np.load(centre_npz), np.load(ring_npz)
    if not np.allclose(c['freq'], r['freq']) or not np.allclose(c['phi'], r['phi']):
        raise SystemExit('the two runs must share frequencies and angular grids')
    nf = len(c['freq'])
    S = np.zeros((nf, 7, 7), complex)
    S[:, :, 0] = c['s_col']
    for k in range(1, 7):
        S[:, 0, k] = r['s_col'][:, 0]
        for j in range(1, 7):
            S[:, j, k] = r['s_col'][:, 1 + ((j - 1) - (k - 1)) % 6]
    nth, nph = len(c['theta']), len(c['phi'])
    step = int(round(60.0 / float(np.mean(np.diff(c['phi'])))))
    Ft = np.zeros((nf, 7, nth, nph), complex)
    Fp = np.zeros_like(Ft)
    Ft[:, 0], Fp[:, 0] = c['E_theta'], c['E_phi']
    for k in range(1, 7):
        Ft[:, k] = np.roll(r['E_theta'], (k - 1) * step, axis=-1)
        Fp[:, k] = np.roll(r['E_phi'], (k - 1) * step, axis=-1)

    # quality metrics
    m = {'freq_ghz': (c['freq'] / 1e9).tolist(), 'cells': [int(c['cells']), int(r['cells'])],
         'run_seconds': [float(c['run_seconds']), float(r['run_seconds'])]}
    m['reciprocity_max_abs_S_minus_ST'] = [float(np.max(np.abs(S[i] - S[i].T))) for i in range(nf)]
    m['max_singular_value'] = [float(np.max(np.linalg.svd(S[i], compute_uv=False))) for i in range(nf)]
    eff = []
    for i in range(nf):
        M = waves.power_matrix(Ft[i], Fp[i], c['theta'], c['phi'])
        absorbed = 1.0 - float(np.sum(np.abs(S[i][:, 0]) ** 2))   # fraction of the incident power not returned
        p_rad = float(np.real(M[0, 0])) * 2 * waves.Z0            # radiated fraction for a_0 = 1
        eff.append({'absorbed_fraction': absorbed, 'radiated_fraction': p_rad,
                    'dielectric_loss_fraction': absorbed - p_rad})
    m['port0_power_budget'] = eff
    out_npz.parent.mkdir(parents=True, exist_ok=True)
    np.savez_compressed(out_npz, freqs=c['freq'], TH=c['theta'], PH=c['phi'], S=S, Ft=Ft, Fp=Fp)
    return m


if __name__ == '__main__':
    d = OUT / 'ems'
    cen = Path(sys.argv[1]) if len(sys.argv) > 1 else d / 'centre.npz'
    rng = Path(sys.argv[2]) if len(sys.argv) > 2 else d / 'ring1.npz'
    metrics = assemble(cen, rng, OUT / 'espar_ems.npz')
    (OUT / 'espar_ems_quality.json').write_text(json.dumps(metrics, indent=1))
    print(json.dumps(metrics, indent=1))
