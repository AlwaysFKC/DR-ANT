import numpy as np
from hypothesis import given, settings, strategies as st

from dr_ant import antenna as an
from dr_ant.seq import loss_from_sequence


# ---- sequence loss
def test_no_loss():
    s = loss_from_sequence(range(100, 200))
    assert (s.received, s.lost) == (100, 0)


def test_gap_counts_missing_frames():
    s = loss_from_sequence([1, 2, 3, 7, 8])
    assert (s.received, s.lost) == (5, 3)
    assert s.loss_rate == 3 / 8


def test_wrap_at_4096():
    s = loss_from_sequence([4094, 4095, 0, 1, 3])
    assert (s.received, s.lost) == (5, 1)


def test_retries_do_not_count_as_new_frames():
    s = loss_from_sequence([5, 6, 6, 7], retry=[False, False, True, False])
    assert (s.received, s.lost, s.retries, s.duplicates) == (3, 0, 1, 1)


def test_reordering_is_ignored():
    s = loss_from_sequence([10, 11, 13, 12, 14])
    assert s.lost == 1 and s.duplicates == 1  # 12 is counted lost when 13 arrives; late 12 is ignored


@given(st.integers(0, 4095), st.lists(st.booleans(), min_size=2, max_size=300))
@settings(max_examples=60, deadline=None)
def test_loss_matches_the_frames_we_dropped(start, keep):
    """Property: when frames are only dropped (never reordered), counted losses equal the dropped
    ones between the first and last frame heard."""
    keep = [True] + keep[:-1] + [True]
    seqs = [(start + i) % 4096 for i, k in enumerate(keep) if k]
    s = loss_from_sequence(seqs)
    assert s.lost == keep.count(False)
    assert s.received == keep.count(True)


# ---- antenna state helpers
@given(st.integers(0, 4095))
def test_state_index_roundtrip(i):
    assert an.state_to_index(an.index_to_state(i)) == i


def test_state_index_convention_matches_the_simulation():
    import itertools
    combos = list(itertools.product(range(4), repeat=6))  # same order as sim/isac_scene.py
    for i in (0, 1, 4, 100, 4095):
        assert combos[i] == an.index_to_state(i)


def test_ctl_word_matches_firmware_mapping():
    # state (0,1,2,3,0,1): element k uses bits 3k..3k+2 with CTL0 at 3k; codes 000,001,010,100
    expected = (0b000 << 0) | (0b001 << 3) | (0b010 << 6) | (0b100 << 9) | (0b000 << 12) | (0b001 << 15)
    assert an.ctl_word((0, 1, 2, 3, 0, 1)) == expected
    assert an.ctl_word(an.OMNI) == 0b100_100_100_100_100_100


def test_ppcc_recovers_the_angle_of_an_ideal_pattern_bank():
    ang = an.ANGLES
    # 12 synthetic cardioid-like beams every 30 degrees
    bank = {}
    for k, c in enumerate(range(0, 360, 30)):
        bank[k] = 10 * np.log10(0.05 + (0.5 + 0.5 * np.cos(np.radians(ang - c))) ** 2)
    pb = an.PatternBank(bank)
    for true in (0, 33, 90, 172, 250, 355):
        i = int(round(true / 5)) % 72
        meas = {k: float(p[i]) for k, p in bank.items()}
        est, corr = pb.estimate_doa(meas)
        assert an.angdiff(est, true) <= 3.0
        assert corr > 0.99
