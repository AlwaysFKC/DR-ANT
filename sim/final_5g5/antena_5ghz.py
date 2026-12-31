"""Antena de 7 varillas escalada a 5.5 GHz. MODELO, NO MEDICION.
Los campos vienen de la simulacion de onda completa a 2.442 GHz (openEMS, malla 1.5 mm); al reducir TODA la geometria 2.252 veces
(varilla 12.8 mm, anillo 13.6 mm, disco 54.5 mm, placa 0.71 mm) son los mismos, salvo las perdidas. Cargas y correcciones: modelo_antena.py.
1) ganancia y nulos;  2) tolerancias de cargas y del interruptor. El modo comunicacion esta en comunicacion_fina.py.
Uso: python antena_5ghz.py"""
import os
os.environ['GHZ'] = '5.5'
import json
import numpy as np
import version_unida as V
import modelo_antena as M

W = 2 * np.pi * 5.5e9
NPZ = V.R / 'sim/out/espar_ems_15.npz'
ANG = np.arange(0, 360, 30)


def antena(l=2.2, c=1.0, dvia=0.0, reparto=0.0, r=None, ron=None):
    """dvia: inductancia extra de via (nH). reparto: error relativo rms de L y C, independiente en cada varilla."""
    if r is None:
        return M.Antena(NPZ, M.cargas(5.5e9, l * 1e-9, c * 1e-12, ron, (.8 + dvia) * 1e-9))
    return M.Antena(NPZ, np.array([M.cargas(5.5e9, l * 1e-9 * (1 + reparto * r.normal()), c * 1e-12 * (1 + reparto * r.normal()), ron) for _ in range(6)]))


def resumen(a):
    k = np.where(a.ok)[0]
    if len(k) < 5:
        return dict(estados=len(k))
    g = np.stack([20 * np.log10(abs(a.pattern(k, p)) + 1e-9) for p in ANG], 1)      # (estados, 12 direcciones)
    o = dict(estados=len(k), ganancia_min=g.max(0).min(), ganancia_max=g.max(0).max())
    for s in (60, 90, 120, 180):                                                     # solo estados que en ese haz pierden como mucho 1.5 dB
        o[f'contraste_{s}'] = float(np.median([np.where(g[:, i] >= g[:, i].max() - 1.5, g[:, i] - np.maximum(g[:, (i + s // 30) % 12], -25), -99).max() for i in range(12)]))
    return {x: round(float(v), 1) for x, v in o.items()}


if __name__ == '__main__':
    r = np.random.default_rng(55)
    a = antena()
    out = {'nominal': resumen(a)}
    for ron in (1.15, 5):
        out[f'interruptor de {ron} ohm'] = resumen(antena(ron=ron))
    for x in out:
        print(x, out[x])
    for dv in (-0.3, 0.2, 0.4, 0.8):
        out[f'via {dv:+.1f} nH'] = resumen(antena(dvia=dv))
        print(f'via {dv:+.1f} nH', out[f'via {dv:+.1f} nH'])
    T = [resumen(antena(reparto=.1, r=r)) for _ in range(20)]
    out['L y C 10% rms, peor de 20'] = {x: min(t.get(x, 0) for t in T) for x in T[0]}
    print('L y C 10% rms, peor de 20', out['L y C 10% rms, peor de 20'])
    json.dump(out, open('resultados_antena_5ghz.json', 'w'), indent=1)
