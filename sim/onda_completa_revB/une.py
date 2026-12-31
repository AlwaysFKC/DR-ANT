"""Une la antena completa (antena.py) con el brazo (brazo.py) y calcula las cargas reales que ve cada varilla."""
import itertools
import sys
from pathlib import Path

import numpy as np

w_ = lambda f: 2 * np.pi * f


def s_a_y(S, z0=50.):
    I = np.eye(len(S))
    return np.linalg.solve(I + S, I - S) / z0


def chip(f, on, ron=13., coff=140e-15, rsh=5.9):
    """BGSA143GL10: nodos RFC, RF1, RF2, RF3, GND. on = 0,1,2 rama cerrada; None = todas abiertas. RF4 abierta no se usa."""
    Y = np.zeros((5, 5), complex)

    def ad(a, b, y):
        Y[a, a] += y; Y[b, b] += y; Y[a, b] -= y; Y[b, a] -= y
    for k in range(3):
        if k == on:
            ad(0, k + 1, 1 / ron)
        else:
            ad(0, k + 1, 1j * w_(f) * coff); ad(k + 1, 4, 1 / rsh)
    ad(0, 4, 1 / (1 / (1j * w_(f) * coff) + rsh))                          # la cuarta rama
    return Y


def zl(f, l, q=35, srf=15.5e9):
    x = w_(f) * l * 1e-9
    return 1 / (1 / (1j * x + x / q) + 1j * w_(f) / (l * 1e-9 * w_(srf) ** 2))


def zc(f, c, r=.3):
    return r + 1 / (1j * w_(f) * c * 1e-12)


LU = -.28                                                                # nH: inductancia del puerto del hueco, contada en los dos modelos. Sale de valida.py + ajusta.py


class Brazo:
    def __init__(self, npz, cierre):
        d, c = np.load(npz), np.load(cierre)
        self.F, self.S, self.C = d['freq'], d['S'], c['S'][:, 0, 0]
        self.rec = float(abs(self.S - self.S.transpose(0, 2, 1)).max())
        self.sv = float(np.linalg.svd(self.S, compute_uv=False).max())

    def cargas(self, f, l, c, lu=None, **kw):
        """Impedancia en el hueco para (corto, bobina, condensador, todo abierto)."""
        i = int(np.argmin(abs(self.F - f)))
        S = (self.S[i] + self.S[i].T) / 2
        Y = s_a_y(S)
        yc = (1 - self.C[i]) / (1 + self.C[i]) / 50
        o = []
        for on in (0, 1, 2, None):
            T = np.zeros((7, 7), complex)
            T[:5, :5] = chip(f, on, **kw); T[5, 5] = 1 / zl(f, l); T[6, 6] = 1 / zc(f, c)
            y = Y[0, 0] - Y[0, 1:] @ np.linalg.solve(Y[1:, 1:] + T, Y[1:, 0])
            o.append(1 / (1 / (1 / y + 1j * w_(f) * (LU if lu is None else lu) * 1e-9) - yc))
        return np.array(o)


if __name__ == '__main__':
    b = Brazo('b.npz', 'c.npz')
    print('error de reciprocidad', round(b.rec, 4), ' capacidad de las tapas %.3f pF' % (((1 - b.C[np.argmin(abs(b.F - 5.5e9))]) / (1 + b.C[np.argmin(abs(b.F - 5.5e9))]) / 50).imag / w_(5.5e9) * 1e12))
    for l, c in ((1.8, .7), (2.2, 1.)):
        print(l, c, np.round(b.cargas(5.5e9, l, c), 1))
