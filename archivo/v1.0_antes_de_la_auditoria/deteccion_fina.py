"""Deteccion con los 4096 estados y con mas tiempo, sin piezas nuevas. MODELO, NO MEDICION.
Se comparan sobre LAS MISMAS escenas:
  base      barrido actual: solo estados adaptados (325), router medido con error de -20 dB
  4096      igual, pero eligiendo entre los 4096
  4096+7s   los 4096, con el router despejado con las 7 senales (64 mediciones, tabla con 5% de error) y los 30 mejores por sector vueltos a medir (error 0.3 dB, piso -35 dB)
Tiempo total 9 s (3 vueltas a los seis sectores y 6 mas a los dos mejores) o 27 s (9 y 18). Horario real de cada tramo; intermitencia hasta 30 s.
Umbral (5%) con la mitad de las escenas sin helice; falsas alarmas con la OTRA mitad.
Uso: GHZ=5.5 ECO_DB=11 NZ=400 ND=100 python deteccion_fina.py 6m|10m|15m PROCESOS   (10 min por grupo; GUARDA=carpeta guarda las escenas)"""
import json
import os
import sys
import time
from multiprocessing import Pool

import numpy as np
import casos_dificiles as D
import rumbo_fino as B

V, K = D.V, D.K
n, fr, t, Z, k, lam, AV = V.n, V.fr, V.t, V.Z, V.k, V.lam, V.AV
T9 = np.r_[np.arange(3) * 1.8, 5.4 + .6 * np.arange(6)]
T27 = np.r_[np.arange(9) * 1.8, 16.2 + .6 * np.arange(18)]
GR = {'6m': ((5, 6, 6), [('5"', 'constante'), ('5"', 'intermitente')]),
      '10m': ((8, 10, 10), [('5"', 'constante'), ('5"', 'intermitente')]),
      '15m': ((10, 15, 15), [('5"', 'constante'), ('10"', 'intermitente')])}
CFG = [('base', T9), ('base', T27), ('4096', T9), ('4096+7s', T9), ('4096+7s', T27)]


def escena(a):
    sem, sig, Rp, pf, geo = a
    F = V.F
    r = np.random.default_rng(sem)
    d, R1, R2 = geo
    A = V.ant('ems')
    PT = B.tabla()[2] if B.POOL == 'todos' else None
    N = 10 ** ((-95 - (10 + 20 * np.log10(lam / (4 * np.pi * d)))) / 10)
    u = lambda: r.uniform(0, 360)
    G = lambda s, x: np.sqrt(s / (4 * np.pi)) * d / (R1 * x)
    aA = u(); aD = aA + r.uniform(45, 315); aB = aA + r.uniform(60, 300)
    az = [aA] + [u() for _ in range(8)]; hh = np.r_[1, .12 * Z(r, 8)]
    bz = [aB] + [u() for _ in range(5)]; bb = np.r_[1, np.ones(5) * 10 ** (-13 / 20)] * 10 ** (-35 / 20)
    af, a1, a2 = u(), u(), u(); ff = [(r.uniform(50, 90), 1.)]
    al = np.arange(4096)
    g = lambda i, zz: np.stack([A.pattern(i, p) for p in zz], -1)
    hs = g(al, az) @ hh; rms = np.sqrt(np.mean(abs(hs) ** 2)); otros = (abs(g(al, bz) * bb) ** 2).sum(-1) / AV + N / AV
    LGn = (PT * B.error_cal(r, 4096))[:, ::30] ** 2                      # ganancia hacia los 6 sectores segun la tabla (1 dB de error)
    e0 = abs(hs + Z(r, 4096) * .1 * rms) ** 2
    M = A.a * (1 + .05 * Z(r, A.a.shape)); so = r.choice(4096, 64, replace=False); X = M[so]; XH = X.conj().T
    e1 = abs(M @ np.linalg.solve(XH @ X + 1e-3 * np.trace(XH @ X).real / 7 * np.eye(7), XH @ (hs[so] + Z(r, 64) * .1 * rms))) ** 2
    sel = {}
    q = LGn / (e0 * F ** 2 + otros)[:, None]
    sel['4096'] = q.argmax(0); sel['base'] = A.idx[q[A.idx].argmax(0)]
    q = LGn / (e1 * F ** 2 + otros)[:, None]; s = []
    for j in range(6):
        c = np.argsort(q[:, j])[-30:]; m = abs(hs[c]) ** 2 * 10 ** (r.normal(0, .3, 30) / 10) + 10 ** -3.5 * rms ** 2 * r.exponential(1, 30)
        s.append(c[(LGn[c, j] / (m * F ** 2 + otros[c])).argmax()])
    sel['4096+7s'] = np.array(s)
    vt = r.uniform(60, 120)
    E0 = dict(w=vt / Rp, q=r.uniform(1, 5), p=r.uniform(0, 6), qv=r.uniform(.5, 2), fase=r.uniform(0, 6)); b = [0.]; v = [0.]; on = r.random() < .4
    while b[-1] < 30:
        L = r.uniform(.2, .5) if on else r.uniform(.3, .75); b += [b[-1] + .03, b[-1] + L]; v += [float(on)] * 2; on = not on
    E0['bt'], E0['bv'] = b, v
    pw = [(q, R2 * r.uniform(.5, 1.2), r.uniform(-1.5, 1.5), r.uniform(0, 6)) for q in (a1, a2)]
    out = []
    for nom, TT in CFG:
        rr = np.random.default_rng(sem + 10 ** 9); E = dict(E0); st = sel[nom]; pat = lambda p: A.pattern(st, p)   # mismo ruido para todas
        H = hs[st]; PB = np.stack([pat(p) for p in bz], -1) * bb; o = []
        for T0 in TT:
            Y = np.repeat(H[:, None], n, 1).astype(complex)
            for q, x, vv, p0 in pw:
                Y += np.outer(pat(q), G(.7, x) * np.exp(1j * k * 1.6 * vv * t) + G(.15, x) * np.exp(1j * k * 1.6 * (vv * t + .45 * np.sin(2 * np.pi * 1.1 * (t + T0) + p0))))
            Y += np.outer(pat(af), G(1, R2) * K.rot(rr, D.VE, ff, .2, 3, T0))
            if pf: Y += np.outer(pat(aD), G(1, R2) * D.helice(rr, sig, Rp, pf, E, T0))
            Y = Y * (1 + F * Z(rr, (6, n))) + PB @ Z(rr, (6, n)) / AV ** .5 + np.sqrt(N / AV) * Z(rr, (6, n))
            i = np.arange(10, n - 1, D.PX); Y[:, i] = (Y[:, i - 1] + Y[:, i + 1]) / 2; o.append(D.feats(Y))
        out.append([np.stack([x[i] for x in o], 1) for i in range(3)])
    return out


class Det(D.V2):
    def nota(s, c):
        a, b = (3, 9) if c[1].shape[1] == 9 else (9, 27)
        z = s.z(c, a).max(1); return s.z(c, b)[np.argsort(z)[-2:]].max()


if __name__ == '__main__':
    g = sys.argv[1]; geo, CS = GR[g]; NZ, ND = int(os.environ.get('NZ', 200)), int(os.environ.get('ND', 60)); T = time.time()
    J = [(8000000 + i, 0, .1, '', geo) for i in range(NZ)] + [(8100000 + 1000 * c + i, *D.Q[h], p, geo) for c, (h, p) in enumerate(CS) for i in range(ND)]
    with Pool(int(sys.argv[2])) as p: X = p.map(escena, J, 4)
    if os.environ.get('GUARDA'): __import__('pickle').dump(X, open(os.environ['GUARDA'] + f'/det_{g}.pkl', 'wb'))
    R = {}
    for i, (nom, TT) in enumerate(CFG):
        m = (3, 9) if len(TT) == 9 else (9, 27); z = [x[i] for x in X[:NZ]]; de = Det(z[:NZ // 2], m); s = np.array([de.nota(x[i]) for x in X])
        U = np.quantile(s[:NZ // 2], .95)
        U5 = np.quantile(s[NZ // 2:NZ], .95)
        R[f'{nom}, {len(TT)} s'] = {'falsas_alarmas': round(100 * float((s[NZ // 2:NZ] > U).mean())), **{f'{h} {q}': round(100 * float((s[NZ + c * ND:][:ND] > U).mean())) for c, (h, q) in enumerate(CS)},
                                             'con umbral ajustado a 5% en las otras': {f'{h} {q}': round(100 * float((s[NZ + c * ND:][:ND] > U5).mean())) for c, (h, q) in enumerate(CS)}}
    print(g, round(time.time() - T), 's'); [print('  ', a, b) for a, b in R.items()]
    json.dump(R, open(f'{os.environ.get("SALIDA", ".")}/resultados_deteccion_{g}.json', 'w', encoding='utf8'), indent=1, ensure_ascii=False)
