"""Antenna states, control words, codebook and RSSI-only direction finding (PPCC)."""
from __future__ import annotations

import json
from dataclasses import dataclass
from pathlib import Path
from typing import Dict, Optional, Sequence, Tuple

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
N_EL = 6
N_ST = 4
# BGSA143GL10 CTL2..CTL0 per state: via short (RF1), 4.7 nH (RF2), 1.0 pF (RF3), all isolated.
CTL_BITS = (0b000, 0b001, 0b010, 0b100)
ANGLES = np.arange(0, 360, 5.0)  # azimuth grid of the stored patterns (deg)

State = Tuple[int, ...]


def state_to_index(s: Sequence[int]) -> int:
    idx = 0
    for c in s:
        idx = idx * N_ST + int(c)
    return idx


def index_to_state(idx: int) -> State:
    out = []
    for _ in range(N_EL):
        out.append(idx % N_ST)
        idx //= N_ST
    return tuple(reversed(out))


def ctl_word(s: Sequence[int]) -> int:
    """24-bit word for the three 74HC595 (same as ant_ctl_word in firmware/csi-probe/main/ant_ctrl.c)."""
    w = 0
    for k, c in enumerate(s):
        w |= (CTL_BITS[c] & 7) << (3 * k)
    return w


OMNI: State = (3, 3, 3, 3, 3, 3)  # all off: quasi-omnidirectional reference


def angdiff(a: float, b: float) -> float:
    return abs((a - b + 180.0) % 360.0 - 180.0)


@dataclass
class Codebook:
    entries: list

    @classmethod
    def load(cls, path: Optional[Path] = None) -> 'Codebook':
        p = Path(path) if path else ROOT / 'sim' / 'out' / 'codebook.json'
        return cls(json.loads(p.read_text()))

    def beams(self) -> Dict[int, State]:
        return {e['beam']: tuple(e['config']) for e in self.entries if e['null'] is None}

    def nearest_beam(self, deg: float) -> Tuple[int, State]:
        beams = self.beams()
        b = min(beams, key=lambda x: angdiff(x, deg))
        return b, beams[b]

    def beam_null(self, beam_deg: float, null_deg: float) -> Tuple[Tuple[int, int], State]:
        """Best stored state for a beam near `beam_deg` and a null near `null_deg`. Falls back to the
        plain beam when the pair is not in the codebook (separation under 60 degrees)."""
        pairs = [e for e in self.entries if e['null'] is not None]
        if pairs:
            cand = min(pairs, key=lambda e: (angdiff(e['beam'], beam_deg) + angdiff(e['null'], null_deg),
                                             -e['contrast_band_min']))
            if angdiff(cand['beam'], beam_deg) <= 15 and angdiff(cand['null'], null_deg) <= 15:
                return (cand['beam'], cand['null']), tuple(cand['config'])
        b, s = self.nearest_beam(beam_deg)
        return (b, -1), s


@dataclass
class PatternBank:
    """Azimuth power patterns (dB) of a set of states, for RSSI-only direction finding (PPCC).

    `patterns[state_index]` has one value per entry of ANGLES."""
    patterns: Dict[int, np.ndarray]

    def estimate_doa(self, rssi_db: Dict[int, float]) -> Tuple[float, float]:
        """Power-pattern cross-correlation: Pearson correlation between the measured RSSI vector
        (over states) and each azimuth column of the patterns. Returns (angle_deg, correlation)."""
        keys = [k for k in rssi_db if k in self.patterns]
        if len(keys) < 4:
            raise ValueError('need RSSI for at least 4 states')
        m = np.array([rssi_db[k] for k in keys], dtype=float)
        P = np.stack([self.patterns[k] for k in keys])  # (states, angles)
        m = m - m.mean()
        P = P - P.mean(axis=0, keepdims=True)
        den = np.linalg.norm(m) * np.linalg.norm(P, axis=0)
        corr = (m @ P) / np.where(den > 0, den, np.inf)
        i = int(np.argmax(corr))
        # parabolic refinement on the circular grid
        l, r = corr[(i - 1) % len(corr)], corr[(i + 1) % len(corr)]
        denom = l - 2 * corr[i] + r
        shift = 0.5 * (l - r) / denom if denom != 0 else 0.0
        return float((ANGLES[i] + shift * (ANGLES[1] - ANGLES[0])) % 360.0), float(corr[i])
