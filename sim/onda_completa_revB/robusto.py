"""Bobina y condensador que mejor aguantan tolerancias, para una antena y un brazo ya simulados.
  python robusto.py a0 a1 b c [lu]"""
import sys
from ciclo import *

A, B = Global(*sys.argv[1:3]), Brazo(*sys.argv[3:5]); lu = float(sys.argv[5]) if len(sys.argv) > 5 else -.28


def caso(l, c, du=0., ron=13., coff=140e-15):
    r = []
    for fi in range(3):
        s, g, _ = A.estados(B.cargas(A.F[fi], l, c, lu + du, ron=ron, coff=coff), fi)
        r.append(resumen(s, g))
    return float(np.dot([.15, .7, .15], [puntos(x) for x in r])), r


# bobina y condensador +-0.1, union de modelos +-0.1 nH, interruptor +-20 %
DES = [dict(dl=.1), dict(dl=-.1), dict(dc=.1), dict(dc=-.1), dict(du=.1), dict(du=-.1), dict(ron=16.), dict(ron=10.5), dict(coff=170e-15), dict(coff=110e-15)]
if __name__ == '__main__':
    T = sorted(((caso(l, c)[0], l, c) for l in LS for c in CS), reverse=True)
    f = []
    for n, l, c in T[:14] + [x for x in T[14:] if x[1:] in ((1.8, .7), (2.2, 1.))]:
        q = []
        for d in DES:
            d = dict(d); q.append(caso(l + d.pop('dl', 0), c + d.pop('dc', 0), **d))
        f.append((min(x[0] for x in q), n, l, c, min(x[1][1]['estados'] for x in q), min(x[1][1].get('ganancia_min', -99) for x in q)))
    for p, n, l, c, e, g in sorted(f, reverse=True):
        r = caso(l, c)[1]
        print(f'{l} nH {c} pF nota {n:.2f} peor {p:.2f} | peor caso 5.5: {e:.0f} estados, {g} dBi | nominal 5.5:', {k: float(v) for k, v in r[1].items()}, '| 5.18', r[0]['estados'], r[0].get('ganancia_min'), '| 5.825', r[2]['estados'], r[2].get('ganancia_min'), flush=True)
