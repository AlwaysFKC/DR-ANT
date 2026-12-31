"""Estudio completo de los 4096 estados. MODELO, NO MEDICION.
1) tabla de cada estado (openEMS escalado): cargas, reflexion, haz, nulo -> estados_4096.csv
2) 1000 salas al azar: se evaluan los 4096 estados en cada una y se compara el mejor de todos con el que encuentra el metodo de 64 + 40 mediciones
3) lo mismo con la antena de NEC-2 (estados_4096_nec.npz, 4096 simulaciones directas), con su tabla y con una tabla equivocada (la de openEMS)
En UNA sola frecuencia: comprueba el metodo, no la limpieza esperable en un canal real (eso es comunicacion_fina.py).
Regla comun: la senal deseada A pierde como mucho 5 dB frente al estado que mas la recibe.
Uso: GHZ=5.5 python estudio_4096.py   (usa estados_4096_nec.npz)"""
import csv
import json
import sys
import numpy as np
import antena_5ghz as A
import espar_nec as E
import estados_4096_nec as N
import waves

NS, NP, NR = 1000, 64, 40
CARGA = ['corto', '2.2nH', '1.0pF', 'apagado']
dB = lambda x: 10 * np.log10(np.maximum(x, 1e-9))
q = lambda v, p: round(float(np.quantile(v, p)), 1)
a = A.antena()
PH = np.arange(0, 360, 5)


def tabla():
    G = 2 * dB(abs(a.g))
    im, i0 = G.argmax(1), G.argmin(1)
    with open('estados_4096.csv', 'w', newline='', encoding='utf8') as f:
        w = csv.writer(f)
        w.writerow(['estado', *[f'varilla_{i}' for i in range(1, 7)], 'S11_dB', 'ganancia_max_dBi', 'direccion_haz_grados', 'ganancia_min_dBi', 'direccion_nulo_grados', 'contraste_dB'])
        for k in range(4096):
            w.writerow([k, *[CARGA[x] for x in a.combos[k]], f'{20 * np.log10(a.gam[k]):.2f}', f'{G[k].max():.2f}', PH[im[k]], f'{G[k].min():.2f}', PH[i0[k]], f'{G[k].max() - G[k].min():.2f}'])
    c = G.max(1) - G.min(1)
    # estados distintos salvo giro (60 grados) y espejo
    rep = {min(tuple(np.roll(x, s)) for x in (t, t[::-1]) for s in range(6)) for t in a.combos}
    return dict(estados=4096, formas_distintas_salvo_giro_y_espejo=len(rep), S11_menor_que_menos6dB=int((a.gam < .5).sum()),
                ganancia_max_al_menos_4dBi=int((G.max(1) >= 4).sum()), contraste_al_menos_10dB=int((c >= 10).sum()), contraste_al_menos_20dB=int((c >= 20).sum()),
                ganancia_max_mediana_dBi=q(G.max(1), .5), mejor_ganancia_dBi=q(G.max(1), 1), direcciones_de_haz_distintas=len(set(im)))


def salas(g, M, semilla, malas={}):
    """g: campo (4096, 72). M: tabla (4096, 7) que conoce el sistema"""
    r = np.random.default_rng(semilla)
    Z = lambda *s: (r.normal(size=s) + 1j * r.normal(size=s)) / 2 ** .5
    gg = np.concatenate([g, g[:, :1]], 1)
    sonda = r.choice(4096, NP, replace=False)
    T = {'metodo 64+40': M * (1 + .10 * Z(*M.shape)), **malas}
    P = {}
    for x, m in T.items():
        X = m[sonda]
        XH = X.conj().T
        P[x] = np.linalg.solve(XH @ X + 1e-3 * np.trace(XH @ X).real / 7 * np.eye(7), XH)

    def enlace(az):
        p = np.r_[az, r.uniform(0, 360, 6)] % 360 / 5
        i = p.astype(int)
        return (gg[:, i] * (1 - p + i) + gg[:, i + 1] * (p - i)) @ np.r_[1, 10 ** (-13 / 20) * Z(6)]
    mide = lambda p, i: p[i] * 10 ** (r.normal(0, 1, len(i)) / 10)
    R = {x: [] for x in ('mejor de los 4096', *T)}
    H = {x: [] for x in T}
    gana = np.zeros(4096, int)
    for _ in range(NS):
        az = r.uniform(0, 360)
        ha, hb = enlace(az), enlace(az + r.uniform(40, 320))
        pa, pb = abs(ha) ** 2, abs(hb) ** 2
        s = np.where(pa > pa.max() / 10 ** .5, pa / pb, 0)
        k = s.argmax()
        gana[k] += 1
        R['mejor de los 4096'].append(dB(s[k]))
        ya, yb = (h[sonda] + .1 * np.sqrt(np.mean(abs(h) ** 2)) * Z(NP) for h in (ha, hb))
        for x, m in T.items():
            qa, qb = abs(m @ (P[x] @ ya)) ** 2, abs(m @ (P[x] @ yb)) ** 2
            c = np.argsort(np.where(qa > qa.max() / 10 ** .5, qa / qb, 0))[-NR:]
            ma, mb = mide(pa, c), mide(pb, c)
            tope = max(ma.max(), qa.max())                                       # mejor nivel de A visto o predicho
            i = c[np.where(ma > tope / 10 ** .5, ma / mb, ma / tope * 1e-9).argmax()]  # la regla de 5 dB se comprueba con lo medido
            R[x].append(dB(pa[i] / pb[i]))
            H[x].append((i == k, dB(pa.max() / pa[i])))
    o = {x: dict(mediana=q(v, .5), peor_decimo=q(v, .1)) for x, v in R.items()}
    for x in T:
        e, h = np.subtract(R['mejor de los 4096'], R[x]), np.array(H[x], float)
        o[x] |= dict(eligio_exactamente_el_mejor=round(float(h[:, 0].mean()), 3), a_menos_de_1dB_del_mejor=round(float((e < 1).mean()), 3),
                     lo_que_cede_p90_dB=q(e, .9), perdida_de_A_mediana_dB=q(h[:, 1], .5), pierde_mas_de_6dB=round(float((h[:, 1] > 6).mean()), 3))
    o['ganadores'] = dict(salas=NS, estados_distintos=int((gana > 0).sum()), veces_del_mas_repetido=int(gana.max()), ganadores_que_antes_se_descartaban=round(float(gana[a.gam >= .5].sum() / NS), 2))
    return o


if __name__ == '__main__':
    out = {'tabla openEMS': tabla(), 'salas, antena openEMS': salas(a.g, a.a, 1)}
    d = np.load(sys.argv[1] if len(sys.argv) > 1 else 'estados_4096_nec.npz')
    assert len(d['k']) == 4096
    Y, Et, _ = E.characterise(N.G, (N.F,))[N.F]
    S7, F7 = waves.embedded_from_short_circuit(Y, Et)
    m, b = waves.solve_waves(S7, np.array(N.ZS)[N.COMBOS])
    alg = (m @ F7[:, 18, :]) * np.sqrt(4 * np.pi / (2 * E.ETA) * 100)
    out['comprobacion: 4096 simulaciones directas NEC-2 contra 7 senales'] = dict(
        diferencia_maxima_reflexion=float(abs(d['gam'] - b[:, 0]).max()), diferencia_maxima_campo_relativa=float(abs(d['g'] - alg).max() / abs(alg).max()),
        rango_de_la_matriz_4096x72=int((lambda s: (s > 1e-5 * s[0]).sum())(np.linalg.svd(d['g'], compute_uv=False))))
    out['salas, antena NEC-2 directa'] = salas(d['g'], m, 2, {'tabla equivocada (openEMS, sin calibrar)': a.a})
    G1, G2 = 2 * dB(abs(a.g)), 2 * dB(abs(d['g']))
    out['openEMS contra NEC-2'] = dict(diferencia_mediana_ganancia_max_dB=q(abs(G1.max(1) - G2.max(1)), .5), p90=q(abs(G1.max(1) - G2.max(1)), .9),
                                       estados_con_S11_menor_que_menos6dB_NEC=int((abs(d['gam']) < .5).sum()))
    json.dump(out, open('resultados_estudio_4096.json', 'w', encoding='utf8'), indent=1, ensure_ascii=False)
    print(json.dumps(out, indent=1, ensure_ascii=False))
