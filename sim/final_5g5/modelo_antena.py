"""Modelo de antena corregido a 5.5 GHz (auditoria del 30 dic 2026). MODELO, NO MEDICION. Lo usan todos los scripts de esta carpeta.
1) Interruptor: la hoja de datos del BGSA143GL10 (rev. 2.2) da 2.05 dB tipicos de insercion y 7.3 dB de retorno a 5-6 GHz: cerca de 19% disipado.
   Los 1.15 ohm son resistencia en continua y solo explican 2%. RON = 13 ohm efectivos reproduce esa disipacion (supone que toda ocurre en el chip: caso prudente).
2) Matriz S de openEMS: tenia error de reciprocidad de 0.10 y un valor singular de 1.08 (mas potencia de salida que de entrada).
   Se promedia con la simetria de la antena (giros de 60 grados y espejo) y reciprocidad, se limita a pasiva y los campos no radian mas de lo que entra.
3) Antena fija de comparacion: las seis varillas en 2.2 nH, el estado sin direccion preferida con mejor nivel; 'todo apagado' era una referencia peor.
RON_OHM=1.15 y ANTENA_CRUDA=1 recuperan el modelo anterior."""
import os
import sys
from pathlib import Path

import numpy as np

sys.path[:0] = [str(Path(__file__).resolve().parents[1]), str(Path(__file__).resolve().parents[1] / 'ems')]
import waves  # noqa: E402
from ems_antenna import EmsAntenna  # noqa: E402

RON = float(os.environ.get('RON_OHM', 13))
CRUDA = os.environ.get('ANTENA_CRUDA') == '1'
FIJA = [3] * 6 if CRUDA else [1] * 6


def cargas(f, l=2.2e-9, c=1.0e-12, ron=None, lvia=.8e-9, coff=140e-15):
    """(corto, bobina, condensador, todo apagado) vistos desde la varilla. l y c pueden ser matrices."""
    w = 2 * np.pi * f
    ron = RON if ron is None else ron
    par = lambda *z: 1 / sum(1 / x for x in z)
    off = -1j / (w * coff)
    t = (0, w * l / 35 + 1j * w * l, .3 - 1j / (w * c))
    return np.array([1j * w * lvia + par(ron + x, off, off, off) for x in t] + [1j * w * lvia + off / 4])


def simetrica(S):
    o = S.copy()
    o[0, 1:] = o[1:, 0] = (S[0, 1:].mean() + S[1:, 0].mean()) / 2
    R = S[1:, 1:]
    m = [np.mean([R[(i + d) % 6, i] for i in range(6)]) for d in range(6)]
    m = [(m[d] + m[-d % 6]) / 2 for d in range(6)]
    o[1:, 1:] = [[m[(i - j) % 6] for j in range(6)] for i in range(6)]
    return o


def fisica(S, Ft, Fp, th, ph):
    S = simetrica(S)
    u, s, v = np.linalg.svd(S)
    S = (u * np.minimum(s, .995)) @ v
    S = (S + S.T) / 2
    P = waves.power_matrix(Ft, Fp, th, ph) * 2 * waves.Z0                 # potencia radiada / incidente
    Q = np.eye(7) - S.conj().T @ S                                       # lo que entra
    L = np.linalg.cholesky(Q)
    Li = np.linalg.inv(L)
    lam, U = np.linalg.eigh(Li @ P @ Li.conj().T)
    V = Li.conj().T @ U                                                  # V^H Q V = 1, V^H P V = lam
    T = V @ np.diag(np.minimum(1, 1 / np.sqrt(np.maximum(lam, 1e-9)))) @ np.linalg.inv(V)
    return S, np.tensordot(T.T, Ft, 1), np.tensordot(T.T, Fp, 1), lam


class Antena(EmsAntenna):
    """Misma interfaz que EmsAntenna. zs: 4 cargas, o (6, 4) si cambian de varilla a varilla."""
    def __init__(self, npz, zs):
        zs = np.asarray(zs)
        super().__init__(npz=npz, zs=zs if zs.ndim == 1 else zs[0])
        if CRUDA:
            return
        self.S, self.Ft, self.Fp, self.lam_pot = fisica(self.S, self.Ft, self.Fp, self.TH, self.PH)
        z = zs[self.combos] if zs.ndim == 1 else zs[np.arange(6), self.combos]
        a, b = waves.solve_waves(self.S, z)
        self.a, self.b, self.gam = a, b, abs(b[:, 0])
        i = int(np.argmin(abs(self.TH - 90)))
        et, ep = a @ self.Ft[:, i], a @ self.Fp[:, i]
        self.g = np.sqrt(4 * np.pi * (abs(et) ** 2 + abs(ep) ** 2) / waves.ETA * waves.Z0) * np.exp(1j * np.angle(et))
        self.ok = self.gam < .5
