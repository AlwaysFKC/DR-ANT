import numpy as np
import pytest

from dr_ant import sense, supervisor as sv
from dr_ant.antenna import index_to_state


def _comb_series(f0, rng, seconds=2.0, rate=500.0, amp=0.5, noise=1.0, harmonics=3):
    n = rng.poisson(rate * seconds)
    t = np.sort(rng.uniform(0, seconds, n))
    x = rng.normal(0, noise, n)
    for h in range(1, harmonics + 1):
        x += amp / h * np.cos(2 * np.pi * h * f0 * t + rng.uniform(0, 6.28))
    return t, x


def test_comb_detector_finds_the_fundamental():
    rng = np.random.default_rng(3)
    det = sense.CombDetector()
    for f0 in (40.0, 80.0, 133.5):
        t, x = _comb_series(f0, rng)
        r = det.statistic(t, x)
        assert abs(r.f0_hz - f0) <= 1.0, (f0, r)
        assert r.stat_db > 10


def test_false_alarm_rate_follows_the_calibration():
    """Property of the detector: with the threshold set for Pfa = 5% on noise-only windows, fresh
    noise-only windows exceed it at about that rate (and clearly less than 12%)."""
    rng = np.random.default_rng(11)
    det = sense.CombDetector()

    def noise_window():
        n = rng.poisson(1000)
        return np.sort(rng.uniform(0, 2, n)), rng.normal(0, 1, n)

    det.calibrate([noise_window() for _ in range(300)], pfa=0.05)
    fresh = [det.statistic(*noise_window()).detected for _ in range(300)]
    assert np.mean(fresh) <= 0.12


def test_weak_comb_is_detected_after_calibration():
    rng = np.random.default_rng(5)
    det = sense.CombDetector()
    det.calibrate([(lambda n: (np.sort(rng.uniform(0, 2, n)), rng.normal(0, 1, n)))(rng.poisson(1000))
                   for _ in range(200)], pfa=0.05)
    hits = [det.statistic(*_comb_series(80.0, rng, amp=0.35)).detected for _ in range(30)]
    assert np.mean(hits) >= 0.8


def test_pc1_recovers_a_common_modulation():
    rng = np.random.default_rng(1)
    n, nsc = 600, 64
    s = np.sin(2 * np.pi * 7 * np.arange(n) / 200.0)
    A = 20 + rng.normal(0, 0.3, (n, nsc)) + np.outer(s, rng.uniform(0.5, 1.5, nsc))
    x = sense.pc1(A)
    assert abs(np.corrcoef(x, s)[0, 1]) > 0.9


def test_motion_snr_rises_only_in_the_limb_band():
    rng = np.random.default_rng(2)
    t = np.arange(0, 20, 0.01)
    quiet = rng.normal(0, 1, len(t))
    moving = quiet + 3 * np.sin(2 * np.pi * 1.2 * t)
    assert sense.motion_snr_db(t, moving) > sense.motion_snr_db(t, quiet) + 10
    # a rise of both bands together (the noise floor moved) is NOT a detection
    louder = 3 * quiet
    assert abs(sense.motion_snr_db(t, louder) - sense.motion_snr_db(t, quiet)) < 3


def test_window_activity_is_zero_db_on_the_baseline_and_grows_with_motion():
    rng = np.random.default_rng(4)
    empty = 20 + rng.normal(0, 0.5, (400, 64))
    b = sense.baseline_std(empty)
    assert abs(sense.window_activity_db(20 + rng.normal(0, 0.5, (40, 64)), b)) < 2
    moving = 20 + rng.normal(0, 0.5, (40, 64)) + 2.0 * rng.normal(0, 1, (40, 1))
    assert sense.window_activity_db(moving, b) > 6


# ---- supervisor
def test_pareto_front_is_non_dominated():
    sir = np.array([10, 5, 0, -5, 8, 2.0])
    sens = np.array([-10, -4, 0, 5, -12, -9.0])
    f = sv.pareto_front(sir, sens)
    for i in f:
        assert not any((sir[j] >= sir[i] and sens[j] >= sens[i]) and (sir[j] > sir[i] or sens[j] > sens[i])
                       for j in range(len(sir)))
    assert list(f) == [0, 1, 2, 3]


def test_pareto_pick_ends():
    p = sv.ParetoFront.from_points(np.array([10, 5, 0, -5.0]), np.array([-10, -4, 0, 5.0]))
    assert p.pick(1.0) == 0 and p.pick(0.0) == 3
    assert p.pick(0.5) in (1, 2)


def test_interleaver_fraction_and_spacing():
    il = sv.Interleaver(10, 20, 0.3)
    s = il.schedule(1000)
    assert abs(s.count(20) / 1000 - 0.3) < 0.01
    runs = max(len(r) for r in ''.join('b' if x == 20 else 'a' for x in s).replace('a', ' ').split())
    assert runs == 1  # the B frames never come in bursts at 30%


def test_firmware_commands_match_the_protocol():
    cmds = sv.Interleaver(4095, 0, 0.3).firmware_commands(cycle_frames=10)
    assert cmds == ['sched clear', 'sched add 3 3 3 3 3 3 7', 'sched add 0 0 0 0 0 0 3', 'sched run']


def test_supervisor_transitions_with_hysteresis():
    s = sv.Supervisor(sv.SupervisorConfig(activity_hold_s=5.0, refine_min_gap_s=2.0))
    s.set_reference(15.0, t=0.0)
    assert s.step(1.0, 14.0, 0.0) == []                                  # small SIR dip: nothing
    a = s.step(3.0, 9.0, 0.0)
    assert [x.kind for x in a] == ['refine']                              # SIR fell by 6 dB
    s.set_reference(15.0, t=3.0)
    a = s.step(4.0, 15.0, 9.0, active_beam=120)                           # motion appears
    assert s.mode == sv.Mode.ISAC and [x.kind for x in a] == ['set_mode', 'focus']
    assert s.step(6.0, 15.0, 4.5) == [] and s.mode == sv.Mode.ISAC        # between on/off: stays
    assert s.step(8.0, 15.0, 1.0) == [] and s.mode == sv.Mode.ISAC        # quiet, but hold time not over
    a = s.step(13.5, 15.0, 1.0)
    assert s.mode == sv.Mode.COMM and a[0].kind == 'set_mode'


def test_supervisor_manual_mode_does_not_switch():
    s = sv.Supervisor(sv.SupervisorConfig(auto=False))
    assert s.step(1.0, 10.0, 20.0) == [] and s.mode == sv.Mode.COMM
