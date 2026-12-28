"""Data source for the dashboard: simulated now, the serial receiver later.

SimBackend wires the simulated room (dr_ant.simsrc) to the real control code (dr_ant.comm,
dr_ant.sense, dr_ant.supervisor). Everything it reports is a MODEL result, except the control logic
itself. The person/activity model is illustrative: a moving person raises the activity of the beams
that look at it, scaled by the beam gain toward the person.
"""
from __future__ import annotations

from pathlib import Path
from typing import Dict, List, Optional

import numpy as np

from dr_ant.antenna import ANGLES, Codebook, OMNI, state_to_index
from dr_ant.comm import CommController
from dr_ant.sense import CombDetector
from dr_ant.simsrc import MAC_A, MAC_B, SimScene
from dr_ant.supervisor import Interleaver, Mode, ParetoFront, Supervisor, SupervisorConfig

ROOT = Path(__file__).resolve().parents[1]
CACHE = ROOT / 'data' / 'cache'
BEAM_STEP = 60  # the activity map visits six beams


class SimBackend:
    def __init__(self, seed: int = 0, model: str = 'nec'):
        self.sim = SimScene(seed=seed, model=model)
        self.sc = self.sim.sc
        self.model = model
        self.cb = Codebook.load(ROOT / 'sim' / 'out' / (f'codebook_ems{model[3:]}.json' if model.startswith('ems') else 'codebook.json'))
        beams = self.cb.beams()
        self.beam_deg = [d for d in sorted(beams) if d % BEAM_STEP == 0]
        self.beam_state = {d: state_to_index(beams[d]) for d in self.beam_deg}
        self.bank = self.sim.pattern_bank([state_to_index(s) for s in beams.values()])
        self.sup = Supervisor(SupervisorConfig())
        self.mode = Mode.COMM
        self.alpha = 1.0
        self.auto = True
        self.t = 0.0
        self.omni = state_to_index(OMNI)
        self.comm_state = self.omni
        self.state = self.omni
        self.person_on = False
        self.person_az = 120.0
        self.rotor_on = False
        self.rng = np.random.default_rng(seed + 1)
        self.j_hist: List[float] = []
        self.comm_runs = 0
        self.last_comm = None
        self.det = CombDetector(threshold_db=12.0)
        self._spec = None
        self._spec_age = 99
        self.pareto = self._load_pareto()
        self._run_comm()

    # ---- setup
    def _load_pareto(self) -> ParetoFront:
        CACHE.mkdir(parents=True, exist_ok=True)
        f = CACHE / f'pareto_{self.model}.npz'
        if f.exists():
            d = np.load(f)
            sir, sens = d['sir'], d['sens']
        else:
            sir, sens = self.sc.pareto(self.sim.ant)
            np.savez(f, sir=sir, sens=sens)
        self._sir, self._sens = sir, sens
        return ParetoFront.from_points(sir, sens, self.sim.ant.ok)

    def _run_comm(self) -> None:
        ctl = CommController(self.sim, self.cb, self.bank, MAC_A, MAC_B)
        self.last_comm = ctl.run(passes=1)
        self.comm_state = self.last_comm.final_state
        self.sup.set_reference(self.last_comm.j_final, self.t)
        self.comm_runs += 1

    # ---- user actions
    def set_mode(self, mode: Mode) -> None:
        self.mode = mode
        self.sup.force_mode(mode)

    def move_tx(self, key: str, az: float, dist: float) -> None:
        self.sim.place(key, az, dist)

    # ---- one step
    def _activity(self, state_idx: int) -> Dict[int, float]:
        out = {}
        sens_bonus = 0.0
        if state_idx in self.pareto.states:
            i = int(np.where(self.pareto.states == state_idx)[0][0])
            sens_bonus = 0.25 * (self.pareto.sens_db[i] - self._sens[self.omni])
        for d in self.beam_deg:
            g2 = float(np.abs(self.sim.ant.pattern(self.beam_state[d], self.person_az)) ** 2)
            moving = 1.0 if self.person_on else 0.0
            out[d] = 10 * np.log10(1 + 40.0 * g2 * moving * 10 ** (sens_bonus / 10)) + self.rng.normal(0, 0.7)
        return out

    def _spectrum(self, state_idx: int):
        if self._spec is None or self._spec_age >= 3 or self._spec[0] != (state_idx, self.rotor_on):
            sig = 1e-3 if self.rotor_on else 0.0
            t, x = self.sc.rotor_series(self.sim.ant, state_idx, 500, 2.0, sig, 2400, agc='lock')
            r = self.det.statistic(t, x)
            p = self.det.periodogram(t, x)
            self._spec = ((state_idx, self.rotor_on), self.det.f, 10 * np.log10(p / np.median(p) + 1e-12), r)
            self._spec_age = 0
        self._spec_age += 1
        return self._spec

    def tick(self, dt: float = 0.3) -> dict:
        self.t += dt
        # communication health of the state we are using
        ctl = CommController(self.sim, self.cb, self.bank, MAC_A, MAC_B)
        j, ra = ctl.j(self.state)
        act = self._activity(self.state)
        beam_hot = max(act, key=act.get)
        actions = self.sup.step(self.t, j, act[beam_hot], beam_hot) if self.auto else []
        for a in actions:
            if a.kind == 'refine':
                self._run_comm()
            elif a.kind == 'set_mode' and a.mode is not None:
                self.mode = a.mode
        # state for the current mode
        if self.mode == Mode.COMM:
            self.state = self.comm_state
        elif self.mode == Mode.SENSE:
            self.state = self.pareto.pick(0.0)
        else:
            self.state = self.pareto.pick(self.alpha)
        j, ra = ctl.j(self.state)
        self.j_hist.append(float(j) if np.isfinite(j) else 0.0)
        self.j_hist = self.j_hist[-120:]
        key, f, pdb, comb = self._spectrum(self.state)
        pat = self.sim.pattern_db(self.state)
        # frame loss shown is the model's: loss grows when the wanted signal approaches the noise floor
        loss = float(np.clip(100 * 10 ** (-(ra + 85) / 10), 0, 100)) if np.isfinite(ra) else 100.0
        i_now = np.where(self.pareto.states == self.state)[0]
        return dict(
            t=self.t, mode=self.mode, state=self.state, pattern_db=pat, angles=ANGLES, j_db=float(j),
            rssi_a=float(ra), loss_pct=loss, j_hist=list(self.j_hist), activity=act, beam_hot=beam_hot,
            spec_f=f, spec_db=pdb, comb_db=comb.stat_db, comb_f0=comb.f0_hz, comb_detected=comb.detected,
            pareto_sir=self.pareto.sir_db, pareto_sens=self.pareto.sens_db, pareto_all=(self._sir, self._sens),
            pareto_now=(float(self._sir[self.state]), float(self._sens[self.state])),
            on_front=bool(len(i_now)), comm_runs=self.comm_runs, doa=(self.last_comm.doa_a, self.last_comm.doa_b),
            actions=[a.kind for a in actions],
        )
