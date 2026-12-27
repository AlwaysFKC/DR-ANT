"""Communication mode: point a beam at TX A and a null at the interferer B, using RSSI only.

Steps (docs/plan-de-trabajo.md, T5.2):
  1. sweep the 12 codebook beams and find the direction of arrival of each MAC (PPCC);
  2. load the codebook state "beam to A, null to B";
  3. refine online with coordinate ascent over the six 4-state loads on J = RSSI_A - RSSI_B.

The controller only needs a receiver with `dwell(state_index, seconds) -> [obs]`, where obs has
`.mac` and `.rssi` (dBm). The simulated and the real receiver both provide it.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Dict, List, Optional, Tuple

import numpy as np

from .antenna import (Codebook, PatternBank, State, index_to_state, state_to_index, N_EL, N_ST)


def mean_power_db(rssi_dbm) -> float:
    """Average in the power domain (not the dB domain); NaN when empty."""
    r = np.asarray(list(rssi_dbm), dtype=float)
    if r.size == 0:
        return float('nan')
    return float(10 * np.log10(np.mean(10 ** (r / 10))))


@dataclass
class CommResult:
    doa_a: float
    doa_b: float
    start_state: int
    final_state: int
    j_start: float
    j_after_codebook: float
    j_final: float
    rssi_a_final: float
    elapsed_s: float
    evaluations: int
    trace: List[Tuple[float, float]] = field(default_factory=list)  # (elapsed s, J)


class CommController:
    def __init__(self, rx, codebook: Codebook, bank: PatternBank, mac_a: str, mac_b: str,
                 dwell_s: float = 0.1, hysteresis_db: float = 0.5, min_rssi_a_dbm: float = -80.0,
                 min_frames: int = 5):
        self.rx = rx
        self.cb = codebook
        self.bank = bank
        self.mac_a, self.mac_b = mac_a, mac_b
        self.dwell_s = dwell_s
        self.hyst = hysteresis_db
        self.min_rssi_a = min_rssi_a_dbm
        self.min_frames = min_frames
        self.evaluations = 0
        self._t0: Optional[float] = None

    # ---- measurement
    def measure(self, state_idx: int) -> Tuple[float, float]:
        """(RSSI_A, RSSI_B) in dBm for one dwell. NaN if too few frames were heard."""
        obs = self.rx.dwell(state_idx, self.dwell_s)
        self.evaluations += 1
        a = [o.rssi for o in obs if o.mac == self.mac_a]
        b = [o.rssi for o in obs if o.mac == self.mac_b]
        ra = mean_power_db(a) if len(a) >= self.min_frames else float('nan')
        rb = mean_power_db(b) if len(b) >= self.min_frames else float('nan')
        return ra, rb

    def j(self, state_idx: int) -> Tuple[float, float]:
        ra, rb = self.measure(state_idx)
        return ra - rb, ra

    # ---- step 1
    def scan_doa(self) -> Dict[str, Tuple[float, float]]:
        beams = self.cb.beams()
        ra, rb = {}, {}
        for deg, st in beams.items():
            idx = state_to_index(st)
            a, b = self.measure(idx)
            if not np.isnan(a):
                ra[idx] = a
            if not np.isnan(b):
                rb[idx] = b
        out = {}
        out[self.mac_a] = self.bank.estimate_doa(ra)
        out[self.mac_b] = self.bank.estimate_doa(rb) if len(rb) >= 4 else (float('nan'), 0.0)
        return out

    # ---- step 3
    def refine(self, start: int, j0: float, passes: int = 1) -> Tuple[int, float, float]:
        """Coordinate ascent. Returns (state_index, J, RSSI_A)."""
        best_state = list(index_to_state(start))
        best_j, best_a = j0, float('nan')
        for _ in range(passes):
            improved = False
            for k in range(N_EL):
                cur = best_state[k]
                cand_best = (best_j, cur, best_a)
                for c in range(N_ST):
                    if c == cur:
                        continue
                    trial = list(best_state)
                    trial[k] = c
                    j, ra = self.j(state_to_index(trial))
                    if np.isnan(j) or ra < self.min_rssi_a:
                        continue
                    if j > cand_best[0] + self.hyst:
                        cand_best = (j, c, ra)
                if cand_best[1] != cur:
                    best_j, best_state[k], best_a = cand_best
                    improved = True
            if not improved:
                break
        return state_to_index(best_state), best_j, best_a

    def run(self, passes: int = 1) -> CommResult:
        t0 = self.rx.elapsed
        n0 = self.evaluations
        omni = state_to_index((3,) * N_EL)
        j_start, _ = self.j(omni)
        doa = self.scan_doa()
        da, db = doa[self.mac_a][0], doa[self.mac_b][0]
        _, st = self.cb.beam_null(da, db)
        idx = state_to_index(st)
        j_cb, ra_cb = self.j(idx)
        trace = [(self.rx.elapsed - t0, j_cb)]
        final, j_fin, ra = self.refine(idx, j_cb, passes)
        if np.isnan(ra):
            ra = ra_cb
        trace.append((self.rx.elapsed - t0, j_fin))
        return CommResult(da, db, omni, final, j_start, j_cb, j_fin, ra, self.rx.elapsed - t0,
                          self.evaluations - n0, trace)
