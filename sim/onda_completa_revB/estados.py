"""Los 4096 estados con la placa real: junta las corridas de antena.py con las cargas de brazo.py.
La antena tiene (casi) simetria de 60 grados: la columna y el campo del puerto 1 se giran para los otros cinco."""
import itertools
import json
import sys

import numpy as np

from une import Brazo

ETA, Z0 = 376.730313, 50.


class Global:
    def __init__(self, a0, a1):
        c, r = np.load(a0), np.load(a1)
        self.F, self.TH, self.PH = c['freq'], c['theta'], c['phi']
        n = len(self.F)
        S = np.zeros((n, 7, 7), complex)
        S[:, :, 0] = c['s_col']
        for k in range(1, 7):
            S[:, 0, k] = r['s_col'][:, 0]
            for j in range(1, 7):
                S[:, j, k] = r['s_col'][:, 1 + (j - k) % 6]
        self.bruta = S
        self.asim = float(np.std(S[:, 1:, 0], axis=1).max())             # cuanto difieren las seis varillas vistas desde el centro
        self.rec = float(abs(S - S.transpose(0, 2, 1)).max())
        self.S = np.array([self.sim(s) for s in S])
        self.sv = float(np.linalg.svd(self.S, compute_uv=False).max())
        st = int(round(60 / (self.PH[1] - self.PH[0])))
        self.Ft = np.stack([c['E_theta']] + [np.roll(r['E_theta'], k * st, -1) for k in range(6)], 1)
        self.Fp = np.stack([c['E_phi']] + [np.roll(r['E_phi'], k * st, -1) for k in range(6)], 1)
        self.combos = np.array(list(itertools.product(range(4), repeat=6)))

    @staticmethod
    def sim(S):
        o = S.copy()
        o[0, 1:] = o[1:, 0] = (S[0, 1:].mean() + S[1:, 0].mean()) / 2
        m = [np.mean([S[1 + (i + d) % 6, 1 + i] for i in range(6)]) for d in range(6)]
        m = [(m[d] + m[-d % 6]) / 2 for d in range(6)]
        o[1:, 1:] = [[m[(i - j) % 6] for j in range(6)] for i in range(6)]
        return o

    def estados(self, zs, fi=1):
        """zs: 4 cargas (corto, L, C, abierto). Devuelve reflexion y ganancia realizada en el horizonte cada 5 grados, en dB."""
        zs = np.asarray(zs)
        z = zs[self.combos] if zs.ndim == 1 else zs[np.arange(6), self.combos]
        G = np.zeros((4096, 7, 7), complex)
        G[:, range(1, 7), range(1, 7)] = (z - Z0) / (z + Z0)
        e = np.zeros((4096, 7, 1), complex); e[:, 0] = 1
        a = np.linalg.solve(np.eye(7) - G @ self.S[fi], e)[..., 0]
        g0 = abs(a @ self.S[fi][0])
        i = int(np.argmin(abs(self.TH - 90)))
        et, ep = a @ self.Ft[fi][:, i], a @ self.Fp[fi][:, i]
        return 20 * np.log10(g0), 10 * np.log10(4 * np.pi * (abs(et) ** 2 + abs(ep) ** 2) / ETA * Z0), a


def resumen(s11, g, lim=-6.):
    ok = np.where(s11 < lim)[0]
    if len(ok) < 5:
        return dict(estados=len(ok))
    h = g[ok][:, ::6]
    o = dict(estados=len(ok), menos10=int((s11 < -10).sum()), ganancia_min=h.max(0).min(), ganancia_max=h.max(0).max())
    for s in (60, 90, 120, 180):
        o[f'contraste_{s}'] = float(np.median([np.where(h[:, i] >= h[:, i].max() - 1.5, h[:, i] - np.maximum(h[:, (i + s // 30) % 12], -25), -99).max() for i in range(12)]))
    return {k: round(float(v), 1) for k, v in o.items()}


if __name__ == '__main__':
    A, B = Global('a0.npz', 'a1.npz'), Brazo('b.npz', 'c.npz')
    print('calidad: reciprocidad antena', round(A.rec, 3), 'brazo', round(B.rec, 4), 'valor singular', round(A.sv, 3), 'diferencia entre varillas', round(A.asim, 4))
    for l, c in ((1.8, .7), (2.2, 1.0)):
        for fi in (0, 1, 2):
            s, g, _ = A.estados(B.cargas(A.F[fi], l, c), fi)
            print(l, c, f'{A.F[fi]/1e9:.3f} GHz', 'mejor reflexion %.1f dB' % s.min(), resumen(s, g))
