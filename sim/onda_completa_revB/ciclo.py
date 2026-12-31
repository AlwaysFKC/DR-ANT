"""Ciclo KiCad <-> openEMS. En cada vuelta:
  1. escribe los parametros y regenera placa y esquema en una copia de trabajo;  2. ERC, DRC y revisa_placa.py: si algo falla, se descarta;
  3. lee la geometria de la placa y simula solo lo que cambio (guarda cada resultado por su huella);
  4. ajusta bobina y condensador entre valores comerciales con los 4096 estados;  5. guarda la vuelta en historial.csv y conserva la mejor.
No toca la placa original: la mejor queda en <trabajo>/mejor para revisarla y copiarla a mano.
  python ciclo.py carpeta_placa carpeta_trabajo [--huecos 1.5 1.3 1.8] [--varillas 12.8:12.8 12.0:12.4] (central:anillo) [--h .3 --hb .1]"""
import argparse
import csv
import hashlib
import json
import os
import re
import shutil
import subprocess
import sys
from pathlib import Path

import numpy as np

from ajusta import ajuste
from simetria import simetria
from estados import Global, resumen
from une import Brazo

AQUI = Path(__file__).resolve().parent
KI = Path(os.environ.get('KICAD_BIN', r'C:\Program Files\KiCad\10.0\bin'))
LS = (1.0, 1.1, 1.2, 1.3, 1.5, 1.6, 1.8, 2.0, 2.2, 2.4, 2.7, 3.0, 3.3, 3.6, 3.9, 4.3, 4.7)
CS = (.2, .3, .4, .5, .6, .7, .8, .9, 1., 1.1, 1.2, 1.5, 1.8, 2.2, 2.7, 3.3)
ENT = {**os.environ, 'PYTHONUTF8': '1', 'PYTHONDONTWRITEBYTECODE': '1'}


def corre(*a, cwd=None, env=None):
    r = subprocess.run([str(x) for x in a], cwd=cwd, env={**ENT, **(env or {})}, capture_output=True, text=True, encoding='utf8', errors='replace')
    return r.returncode, r.stdout + r.stderr


def placa(d, hueco):
    """Regenera y revisa. Devuelve lista de fallos (vacia = pasa todo)."""
    e = {'HUECO': str(hueco)}
    malo = []
    for s in ('genera_placa.py', 'genera_esquema.py'):
        c, o = corre(KI / 'python.exe', s, cwd=d, env=e)
        if c:
            return [s + ': ' + o[-300:]]
    corre(KI / 'kicad-cli.exe', 'sch', 'erc', '--severity-all', '--format', 'json', '-o', 'erc.json', 'DR-ANT_antenna.kicad_sch', cwd=d)
    corre(KI / 'kicad-cli.exe', 'pcb', 'drc', '--schematic-parity', '--severity-all', '--format', 'json', '-o', 'drc.json', 'DR-ANT_antenna.kicad_pcb', cwd=d)
    x, y = json.load(open(d / 'erc.json', encoding='utf8')), json.load(open(d / 'drc.json', encoding='utf8'))
    n = {'erc': sum(len(h['violations']) for h in x['sheets']), **{k: len(y[k]) for k in ('violations', 'unconnected_items', 'schematic_parity')}}
    malo += [f'{k}: {v}' for k, v in n.items() if v]
    c, o = corre(KI / 'python.exe', 'revisa_placa.py', cwd=d, env=e)
    if 'todo bien' not in o:
        malo.append(o.strip().splitlines()[-1])
    return malo


def huella(*x):
    return hashlib.sha1(json.dumps(x, sort_keys=True).encode()).hexdigest()[:12]


def parte_brazo(g):
    """Solo lo que ve el brazo ampliado: si no cambia, no se vuelve a simular."""
    x0, y0 = g['patas']['A1.1']['xy']
    c = lambda q: x0 - 6.5 < q[0] < x0 + 8.5 and y0 - 8 < q[1] < y0 + 6.5
    return [[t for t in g['cobre'] if any(map(c, t['p']))], [v for v in g['vias'] if c(v)], {k: p for k, p in g['patas'].items() if c(p['xy'])}, {l: [[q for q in p if c(q)] for p in g['tierra'][l]] for l in 'FB'}, g['espesor']]


def simula(geo, dep, hv, h, hb):
    g = json.load(open(geo))
    cod = [(AQUI / f).read_text(encoding='utf8') for f in ('comun.py', 'antena.py')]
    cob = [cod[0], (AQUI / 'brazo.py').read_text(encoding='utf8'), (AQUI / 'valida.py').read_text(encoding='utf8')]
    kb, ka = huella(parte_brazo(g), hb, cob), huella({k: g[k] for k in ('tierra', 'vias', 'espesor')}, g['patas'], [float(x) for x in hv.split(':')], h, cod)
    for sal, a in ((f'c_{kb}', ['brazo.py', '--cierre', '--h', hb]), (f'b_{kb}', ['brazo.py', '--h', hb]), (f'v_{kb}', ['valida.py']), (f'a0_{ka}', ['antena.py', '--exc', 0, '--h', h, '--hc', hv.split(':')[0], '--ha', hv.split(':')[1]]), (f'a1_{ka}', ['antena.py', '--exc', 1, '--h', h, '--hc', hv.split(':')[0], '--ha', hv.split(':')[1]]), (f'a2_{ka}', ['antena.py', '--exc', 2, '--h', h, '--hc', hv.split(':')[0], '--ha', hv.split(':')[1]])):
        p = dep / (sal + '.npz')
        if p.exists():
            print('   ya simulado', sal, flush=True); continue
        print('   simulando', sal, flush=True)
        q = [sys.executable, AQUI / a[0], geo, p, *a[1:]] if a[0] != 'valida.py' else [sys.executable, AQUI / a[0], geo, dep / f'b_{kb}.npz', dep / f'c_{kb}.npz', int(1.7e-9 / (1.435e-12 * hb)), hb, p]
        c, o = corre(*q)
        (dep / (sal + '.log')).write_text(o, encoding='utf8')
        if not p.exists():
            raise SystemExit('fallo la simulacion ' + sal + ': ' + o[-500:])
    u, antes, dif = ajuste(dep / f'b_{kb}.npz', dep / f'c_{kb}.npz', dep / f'v_{kb}.npz')
    A, B = Global(dep / f'a0_{ka}.npz', dep / f'a1_{ka}.npz'), Brazo(dep / f'b_{kb}.npz', dep / f'c_{kb}.npz')
    sim = simetria(dep / f'a1_{ka}.npz', dep / f'a2_{ka}.npz')
    print(f'   calidad: varillas iguales {sim:.3f}; union {u:.3f} nH, diferencia {dif:.4f}; reciprocidad antena {A.rec:.3f} brazo {B.rec:.4f}; valor singular {A.sv:.3f}', flush=True)
    if sim > .03 or dif > .03 or A.rec > .06 or B.rec > .02 or max(A.sv, B.sv) > 1.03:
        raise ValueError('simulacion poco fiable: no se usa')
    return A, B, u


def puntos(x):
    """Ganancia del haz mas debil mas una decima de los contrastes; sin haces validos vale 0."""
    return x['ganancia_min'] + .1 * (x['contraste_60'] + x['contraste_90'] + x['contraste_120'] + x['contraste_180'] / 2) if 'ganancia_min' in x else 0.


def nota(A, B, l, c, lu=None):
    """5.5 GHz pesa 0.7; las puntas de la banda, 0.15 cada una: premian que un pequeno corrimiento no la estropee."""
    r = []
    for fi in range(3):
        s, g, _ = A.estados(B.cargas(A.F[fi], l, c, lu), fi)
        r.append(resumen(s, g))
    return float(np.dot([.15, .7, .15], [puntos(x) for x in r])), r


if __name__ == '__main__':
    a = argparse.ArgumentParser()
    a.add_argument('placa'); a.add_argument('trabajo'); a.add_argument('--huecos', type=float, nargs='*', default=[1.5]); a.add_argument('--varillas', nargs='*', default=['12.8:12.8'])
    a.add_argument('--h', type=float, default=.3); a.add_argument('--hb', type=float, default=.1)
    a.add_argument('--margen', type=float, default=.6, help='mejora minima: lo que cambia el resultado al afinar la malla')
    a = a.parse_args()
    T = Path(a.trabajo).resolve(); T.mkdir(parents=True, exist_ok=True)
    dep = T / 'resultados'; dep.mkdir(exist_ok=True)
    mejor = -99.
    hist = T / 'historial.csv'
    if hist.exists():
        mejor = max([float(x['nota']) for x in csv.DictReader(open(hist, encoding='utf8')) if x['nota']] + [-99.])
    for hu in a.huecos:
        for hv in a.varillas:
            print(f'== hueco {hu} mm, varilla {hv} mm', flush=True)
            d = T / 'placa'
            shutil.rmtree(d, ignore_errors=True)
            shutil.copytree(a.placa, d)
            fila = dict(hueco=hu, varilla=hv, L='', C='', nota='', fallos='')
            f = placa(d, hu)
            if f:
                fila['fallos'] = ' | '.join(f); print('   descartada:', fila['fallos'], flush=True)
            else:
                geo = T / 'geometria.json'
                c, o = corre(KI / 'python.exe', AQUI / 'lee_placa.py', d / 'DR-ANT_antenna.kicad_pcb', geo)
                l0, c0 = (json.load(open(geo))[k] for k in ('L_nH', 'C_pF'))
                try:
                    A, B, u = simula(geo, dep, hv, a.h, a.hb)
                except ValueError as x:
                    A = None; fila['fallos'] = str(x); print('  ', x, flush=True)
                if A:
                    n0, r0 = nota(A, B, l0, c0, u)
                    T_ = sorted(((nota(A, B, l, c, u)[0], l, c) for l in LS for c in CS), reverse=True)
                    print(f'   con los valores de la placa ({l0} nH, {c0} pF): nota {n0:.2f}', r0[1], '| mejores:', [(round(x, 2), l, c) for x, l, c in T_[:4]], flush=True)
                    n, l, c = T_[0] if T_[0][0] > n0 + a.margen else (n0, l0, c0)      # no cambia componentes por una diferencia menor que el error
                    r = nota(A, B, l, c, u)[1]
                    fila.update(L=l, C=c, nota=round(n, 3), **r[1])
                    if n > mejor + (a.margen if mejor > -90 else 0):
                        if (l, c) != (l0, c0):                               # los valores elegidos vuelven a KiCad y la placa se revisa otra vez
                            t = (d / 'netlist.py').read_text(encoding='utf8')
                            t = re.sub(r"^LNH, CPF = \S+ \S+", f'LNH, CPF = {l}, {c}', t, flags=re.M)
                            (d / 'netlist.py').write_text(t, encoding='utf8')
                            f = placa(d, hu)
                        if f:
                            fila['fallos'] = ' | '.join(f)
                        else:
                            mejor = n
                            shutil.rmtree(T / 'mejor', ignore_errors=True); shutil.copytree(d, T / 'mejor')
                            (T / 'mejor.json').write_text(json.dumps(dict(hueco=hu, varilla=hv, L_nH=l, C_pF=c, nota=n, por_frecuencia=r), indent=1), encoding='utf8')
                            print('   nueva mejor, guardada en', T / 'mejor', flush=True)
                    else:
                        print('   no mejora a la guardada por mas del margen', flush=True)
            cab = ['hueco', 'varilla', 'L', 'C', 'nota', 'estados', 'menos10', 'ganancia_min', 'ganancia_max', 'contraste_60', 'contraste_90', 'contraste_120', 'contraste_180', 'fallos']
            nuevo = not hist.exists()
            with open(hist, 'a', newline='', encoding='utf8') as q:
                w = csv.DictWriter(q, cab, extrasaction='ignore')
                if nuevo:
                    w.writeheader()
                w.writerow(fila)
