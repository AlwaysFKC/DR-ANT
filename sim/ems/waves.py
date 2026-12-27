"""Wave-domain network algebra for the 7-port ESPAR (numpy only; runs in .venv).

Given the S-matrix of the antenna with 50-ohm ports at the base of every monopole and the
*embedded* far fields F_k (unit incident voltage wave at port k, the other ports matched),
any set of lumped terminations on the six parasitic ports is solved exactly:

    Gamma = diag(0, G_1 ... G_6),   G_k = (Z_k - Z0) / (Z_k + Z0)
    a = (I - Gamma S)^-1 e_0        incident waves, the receiver port (0) driven with a_0 = 1
    b = S a                          outgoing waves,  Gamma_in = b_0
    E = sum_k a_k F_k                far field

Realized gain uses the available power |a_0|^2 / (2 Z0). The same algebra works for the NEC
short-circuit data (Y matrix), which is how it is validated (tests/test_waves.py).
"""
from __future__ import annotations

import numpy as np

Z0 = 50.0
ETA = 376.730313


def y_to_s(Y: np.ndarray, z0: float = Z0) -> np.ndarray:
    n = Y.shape[0]
    I = np.eye(n)
    return (I - z0 * Y) @ np.linalg.inv(I + z0 * Y)


def embedded_from_short_circuit(Y: np.ndarray, E_sc: np.ndarray, z0: float = Z0):
    """NEC data: E_sc[j] is the field for V_j = 1 V with the other ports shorted.
    Returns (S, F) with F_k = sum_j (delta_jk + S_jk) E_j."""
    S = y_to_s(Y, z0)
    n = S.shape[0]
    F = np.tensordot((np.eye(n) + S).T, E_sc, axes=(1, 0))
    return S, F


def gamma_of_load(z: np.ndarray, z0: float = Z0) -> np.ndarray:
    z = np.asarray(z, dtype=complex)
    return (z - z0) / (z + z0)


def solve_waves(S: np.ndarray, load_z: np.ndarray, z0: float = Z0):
    """load_z: (n_states, 6) impedances terminating the parasitic ports.
    Returns a (n_states, 7), b (n_states, 7)."""
    load_z = np.atleast_2d(load_z)
    n_states, n_par = load_z.shape
    n = n_par + 1
    G = np.zeros((n_states, n, n), dtype=complex)
    idx = np.arange(1, n)
    G[:, idx, idx] = gamma_of_load(load_z, z0)
    A = np.eye(n)[None] - G @ S[None]
    e0 = np.zeros((n_states, n, 1), dtype=complex)
    e0[:, 0, 0] = 1.0
    a = np.linalg.solve(A, e0)[..., 0]
    b = a @ S.T
    return a, b


def realized_gain_lin(a: np.ndarray, F_theta: np.ndarray, F_phi: np.ndarray, z0: float = Z0) -> np.ndarray:
    """Realized gain (linear, includes mismatch) over the field grid, for each state.
    F_* have shape (7, ...); returns (n_states, ...)."""
    et = np.tensordot(a, F_theta, axes=(1, 0))
    ep = np.tensordot(a, F_phi, axes=(1, 0))
    u = (np.abs(et) ** 2 + np.abs(ep) ** 2) / (2 * ETA)
    p_avail = 1.0 / (2 * z0)
    return 4 * np.pi * u / p_avail


def power_matrix(F_theta: np.ndarray, F_phi: np.ndarray, theta_deg: np.ndarray, phi_deg: np.ndarray) -> np.ndarray:
    """M[k, l] = integral of conj(F_k) . F_l over the sphere / (2 eta): P_rad = a^H M a."""
    dth = np.deg2rad(np.mean(np.diff(theta_deg)))
    dph = np.deg2rad(np.mean(np.diff(phi_deg)))
    w = np.sin(np.deg2rad(theta_deg))[:, None] * dth * dph * np.ones(len(phi_deg))[None, :]
    return (np.einsum('kab,lab,ab->kl', F_theta.conj(), F_theta, w) +
            np.einsum('kab,lab,ab->kl', F_phi.conj(), F_phi, w)) / (2 * ETA)
