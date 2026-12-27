from pathlib import Path

import numpy as np
import pytest

ROOT = Path(__file__).resolve().parents[1]
pytestmark = pytest.mark.skipif(not (ROOT / 'sim' / 'out' / 'espar_design.npz').exists(),
                                reason='run sim/espar_design.py first')


@pytest.fixture(scope='module')
def be():
    from dashboard.backend import SimBackend
    return SimBackend(seed=0)


def test_tick_reports_everything_the_dashboard_draws(be):
    d = be.tick()
    for k in ('mode', 'state', 'pattern_db', 'j_db', 'activity', 'spec_f', 'spec_db', 'pareto_sir',
              'pareto_sens', 'pareto_now', 'loss_pct', 'doa'):
        assert k in d
    assert len(d['pattern_db']) == 72 and len(d['activity']) == 6


def test_starts_in_communication_with_a_good_sir(be):
    d = be.tick()
    assert d['mode'].value == 'comm'
    omni = be.sim.true_sir_db(be.omni)
    assert be.sim.true_sir_db(d['state']) - omni > 5


def test_motion_switches_to_isac_and_back(be):
    from dr_ant.supervisor import Mode
    be.person_on = True
    modes = [be.tick(dt=1.0)['mode'] for _ in range(4)]
    assert Mode.ISAC in modes
    be.person_on = False
    modes = [be.tick(dt=1.0)['mode'] for _ in range(12)]
    assert modes[-1] == Mode.COMM


def test_sensing_state_trades_sir_for_echo(be):
    from dr_ant.supervisor import Mode
    be.set_mode(Mode.SENSE)
    be.auto = False
    d = be.tick()
    assert d['pareto_now'][1] > be._sens[be.omni] + 10      # echo/direct far above the omni state
    assert d['pareto_now'][0] < be._sir[be.omni]            # at the cost of the SIR
    be.set_mode(Mode.COMM)
    be.auto = True


def test_rotor_comb_is_detected_in_the_sensing_state(be):
    from dr_ant.supervisor import Mode
    be.set_mode(Mode.SENSE)
    be.auto = False
    be.rotor_on = True
    hits = [be.tick()['comb_detected'] for _ in range(4)]
    be.rotor_on = False
    assert any(hits)
