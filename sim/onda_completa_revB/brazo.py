"""Un brazo ampliado: hueco de la varilla, contactos del interruptor, pistas, vias, bobina y condensador, con el cobre real de la placa.
Puertos: 0 hueco (arriba); 1 RFC, 2 RF1, 3 RF2, 4 RF3, 5 GND del chip, contra una placa flotante; 6 bobina; 7 condensador.
Con --cierre calcula solo las tapas del hueco, que se restan al unir.  python brazo.py geometria.json salida.npz [--exc k ...] [--h .1]"""
import argparse
import sys
import tempfile

from comun import *

CHIP = ('U1.10', 'U1.2', 'U1.8', 'U1.9', 'U1.7')


def arma(g, exc, h, cierre=False, hp=.2, varilla=0., directo=False, pasos=200000):
    """varilla y directo solo se usan en valida.py: varilla corta encima, y todo junto sin el puerto del hueco."""
    M = Modelo(g, 6.0e9, 4.0e9, 'MUR', pasos)
    H = M.H
    P = g['patas']
    x0, y0 = P['A1.1']['xy']
    r1 = g.get('hueco', 1.5)
    pt = [P[k]['xy'] for k in CHIP]
    com = [P[k]['xy'] for k in ('L1.1', 'L1.2', 'C1.1', 'C1.2')]
    fx = [x0 + s * q for q in (0, .15, .5, .7, r1) for s in (1, -1)]
    fy = [y0 + s * q for q in (0, .15, .5, .7, r1) for s in (1, -1)]
    if not cierre:
        fx += [p[0] + s for p in pt for s in (-.125, .125)] + [p[0] + s for p in com for s in (-.15, .15)]
        fy += [p[1] + s for p in pt for s in (-.125, .125)] + [p[1] + s for p in com for s in (-.15, .15)]
    xs = [x0 - 1.6, max(p[0] for p in pt + com) + .3]
    ys = [min(p[1] for p in pt + com) - .9, max(1.6, max(p[1] for p in pt) + .3)]
    x = lineas(fx, [(*xs, h)], x0 - 6.5, x0 + 8.5, .8, .3)
    y = lineas(fy, [(*ys, h)], y0 - 8, y0 + 6.5, .8, .3)
    z = lineas([-H - hp, -H, 0], [(-H - hp, -H, hp / 2), (-H, 0, max(h, H / 6)), (0, .3, h)], -H - 5, 5 + varilla, .8, .3)
    M.malla(x, y, z)
    M.fr4.AddBox([x[0], y[0], -H], [x[-1], y[-1], 0], priority=1)
    for p in g['tierra']['F']:
        M.poli(p, 0.)
    for p in g['tierra']['B']:
        M.poli(p, -H)
    for vx, vy, b, red, d in g['vias']:
        if red == 'GND' and x[0] < vx < x[-1] and y[0] < vy < y[-1]:
            M.via(vx, vy, -H, 0)
            M.cu.AddCylinder([vx, vy, -H], [vx, vy, 0], radius=b / 2, priority=10)
    M.disco(x0, y0, .7, 0, 13)
    if varilla:
        M.cu.AddCylinder([x0, y0, 0], [x0, y0, varilla], radius=RV, priority=13)
    if not directo:
        M.radial(x0, y0, .7, r1, 0., exc == 0)
    if cierre:
        M.disco(x0, y0, r1 + .2, -H, 12)
        return M
    cerca = lambda q: x[0] < q[0] < x[-1] and y[0] < q[1] < y[-1]
    for t in g['cobre']:
        if t['capa'] == 'B' and t['red'] != 'GND' and any(cerca(q) for q in t['p']):
            M.poli(t['p'], -H)
        elif t['capa'] == 'B' and any(cerca(q) for q in t['p']):
            M.poli(t['p'], -H)
    for k, p in P.items():
        if 'B' in p and cerca(p['xy']):
            M.poli(p['B'], -H)
    M.cu.AddCylinder([x0, y0, -H], [x0, y0, 0], radius=.5, priority=13)
    zp = -H - hp
    M.cu.AddBox([min(p[0] for p in pt) - .125, min(p[1] for p in pt) - .125, zp], [max(p[0] for p in pt) + .125, max(p[1] for p in pt) + .125, zp], priority=10)
    for k, p in enumerate(pt, 1):
        M.vertical(*p, .25, zp, -H, exc == k)
    for k, (a, b) in enumerate((('L1.1', 'L1.2'), ('C1.1', 'C1.2')), 6):  # componente = puente a 0.2 mm de la placa con un puerto en una punta
        a, b = P[a]['xy'], P[b]['xy']
        w = .15 if abs(a[0] - b[0]) < abs(a[1] - b[1]) else 0.
        M.cu.AddBox([min(a[0], b[0]) - .15, min(a[1], b[1]) - .15, zp], [max(a[0], b[0]) + .15, max(a[1], b[1]) + .15, zp], priority=10)
        M.cu.AddBox([b[0] - .15, b[1] - .15, zp], [b[0] + .15, b[1] + .15, -H], priority=10)
        M.vertical(*a, .3, zp, -H, exc == k)
    return M


if __name__ == '__main__':
    a = argparse.ArgumentParser()
    a.add_argument('geo'); a.add_argument('sal'); a.add_argument('--exc', type=int, nargs='*'); a.add_argument('--h', type=float, default=.1); a.add_argument('--cierre', action='store_true')
    a.add_argument('--hilos', type=int, default=0); a.add_argument('--seco', action='store_true')
    a = a.parse_args()
    a.geo, a.sal = os.path.abspath(a.geo), os.path.abspath(a.sal)
    ex = [0] if a.cierre else a.exc if a.exc is not None else list(range(8))
    F = np.linspace(4.5e9, 6.5e9, 21)
    F = np.sort(np.r_[F, FREC])
    col, tt = {}, 0
    for e in ex:
        M = arma(geometria(a.geo), e, a.h, a.cierre, pasos=int(4e-9 / (1.435e-12 * a.h)))   # 4 ns: mas tarde solo queda carga estatica, que a veces diverge
        if e == ex[0]:
            print('celdas', {k: len(v) for k, v in M.L.items()}, f'{M.celdas/1e6:.2f} M', 'paso minimo', {k: round(float(np.diff(v).min()), 3) for k, v in M.L.items()}, flush=True)
        if a.seco:
            sys.exit()
        with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as tmp:
            tt += M.corre(tmp + '/w', a.hilos)
            s, inc, res = M.ondas(tmp + '/w', e, F)
        col[e] = s
        if (abs(s) ** 2).sum(1).max() > 1.03:
            sys.exit(f'puerto {e}: sale mas energia de la que entra; corrida no valida')
        print('puerto', e, 'suma |S|^2 a 5.5', round(float((abs(s[np.argmin(abs(F - 5.5e9))]) ** 2).sum()), 3), 'residuo', round(res, 4), f'{tt:.0f} s', flush=True)
    np.savez_compressed(a.sal, freq=F, S=np.stack([col[e] for e in ex], 2), exc=ex, celdas=M.celdas, segundos=tt)
