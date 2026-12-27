"""ISAC supervisor: Pareto front between communication and sensing, packet interleaving and
the automatic mode switching (docs/plan-de-trabajo.md, T5.4)."""
from __future__ import annotations

from dataclasses import dataclass
from enum import Enum
from typing import List, Optional, Sequence, Tuple

import numpy as np

from .antenna import index_to_state


class Mode(Enum):
    COMM = 'comm'
    SENSE = 'sense'
    ISAC = 'isac'


# ----------------------------------------------------------------------------- Pareto
def pareto_front(x: np.ndarray, y: np.ndarray, ok: Optional[np.ndarray] = None) -> np.ndarray:
    """Indices of the non-dominated points when both x and y are to be maximized, sorted by
    decreasing x (best communication first)."""
    idx = np.where(ok)[0] if ok is not None else np.arange(len(x))
    order = idx[np.argsort(-x[idx], kind='stable')]
    best, keep = -np.inf, []
    for i in order:
        if y[i] > best:
            keep.append(int(i))
            best = y[i]
    return np.array(keep, dtype=int)


@dataclass
class ParetoFront:
    """Measured trade-off: sir (communication figure) and sens (sensing figure) per state index."""
    states: np.ndarray   # state indices on the front, best communication first
    sir_db: np.ndarray
    sens_db: np.ndarray

    @classmethod
    def from_points(cls, sir: np.ndarray, sens: np.ndarray, ok: Optional[np.ndarray] = None) -> 'ParetoFront':
        f = pareto_front(sir, sens, ok)
        return cls(f, sir[f], sens[f])

    def pick(self, alpha: float) -> int:
        """alpha = 1: best communication; alpha = 0: best sensing; in between: along the front."""
        alpha = float(np.clip(alpha, 0.0, 1.0))
        i = int(round((1.0 - alpha) * (len(self.states) - 1)))
        return int(self.states[i])


# ----------------------------------------------------------------------------- interleaving
@dataclass
class Interleaver:
    """Alternates two antenna states so that a fraction `frac_b` of the frames use state b."""
    state_a: int
    state_b: int
    frac_b: float

    def schedule(self, n: int) -> List[int]:
        out, acc = [], 0.0
        for _ in range(n):
            acc += self.frac_b
            if acc >= 0.5:  # error-accumulation (Bresenham) keeps the pattern evenly spread
                out.append(self.state_b)
                acc -= 1.0
            else:
                out.append(self.state_a)
        return out

    def firmware_commands(self, cycle_frames: int = 20) -> List[str]:
        """`sched` commands for the firmware: one dwell of each state per cycle."""
        nb = int(round(self.frac_b * cycle_frames))
        nb = min(max(nb, 1), cycle_frames - 1)
        na = cycle_frames - nb
        fmt = lambda i: ' '.join(str(c) for c in index_to_state(i))
        return ['sched clear', f'sched add {fmt(self.state_a)} {na}', f'sched add {fmt(self.state_b)} {nb}',
                'sched run']


# ----------------------------------------------------------------------------- state machine
@dataclass
class SupervisorConfig:
    j_drop_db: float = 3.0          # SIR fall that triggers a new refinement
    refine_min_gap_s: float = 2.0
    activity_on_db: float = 6.0
    activity_off_db: float = 3.0    # lower than "on": hysteresis
    activity_hold_s: float = 5.0
    auto: bool = True


@dataclass
class Action:
    kind: str                       # 'refine' | 'set_mode' | 'focus'
    mode: Optional[Mode] = None
    beam: Optional[int] = None


class Supervisor:
    def __init__(self, cfg: Optional[SupervisorConfig] = None):
        self.cfg = cfg or SupervisorConfig()
        self.mode = Mode.COMM
        self.j_ref: Optional[float] = None
        self._last_refine = -1e9
        self._last_active = -1e9

    def set_reference(self, j_db: float, t: float) -> None:
        """Call after a refinement finishes."""
        self.j_ref = j_db
        self._last_refine = t

    def force_mode(self, mode: Mode) -> None:
        self.mode = mode

    def step(self, t: float, j_db: float, activity_db: float, active_beam: Optional[int] = None) -> List[Action]:
        """One supervisory step. `j_db` is the current SIR (A over B); `activity_db` the largest
        beam activity of the last map."""
        acts: List[Action] = []
        c = self.cfg
        # communication health
        if self.mode in (Mode.COMM, Mode.ISAC) and self.j_ref is not None:
            if j_db < self.j_ref - c.j_drop_db and t - self._last_refine >= c.refine_min_gap_s:
                acts.append(Action('refine'))
                self._last_refine = t
        if not c.auto:
            return acts
        # sensing triggers
        if activity_db >= c.activity_on_db:
            self._last_active = t
            if self.mode == Mode.COMM:
                self.mode = Mode.ISAC
                acts.append(Action('set_mode', mode=Mode.ISAC))
            if active_beam is not None:
                acts.append(Action('focus', beam=active_beam))
        elif self.mode in (Mode.ISAC, Mode.SENSE):
            quiet = activity_db < c.activity_off_db
            if quiet and t - self._last_active >= c.activity_hold_s:
                self.mode = Mode.COMM
                acts.append(Action('set_mode', mode=Mode.COMM))
        return acts
