"""Antenna object backed by the openEMS data, with the same interface as isac_scene.Antenna
(f, lam, g, gam, ok, combos, index(), pattern()), so the simulated scene can use either model.

    from ems_antenna import EmsAntenna
    ant = EmsAntenna(fi=1)          # 2.442 GHz
"""
from __future__ import annotations

import itertools
import sys
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(HERE.parent))
import waves  # noqa: E402

C0 = 299_792_458.0
NPZ = HERE.parent / 'out' / 'espar_ems.npz'


class EmsAntenna:
    def __init__(self, npz: Path = NPZ, fi: int = 1, term: str = 'sp4t:4.7:1.0', zs=None):
        d = np.load(npz)
        self.f = float(d['freqs'][fi])
        self.lam = C0 / self.f
        self.S = d['S'][fi]
        self.Ft, self.Fp = d['Ft'][fi], d['Fp'][fi]
        self.TH, self.PH = d['TH'], d['PH']
        if zs is None:
            from espar_nec import termination_set  # reuse the switch model of the NEC study
            zs = termination_set(term, self.f)
        self.zs = np.array(zs)
        self.combos = np.array(list(itertools.product(range(len(self.zs)), repeat=6)))
        a, b = waves.solve_waves(self.S, self.zs[self.combos])
        self.a, self.b = a, b
        self.gam = np.abs(b[:, 0])
        ti = int(np.argmin(np.abs(self.TH - 90.0)))
        et = np.tensordot(a, self.Ft[:, ti, :], axes=(1, 0))
        ep = np.tensordot(a, self.Fp[:, ti, :], axes=(1, 0))
        u = (np.abs(et) ** 2 + np.abs(ep) ** 2) / (2 * waves.ETA)
        amp = np.sqrt(4 * np.pi * u / (1.0 / (2 * waves.Z0)))
        self.g = amp * np.exp(1j * np.angle(et))
        self.ok = self.gam < 0.5

    def pattern(self, k, phi_deg):
        x = (np.asarray(phi_deg) % 360) / 5.0
        i0 = np.floor(x).astype(int) % 72
        i1 = (i0 + 1) % 72
        w = x - np.floor(x)
        return (1 - w) * self.g[k, i0] + w * self.g[k, i1]

    def index(self, cfg):
        return int(np.where((self.combos == np.array(cfg)).all(axis=1))[0][0])
