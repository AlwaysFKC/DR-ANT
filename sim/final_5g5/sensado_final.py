"""Deteccion y direccion de la version final, con los supuestos corregidos en la auditoria del 30 dic 2026. MODELO, NO MEDICION.
Reemplaza a escenas_5ghz.py, deteccion_fina.py y rumbo_fino.py (archivados) y a la parte de antena de analisis_5ghz.py (hoy respuestas_final.py). Diferencias con ellos:
- antena de modelo_antena.py (interruptor con la perdida de la hoja de datos) y antena fija = seis varillas en 2.2 nH;
- el eco de la helice, de las personas y del ventilador tambien rebota en la sala (8 reflexiones de 0.12, como el router);
- cada estado se escucha en su propio instante, con su propio ruido: la helice intermitente puede callar justo en el sector que la mira;
- el router llega con retardos (media 20 ns): el nulo se calcula sobre 20 MHz, no en una sola frecuencia;
- pausas al azar entre tramas (router A saturado: rafagas de 0.5-3 ms, huecos de 34-170 us) rellenadas por prediccion optima; la antena fija tiene el MISMO tiempo (9 y 27 s).
Uso: GHZ=5.5 ECO_DB=11 python sensado_final.py GRUPO PROCESOS CARPETA   -> CARPETA/sens_GRUPO.pkl y resultados_sensado_GRUPO.json
Umbral (5%) con la mitad de las escenas sin helice; falsas alarmas con la otra mitad. NZ y ND cambian el numero de escenas."""
import json
import os
import pickle
import sys
import time
from multiprocessing import Pool

import numpy as np
import casos_dificiles as D

V = D.V
n, fr, t, k, lam, AV, F = V.n, V.fr, V.t, V.k, V.lam, V.AV, V.F
Z, DT = V.Z, n / fr
AN = np.arange(0, 360, 2.)
CAL = float(os.environ.get('CAL', 1.0))                                  # error de la tabla de patrones, dB rms
FQ = (np.arange(4) - 1.5) / 4 * 20e6
G = {'mesa': ((3, 2.5, 2.5), -35, [('5"', p) for p in ('constante', 'variable', 'intermitente', 'lenta')] + [('10"', 'lenta')]),
     'lejos6': ((5, 6, 6), -35, [('5"', 'constante'), ('5"', 'intermitente')]),
     'lejos10': ((8, 10, 10), -35, [('5"', 'constante'), ('5"', 'intermitente'), ('10"', 'intermitente')]),
     'mismo_canal': ((3, 2.5, 2.5), -5, [('5"', 'constante'), ('5"', 'intermitente')])}
_P = [None]


def tabla():
    if _P[0] is None:
        A = V.ant('ems')
        _P[0] = A, np.stack([abs(A.pattern(np.arange(4096), p)) for p in AN], 1)
    return _P[0]


def error_cal(r):
    """factor de amplitud (4096, angulos) con CAL dB rms: una parte fija por estado y cuatro armonicos del angulo"""
    x, a = r.normal(size=(4096, 1)), np.radians(AN)
    for h in (1, 2, 3, 4):
        x = x + r.normal(size=(4096, 1)) * np.cos(h * a) + r.normal(size=(4096, 1)) * np.sin(h * a)
    return 10 ** (CAL * x / 5 ** .5 / 20)


NV, MODO = 8, os.environ.get('HUECOS', 'optima')                          # optima | lineal | continuo


def pesos(L):
    """interpolador de minimo error para un hueco de L muestras con NV vecinas a cada lado: eco dentro de +-1500 Hz, ruido 60 dB abajo"""
    v, h = np.r_[np.arange(-NV, 0), np.arange(L, L + NV)], np.arange(L)
    c = lambda a, b: np.sinc(2 * 1500 / fr * (a[:, None] - b))
    return np.linalg.solve(c(v, v) + 1e-6 * np.eye(2 * NV), c(v, h)).T


PE = {L: pesos(L) for L in range(1, 5)}


def huecos(r, y):
    """pausas al azar entre tramas; el procesamiento las rellena a partir de las muestras vecinas. y: (muestras,)"""
    if MODO == 'continuo':
        return y
    m = int(n / (.5e-3 * fr))
    L = np.clip(np.rint(r.uniform(34e-6, 170e-6, m) * fr).astype(int), 1, 4)
    B = np.maximum(NV, (r.uniform(.5e-3, 3e-3, m) * fr).astype(int))
    i0 = np.cumsum(B) + np.r_[0, np.cumsum(L)[:-1]]
    for q in PE:
        i = i0[(L == q) & (i0 + q + NV < n)]
        if MODO == 'optima':
            y[i[:, None] + np.arange(q)] = y[i[:, None] + np.r_[np.arange(-NV, 0), np.arange(q, q + NV)]] @ PE[q].T
        else:
            y[i[:, None] + np.arange(q)] = y[i - 1][:, None] + (y[i + q] - y[i - 1])[:, None] * np.arange(1, q + 1) / (q + 1)
    return y


HW = np.hanning(D.w3)


def feats(Y):
    """como casos_dificiles.feats, sin el borrador de rafagas de 2.4 GHz (aqui se escucha 5.5 GHz)"""
    Y = Y - (Y @ V.BG.T) @ V.B.T
    P = abs(np.fft.fft(Y.reshape(len(Y), 3, D.w3) * HW, axis=2)) ** 2
    return None, np.stack([P[:, :, m].mean(2) for m in D.MB], -1), P[:, :, D.MR].mean(2)


def ventilador(r, f0, T0, Rh=.2, b=3):
    """giro con inercia, como version_unida.rot_inercia"""
    w = sum(r.normal() * np.sin(2 * np.pi * q * t + r.uniform(0, 6)) for q in r.uniform(1, 10, 4)) / 2 ** .5
    p = 2 * np.pi * f0 / b * (t + T0) + 2 * np.pi * f0 / b * .01 * np.cumsum(w) / fr
    x = (np.linspace(.25, 1, 8) * Rh)[:, None]
    s = sum(D.cis(k * 1.6 * x * np.cos(p + 2 * np.pi * q / b)).mean(0) for q in range(b))
    return s / np.sqrt(np.mean(abs(s - s.mean()) ** 2)) * np.sqrt(D.VE)


class Escena:
    def __init__(s, sem, sig, Rp, pf, ib, geo):
        A, PT = tabla()
        r = s.r = np.random.default_rng(sem)
        d, R1, R2 = geo
        s.pf, s.sig, s.Rp, al = pf, sig, Rp, np.arange(4096)
        N = 10 ** ((-95 - (10 + 20 * np.log10(lam / (4 * np.pi * d)))) / 10)
        u = lambda: r.uniform(0, 360)
        s.G = lambda q, x: np.sqrt(q / (4 * np.pi)) * d / (R1 * x)
        s.R2 = R2
        aA = u()
        s.aD = aA + r.uniform(45, 315)
        aB = aA + r.uniform(60, 300)
        g = lambda zz: np.stack([A.pattern(al, p) for p in zz], -1)
        eco = lambda az: g(np.r_[az, r.uniform(0, 360, 8)]) @ np.r_[1, .12 * Z(r, 8)]
        h = np.r_[1, .12 * Z(r, 8)][:, None] * np.exp(-2j * np.pi * np.r_[0, r.exponential(20e-9, 8)][:, None] * FQ)
        hs = g(np.r_[aA, r.uniform(0, 360, 8)]) @ h                                  # router, (4096, frecuencias)
        s.dire = (abs(hs) ** 2).mean(1)
        rms2 = s.dire.mean()
        bb = np.r_[1, np.ones(5) * 10 ** (-13 / 20)] * 10 ** (ib / 20)
        s.otros = (abs(g(np.r_[aB, r.uniform(0, 360, 5)]) * bb) ** 2).sum(-1) / AV + N / AV
        s.pD, s.pV, s.p1, s.p2 = eco(s.aD), eco(u()), eco(u()), eco(u())
        s.fv = r.uniform(50, 90)
        s.pw = [(q, R2 * r.uniform(.5, 1.2), r.uniform(-1.5, 1.5), r.uniform(0, 6)) for q in (s.p1, s.p2)]
        vt = r.uniform(35, 50) if pf == 'lenta' else r.uniform(60, 120)
        s.E = dict(w=vt / Rp, q=r.uniform(1, 5), p=r.uniform(0, 6), qv=r.uniform(.5, 2), fase=r.uniform(0, 6))
        b, v, on = [0.], [0.], r.random() < .4
        while b[-1] < 55:
            L = r.uniform(.2, .5) if on else r.uniform(.3, .75)
            b += [b[-1] + .03, b[-1] + L]
            v += [float(on)] * 2
            on = not on
        s.E['bt'], s.E['bv'] = b, v
        # lo que el sistema sabe: tabla con error, router medido con 64 estados + 7 senales, y los 30 mejores comprobados
        s.TB = PT * error_cal(r)
        M = A.a * (1 + .10 * Z(r, A.a.shape))
        so = r.choice(4096, 64, replace=False)
        X = M[so]
        XH = X.conj().T
        y = hs[so] + .1 * np.sqrt(rms2) * Z(r, (64, len(FQ)))
        est = (abs(M @ np.linalg.solve(XH @ X + 1e-3 * np.trace(XH @ X).real / 7 * np.eye(7), XH @ y)) ** 2).mean(1)
        s.LG = s.TB ** 2 / (est * F ** 2 + s.otros)[:, None]
        sec = []
        for j in range(0, len(AN), len(AN) // 6):
            c = np.argsort(s.LG[:, j])[-30:]
            m = s.dire[c] * 10 ** (r.normal(0, 1, 30) / 10) + 10 ** -3.5 * rms2
            sec.append(c[(s.TB[c, j] ** 2 / (m * F ** 2 + s.otros[c])).argmax()])
        s.sec = np.array(sec)

    def oye(s, st, T):
        """tramos de 0.3 s: estado st[i] desde el instante T[i] -> caracteristicas (tramos, ...)"""
        r, o = s.r, []
        for i, T0 in zip(st, T):
            y = np.zeros(n, complex)
            for q, x, vv, p0 in s.pw:
                y += q[i] * (s.G(.7, x) * np.exp(1j * k * 1.6 * vv * t) + s.G(.15, x) * np.exp(1j * k * 1.6 * (vv * t + .45 * np.sin(2 * np.pi * 1.1 * (t + T0) + p0))))
            y += s.pV[i] * s.G(1, s.R2) * ventilador(r, s.fv, T0)
            if s.pf:
                y += s.pD[i] * s.G(1, s.R2) * D.helice(r, s.sig, s.Rp, s.pf, s.E, T0)
            o.append(huecos(r, y + np.sqrt(s.dire[i] * F ** 2 + s.otros[i]) * Z(r, n)))
        return feats(np.array(o))

    def barrido(s, vueltas, repas, T0=0):
        """vueltas a los seis sectores; el repaso de los dos mejores se simula para los seis y luego solo se usan dos (cada uno, 1 de cada 2 tramos)"""
        a = s.oye(np.tile(s.sec, vueltas), T0 + DT * np.arange(6 * vueltas))
        T1 = T0 + DT * 6 * vueltas + 2 * DT * np.arange(repas)
        b = [s.oye(np.full(repas, q), T1 + DT * (j % 2)) for j, q in enumerate(s.sec)]
        return [np.concatenate([x.reshape(vueltas, 6, *x.shape[1:]).swapaxes(0, 1), np.stack([q[i] for q in b])], 1) if x is not None else None for i, x in enumerate(a)]


def uno(a):
    s = Escena(*a)
    om = V.ant('ems').index(V.FIJA)
    fi = [None if x is None else x[None] for x in s.oye(np.full(90, om), DT * np.arange(90))]
    b = s.barrido(9, 18)
    return fi, [None if x is None else x[:, np.r_[0:3, 9:15]] for x in b], b, s.E          # 9 s: 3 vueltas y 6 repasos de la misma escucha


class Det(D.V2):
    def nota(s, c, m):
        j = np.argsort(s.z(c, m[0]).max(1))[-2:]
        z = s.z(c, m[1])[j].max(1)
        return z.max(), j[z.argmax()]


def enfoque(a):
    """se repite la escena con alarma; direccion gruesa con las 9 vueltas y dos enfoques de 12 estados x 3 (10.8 s cada uno)"""
    esc, c, j, bd, mu = a
    s = Escena(*esc)

    def ang(c, st, cen):
        e = np.maximum((c[1][..., bd] - c[2] * mu).reshape(len(st), -1).mean(1), 0)
        M = s.TB[st] ** 2
        q = e @ (M / np.linalg.norm(M, axis=0))
        return AN[(q if cen is None else np.where(abs((AN - cen + 180) % 360 - 180) <= 45, q, -1)).argmax()]
    aa = [ang([None] + [x[:, :9] for x in c[1:]], s.sec, None)]
    lg = 10 * np.log10(s.LG)
    for v in range(2):
        i0 = int(round(aa[-1] / 2)) % 180
        w = [(i0 + q) % 180 for q in (-5, 0, 5)]
        niv = lg[:, w].min(1)
        o = np.argsort(np.where(niv > niv.max() - 8, lg[:, w[2]] - lg[:, w[0]], 0))
        f = np.r_[o[:6], o[-6:]]
        x = s.oye(np.tile(f, 3), 27 + 10.8 * v + DT * np.arange(36))
        aa.append(ang([None] + [y.reshape(3, 12, *y.shape[1:]).swapaxes(0, 1) for y in x[1:]], f, aa[-1]))
    return [abs((x - s.aD + 180) % 360 - 180) for x in aa]


def detectores(X, NZ):
    H = NZ // 2
    df, d9, d27 = Det([x[0] for x in X[:H]], (30, 90)), Det([x[1] for x in X[:H]], (3, 9)), Det([x[2] for x in X[:H]], (9, 27))
    f = {'fija, 9 s': lambda x: df.z(x[0], 30).max(), 'fija, 27 s': lambda x: df.z(x[0], 90).max(),
         'barrido, 9 s': lambda x: d9.nota(x[1], (3, 9))[0], 'barrido, 27 s': lambda x: d27.nota(x[2], (9, 27))[0]}
    return f, d9, d27


if __name__ == '__main__':
    g, np_, DIR = sys.argv[1], int(sys.argv[2]), sys.argv[3]
    geo, ib, CS = G[g]
    NZ, ND, T0 = int(os.environ.get('NZ', 300)), int(os.environ.get('ND', 100)), time.time()
    S0 = 21000000 + 100000 * list(G).index(g)
    J = [(S0 + i, 0, .1, '', ib, geo) for i in range(NZ)] + [(S0 + 5000 + 1000 * c + i, *D.Q[h], p, ib, geo) for c, (h, p) in enumerate(CS) for i in range(ND)]
    with Pool(np_) as p:
        X = p.map(uno, J, 2)
        f, d9, d27 = detectores(X, NZ)
        nota = {x: np.array([h(q) for q in X]) for x, h in f.items()}
        U = {x: np.quantile(v[:NZ // 2], .95) for x, v in nota.items()}
        R = {'escenas': dict(sin_helice=NZ, por_caso=ND), 'falsas alarmas (%)': {x: round(100 * float((v[NZ // 2:NZ] > U[x]).mean()), 1) for x, v in nota.items()}}
        for c, (h, pf) in enumerate(CS):
            i = np.arange(NZ + c * ND, NZ + (c + 1) * ND)
            R[f'{h} {pf}'] = {x: round(100 * float((v[i] > U[x]).mean())) for x, v in nota.items()}
            if pf == 'lenta' or g == 'mismo_canal':
                continue
            B = []
            for q in i[nota['barrido, 27 s'][i] > U['barrido, 27 s']]:
                j = d27.nota(X[q][2], (9, 27))[1]
                bd = d27.z(X[q][2], 27)[j].argmax() % 5
                B.append((J[q], X[q][2], j, bd, 10 ** d27.c[27][0][bd]))
            if B:
                er = np.array(p.map(enfoque, B, 2))
                R[f'{h} {pf}']['direccion'] = dict(alarmas=len(er), **{x: dict(mediana=round(float(np.median(e)), 1), p90=round(float(np.quantile(e, .9)), 1), hasta_15_grados=round(100 * float((e <= 15).mean())))
                                                                       for x, e in zip(('barrido', 'enfoque 1', 'enfoque 2'), er.T)})
    if DIR != '-':
        pickle.dump((NZ, CS, ND, X, nota), open(f'{DIR}/sens_{g}.pkl', 'wb'))
        json.dump(R, open(f'{DIR}/resultados_sensado_{g}.json', 'w', encoding='utf8'), indent=1, ensure_ascii=False)
    print(g, round(time.time() - T0), 's')
    [print('  ', x, y) for x, y in R.items()]
