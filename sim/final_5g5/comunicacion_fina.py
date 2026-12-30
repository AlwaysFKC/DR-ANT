"""Limpieza de la senal (router A sobre router B) sin piezas nuevas. MODELO, NO MEDICION. 300 salas al azar.
La salida de la antena es una suma de 7 ondas (una por puerto) con pesos conocidos para cada estado. Metodo:
1) medir A y B en 64 estados fijos (error de -20 dB);  2) despejar las 7 senales de cada router y predecir los 4096 estados con la tabla de la antena;
3) medir de verdad los 40 mejores (error de 0.3 dB) y quedarse con el mejor. Se exige perder como mucho 5 dB de A frente al mejor estado.
Pruebas de robustez: tabla con error de 5, 10 y 20 % por entrada, y una reflexion nueva de -25 dB en cada enlace despues de elegir.
Uso: GHZ=5.5 python comunicacion_fina.py"""
import json
import numpy as np
import antena_5ghz as A

NS, NP, NR = 300, 64, 40
a = A.antena()
ok, om, todos = np.where(a.ok)[0], a.index([3] * 6), np.arange(4096)
r = np.random.default_rng(2027)
Z = lambda *s: (r.normal(size=s) + 1j * r.normal(size=s)) / 2 ** .5
dB = lambda x: 10 * np.log10(x)
sonda = r.choice(4096, NP, replace=False)
haz = {p: ok[abs(a.pattern(ok, p)).argmax()] for p in A.ANG}
tablas = {e: a.a * (1 + e * Z(*a.a.shape)) for e in (.05, .10, .20)}
mide = lambda P, i, e: P[i] * 10 ** (r.normal(0, e, len(i)) / 10)


def enlace(az):
    h = np.r_[1, 10 ** (-13 / 20) * Z(6)]
    return sum(a.pattern(todos, p) * c for p, c in zip(np.r_[az, r.uniform(0, 360, 6)], h))


def siete(M, y):
    X = M[sonda]
    XH = X.conj().T
    v = np.linalg.solve(XH @ X + 1e-3 * np.trace(XH @ X).real / 7 * np.eye(7), XH @ y)
    return abs(M @ v) ** 2


Q, C, S, perdida = {}, {}, {}, []
for _ in range(NS):
    az = r.uniform(0, 360)
    ha, hb = enlace(az), enlace(az + r.uniform(40, 320))
    pa, pb = abs(ha) ** 2, abs(hb) ** 2
    ca, cb = (abs(h + 10 ** (-25 / 20) * np.exp(2j * np.pi * r.random()) * a.pattern(todos, r.uniform(0, 360))) ** 2 for h in (ha, hb))
    eleg = {'antena fija': om, 'solo haz': haz[int(round(az / 30) % 12 * 30)], 'metodo anterior (325 estados)': ok[(mide(pa, ok, 1) / mide(pb, ok, 1)).argmax()]}
    ya, yb = (h[sonda] + .1 * np.sqrt(np.mean(abs(h) ** 2)) * Z(NP) for h in (ha, hb))
    for e, M in tablas.items():
        qa, qb = siete(M, ya), siete(M, yb)
        c = np.argsort(np.where(qa > qa.max() / 10 ** .5, qa / qb, 0))[-NR:]
        eleg[f'siete senales, tabla {e:.0%}'] = c[(mide(pa, c, .3) / mide(pb, c, .3)).argmax()]
    for x, i in eleg.items():
        Q.setdefault(x, []).append(dB(pa[i] / pb[i]))
        C.setdefault(x, []).append(dB(ca[i] / cb[i]))
    i = eleg['siete senales, tabla 5%']
    perdida.append(dB(pa.max() / pa[i]))
    S.setdefault('S11', []).append(20 * np.log10(a.gam[i]))
f = lambda v, q: round(float(np.quantile(v, q)), 1)
out = {x: dict(mediana=f(Q[x], .5), peor_decimo=f(Q[x], .1), tras_cambio_mediana=f(C[x], .5), tras_cambio_peor_decimo=f(C[x], .1)) for x in Q}
out['costo'] = dict(perdida_de_A_mediana_dB=f(perdida, .5), perdida_de_A_p90_dB=f(perdida, .9), S11_mediana_dB=f(S['S11'], .5))
for x, y in out.items():
    print(f'{x:32s}', y)
json.dump(out, open('resultados_comunicacion_fina.json', 'w'), indent=1)
