"""Escribe contraste_antena.m con los datos y valores de referencia del proyecto. MODELO, NO MEDICION.
Referencia de la parte B: NEC-2 con las mismas siete varillas sobre plano de tierra infinito (lo que MATLAB resuelve como dipolos).
Uso: GHZ=5.5 ECO_DB=11 python genera_m.py"""
import itertools
import sys
from pathlib import Path

import numpy as np

A = Path(__file__).resolve().parent
sys.path[:0] = [str(A.parent / 'final_5g5'), str(A.parent)]
import modelo_antena as MA  # noqa: E402
import version_unida as V  # noqa: E402
import espar_nec as E  # noqa: E402
from PyNEC import nec_context  # noqa: E402

F, C0 = 5.5e9, 299792458.0
ZL = MA.cargas(F)
CO = np.array(list(itertools.product(range(4), repeat=6)))
PH = np.arange(0, 360, 5.)


def estados(S, G, zl, z0):
    """S 7x7, G campo a horizonte (7 x angulos) con |G|^2 = ganancia por onda incidente. Devuelve reflexion y ganancia realizada."""
    r = (zl - z0) / (zl + z0)
    gam, g = np.zeros(4096), np.zeros((4096, G.shape[1]))
    for n, c in enumerate(CO):
        D = np.diag(r[c])
        a = np.linalg.solve(np.eye(6) - D @ S[1:, 1:], D @ S[1:, 0])
        gam[n] = abs(S[0, 0] + S[0, 1:] @ a)
        g[n] = abs(G[0] + a @ G[1:]) ** 2
    return gam, g


def nec_infinito():
    """Siete varillas de 12.8 mm sobre tierra perfecta infinita. Y por excitacion de cada puerto con los otros en corto."""
    lam = C0 / F
    Y, Es = np.zeros((7, 7), complex), []
    for j in range(7):
        c = nec_context()
        g = c.get_geometry()
        pos = [(0, 0)] + [(13.6e-3 * np.cos(np.pi / 3 * k), 13.6e-3 * np.sin(np.pi / 3 * k)) for k in range(6)]
        for t, (x, y) in enumerate(pos):
            g.wire(t + 1, 11, x, y, 0., x, y, 12.8e-3, .45e-3, 1., 1.)
        c.geometry_complete(1)
        c.gn_card(1, 0, 0, 0, 0, 0, 0, 0)
        c.ex_card(0, j + 1, 1, 0, 1., 0, 0, 0, 0, 0)
        c.fr_card(0, 1, F / 1e6, 0)
        c.rp_card(0, 1, 72, 0, 0, 0, 0, 90., 0., 0., 5., 0, 0)
        q = c.get_structure_currents(0)
        I, tag = np.array(q.get_current()), np.array(q.get_current_segment_tag())
        Y[:, j] = [I[np.where(tag == k + 1)[0][0]] for k in range(7)]
        Es.append(np.array(c.get_radiation_pattern(0).get_e_theta()).ravel())
    Es = np.array(Es)
    U = np.eye(7)
    S = (U - 50 * Y) @ np.linalg.inv(U + 50 * Y)
    # onda incidente 1 en el puerto k: V = (I+S) e_k ; potencia incidente = 1/(2*50)
    G = ((U + S).T @ Es) * np.sqrt(4 * np.pi / (2 * E.ETA) * 2 * 50)
    return S, G


def m(M, d=5):
    return '[' + ';...\n'.join(' '.join(f'{x.real:.{d}f}{x.imag:+.{d}f}i' for x in f) for f in np.atleast_2d(M)) + ']'


if __name__ == '__main__':
    a = MA.Antena(V.NPZ if hasattr(V, 'NPZ') else A.parent / 'out/espar_ems_15.npz', ZL)
    i = int(np.argmin(abs(a.TH - 90)))
    k = np.sqrt(4 * np.pi / MA.waves.ETA * MA.waves.Z0)
    idx = [int(np.argmin(abs(np.asarray(a.PH) - p))) for p in PH]
    assert np.allclose(np.asarray(a.PH)[idx], PH)
    pol = np.sum(abs(a.Fp[:, i]) ** 2) / np.sum(abs(a.Ft[:, i]) ** 2)
    Go = k * a.Ft[:, i][:, idx]
    gamo, go = estados(a.S, Go, ZL, 50)
    assert np.allclose(gamo, a.gam, atol=1e-9)
    print('potencia cruzada / principal', pol, 'error contra el modelo', np.max(abs(go - abs(a.g[:, idx]) ** 2)))
    Sn, Gn = nec_infinito()
    gamn, gn = estados(Sn, Gn, ZL, 50)
    cA, cB = 0, 24                                                      # 0 y 120 grados
    cand = np.where(gamo < .5)[0]
    cand = cand[go[cand, cA] >= go[cand, cA].max() / 10 ** .1]          # a menos de 1 dB del mejor haz
    haz = cand[np.argmin(go[cand, cB])]
    fijo = int(np.where((CO == 1).all(1))[0][0])

    def ref(gam, g):
        db = lambda x: 10 * np.log10(x)
        f = lambda n: [20 * np.log10(gam[n])] + [db(g[n, j]) for j in (0, 12, 24, 36)]
        return np.array([f(fijo), f(haz)]), [int((gam < .5).sum()), db(g[gam < .5].max()), db(g.max())]
    Ro, to = ref(gamo, go)
    Rn, tn = ref(gamn, gn)
    print('openEMS', Ro.round(2), to, '\nNEC infinito', Rn.round(2), tn, '\nestado', CO[haz], 'S NEC', abs(Sn).round(3)[0], 'pasiva', np.linalg.svd(Sn)[1].max())
    t = (A / 'plantilla.m').read_text(encoding='utf8')
    num = lambda M: '[' + ';'.join(' '.join(f'{x:.2f}' for x in f) for f in np.atleast_2d(M)) + ']'
    for q, v in {'@ZL@': m(ZL, 4), '@S@': m(a.S), '@G@': m(Go), '@FIJO@': str(fijo + 1), '@HAZ@': str(haz + 1), '@RO@': num(Ro), '@TO@': num(to), '@RN@': num(Rn), '@TN@': num(tn),
                 '@SN@': m(Sn, 4)}.items():
        t = t.replace(q, v)
    assert '@' not in t.replace('@(', '')
    (A / 'contraste_antena.m').write_text(t, encoding='ascii', newline='\n')
