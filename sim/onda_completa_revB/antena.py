"""Antena completa: 7 varillas, las dos caras de tierra reales de la placa, vias, faldon y SMA. Un puerto en el SMA y uno en el hueco de cada varilla.
python antena.py geometria.json salida.npz --exc 0|1..6 [--h .3]"""
import argparse
import sys
import tempfile

from comun import *


def arma(g, exc, h, hl=.7, sma_l=5., hc=HV, ha=HV):
    """hc y ha: alto de la varilla central y de las seis del anillo."""
    M = Modelo(g, 5.5e9, 2.0e9, 'PML_8')
    H, lam = M.H, C0 / 7.0e9 * 1e3
    aire, mar = lam / 15, .3 * lam
    var = [(0., 0.)] + [tuple(round(v, 3) for v in g['patas'][f'A{k}.1']['xy']) for k in range(1, 7)]   # igual que las lineas de malla: 0.1 um de diferencia deja un borde del puerto fuera
    ej = {}
    for d in (0, 1):
        cs = sorted({round(v[d], 3) for v in var})
        fij = [-RB, RB] + [c + s * q for c in cs for q in (0, .225, .45, .7, 1.5, g.get('hueco', 1.5)) for s in (1, -1)]
        zon = [(c - 1.5, c + 1.5, h) for c in cs] + [(-RB - .3, RB + .3, hl)]
        ej[d] = lineas(fij, zon, -RB - mar - 8 * aire, RB + mar + 8 * aire, aire)
    zb = -H - sma_l
    z = lineas([-H - HF, zb, zb + .3, -H, -H / 2, 0, hc, ha], [(-H, 0, H / 3), (-H - .3, .3, h), (min(hc, ha) - .3, max(hc, ha) + .3, h), (zb - .2, zb + .5, h), (-H - HF, max(hc, ha), 1.)], -H - HF - mar - 8 * aire, HV + mar + 8 * aire, aire)
    M.malla(ej[0], ej[1], z)
    M.fr4.AddCylinder([0, 0, -H], [0, 0, 0], radius=RB, priority=1)
    for p in g['tierra']['F']:
        M.poli(p, 0.)
    for p in g['tierra']['B']:
        M.poli(p, -H)
    for zz in (0., -H):                                                   # anillo de borde para soldar el faldon
        t = np.r_[np.linspace(0, 2 * np.pi, 181), np.linspace(2 * np.pi, 0, 181)]
        r = np.r_[np.full(181, RB), np.full(181, RB - .9)]
        M.poli(np.c_[r * np.cos(t), r * np.sin(t)], zz)
    M.cu.AddCylindricalShell([0, 0, -H - HF], [0, 0, 0], radius=RB, shell_width=.6, priority=10)
    for x, y, b, red, d in g['vias']:
        if red == 'GND':
            M.via(x, y, -H, 0)
    # SMA generico: pin de 1.27 mm, teflon de 4.1 mm, cuerpo de 6.35 mm y cuatro patas a tierra
    pt = M.c.AddMaterial('teflon', epsilon=2.08)
    M.cu.AddBox([-3.175, -3.175, zb], [3.175, 3.175, -H], priority=11)
    pt.AddCylinder([0, 0, zb], [0, 0, -H], radius=2.05, priority=12)
    M.cu.AddCylinder([0, 0, zb], [0, 0, 0], radius=.645, priority=13)
    M.disco(0, 0, 1.025, -H, 13); M.disco(0, 0, 1.025, 0, 13)
    for k in g['patas']:
        if k.startswith('J1.2'):
            x, y = g['patas'][k]['xy']
            M.cu.AddCylinder([x, y, -H], [x, y, 0], radius=.85, priority=11)
    M.cu.AddCylinder([0, 0, 0], [0, 0, hc], radius=RV + .01, priority=13)
    c22 = g['patas'].get('C22.1')                                         # sitio libre junto a la entrada
    if c22:
        M.poli(c22['F'], 0., 13)
        for t in g['cobre']:
            if t['red'] == '/FEED':
                M.poli(t['p'], 0., 13)
    M.radial(0, 0, .635, 2.05, zb, exc == 0, .45)
    for k, (x, y) in enumerate(var[1:], 1):
        M.disco(x, y, g.get('hueco', 1.5) + .2, -H, 12)                                        # cierre de abajo: el brazo real se calcula aparte (brazo.py)
        M.cu.AddCylinder([x, y, 0], [x, y, ha], radius=RV + .01, priority=13)
        M.disco(x, y, .71, 0, 13)
        M.radial(x, y, .7, g.get('hueco', 1.5), 0., exc == k, .45)
    return M


if __name__ == '__main__':
    a = argparse.ArgumentParser()
    a.add_argument('geo'); a.add_argument('sal'); a.add_argument('--exc', type=int, default=0); a.add_argument('--h', type=float, default=.3); a.add_argument('--hl', type=float, default=.7)
    a.add_argument('--hc', type=float, default=HV); a.add_argument('--ha', type=float, default=HV)
    a.add_argument('--hilos', type=int, default=0); a.add_argument('--seco', action='store_true')
    a = a.parse_args()
    a.geo, a.sal = os.path.abspath(a.geo), os.path.abspath(a.sal)
    M = arma(geometria(a.geo), a.exc, a.h, a.hl, hc=a.hc, ha=a.ha)
    q = M.f.CreateNF2FFBox(frequency=list(FREC))
    print('celdas', {k: len(v) for k, v in M.L.items()}, f'{M.celdas/1e6:.2f} M', 'paso minimo', {k: round(float(np.diff(v).min()), 3) for k, v in M.L.items()}, flush=True)
    if a.seco:
        sys.exit()
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as tmp:
        t = M.corre(tmp + '/w', a.hilos)
        s, inc, res = M.ondas(tmp + '/w', a.exc)
        th, ph = np.arange(0, 181, 5.), np.arange(0, 360, 5.)
        r = q.CalcNF2FF(tmp + '/w', FREC, th, ph, center=[0, 0, 0], verbose=0)
        np.savez_compressed(a.sal, freq=FREC, theta=th, phi=ph, E_theta=np.array(r.E_theta) / inc[:, None, None], E_phi=np.array(r.E_phi) / inc[:, None, None], s_col=s, excite=a.exc, cells=M.celdas, run_seconds=t, prad=np.array(r.Prad), dmax=np.array(r.Dmax), residuo=res)
    print(f'{t:.0f} s', 'S11 dB', np.round(20 * np.log10(abs(s[:, a.exc])), 1), 'suma |S|^2', np.round((abs(s) ** 2).sum(1), 3), 'residuo', round(res, 4), 'Dmax', np.round(r.Dmax, 2))
