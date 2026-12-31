"""Limpieza de la senal (router A sobre router B) en un canal Wi-Fi completo. MODELO, NO MEDICION. 300 salas al azar.
Cada router llega por el camino directo y 6 reflexiones (-13 dB cada una) con retardos exponenciales: media de 20 ns (tambien 10 y 40).
La salida es una suma de 7 ondas con pesos conocidos por estado. Con el otro router en pausa, el SDR mide amplitud y fase (contra la antena de referencia):
1) 64 estados fijos, 8 frecuencias dentro de 20 MHz (error de -20 dB);  2) despeja las 7 senales por frecuencia y predice la potencia de los 4096 en todo el canal;
3) mide los 40 mejores (error de 1 dB) y elige. Perdida maxima de A: unos 5 dB frente al estado que mas la recibe. Tabla de la antena con 10 % de error por entrada.
Se supone que la antena no cambia dentro del canal. Uso: GHZ=5.5 python comunicacion_fina.py"""
import json
import numpy as np
import antena_5ghz as A

NS, NP, NR, NF = 300, 64, 40, 8
a = A.antena()
ok, om, todos = np.where(a.ok)[0], a.index(A.M.FIJA), np.arange(4096)
dB = lambda x: 10 * np.log10(x)
q = lambda v, p: round(float(np.quantile(v, p)), 1)
haz = {p: ok[abs(a.pattern(ok, p)).argmax()] for p in A.ANG}
pot = lambda h: (abs(h) ** 2).mean(1)


def corre(ns_ret, mhz, etab, semilla=2027):
    r = np.random.default_rng(semilla)
    Z = lambda *s: (r.normal(size=s) + 1j * r.normal(size=s)) / 2 ** .5
    fr = (np.arange(NF) - (NF - 1) / 2) / NF * mhz * 1e6
    sonda = r.choice(4096, NP, replace=False)
    T = a.a * (1 + etab * Z(*a.a.shape))
    X = T[sonda]
    XH = X.conj().T
    INV = np.linalg.solve(XH @ X + 1e-3 * np.trace(XH @ X).real / 7 * np.eye(7), XH)
    mide = lambda P, i: P[i] * 10 ** (r.normal(0, 1, len(i)) / 10)

    def enlace(az):
        g = np.stack([a.pattern(todos, p) for p in np.r_[az, r.uniform(0, 360, 6)]], 1)
        h = np.r_[1, 10 ** (-13 / 20) * Z(6)][:, None] * np.exp(-2j * np.pi * np.r_[0, r.exponential(ns_ret * 1e-9, 6)][:, None] * fr)
        return g @ h                                                       # (4096, frecuencias)
    Q, C, per = {}, {}, []
    for _ in range(NS):
        az = r.uniform(0, 360)
        ha, hb = enlace(az), enlace(az + r.uniform(40, 320))
        pa, pb = pot(ha), pot(hb)
        nue = [10 ** (-25 / 20) * np.exp(2j * np.pi * r.random()) * a.pattern(todos, r.uniform(0, 360))[:, None] for _ in 'ab']
        ca, cb = pot(ha + nue[0]), pot(hb + nue[1])
        ya, yb = (h[sonda] + .1 * np.sqrt(np.mean(abs(h) ** 2)) * Z(NP, NF) for h in (ha, hb))
        qa, qb = pot(T @ (INV @ ya)), pot(T @ (INV @ yb))
        c = np.argsort(np.where(qa > qa.max() / 10 ** .5, qa / qb, 0))[-NR:]
        i = c[(mide(pa, c) / mide(pb, c)).argmax()]
        for x, j in {'antena fija': om, 'solo haz': haz[int(round(az / 30) % 12 * 30)], 'busqueda del nulo': i,
                     'mejor de los 4096': np.where(pa > pa.max() / 10 ** .5, pa / pb, 0).argmax()}.items():
            Q.setdefault(x, []).append(dB(pa[j] / pb[j]))
            C.setdefault(x, []).append(dB(ca[j] / cb[j]))
        per.append(dB(pa.max() / pa[i]))
    o = {x: dict(mediana=q(Q[x], .5), peor_decimo=q(Q[x], .1), tras_cambio_mediana=q(C[x], .5), tras_cambio_peor_decimo=q(C[x], .1)) for x in Q}
    o['ganancia sobre la fija'] = dict(mediana=q(np.subtract(Q['busqueda del nulo'], Q['antena fija']), .5), peor_decimo=q(np.subtract(Q['busqueda del nulo'], Q['antena fija']), .1))
    o['perdida_de_A'] = dict(mediana=q(per, .5), p90=q(per, .9))
    return o


if __name__ == '__main__':
    from multiprocessing import Pool
    CASOS = {'principal: 20 ns, 20 MHz, tabla 10%': (20, 20, .1), '10 ns, 20 MHz': (10, 20, .1), '40 ns, 20 MHz': (40, 20, .1), '20 ns, 40 MHz': (20, 40, .1),
             'una sola frecuencia': (0, 20, .1), 'tabla 20%': (20, 20, .2)}
    with Pool(4) as p:
        out = dict(zip(CASOS, p.starmap(corre, CASOS.values(), 1)))
    for x, y in out.items():
        print(x)
        [print('    ', k, v) for k, v in y.items()]
    json.dump(out, open('resultados_comunicacion_fina.json', 'w'), indent=1)
