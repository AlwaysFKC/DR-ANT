"""Une los cuatro grupos de sensado_final.py en resultados_sensado.json. MODELO, NO MEDICION.
Umbral de 5% cruzado: se calibra con la mitad A de las escenas sin helice y se fija el umbral con la mitad B, y al reves; se promedia.
Asi se usan todas las escenas vacias sin que ninguna juzgue lo que calibro. Intervalo del 95%: 1000 remuestreos de escenas vacias Y con helice.
Uso: GHZ=5.5 ECO_DB=11 python resumen_sensado.py CARPETA"""
import json
import os
import pickle
import sys

import numpy as np
import sensado_final as F

NOM = ('fija, 9 s', 'fija, 27 s', 'barrido, 9 s', 'barrido, 27 s')
R = {}
r = np.random.default_rng(3)
for g in F.G:
    f = f'{sys.argv[1]}/sens_{g}.pkl'
    if not os.path.exists(f):
        continue
    NZ, CS, ND, X, _ = pickle.load(open(f, 'rb'))
    H = NZ // 2
    J = [np.r_[:H], np.r_[H:NZ]]
    N = []
    for a in J:                                                          # una calibracion por mitad
        z = [X[i] for i in a]
        N.append({x: np.array([h(q) for q in X]) for x, h in F.detectores(z + z, 2 * H)[0].items()})
    viejo = json.load(open(f'{sys.argv[1]}/resultados_sensado_{g}.json', encoding='utf8'))
    R[g] = {'escenas': dict(sin_helice=NZ, por_caso=ND)}

    def tasa(x, i, za, zb):
        return np.mean([(n[x][i] > np.quantile(n[x][o], .95)).mean() for n, o in zip(N, (zb, za))])
    for c, (h, pf) in enumerate(CS):
        i = np.arange(NZ + c * ND, NZ + (c + 1) * ND)
        o = {}
        B = [(r.choice(i, ND), r.choice(J[0], H), r.choice(J[1], H)) for _ in range(1000)]
        for x in NOM:
            b = [tasa(x, *q) for q in B]
            o[x] = dict(deteccion=round(100 * tasa(x, i, *J)), intervalo_95=[round(100 * float(np.quantile(b, q))) for q in (.025, .975)])
        d = [tasa(NOM[3], *q) - tasa(NOM[1], *q) for q in B]              # mismas escenas: diferencia pareada
        o['barrido menos fija, 27 s'] = [round(100 * float(np.quantile(d, q))) for q in (.025, .5, .975)]
        if 'direccion' in viejo.get(f'{h} {pf}', {}):
            o['direccion'] = viejo[f'{h} {pf}']['direccion']
        R[g][f'{h} {pf}'] = o
    print(g)
    for x, y in R[g].items():
        print('  ', x, {a: (b['deteccion'], b['intervalo_95']) if isinstance(b, dict) and 'deteccion' in b else b for a, b in y.items()})
if len(R) == len(F.G):
    json.dump(R, open('resultados_sensado.json', 'w', encoding='utf8'), indent=1, ensure_ascii=False)
