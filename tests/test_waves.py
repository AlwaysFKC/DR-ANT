"""The wave-domain algebra (used for the openEMS data) must reproduce the NEC-2 network solution
of sim/espar_nec.py exactly when fed with the NEC data. Same physics, two formulations."""
import sys
from pathlib import Path

import numpy as np
import pytest

ROOT = Path(__file__).resolve().parents[1]
NPZ = ROOT / 'sim' / 'out' / 'espar_design.npz'
pytestmark = pytest.mark.skipif(not NPZ.exists(), reason='run sim/espar_design.py first')

sys.path.insert(0, str(ROOT / 'sim'))
sys.path.insert(0, str(ROOT / 'sim' / 'ems'))


@pytest.fixture(scope='module')
def nec():
    import waves
    from espar_nec import solve, termination_set, TH, ETA
    d = np.load(NPZ)
    fi = 1
    Y, Et, Ep = d[f'Y_{fi}'], d[f'Et_{fi}'], d[f'Ep_{fi}']
    S, Ft = waves.embedded_from_short_circuit(Y, Et)
    _, Fp = waves.embedded_from_short_circuit(Y, Ep)
    zs = np.array(termination_set('sp4t:4.7:1.0', float(d['freqs'][fi])))
    return dict(waves=waves, solve=solve, S=S, Ft=Ft, Fp=Fp, Y=Y, Et=Et, Ep=Ep, zs=zs, TH=d['TH'])


def test_s_matrix_is_symmetric_and_passive(nec):
    S = nec['S']
    # NEC discretizes the ground grid, so reciprocity and passivity hold to a few percent only
    assert np.allclose(S, S.T, atol=0.03)
    assert np.max(np.linalg.svd(S, compute_uv=False)) <= 1.03


def test_input_reflection_matches_nec(nec):
    rng = np.random.default_rng(0)
    combos = rng.integers(0, 4, size=(200, 6))
    loads = nec['zs'][combos]
    a, b = nec['waves'].solve_waves(nec['S'], loads)
    _, _, zin = nec['solve'](nec['Y'], loads)
    gam_nec = (zin - 50) / (zin + 50)
    np.testing.assert_allclose(b[:, 0], gam_nec, atol=1e-6)


def test_patterns_match_nec_up_to_a_constant(nec):
    rng = np.random.default_rng(1)
    combos = rng.integers(0, 4, size=(60, 6))
    loads = nec['zs'][combos]
    w = nec['waves']
    a, _ = w.solve_waves(nec['S'], loads)
    V, _, _ = nec['solve'](nec['Y'], loads)
    ti = 18  # theta = 90 deg
    et_w = np.tensordot(a, nec['Ft'][:, ti, :], axes=(1, 0))
    et_n = np.tensordot(V, nec['Et'][:, ti, :], axes=(1, 0))
    for n in range(len(combos)):
        k = np.argmax(np.abs(et_n[n]))
        ratio = et_n[n, k] / et_w[n, k]
        np.testing.assert_allclose(et_n[n], ratio * et_w[n], rtol=1e-6, atol=1e-9 * np.abs(et_n[n]).max())


def test_realized_gain_matches_nec_definition(nec):
    """Realized gain from the wave formulation equals NEC's directivity x efficiency x (1-|G|^2)."""
    from espar_nec import gains, power_matrix
    w = nec['waves']
    rng = np.random.default_rng(2)
    combos = rng.integers(0, 4, size=(40, 6))
    loads = nec['zs'][combos]
    a, b = w.solve_waves(nec['S'], loads)
    g_w = 10 * np.log10(np.maximum(w.realized_gain_lin(a, nec['Ft'][:, 18, :], nec['Fp'][:, 18, :]), 1e-6))
    V, I, zin = nec['solve'](nec['Y'], loads)
    M = power_matrix(nec['Et'], nec['Ep'])
    g_n, gam, eff = gains(V, I, zin, loads, nec['Et'], nec['Ep'], M, 18)
    # NEC `gains` is 4 pi U / P_accepted times (1-|G|^2): already a realized gain that includes the
    # dissipation in the loads, which is exactly the wave-domain definition.
    mask = g_n > -15  # skip deep nulls, where the two discretizations differ by a fraction of a dB
    np.testing.assert_allclose(g_w[mask], g_n[mask], atol=0.15)
