"""Closed-loop communication mode against the simulated room (model results, not measurements).

Acceptance numbers come from tools/explore_comm.py (10 random placements, seed 0): median SIR gain
over the omni state 18.5 dB, 90% of placements reach 10 dB, 3.2 s per run. The thresholds below are
looser than that on purpose, so the test guards against regressions without tuning to one seed.
"""
from pathlib import Path

import numpy as np
import pytest

from dr_ant.antenna import Codebook, OMNI, angdiff, state_to_index

ROOT = Path(__file__).resolve().parents[1]
pytestmark = pytest.mark.skipif(not (ROOT / 'sim' / 'out' / 'espar_design.npz').exists(),
                                reason='run sim/espar_design.py first')


@pytest.fixture(scope='module', params=['nec', 'ems_15'])
def world(request):
    """The same acceptance runs on the NEC-2 patterns and on the full-wave (openEMS, 1.5 mm) ones."""
    from dr_ant.simsrc import SimScene
    model = request.param
    sfx = model[3:]
    if model != 'nec' and not (ROOT / 'sim' / 'out' / f'espar_ems{sfx}.npz').exists():
        pytest.skip('run sim/ems/post_ems.py first')
    sim = SimScene(seed=0, model=model)
    book = 'codebook.json' if model == 'nec' else f'codebook_ems{sfx}.json'
    cb = Codebook.load(ROOT / 'sim' / 'out' / book)
    bank = sim.pattern_bank([state_to_index(s) for s in cb.beams().values()])
    return sim, cb, bank


def _runs(world, n=10, seed=0):
    from dr_ant.comm import CommController
    from dr_ant.simsrc import MAC_A, MAC_B
    sim, cb, bank = world
    rng = np.random.default_rng(seed)
    omni = state_to_index(OMNI)
    out = []
    for _ in range(n):
        while True:
            a, b = rng.uniform(0, 360, 2)
            if angdiff(a, b) >= 60:
                break
        sim.place('A', a, rng.uniform(1.5, 4.0))
        sim.place('B', b, rng.uniform(1.0, 3.0))
        r = CommController(sim, cb, bank, MAC_A, MAC_B).run(passes=1)
        out.append({
            'gain_cb': sim.true_sir_db(state_to_index(cb.beam_null(r.doa_a, r.doa_b)[1])) - sim.true_sir_db(omni),
            'gain_final': sim.true_sir_db(r.final_state) - sim.true_sir_db(omni),
            'elapsed': r.elapsed_s,
            'rssi_a': r.rssi_a_final,
        })
    return out


def test_sir_improvement_over_omni(world):
    runs = _runs(world)
    gain = np.array([r['gain_final'] for r in runs])
    assert np.median(gain) >= 10.0
    assert np.mean(gain >= 10.0) >= 0.7


def test_refinement_does_not_hurt_on_average(world):
    runs = _runs(world, seed=1)
    d = np.array([r['gain_final'] - r['gain_cb'] for r in runs])
    assert np.median(d) >= 0.0


def test_convergence_time_under_five_seconds(world):
    runs = _runs(world, seed=2)
    assert max(r['elapsed'] for r in runs) < 5.0


def test_desired_link_stays_above_the_noise(world):
    runs = _runs(world, seed=3)
    assert all(r['rssi_a'] > -80.0 for r in runs)  # nulling B must not bury A
