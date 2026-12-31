"""Inductancia del puerto del hueco que queda contada en los dos modelos: la que iguala el modelo unido con la simulacion directa de valida.py.
  python ajusta.py brazo cierre valida"""
import sys

import numpy as np
from scipy.optimize import least_squares

from une import s_a_y, w_


def ajuste(b, c, v):
    v, b, c = np.load(v), np.load(b), np.load(c)
    y1 = lambda s: (1 - s) / (1 + s) / 50

    def e(L):
        o = []
        for n, f in enumerate(v['F']):
            i = int(np.argmin(abs(b['freq'] - f)))
            Y = s_a_y((b['S'][i] + b['S'][i].T) / 2)
            ya = 1 / (1 / (y1(v['u'][n, 0]) - y1(c['S'][i, 0, 0])) + 1j * w_(f) * L * 1e-9)
            R = Y[1:, 1:] - np.outer(Y[1:, 0], Y[0, 1:]) / (Y[0, 0] + ya)
            o.append(np.linalg.solve(np.eye(7) + 50 * R, np.eye(7) - 50 * R)[:, 0] - v['d'][n])
        return np.array(o)
    r = least_squares(lambda p: np.r_[e(p[0]).real.ravel(), e(p[0]).imag.ravel()], [0.])
    return float(r.x[0]), float(abs(e(0.)).max()), float(abs(e(r.x[0])).max())


if __name__ == '__main__':
    print('inductancia %.3f nH, diferencia maxima antes %.4f y despues %.4f' % ajuste(*sys.argv[1:4]))
