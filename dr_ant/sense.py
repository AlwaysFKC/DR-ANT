"""Sensing mode: motion activity per beam and the rotor harmonic-comb detector.

Two different features, because they need different observation times:
  * `window_activity_db`  - short windows (about 200 ms per beam). Std of the amplitude inside the
    window relative to an empty-room baseline (the "delta H" feature of Santoboni 2022). Used for
    the angular activity map, where the six beams are visited in turn.
  * `motion_snr_db` and `CombDetector` - long continuous series on one antenna state: limb band
    (0.5-3 Hz) against a control band (10-20 Hz), and Lomb-Scargle harmonic comb for the rotor.
"""
from __future__ import annotations

from dataclasses import dataclass
from typing import Dict, Optional, Sequence, Tuple

import numpy as np
from scipy.signal import lombscargle

from .frames import LLTF_USABLE


# ----------------------------------------------------------------------------- series
def pc1(amps: np.ndarray, usable: Optional[np.ndarray] = LLTF_USABLE) -> np.ndarray:
    """First principal component of the subcarrier amplitudes over time (frames x subcarriers).
    The result is a single mean-free series."""
    A = np.asarray(amps, dtype=float)
    if usable is not None and A.shape[1] > int(np.max(usable)):
        A = A[:, usable]
    A = A - A.mean(axis=0, keepdims=True)
    if A.shape[0] < 3:
        return np.zeros(A.shape[0])
    _, _, vt = np.linalg.svd(A, full_matrices=False)
    x = A @ vt[0]
    return x - x.mean()


def resample_uniform(t: np.ndarray, x: np.ndarray, fs: float) -> Tuple[np.ndarray, np.ndarray]:
    tu = np.arange(t[0], t[-1], 1.0 / fs)
    return tu, np.interp(tu, t, x)


def band_power(x: np.ndarray, fs: float, f_lo: float, f_hi: float) -> float:
    n = len(x)
    X = np.fft.rfft((x - x.mean()) * np.hanning(n))
    f = np.fft.rfftfreq(n, 1.0 / fs)
    m = (f >= f_lo) & (f <= f_hi)
    return float(np.sum(np.abs(X[m]) ** 2)) if m.any() else 0.0


def motion_snr_db(t: np.ndarray, x: np.ndarray, fs: float = 100.0) -> float:
    """Power in the limb band (0.5-3 Hz) over a control band (10-20 Hz) where no limb motion lives.
    A rise of both bands together means the noise floor moved, not a detection (gotcha 6)."""
    tu, xu = resample_uniform(np.asarray(t, float), np.asarray(x, float), fs)
    if len(xu) < int(4 * fs):
        raise ValueError('need at least 4 s of data')
    return 10 * np.log10(band_power(xu, fs, 0.5, 3.0) / max(band_power(xu, fs, 10.0, 20.0), 1e-12))


def window_activity_db(amps: np.ndarray, baseline_std: float) -> float:
    """20 log10 of the within-window amplitude std (mean over usable subcarriers) over the empty
    baseline. 0 dB = same as the empty room."""
    A = np.asarray(amps, dtype=float)
    if A.shape[1] > int(np.max(LLTF_USABLE)):
        A = A[:, LLTF_USABLE]
    if A.shape[0] < 4:
        return float('nan')
    s = float(np.mean(np.std(A, axis=0, ddof=1)))
    return 20 * np.log10(max(s, 1e-9) / max(baseline_std, 1e-9))


def baseline_std(amps: np.ndarray) -> float:
    A = np.asarray(amps, dtype=float)
    if A.shape[1] > int(np.max(LLTF_USABLE)):
        A = A[:, LLTF_USABLE]
    return float(np.mean(np.std(A, axis=0, ddof=1)))


def activity_map(per_beam: Dict[int, np.ndarray], baselines: Dict[int, float]) -> Dict[int, float]:
    """Beam azimuth (deg) -> activity (dB over the empty room)."""
    return {b: window_activity_db(a, baselines[b]) for b, a in per_beam.items()}


# ----------------------------------------------------------------------------- rotor comb
@dataclass
class CombResult:
    stat_db: float
    f0_hz: float
    detected: bool


class CombDetector:
    """Harmonic-comb statistic on a Lomb-Scargle periodogram (packets arrive at random times).

    stat = 10 log10( mean power at f0, 2 f0, ..., n f0 / median power ). The line spacing of a
    rotor is N_blades * rev/s, so f0 is searched between `f_lo` and `f_hi`."""

    def __init__(self, f_lo: float = 20.0, f_hi: float = 200.0, harmonics: int = 4,
                 fmax: float = 800.0, df: float = 0.5, threshold_db: float = 10.0):
        self.f_lo, self.f_hi, self.n_h = f_lo, f_hi, harmonics
        self.fmax, self.df = fmax, df
        self.threshold_db = threshold_db
        self.f = np.arange(2.0, fmax, df)

    def periodogram(self, t: np.ndarray, x: np.ndarray) -> np.ndarray:
        t = np.asarray(t, float)
        t = t - t.mean()
        x = np.asarray(x, float)
        x = x - x.mean()
        return lombscargle(t, x, 2 * np.pi * self.f, normalize=False)

    def statistic(self, t: np.ndarray, x: np.ndarray) -> CombResult:
        p = self.periodogram(t, x)
        noise = max(float(np.median(p)), 1e-30)
        f0s = np.arange(self.f_lo, self.f_hi, self.df)
        stat = np.full(len(f0s), -np.inf)
        for i, f0 in enumerate(f0s):
            idx = [int(round((h * f0 - self.f[0]) / self.df)) for h in range(1, self.n_h + 1)
                   if h * f0 < self.fmax - self.df]
            if idx:
                stat[i] = np.mean(p[idx]) / noise
        j = int(np.argmax(stat))
        s_db = 10 * np.log10(max(stat[j], 1e-12))
        return CombResult(s_db, float(f0s[j]), s_db >= self.threshold_db)

    def calibrate(self, noise_windows: Sequence[Tuple[np.ndarray, np.ndarray]], pfa: float = 0.05,
                  margin_db: float = 0.0) -> float:
        """Set the threshold from windows without target so that about `pfa` of them exceed it."""
        stats = [self.statistic(t, x).stat_db for t, x in noise_windows]
        self.threshold_db = float(np.quantile(stats, 1 - pfa)) + margin_db
        return self.threshold_db
