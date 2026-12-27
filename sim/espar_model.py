"""First-order model of a 7-element ESPAR (1 fed monopole + 6 loaded parasitics).

Purpose: check, before any full-wave simulation, that a digitally switched
reactive termination per parasitic element (4 states) can steer a beam AND place a
null on a second direction at 2.45 GHz, and quantify how much is lost compared with
a continuous reactance (varactor) design.

Model (standard ESPAR theory, see docs/05-referencias.md):
  - monopoles of height lambda/4 over an infinite ground plane (image theory)
  - mutual impedance of two monopoles = 1/2 of the mutual impedance of two
    side-by-side lambda/2 dipoles (induced EMF method, Balanis)
  - currents:  I = (Z + diag(0, jX1..jX6))^-1 * [V, 0, ..., 0]
  - far field: F = f(theta) * sum_n I_n exp(j k r_n sin(theta) cos(phi - phi_n))
Limits (stated in the docs): thin lossless wires, infinite ground, no feed
network, no coupling to the PCB/bias lines. Full-wave (openEMS) must confirm.
"""
from __future__ import annotations

import itertools
import json
import sys
from pathlib import Path

import numpy as np
from scipy.optimize import minimize
from scipy.special import sici

C0 = 299_792_458.0
F0 = 2.45e9
LAM = C0 / F0
K = 2 * np.pi / LAM
ETA = 376.730313
NULL_FLOOR_DBI = -25.0  # a real null is never deeper than this (tolerances, PCB coupling)


def dipole_mutual(d: float) -> complex:
    """Mutual impedance of two parallel side-by-side half-wave dipoles at spacing d."""
    L = LAM / 2
    kd = K * d
    u1 = K * (np.sqrt(d * d + L * L) + L)
    u2 = K * (np.sqrt(d * d + L * L) - L)
    si0, ci0 = sici(kd)
    si1, ci1 = sici(u1)
    si2, ci2 = sici(u2)
    r = 30 * (2 * ci0 - ci1 - ci2)
    x = -30 * (2 * si0 - si1 - si2)
    return complex(r, x)


Z_SELF_MONO = complex(36.5, 21.25)  # half of 73 + j42.5


def build_geometry(radius: float):
    pos = [(0.0, 0.0)]
    for n in range(6):
        a = np.deg2rad(60 * n)
        pos.append((radius * np.cos(a), radius * np.sin(a)))
    return np.array(pos)


def build_z(pos: np.ndarray) -> np.ndarray:
    n = len(pos)
    z = np.zeros((n, n), dtype=complex)
    for i in range(n):
        for j in range(n):
            if i == j:
                z[i, j] = Z_SELF_MONO
            else:
                d = float(np.hypot(*(pos[i] - pos[j])))
                z[i, j] = 0.5 * dipole_mutual(d)
    return z


# ---------------------------------------------------------------- pattern grid
TH = np.deg2rad(np.arange(2.5, 90.0, 2.5))  # theta from zenith, upper hemisphere
PH = np.deg2rad(np.arange(0, 360, 5.0))
PH_AZ = np.deg2rad(np.arange(0, 360, 1.0))


def element_pattern(theta: np.ndarray) -> np.ndarray:
    s = np.sin(theta)
    s = np.where(s < 1e-6, 1e-6, s)
    return np.cos(np.pi / 2 * np.cos(theta)) / s


class Espar:
    def __init__(self, radius_lambda: float = 0.25):
        self.radius = radius_lambda * LAM
        self.pos = build_geometry(self.radius)
        self.z = build_z(self.pos)
        self.ph_n = np.arctan2(self.pos[:, 1], self.pos[:, 0])
        self.r_n = np.hypot(self.pos[:, 0], self.pos[:, 1])
        # steering matrices for the azimuth cut (theta = 90 deg) and the full grid
        self.a_az = np.exp(1j * K * self.r_n[None, :] * np.cos(PH_AZ[:, None] - self.ph_n[None, :]))
        tt, pp = np.meshgrid(TH, PH, indexing="ij")
        self.tt, self.pp = tt, pp
        sin_t = np.sin(tt)[..., None]
        self.a_full = np.exp(1j * K * self.r_n * sin_t * np.cos(pp[..., None] - self.ph_n))
        self.f_full = element_pattern(tt)
        self.w = np.sin(tt) * np.deg2rad(2.5) * np.deg2rad(5.0)

    def currents(self, loads: np.ndarray, r_loss: float = 2.0):
        """loads: 6 complex reactances (jX). r_loss: series loss per loaded element (ohm, switch + chip L/C)."""
        x = np.zeros(7, dtype=complex)
        x[1:] = loads + r_loss
        i = np.linalg.solve(self.z + np.diag(x), np.r_[1.0, np.zeros(6)])
        return i

    def metrics(self, loads: np.ndarray, r_loss: float = 2.0):
        i = self.currents(loads, r_loss)
        zin = 1.0 / i[0]
        gam = (zin - 50) / (zin + 50)
        p_in = 0.5 * np.real(i[0].conjugate() * 1.0)
        p_loss = 0.5 * r_loss * np.sum(np.abs(i[1:]) ** 2)
        eff = max(0.0, 1 - p_loss / p_in) if p_in > 0 else 0.0
        # directivity on hemisphere
        fld = (self.a_full @ i) * self.f_full
        u = np.abs(fld) ** 2
        p_rad = np.sum(u * self.w)
        d_lin = 4 * np.pi * u / p_rad  # directivity, power radiated only in the upper hemisphere
        az = np.abs((self.a_az @ i)) ** 2  # theta = 90 deg, f(theta)=1
        d_az = 4 * np.pi * az / p_rad
        return {
            "zin": zin,
            "gamma": float(np.abs(gam)),
            "eff": eff,
            "d_az_dbi": 10 * np.log10(np.maximum(d_az, 1e-12)),
            "d_max_dbi": 10 * np.log10(d_lin.max()),
        }


def realized_az(m) -> np.ndarray:
    """Realized gain (dBi) over azimuth: directivity x efficiency x (1 - |gamma|^2)."""
    g = m["d_az_dbi"] + 10 * np.log10(max(m["eff"], 1e-6) * max(1 - m["gamma"] ** 2, 1e-6))
    return np.maximum(g, NULL_FLOOR_DBI)


def main(out_dir: Path):
    out_dir.mkdir(parents=True, exist_ok=True)
    sp = Espar(0.25)

    # sanity: monopole alone (all parasitics open) -> hemisphere directivity ~ 5.16 dBi
    open_load = np.full(6, -1j * 2000.0)
    m0 = sp.metrics(open_load)
    print(f"sanity: all open -> Dmax = {m0['d_max_dbi']:.2f} dBi (theory 5.16), Zin = {m0['zin']:.1f}")

    # four termination states per element (to be realized with SP4T switch + chip L/C)
    state_sets = {
        "A: short/open/+50j/-50j": np.array([0.0, -2000.0, 50.0, -50.0]),
        "B: short/open/+25j/-100j": np.array([0.0, -2000.0, 25.0, -100.0]),
        "C: +100j/+30j/-30j/-100j": np.array([100.0, 30.0, -30.0, -100.0]),
    }
    results = {}
    angles = np.arange(0, 360, 1)
    for name, xs in state_sets.items():
        loads_all = [1j * np.array(c) for c in itertools.product(xs, repeat=6)]
        gains = np.zeros((len(loads_all), 360))
        gam = np.zeros(len(loads_all))
        for idx, ld in enumerate(loads_all):
            m = sp.metrics(ld)
            gains[idx] = realized_az(m)
            gam[idx] = m["gamma"]
        ok = gam < 0.5  # return loss > 6 dB
        results[name] = (gains, gam, ok, loads_all)
        print(f"\nstate set {name}: {ok.sum()}/{len(ok)} configs with return loss > 6 dB")
        # best beam in 6 directions, and best beam+null pairs
        for phi_b in range(0, 360, 60):
            g = gains[ok][:, phi_b]
            print(f"  beam {phi_b:3d} deg: max realized gain {g.max():5.2f} dBi")
        for delta in (60, 90, 120, 180):
            vals = []
            for phi_b in range(0, 360, 30):
                phi_n = (phi_b + delta) % 360
                sir = gains[ok][:, phi_b] - gains[ok][:, phi_n]
                vals.append(sir.max())
            vals = np.array(vals)
            print(f"  beam/null separation {delta:3d} deg: best G_beam - G_null = "
                  f"min {vals.min():5.1f} / median {np.median(vals):5.1f} / max {vals.max():5.1f} dB")

    # continuous-reactance upper bound (varactor-like), multi-start Nelder-Mead
    rng = np.random.default_rng(1)

    def cost(x, phi_b, phi_n):
        m = sp.metrics(1j * np.clip(x, -150, 150))
        g = realized_az(m)
        pen = 0.0 if m["gamma"] < 0.5 else 40 * (m["gamma"] - 0.5)
        return -(g[phi_b] - g[phi_n]) + pen

    print("\ncontinuous reactance (-150..150 j ohm), best G_beam - G_null (dB):")
    for delta in (60, 90, 120, 180):
        best = -1e9
        for _ in range(12):
            x0 = rng.uniform(-100, 100, 6)
            r = minimize(cost, x0, args=(0, delta), method="Nelder-Mead",
                         options={"maxiter": 800, "xatol": 0.1, "fatol": 0.01})
            best = max(best, -r.fun)
        print(f"  separation {delta:3d} deg: {best:5.1f} dB")

    # plots + machine-readable summary for the docs
    try:
        import matplotlib
        matplotlib.use("Agg")
        import matplotlib.pyplot as plt

        name = "B: short/open/+25j/-100j"
        gains, gam, ok, loads_all = results[name]

        # beam statistics for state set B (best-gain config per direction)
        print("\nset B beam statistics (best-gain config per direction):")
        for phi_b in range(0, 360, 60):
            idx = np.where(ok)[0][np.argmax(gains[ok][:, phi_b])]
            g = gains[idx]
            half = g[phi_b] - 3.0
            lo = hi = 0
            while g[(phi_b + hi + 1) % 360] >= half and hi < 180: hi += 1
            while g[(phi_b - lo - 1) % 360] >= half and lo < 180: lo += 1
            print(f"  beam {phi_b:3d}: peak {g[phi_b]:.1f} dBi, HPBW {lo+hi+1} deg, "
                  f"front/back {g[phi_b]-g[(phi_b+180)%360]:.1f} dB, min {g.min():.1f} dBi")
        fig = plt.figure(figsize=(11, 4.5))
        ax = fig.add_subplot(1, 2, 1, projection="polar")
        for phi_b in range(0, 360, 60):
            idx = np.where(ok)[0][np.argmax(gains[ok][:, phi_b])]
            ax.plot(np.deg2rad(angles), np.maximum(gains[idx], -20), label=f"{phi_b} deg")
        ax.set_rlim(-20, 10)
        ax.set_title("Six steered beams (model, state set B)", fontsize=9)
        ax.legend(fontsize=6, loc="lower left")
        ax2 = fig.add_subplot(1, 2, 2, projection="polar")
        phi_b, phi_n = 0, 120
        sir = gains[ok][:, phi_b] - gains[ok][:, phi_n]
        idx = np.where(ok)[0][np.argmax(sir)]
        ax2.plot(np.deg2rad(angles), gains[idx], label="beam 0 / null 120 (red: null direction)")
        ax2.plot(np.deg2rad(angles), np.full(360, 5.16), "k--", lw=0.8, label="monopole")
        ax2.set_rlim(-25, 10)
        ax2.axvline(np.deg2rad(phi_n), color="r", lw=0.8, ls=":")
        ax2.set_title("Beam at 0 deg, null at 120 deg", fontsize=9)
        ax2.legend(fontsize=6, loc="lower left")
        fig.tight_layout()
        fig.savefig(out_dir / "espar_model_patterns.png", dpi=140)
    except Exception as exc:  # plotting is optional
        print("plot skipped:", exc)


if __name__ == "__main__":
    main(Path(sys.argv[1]) if len(sys.argv) > 1 else Path(__file__).parent / "out")



