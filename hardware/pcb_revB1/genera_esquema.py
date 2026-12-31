"""Escribe el simbolo propio y DR-ANT_antenna.kicad_sch (KiCad 10). Uso: python genera_esquema.py"""
import os
import re
import uuid
from pathlib import Path

import netlist
from netlist import componentes

A = Path(__file__).resolve().parent
LIB = Path(os.environ.get('KICAD_SYM', r'C:\Program Files\KiCad\10.0\share\kicad\symbols'))
U = lambda s: str(uuid.uuid5(uuid.NAMESPACE_URL, 'dr-ant/' + s))


def leer(t):
    pila, cur = [], []
    for m in re.finditer(r'"(?:\\.|[^"\\])*"|[()]|[^\s()]+', t):
        q = m.group()
        if q == '(':
            pila.append(cur)
            cur = []
        elif q == ')':
            pila[-1].append(cur)
            cur = pila.pop()
        else:
            cur.append(q)
    return cur[0]


def txt(e, n=0):
    if isinstance(e, str):
        return e
    s = '(' + ' '.join(x for x in e if isinstance(x, str))
    h = [x for x in e if not isinstance(x, str)]
    if e[0] in ('at', 'xy', 'size', 'start', 'end', 'pts', 'stroke', 'font', 'effects', 'justify') or not h:
        return '(' + ' '.join(txt(x) for x in e) + ')'
    return s + ''.join('\n' + '\t' * (n + 1) + txt(x, n + 1) for x in h) + ')'


def pin(num, nom, tipo, x, y, a):
    return f'(pin {tipo} line (at {x} {y} {a}) (length 2.54) (name "{nom}" (effects (font (size 1.27 1.27)))) (number "{num}" (effects (font (size 1.27 1.27)))))'


def simbolo(n, ref, cuerpo, pines, fp, ds=''):
    p = lambda k, v, y, h='': f'(property "{k}" "{v}" (at 0 {y} 0) {h} (effects (font (size 1.27 1.27))))'
    return (f'(symbol "{n}" (pin_names (offset 1.016)) (exclude_from_sim no) (in_bom yes) (on_board yes) {p("Reference", ref, 12.7)} {p("Value", n, -15.24)} '
            f'{p("Footprint", fp, 0, "(hide yes)")} {p("Datasheet", ds, 0, "(hide yes)")} {p("Description", "", 0, "(hide yes)")} (symbol "{n}_0_1" {cuerpo}) (symbol "{n}_1_1" {" ".join(pines)}))')


F = '(stroke (width 0.254) (type default)) (fill (type background))'
BG = simbolo('BGSA143GL10', 'U', f'(rectangle (start -10.16 11.43) (end 10.16 -11.43) {F})',
             [pin(10, 'RFC', 'passive', -12.7, 7.62, 0), pin(3, 'CTL2', 'input', -12.7, 0, 0), pin(5, 'CTL1', 'input', -12.7, -2.54, 0), pin(6, 'CTL0', 'input', -12.7, -5.08, 0),
              pin(2, 'RF1', 'passive', 12.7, 7.62, 180), pin(8, 'RF2', 'passive', 12.7, 5.08, 180), pin(9, 'RF3', 'passive', 12.7, 2.54, 180), pin(1, 'RF4', 'passive', 12.7, 0, 180),
              pin(4, 'VDD', 'power_in', -12.7, -8.89, 0), pin(7, 'GND', 'power_in', 12.7, -8.89, 180)], 'DRANT:TSLP-10-2', 'https://www.infineon.com')
RO = simbolo('Rod', 'A', f'(polyline (pts (xy 0 0) (xy 0 7.62)) {F.replace("0.254", "0.6")})', [pin(1, 'ROD', 'passive', 0, -2.54, 90)], 'DRANT:Rod_0.9mm')


def biblioteca():
    g = '(kicad_symbol_lib (version 20241209) (generator "dr_ant") (generator_version "10.0") ' + BG + ' ' + RO + ')'
    (A / 'DRANT.kicad_sym').write_text(txt(leer(g)) + '\n', encoding='utf8', newline='\n')


def buscar(sim, cache={}):
    """Simbolo sin herencia, con nombre lib:nombre."""
    lib, n = sim.split(':')
    if lib not in cache:
        t = (A / 'DRANT.kicad_sym' if lib == 'DRANT' else LIB / f'{lib}.kicad_sym').read_text(encoding='utf8')
        cache[lib] = {e[1].strip('"'): e for e in leer(t) if isinstance(e, list) and e[0] == 'symbol'}
    import copy
    s = copy.deepcopy(cache[lib][n])
    ex = [e for e in s if isinstance(e, list) and e[0] == 'extends']
    if ex:
        padre = ex[0][1].strip('"')
        b = copy.deepcopy(cache[lib][padre])
        while any(isinstance(e, list) and e[0] == 'extends' for e in b):
            raise SystemExit('herencia doble: ' + n)
        pr = {e[1]: e for e in s if isinstance(e, list) and e[0] == 'property'}
        b = [pr.pop(e[1]) if isinstance(e, list) and e[0] == 'property' and e[1] in pr else e for e in b]
        for e in b:
            if isinstance(e, list) and e[0] == 'symbol':
                e[1] = e[1].replace(padre, n)
        s = b
    s[1] = f'"{sim}"'
    return s


def pines(s):
    o = {}
    for u in s:
        if isinstance(u, list) and u[0] == 'symbol':
            for p in u:
                if isinstance(p, list) and p[0] == 'pin':
                    d = {q[0]: q for q in p if isinstance(q, list)}
                    o[d['number'][1].strip('"')] = tuple(float(v) for v in d['at'][1:4])
    return o


def main():
    biblioteca()
    R = U('raiz')
    usados, cu, npw = {}, [], [0]
    ef = lambda j='': f'(effects (font (size 1.27 1.27)){f" (justify {j})" if j else ""})'

    def poner(sim, ref, val, x, y, fp='', mpn='', extra='', vista=True, vv=True, dy=None):
        s = usados.setdefault(sim, buscar(sim))
        pn = pines(s)
        ys = [p[1] for p in pn.values()]
        t = y - max(max(ys), 0) - 5 if dy is None else y + dy
        b = y - min(min(ys), 0) + 5 if dy is None else y - dy
        alto = {'DRANT:BGSA143GL10': 12.7, '74xx:74HC595': 20, 'Regulator_Linear:AP2127K-2.5': 8, 'Connector_Generic_MountingPin:Conn_01x06_MountingPin': 9}.get(sim)
        lado = sim in ('Device:L', 'Device:C', 'Device:R', 'DRANT:Rod')
        if alto:
            t, b = y - alto - 1, y + alto + (2.5 if sim != '74xx:74HC595' else 3)
        rx, ry, vx, vy = (x + 2.2, y - 1.3, x + 2.2, y + 1.3) if lado else (x, t, x, b)
        if sim in ('74xx:74HC595', 'Regulator_Linear:AP2127K-2.5', 'Connector:Conn_Coaxial', 'Connector_Generic_MountingPin:Conn_01x06_MountingPin'):
            rx, vx = x + 10, x + 14                                      # al lado de los simbolos de alimentacion
        h = lambda q: '' if q else '(hide yes)'
        j = 'left' if lado else ''
        cu.append(f'(symbol (lib_id "{sim}") (at {x} {y} 0) (unit 1) (exclude_from_sim no) (in_bom {"yes" if mpn else "no"}) (on_board {"no" if sim == "DRANT:Rod" and not fp else "yes"}) (dnp {"yes" if val == "DNP" else "no"}) (uuid "{U(ref)}") '
                  f'(property "Reference" "{ref}" (at {rx} {ry} 0) {h(vista)} {ef(j)}) (property "Value" "{val}" (at {vx} {vy} 0) {h(vv)} {ef(j)}) (property "Footprint" "{fp}" (at {x} {y} 0) (hide yes) {ef()}) '
                  f'(property "Datasheet" "" (at {x} {y} 0) (hide yes) {ef()}) (property "Description" "" (at {x} {y} 0) (hide yes) {ef()}) ' + (f'(property "MPN" "{mpn}" (at {x} {y} 0) (hide yes) {ef()}) ' if mpn else '') +
                  ' '.join(f'(pin "{q}" (uuid "{U(ref + "p" + q)}"))' for q in pn) + f' (instances (project "DR-ANT_antenna" (path "/{R}" (reference "{ref}") (unit 1)))))')
        return pn

    def poder(n, x, y):
        npw[0] += 1
        poner(f'power:{n}', f'#PWR{npw[0]:03d}', n, x, y, vista=False, dy=-3.8 if n == 'GND' else 3.8)

    def hilo(x1, y1, x2, y2):
        cu.append(f'(wire (pts (xy {x1:g} {y1:g}) (xy {x2:g} {y2:g})) (stroke (width 0) (type default)) (uuid "{U(f"w{x1:.3f},{y1:.3f},{x2:.3f},{y2:.3f}")}"))')
    G = 1.27
    for c in componentes():
        x, y = round(c['x'] / G) * G, round(c['y'] / G) * G
        pn = poner(c['sim'], c['ref'], c['val'], x, y, c['fp'], c['mpn'], vv=c['sim'] not in ('DRANT:Rod', 'Connector:TestPoint'))
        assert set(c['pin']) == set(pn), (c['ref'], set(c['pin']) ^ set(pn))
        hechos = set()
        for q, red in c['pin'].items():
            px, py, a = pn[q]
            X, Y = round(x + px, 4), round(y - py, 4)
            if (X, Y) in hechos:
                continue
            hechos.add((X, Y))
            if red is None:
                cu.append(f'(no_connect (at {X:g} {Y:g}) (uuid "{U(c["ref"] + "nc" + q)}"))')
                continue
            d = {0: (-1, 0), 180: (1, 0), 90: (0, 1), 270: (0, -1)}[int(a)]
            lg = 2.54                                                    # tierra y alimentacion salen mas largas para no tapar rotulos
            if red in ('GND', '+3V3', '+2V5') and d[0]:
                lg = {'J2': {'1': 15.24, '2': 20.32}.get(q, 15.24), 'U10': 5.08}.get(c['ref'], 15.24 if q == '10' else 10.16)
            X2, Y2 = round(X + lg * d[0], 4), round(Y + lg * d[1], 4)
            hilo(X, Y, X2, Y2)
            if red in ('GND', '+3V3', '+2V5'):
                poder(red, X2, Y2)
            else:
                ang = {(-1, 0): 180, (1, 0): 0, (0, 1): 270, (0, -1): 90}[d]
                cu.append(f'(label "{red}" (at {X2:g} {Y2:g} {ang}) {ef("right bottom" if ang in (180, 270) else "left bottom")} (uuid "{U(c["ref"] + "l" + q)}"))')
    for i, (n, x) in enumerate((('GND', 401.32), ('+3V3', 414.02))):
        poner('power:PWR_FLAG', f'#FLG0{i + 1}', 'PWR_FLAG', x, 317.5, vista=False, vv=False)
        poder(n, x, 317.5)
    for i in range(6):                                                   # la alimentacion de cada interruptor llega por su resistencia de 100 ohm
        x = 426.72 + 12.7 * i
        poner('power:PWR_FLAG', f'#FLG{i + 11}', 'PWR_FLAG', x, 317.5, vista=False, vv=False)
        hilo(x, 317.5, x, 322.58)
        cu.append(f'(label "P{i + 1}_VDD" (at {x:g} 322.58 270) {ef("right bottom")} (uuid "{U(f"lf{i}")}"))')
    nota = lambda t, x, y, z=2: cu.append(f'(text "{t}" (exclude_from_sim no) (at {x} {y} 0) (effects (font (size {z} {z})) (justify left)) (uuid "{U("t" + t[:30])}"))')
    nota(f'Six parasitic rods, one SP4T switch each: RF1 = short, RF2 = {netlist.LNH} nH, RF3 = {netlist.CPF} pF (provisional), RF4 unused. CTL = 100 opens all four.', 25, 22, 2.2)
    nota('Three shift registers at 2.5 V: the switch accepts at most 2.85 V on its control pins, and less than VDD.', 25, 192, 2.2)
    nota('Cable from the ESP32-S3', 50, 268)
    nota('Test points and cable filters', 390, 192)
    nota('ERC power flags', 400, 305)
    nota('2.5 V supply', 180, 268)
    nota('Receiver output and fed rod', 275, 268)
    s = (f'(kicad_sch (version 20250114) (generator "eeschema") (generator_version "10.0") (uuid "{R}") (paper "A2") (title_block (title "DR-ANT 5.5 GHz antenna board") (date "2026-12-30") (rev "B1") '
         f'(comment 1 "Not fabricated. Final loads after the 5.5 GHz full-wave run.")) (lib_symbols ' + ' '.join(txt(v) for v in usados.values()) + ') ' + ' '.join(cu) +
         ' (sheet_instances (path "/" (page "1"))) (embedded_fonts no))')
    (A / 'DR-ANT_antenna.kicad_sch').write_text(txt(leer(s)) + '\n', encoding='utf8', newline='\n')
    T = '(version 7) (lib (name "DRANT") (type "KiCad") (uri "${KIPRJMOD}/%s") (options "") (descr "")))\n'
    (A / 'sym-lib-table').write_text('(sym_lib_table ' + T % 'DRANT.kicad_sym')
    (A / 'fp-lib-table').write_text('(fp_lib_table ' + T % 'DRANT.pretty')


if __name__ == '__main__':
    main()
