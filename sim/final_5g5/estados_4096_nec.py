"""Simula DIRECTAMENTE los 4096 estados a 5.5 GHz, uno por uno, con NEC-2 (metodo de momentos). MODELO, NO MEDICION.
Cada estado es una simulacion completa: las seis cargas se ponen dentro del simulador, sin usar el algebra de 7 puertos.
Sirve para (a) comprobar que ese algebra es exacta y (b) tener un segundo modelo de antena independiente de openEMS.
Limites de NEC-2: conductores perfectos, disco y falda de malla de alambre, sin la placa FR4.
Uso: python estados_4096_nec.py PROCESOS [N]   -> estados_4096_nec.npz (gam: reflexion compleja, g: campo a horizonte cada 5 grados)"""
import itertools
import os
import sys
import time
from multiprocessing import Pool
from pathlib import Path

import numpy as np
from PyNEC import nec_context

R = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(R / 'sim'), str(R / 'sim/ems')]
import espar_nec as E  # noqa: E402
import modelo_antena as MA  # noqa: E402

F = 5.5e9
G = E.Geometry(f0=F, ring_lambda=.25, height_lambda=.235, rod_radius=.45e-3, ground_lambda=.5, skirt_lambda=.25, grid_radius=.6e-3 / 2.2523)
ZS = MA.cargas(F)                                                       # mismas cargas que modelo_antena.py
COMBOS = np.array(list(itertools.product(range(4), repeat=6)))
PH = np.arange(0, 360, 5.)


def uno(k):
    c = nec_context()
    tags, _ = E.build(c, G)
    c.geometry_complete(0)
    for t, s in zip(tags[1:], COMBOS[k]):
        c.ld_card(4, t, 1, 1, ZS[s].real, ZS[s].imag, 0)
    c.ex_card(0, tags[0], 1, 0, 1., 0, 0, 0, 0, 0)
    c.fr_card(0, 1, F / 1e6, 0)
    c.rp_card(0, 1, len(PH), 0, 0, 0, 0, 90., 0., 5., 5., 0, 0)
    q = c.get_structure_currents(0)
    i0 = np.array(q.get_current())[np.where(np.array(q.get_current_segment_tag()) == tags[0])[0][0]]
    z = 1 / i0
    e = np.array(c.get_radiation_pattern(0).get_e_theta()).ravel()
    # fuente de 50 ohm con onda incidente 1: la tension en el puerto es 1+gam
    gam = (z - 50) / (z + 50)
    return gam, e * (1 + gam) * np.sqrt(4 * np.pi / (2 * E.ETA) * 2 * 50)


if __name__ == '__main__':
    n = int(sys.argv[2]) if len(sys.argv) > 2 else 4096
    ks = np.arange(4096) if n == 4096 else np.random.default_rng(1).choice(4096, n, replace=False)
    t = time.time()
    with Pool(int(sys.argv[1])) as p:
        o = p.map(uno, ks, max(1, len(ks) // 200))
    np.savez_compressed(os.environ.get('SALIDA', '.') + '/estados_4096_nec.npz', k=ks, gam=np.array([x[0] for x in o]), g=np.array([x[1] for x in o]).astype(np.complex64))
    print(len(ks), 'simulaciones en', round(time.time() - t), 's')
