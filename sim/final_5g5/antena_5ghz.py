"""Antena de 7 varillas escalada a 5.5 GHz. MODELO, NO MEDICION.
Los campos vienen de la simulacion de onda completa a 2.442 GHz (openEMS, malla 1.5 mm); al reducir TODA la geometria 2.252 veces
(varilla 12.8 mm, anillo 13.6 mm, disco 54.5 mm, placa 0.71 mm) son los mismos, salvo las perdidas. Las cargas se recalculan a 5.5 GHz.
1) ganancia y nulos;  2) tolerancias de cargas;  3) modo comunicacion: senal/interferencia en 300 salas al azar.
Uso: python antena_5ghz.py"""
import os
os.environ['GHZ'] = '5.5'
import json
import numpy as np
import version_unida as V

W = 2 * np.pi * 5.5e9
NPZ = V.R / 'sim/out/espar_ems_15.npz'
ANG = np.arange(0, 360, 30)


def antena(l=2.2, c=1.0, dvia=0.0, reparto=0.0, r=None):
    """dvia: inductancia extra de via (nH). reparto: error relativo rms de L y C (el mismo para las 6 varillas: tolerancia de lote)."""
    if r is not None:
        l, c = l * (1 + reparto * r.normal()), c * (1 + reparto * r.normal())
    zs = np.array(V.TS(f'sp4t:{l}:{c}', 5.5e9)) + 1j * W * dvia * 1e-9
    return V.EmsAntenna(npz=NPZ, zs=zs)


def resumen(a):
    k = np.where(a.ok)[0]
    if len(k) < 5:
        return dict(estados=len(k))
    g = np.stack([20 * np.log10(abs(a.pattern(k, p)) + 1e-9) for p in ANG], 1)      # (estados, 12 direcciones)
    o = dict(estados=len(k), ganancia_min=g.max(0).min(), ganancia_max=g.max(0).max())
    for s in (60, 90, 120, 180):
        o[f'contraste_{s}'] = float(np.median([(g[:, i] - np.maximum(g[:, (i + s // 30) % 12], -25)).max() for i in range(12)]))
    return {x: round(float(v), 1) for x, v in o.items()}


def comunicacion(a, r, nsalas=300):
    """Router A deseado y router B estorbo con igual potencia media, cada uno con 6 reflexiones a -13 dB; separacion 40-320 grados."""
    k = np.where(a.ok)[0]
    om = a.index([3] * 6)
    haz = {p: k[abs(a.pattern(k, p)).argmax()] for p in ANG}
    q = {'antena fija': [], 'solo haz': [], 'haz y nulo': []}
    for _ in range(nsalas):
        def tx(az):
            p = np.r_[az, r.uniform(0, 360, 6)]
            h = np.r_[1, 10 ** (-13 / 20) * (r.normal(size=6) + 1j * r.normal(size=6)) / 2 ** .5]
            return lambda i: abs(sum(a.pattern(i, x) * y for x, y in zip(p, h))) ** 2
        az = r.uniform(0, 360)
        A, B = tx(az), tx(az + r.uniform(40, 320))
        est = lambda P: P * 10 ** (r.normal(0, 1, np.shape(P)) / 10)               # potencia medida con 1 dB de error
        db = lambda i: 10 * np.log10(A(np.array([i]))[0] / B(np.array([i]))[0])
        q['antena fija'].append(db(om))
        q['solo haz'].append(db(haz[int(round(az / 30) % 12 * 30)]))
        q['haz y nulo'].append(db(k[(est(A(k)) / est(B(k))).argmax()]))
    return {x: dict(mediana=round(float(np.median(v)), 1), peor_decimo=round(float(np.quantile(v, .1)), 1)) for x, v in q.items()}


if __name__ == '__main__':
    r = np.random.default_rng(55)
    a = antena()
    out = {'nominal': resumen(a), 'comunicacion': comunicacion(a, r)}
    print('nominal', out['nominal'])
    print('comunicacion', out['comunicacion'])
    for dv in (-0.3, 0.2, 0.4, 0.8):
        out[f'via {dv:+.1f} nH'] = resumen(antena(dvia=dv))
        print(f'via {dv:+.1f} nH', out[f'via {dv:+.1f} nH'])
    T = [resumen(antena(reparto=.1, r=r)) for _ in range(20)]
    out['L y C 10% rms, peor de 20'] = {x: min(t.get(x, 0) for t in T) for x in T[0]}
    print('L y C 10% rms, peor de 20', out['L y C 10% rms, peor de 20'])
    json.dump(out, open('resultados_antena_5ghz.json', 'w'), indent=1)
