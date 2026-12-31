"""Saca de la placa de KiCad la geometria para openEMS. Usa el Python de KiCad:  python.exe lee_placa.py placa.kicad_pcb geometria.json
Coordenadas en mm con el centro de la antena en (0,0) y la varilla 1 en +x; z = 0 en el cobre de arriba."""
import json
import sys

import pcbnew as P

b = P.LoadBoard(sys.argv[1])
mm = P.ToMM
xy = lambda v: [round(mm(v.x) - 100, 4), round(100 - mm(v.y), 4)]


def anillos(s):
    s = P.SHAPE_POLY_SET(s)
    s.Fracture()                                                         # los huecos quedan unidos al borde: un solo contorno
    return [[xy(s.COutline(i).CPoint(k)) for k in range(s.COutline(i).PointCount())] for i in range(s.OutlineCount())]


g = {'cobre': [], 'vias': [], 'patas': {}, 'tierra': {'F': [], 'B': []}}
for c, l in (('F', P.F_Cu), ('B', P.B_Cu)):
    for z in b.Zones():
        if not z.GetIsRuleArea() and z.IsOnLayer(l):
            g['tierra'][c] += anillos(z.GetFilledPolysList(l))
    for t in b.GetTracks():
        if t.Type() != P.PCB_VIA_T and t.GetLayer() == l:
            s = P.SHAPE_POLY_SET(); t.TransformShapeToPolygon(s, l, 0, P.FromMM(.005), P.ERROR_INSIDE)
            g['cobre'].append({'capa': c, 'red': t.GetNetname(), 'p': anillos(s)[0]})
for t in b.GetTracks():
    if t.Type() == P.PCB_VIA_T:
        g['vias'].append([*xy(t.GetPosition()), round(mm(t.GetDrillValue()), 3), t.GetNetname(), round(mm(t.GetWidth(P.F_Cu)), 3)])
for f in b.GetFootprints():
    for p in f.Pads():
        if not p.GetNumber():
            continue
        pas = p.GetAttribute() in (P.PAD_ATTRIB_PTH, P.PAD_ATTRIB_NPTH)
        d = {'red': p.GetNetname(), 'xy': xy(p.GetPosition()), 'broca': round(mm(p.GetDrillSize().x), 3) if pas else 0, 'tam': [round(mm(p.GetSize().x), 3), round(mm(p.GetSize().y), 3)]}
        for c, l in (('F', P.F_Cu), ('B', P.B_Cu)):
            if p.IsOnLayer(l):
                s = P.SHAPE_POLY_SET(); p.TransformShapeToPolygon(s, l, 0, P.FromMM(.005), P.ERROR_INSIDE)
                d[c] = anillos(s)[0]
        g['patas'][f'{f.GetReference()}.{p.GetNumber()}' + ('' if f'{f.GetReference()}.{p.GetNumber()}' not in g['patas'] else f'#{len(g["patas"])}')] = d
# radio sin tierra alrededor de la varilla 1: sale de la zona prohibida de la placa
for z in b.Zones():
    c = xy(z.GetBoundingBox().GetCenter())
    if z.GetIsRuleArea() and abs(c[0] - 13.6) < .05 and abs(c[1]) < .05:
        p = xy(z.Outline().COutline(0).CPoint(0))
        g['hueco'] = round(((p[0] - 13.6) ** 2 + p[1] ** 2) ** .5, 2)
val = {f.GetReference(): f.GetValue() for f in b.GetFootprints()}
g['L_nH'] = float(val['L1'].replace('nH', '')); g['C_pF'] = float(val['C1'].replace('pF', ''))
g['espesor'] = round(mm(b.GetDesignSettings().GetBoardThickness()), 3)
json.dump(g, open(sys.argv[2], 'w'))
print('tierra', {k: len(v) for k, v in g['tierra'].items()}, 'cobre', len(g['cobre']), 'vias', len(g['vias']), 'L', g['L_nH'], 'C', g['C_pF'], 'espesor', g['espesor'])
for k in ('A1.1', 'U1.10', 'U1.2', 'U1.8', 'U1.9', 'U1.1', 'U1.7', 'L1.1', 'L1.2', 'C1.1', 'C1.2', 'J1.1'):
    print(k, {a: g['patas'][k][a] for a in ('red', 'xy', 'tam')})
for k in range(1, 7): print('varilla', k, g['patas'][f'A{k}.1']['xy'])
