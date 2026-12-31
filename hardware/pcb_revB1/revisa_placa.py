"""Medidas que el DRC no revisa: brazos de radio, tierra, borde, regulador, pistas paralelas y cortes en la tierra de la antena.
Uso: "C:\\Program Files\\KiCad\\10.0\\bin\\python.exe" revisa_placa.py [placa.kicad_pcb]"""
import collections
import math
import os
import sys
from pathlib import Path

import pcbnew as P

import netlist

b = P.LoadBoard(sys.argv[1] if len(sys.argv) > 1 else str(Path(__file__).with_name('DR-ANT_antenna.kicad_pcb')))
mm = P.ToMM
xy = lambda v: (mm(v.x) - 100, 100 - mm(v.y))
F = {f.GetReference(): {p.GetNumber(): p for p in f.Pads()} for f in b.GetFootprints()}
g = lambda r, n: xy(F[r][str(n)].GetPosition())
fallas = []


def ver(n, v, ok):
    print(('bien ' if ok else 'MAL  ') + n + ':', v)
    if not ok:
        fallas.append(n)


# 1. cada pata contra netlist.py
mal = []
for c in netlist.componentes():
    if not c['fp']:
        continue
    for q, n in c['pin'].items():
        r = F[c['ref']][q].GetNetname().lstrip('/')
        if (n is None and not r.startswith('unconnected')) or (n is not None and r != n):
            mal.append((c['ref'], q, n, r))
ver('patas distintas al listado', mal, not mal)
# 2. simetria: posiciones de cada brazo giradas 60 grados
pistas = [t for t in b.GetTracks() if t.Type() != P.PCB_VIA_T]
vias = [(xy(t.GetPosition()), t.GetNetname()) for t in b.GetTracks() if t.Type() == P.PCB_VIA_T]
vg = [p for p, n in vias if n == 'GND']
giro = lambda p, k: (p[0] * math.cos(-k * math.pi / 3) - p[1] * math.sin(-k * math.pi / 3), p[0] * math.sin(-k * math.pi / 3) + p[1] * math.cos(-k * math.pi / 3))
e = 0
for k in range(6):
    for r in ('U{}', 'C{}', 'L{}'):
        for q in F[r.format(1)]:
            if q:
                e = max(e, math.dist(giro(g(r.format(k + 1), q), k), g(r.format(1), q)))
ver('diferencia maxima entre los seis brazos (mm)', round(e, 3), e < .02)
# 3. radio
for s in ('ROD', 'C', 'L'):
    L = [round(sum(mm(t.GetLength()) for t in pistas if t.GetNetname() == f'/P{k}_{s}'), 2) for k in range(1, 7)]
    ver(f'largo de pista {s} por brazo (mm)', L, max(L) - min(L) < .02 and max(L) < 1.05)
n = [sum(math.dist(g(f'C{k}', 2), v) < .8 for v in vg) for k in range(1, 7)]
ver('vias a menos de 0.8 mm de la tierra de cada condensador', n, min(n) >= 2)
for l in (P.F_Cu, P.B_Cu):
    d = []
    for k in range(1, 7):
        c = F[f'A{k}']['1'].GetPosition()
        d.append(min(mm(z.GetFilledPolysList(l).COutline(i).Distance(c, True)) if z.GetFilledPolysList(l).HoleCount(i) == 0 else min([mm(z.GetFilledPolysList(l).COutline(i).Distance(c, True))] + [mm(z.GetFilledPolysList(l).CHole(i, h).Distance(c, True)) for h in range(z.GetFilledPolysList(l).HoleCount(i))])
                     for z in b.Zones() if not z.GetIsRuleArea() and z.IsOnLayer(l) for i in range(z.GetFilledPolysList(l).OutlineCount())))
    ver(f'relleno de tierra al eje de cada varilla, {b.GetLayerName(l)} (mm)', [round(x, 2) for x in d], min(d) > float(os.environ.get('HUECO', 1.5)) - .05)
# 3b. blindaje de cada brazo
hue = []
for k in range(6):
    c = g(f'A{k + 1}', 1)
    q = sorted((math.degrees(math.atan2(v[1] - c[1], v[0] - c[0])) - 60 * k) % 360 for v in vg if math.dist(v, c) < 3.6)
    hue.append(round(max((q[(i + 1) % len(q)] - q[i]) % 360 for i in range(len(q)))))
ver('cerca de vias: mayor hueco por brazo (grados)', hue, max(hue) < 65)
rf = [(p.GetNetname(), p) for f in b.GetFootprints() for p in f.Pads() if p.GetNetname().endswith(('_ROD', '_L', '_C'))]
d = min((mm(P.SEG(t.GetStart(), t.GetEnd()).Distance(p.GetPosition())) - mm(max(p.GetSize().x, p.GetSize().y)) / 2 - mm(t.GetWidth()) / 2, t.GetNetname(), n)
        for t in pistas for n, p in rf if t.GetNetname() in ('/SCLK', '/MOSI', '/LATCH', '/SER1', '/SER2', '+3V3', '+2V5') or ('_CTL' in t.GetNetname() and t.GetNetname()[:3] != n[:3]))
ver('senal digital o alimentacion mas cercana a la radio (mm)', (round(d[0], 2), *d[1:]), d[0] >= 2.)
malas = sum(t.Type() == P.PCB_VIA_T and t.GetNetname().endswith(('_ROD', '_L', '_C', 'FEED')) for t in b.GetTracks())
ver('vias en pistas de radio', malas, malas == 0)
# 4. cara de arriba: senales
sup = [t for t in pistas if t.GetLayer() == P.F_Cu and t.GetNetname() not in ('GND', '/FEED')]
dr = [min(P.SEG(t.GetStart(), t.GetEnd()).Distance(F[f'A{k}']['1'].GetPosition()) for k in range(1, 7)) for t in sup]
red = collections.defaultdict(float)
for t in sup:
    red[t.GetNetname()] += mm(t.GetLength())
ver('pistas de senal arriba: tramos, largo total, minima distancia a una varilla (mm)', (len(sup), round(sum(red.values()), 1), round(mm(min(dr)), 2) if dr else None), not dr or mm(min(dr)) >= 3.9)
print('     por red:', {k: round(v, 2) for k, v in red.items()})
rm = max(math.hypot(*xy(p)) + mm(t.GetWidth()) / 2 for t in pistas if t.GetNetname() != 'GND' for p in (t.GetStart(), t.GetEnd()))
ver('radio maximo de una senal (borde sin barniz desde 25.6 mm)', round(rm, 2), rm < 25.1)
b.BuildConnectivity()
n = b.GetConnectivity().GetUnconnectedCount(False)
ver('conexiones pendientes', n, n == 0)
# 4b. trazado limpio: nada de escalones, centro libre y lejos del SMA
nudo = {}
for t in pistas:
    if t.GetNetname() != 'GND':
        for u, v in ((t.GetStart(), t.GetEnd()), (t.GetEnd(), t.GetStart())):
            nudo.setdefault((t.GetNetname(), t.GetLayer(), u.x, u.y), []).append(math.degrees(math.atan2(v.y - u.y, v.x - u.x)))
giro = [180 - abs((v[0] - v[1] + 180) % 360 - 180) for v in nudo.values() if len(v) == 2]
ver('giros en las pistas de senal (antes del alisado eran 1699)', sum(g > 3 for g in giro), sum(g > 3 for g in giro) < 450)
patas = [(xy(p.GetPosition()), mm(max(p.GetSize().x, p.GetSize().y)) / 2) for f in b.GetFootprints() for p in f.Pads()]
feos = [(k[0], xy(P.VECTOR2I(k[2], k[3])), round(180 - abs((v[0] - v[1] + 180) % 360 - 180))) for k, v in nudo.items() if len(v) == 2 and 180 - abs((v[0] - v[1] + 180) % 360 - 180) > 60]
feos = [f for f in feos if not any(math.dist(f[1], q) < r for q, r in patas)]
ver('giros de mas de 60 grados fuera de una pata', feos, not feos)
otras = [t for t in pistas if t.GetNetname() not in ('GND', '/FEED')]
c0 = min(mm(P.SEG(t.GetStart(), t.GetEnd()).Distance(P.VECTOR2I(P.FromMM(100), P.FromMM(100)))) for t in otras)
ver('pista de senal mas cercana al centro (mm)', round(c0, 2), c0 > 10)
j1 = sorted(round(math.degrees(math.atan2(v[1], v[0]))) % 360 for v in vg if 2.3 < math.hypot(*v) < 2.4)
ver('vias de tierra junto al pin central de J1 (angulos)', j1, len(j1) >= 8)
# 5. borde y tierra de abajo
for z in b.Zones():
    if z.GetIsRuleArea():
        continue
    for l in z.GetLayerSet().Seq():
        s = z.GetFilledPolysList(l)
        R = max(math.hypot(*xy(s.COutline(i).CPoint(j))) for i in range(s.OutlineCount()) for j in range(s.COutline(i).PointCount()))
        for d in b.GetDrawings():                                        # anillo del borde
            if d.GetLayer() == l and isinstance(d, P.PCB_SHAPE) and d.GetNetname() == 'GND':
                R = max(R, mm(d.GetRadius() + d.GetWidth() / 2))
        pts = [xy(s.COutline(i).CPoint(j)) for i in range(s.OutlineCount()) for j in range(s.COutline(i).PointCount())]
        lej = 0
        pg = vg + [xy(p.GetPosition()) for f in b.GetFootprints() for p in f.Pads() if p.GetNetname() == 'GND' and p.GetAttribute() == P.PAD_ATTRIB_PTH]
        for p in pts:
            m = min(math.dist(p, v) for v in pg)
            if m > lej:
                lej, don = m, p
        ver(f'{b.GetLayerName(l)}: trozos {s.OutlineCount()}, radio del cobre (borde 26.95)', round(R, 2), R > 26.7)
        if l == P.B_Cu:
            ver('punto de tierra de abajo mas lejos de una via (mm)', (round(lej, 2), tuple(round(x, 1) for x in don)), lej < 3.9)                 # 0.6 de un cuarto de onda en la placa (6.5 mm)
# 6. regulador y filtros
for r, u, q in (('C20', 'U10', 1), ('C21', 'U10', 5), ('C24', 'J2', 1), ('R31', 'U7', 9), ('R32', 'U8', 9)):
    d = math.dist(g(r, 1), g(u, q))
    ver(f'{r} a la pata {q} de {u} (mm)', round(d, 2), d < 3.2)
for k in range(6):
    for j, q in enumerate((6, 5, 3)):
        d = math.dist(g(f'R{3 * k + j + 1}', 1), g(f'U{k + 1}', q))
        if k == 0:
            ver(f'resistencia de control {j} a su pata (mm)', round(d, 2), d < 2.6)
L = {n: 0 for n in {t.GetNetname() for t in pistas}}
for t in pistas:
    L[t.GetNetname()] += mm(t.GetLength())
sw = [v for n, v in L.items() if '_SW' in n]
ver('pista entre interruptor y resistencia, maximo (mm; un cuarto de onda es 8)', round(max(sw), 2), max(sw) < 3.5)
# 7. senales paralelas
pares = collections.defaultdict(float)
mn = 9
for i, a in enumerate(pistas):
    for c in pistas[i + 1:]:
        if a.GetNetname() == c.GetNetname() or 'GND' in (a.GetNetname(), c.GetNetname()) or a.GetLayer() != c.GetLayer():
            continue
        if a.GetNetname()[:4] == c.GetNetname()[:4] and '/P' in a.GetNetname() and a.GetNetname()[4:6] in ('SW', 'VD'):
            continue                                                     # patas vecinas del interruptor, a 0.4 mm
        s = mm(P.SEG(a.GetStart(), a.GetEnd()).Distance(P.SEG(c.GetStart(), c.GetEnd()))) - mm(a.GetWidth() + c.GetWidth()) / 2
        if s < mn:
            mn, qm = s, (a.GetNetname(), c.GetNetname(), xy(a.GetPosition()))
        if s < .3:
            pares[tuple(sorted((a.GetNetname(), c.GetNetname())))] += min(mm(a.GetLength()), mm(c.GetLength()))
ver('separacion minima entre pistas de senal (mm)', (round(mn, 3), qm), mn >= .127)
print('     mas tiempo juntas (<0.3 mm):', sorted(((round(v, 1), *k) for k, v in pares.items()), reverse=True)[:5])
print('salidas del registro:', netlist.SAL)
print('RESULTADO:', 'todo bien' if not fallas else fallas)
