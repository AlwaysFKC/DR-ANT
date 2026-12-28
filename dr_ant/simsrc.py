"""Simulated receiver built on sim/isac_scene.py (NEC-2 patterns + room model).

It implements the same `dwell()` interface as the real serial receiver, so the control code
(comm, sense, supervisor) and the dashboard run unchanged on simulated or real data.

All numbers are model results (see docs/contexto.md section 5.1).
"""
from __future__ import annotations

import sys
from collections import namedtuple
from pathlib import Path
from typing import Dict, Optional

import numpy as np

from .antenna import ANGLES, PatternBank, OMNI, state_to_index

ROOT = Path(__file__).resolve().parents[1]

Obs = namedtuple('Obs', 't mac rssi')

MAC_A = 'aa:00:00:00:00:0a'
MAC_B = 'bb:00:00:00:00:0b'


def _load_scene_module():
    sim = str(ROOT / 'sim')
    if sim not in sys.path:
        sys.path.insert(0, sim)
    import isac_scene  # noqa: E402  (needs sim/out/espar_design.npz; run sim/espar_design.py first)
    return isac_scene


class SimScene:
    """Router A (desired), hotspot B (interferer) and an optional rotor/person target."""

    def __init__(self, seed: int = 0, rate_a: float = 400.0, rate_b: float = 200.0,
                 rssi_sigma_db: float = 1.5, model: str = 'nec'):
        """`model`: 'nec' (sim/out/espar_design.npz) or 'ems' (openEMS, sim/out/espar_ems.npz,
        built by sim/ems/post_ems.py)."""
        self.sc = _load_scene_module()
        self.model = model
        if model.startswith('ems'):
            ems = str(ROOT / 'sim' / 'ems')
            if ems not in sys.path:
                sys.path.insert(0, ems)
            from ems_antenna import EmsAntenna
            self.ant = EmsAntenna(npz=ROOT / 'sim' / 'out' / f'espar_ems{model[3:]}.npz')
        else:
            self.ant = self.sc.Antenna()
        self.rng = np.random.default_rng(seed)
        self.rate = {'A': rate_a, 'B': rate_b}
        self.sigma = rssi_sigma_db
        self.mac = {'A': MAC_A, 'B': MAC_B}
        self.pos = {'A': self.sc.TXA.copy(), 'B': self.sc.TXB.copy()}
        self._cache: Dict[tuple, float] = {}
        self.elapsed = 0.0
        self.t = 0.0

    # ---- geometry
    def place(self, key: str, az_deg: float, dist_m: float) -> None:
        self.pos[key] = self.sc.polar(az_deg, dist_m)

    def azimuth(self, key: str) -> float:
        p = self.pos[key]
        return float(np.degrees(np.arctan2(p[1], p[0])) % 360.0)

    # ---- model
    def mean_power_dbm(self, state_idx: int, key: str) -> float:
        p = self.pos[key]
        ck = (state_idx, key, round(float(p[0]), 3), round(float(p[1]), 3))
        if ck not in self._cache:
            h = self.sc.static_channel(self.ant, state_idx, p, self.ant.f)
            w = float(np.mean(np.abs(h) ** 2)) + self.sc.NOISE_W
            self._cache[ck] = 10 * np.log10(w * 1000.0)
        return self._cache[ck]

    def pattern_db(self, state_idx: int) -> np.ndarray:
        return 20 * np.log10(np.maximum(np.abs(self.ant.g[state_idx]), 1e-2))

    def pattern_bank(self, states) -> PatternBank:
        return PatternBank({int(s): self.pattern_db(int(s)) for s in states})

    # ---- receiver interface
    def dwell(self, state_idx: int, seconds: float):
        """Frames heard in `seconds` with the antenna in `state_idx` (RSSI rounded to 1 dB)."""
        obs = []
        for key in ('A', 'B'):
            n = self.rng.poisson(self.rate[key] * seconds)
            if n == 0:
                continue
            base = self.mean_power_dbm(state_idx, key)
            t = self.t + np.sort(self.rng.uniform(0, seconds, n))
            r = np.round(base + self.rng.normal(0, self.sigma, n))
            obs += [Obs(float(ti), self.mac[key], int(ri)) for ti, ri in zip(t, r)]
        self.t += seconds
        self.elapsed += seconds
        return sorted(obs, key=lambda o: o.t)

    # ---- scene truth, for tests
    def true_sir_db(self, state_idx: int) -> float:
        return self.mean_power_dbm(state_idx, 'A') - self.mean_power_dbm(state_idx, 'B')

    def omni_index(self) -> int:
        return state_to_index(OMNI)
