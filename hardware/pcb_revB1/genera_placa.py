"""Coloca, traza y rellena DR-ANT_antenna.kicad_pcb. Usa el Python de KiCad 10: "C:\\Program Files\\KiCad\\10.0\\bin\\python.exe" genera_placa.py
Dos capas, 0.8 mm. Arriba: tierra continua. Abajo: componentes. Eje x del dibujo = varilla 1 (0 grados)."""
import ctypes
import json
import math
import os
import uuid
from pathlib import Path

import numpy as np
import pcbnew as P

import netlist

A = Path(__file__).resolve().parent
FPS = Path(os.environ.get('KICAD_FP', r'C:\Program Files\KiCad\10.0\share\kicad\footprints'))
CX, CY = 100., 100.
RA, RB, DS = 13.6, 26.95, 1.62                                           # anillo, borde de la placa, varilla a centro del interruptor
HUECO = float(os.environ.get('HUECO', 1.5))                               # radio sin tierra alrededor de cada varilla
AN, CL = .15, .135                                                        # ancho de pista y separacion
VD, VH = .5, .25                                                         # via: cobre y broca
mm = P.FromMM
V = lambda x, y: P.VECTOR2I(mm(float(CX + x)), mm(float(CY - y)))
UU = lambda s: str(uuid.uuid5(uuid.NAMESPACE_URL, 'dr-ant/' + s))


def huellas():
    d = A / 'DRANT.pretty'
    d.mkdir(exist_ok=True)
    pos = {1: (-.4, -.6), 2: (-.4, -.2), 3: (-.4, .2), 4: (-.4, .6), 5: (0, .6), 6: (.4, .6), 7: (.4, .2), 8: (.4, -.2), 9: (.4, -.6), 10: (0, -.6)}
    tx = lambda k, v, y, c: f'(property "{k}" "{v}" (at 0 {y} 0) (layer "{c}") (effects (font (size 0.6 0.6) (thickness 0.1))))'
    lin = lambda x1, y1, x2, y2, c, w=.05: f'(fp_line (start {x1} {y1}) (end {x2} {y2}) (stroke (width {w}) (type solid)) (layer "{c}"))'
    rec = lambda a, b, c, w=.05: f'(fp_rect (start {-a} {-b}) (end {a} {b}) (stroke (width {w}) (type solid)) (fill no) (layer "{c}"))'
    pads = ' '.join(f'(pad "{n}" smd rect (at {x} {y}) (size 0.25 0.25) (layers "F.Cu" "F.Mask") (solder_mask_margin 0.02)) (pad "" smd circle (at {x} {y}) (size 0.25 0.25) (layers "F.Paste"))' for n, (x, y) in pos.items())
    (d / 'TSLP-10-2.kicad_mod').write_text(f'(footprint "TSLP-10-2" (version 20241229) (generator "dr_ant") (layer "F.Cu") (descr "Infineon TSLP-10-2, 1.1 x 1.5 mm, hoja de datos BGSA143GL10 rev 2.2 fig. 7") (attr smd) '
                                           f'{tx("Reference", "REF**", -1.5, "F.SilkS")} {tx("Value", "TSLP-10-2", 1.5, "F.Fab")} {rec(.55, .75, "F.Fab")} {rec(.65, .85, "F.CrtYd")} (fp_circle (center -0.8 -0.95) (end -0.72 -0.95) (stroke (width 0.1) (type solid)) (fill yes) (layer "F.SilkS")) {pads})\n', encoding='utf8')
    (d / 'Rod_0.9mm.kicad_mod').write_text(f'(footprint "Rod_0.9mm" (version 20241229) (generator "dr_ant") (layer "F.Cu") (descr "Varilla de laton de 0.9 mm") (attr through_hole) '
                                           f'{tx("Reference", "REF**", -1.3, "F.SilkS")} {tx("Value", "Rod", 1.3, "F.Fab")} (fp_circle (center 0 0) (end 0.45 0) (stroke (width 0.05) (type solid)) (fill no) (layer "F.Fab")) (fp_circle (center 0 0) (end 0.7 0) (stroke (width 0.05) (type solid)) (fill no) (layer "F.CrtYd")) '
                                           f'(pad "1" thru_hole circle (at 0 0) (size 1.4 1.4) (drill 1.0) (layers "*.Cu" "*.Mask")))\n', encoding='utf8')


class Mapa:
    """Rejilla de 0.05 mm con la distancia al cobre de cada red. capa 0 = arriba, 1 = abajo."""
    PASO, N = .05, 1081

    def __init__(self):
        g = (np.arange(self.N) - self.N // 2) * self.PASO
        self.X, self.Y = np.meshgrid(g, g, indexing='ij')
        self.d = {}                                                      # red -> distancia a su cobre en cada capa

    def pon(self, red, capas, d):
        z = self.d.setdefault(red, np.full((2, self.N, self.N), 9., np.float32))
        for c in capas:
            np.minimum(z[c], d, out=z[c])

    def ij(self, x, y):
        return round(x / self.PASO) + self.N // 2, round(y / self.PASO) + self.N // 2

    def xy(self, i, j):
        return (i - self.N // 2) * self.PASO, (j - self.N // 2) * self.PASO

    def rect(self, red, capas, x, y, w, h, a):
        c, s = math.cos(a), math.sin(a)
        u, v = abs((self.X - x) * c + (self.Y - y) * s) - w / 2, abs(-(self.X - x) * s + (self.Y - y) * c) - h / 2
        self.pon(red, capas, (np.hypot(np.maximum(u, 0), np.maximum(v, 0)) + np.minimum(np.maximum(u, v), 0)).astype(np.float32))

    def seg(self, red, capas, x1, y1, x2, y2, w):
        """Solo se calcula a menos de 2.5 mm del segmento."""
        a, c = self.ij(min(x1, x2) - 2.5, min(y1, y2) - 2.5)
        e, f = self.ij(max(x1, x2) + 2.5, max(y1, y2) + 2.5)
        v = slice(max(a, 0), e), slice(max(c, 0), f)
        X, Y, dx, dy = self.X[v], self.Y[v], x2 - x1, y2 - y1
        t = np.clip(((X - x1) * dx + (Y - y1) * dy) / max(dx * dx + dy * dy, 1e-12), 0, 1)
        d = (np.hypot(X - x1 - t * dx, Y - y1 - t * dy) - w / 2).astype(np.float32)
        z = self.d.setdefault(red, np.full((2, self.N, self.N), 9., np.float32))
        for q in capas:
            np.minimum(z[(q, *v)], d, out=z[(q, *v)])

    def libre(self, red):
        o = np.full((2, self.N, self.N), 9., np.float32)
        for r, d in self.d.items():
            if r != red:
                np.minimum(o, d, out=o)
        return o


def main():
    huellas()
    b = P.CreateEmptyBoard()
    b.SetFileName(str(A / 'DR-ANT_antenna.kicad_pcb'))
    ds = b.GetDesignSettings()
    ds.SetBoardThickness(mm(.8))
    ds.m_TrackMinWidth, ds.m_MinClearance, ds.m_ViasMinSize, ds.m_MinThroughDrill = mm(.15), mm(.127), mm(.45), mm(.2)
    ds.m_CopperEdgeClearance = mm(.2)
    nc = ds.m_NetSettings.GetDefaultNetclass()
    nc.SetClearance(mm(.127)); nc.SetTrackWidth(mm(AN)); nc.SetViaDiameter(mm(VD)); nc.SetViaDrill(mm(VH))
    red = {}

    def net(n):
        if n not in red:
            red[n] = P.NETINFO_ITEM(b, n)
            b.Add(red[n])
        return red[n]
    comp = {c['ref']: c for c in netlist.componentes()}
    hu = {}

    def poner(ref, x, y, ang, abajo=True):
        c = comp[ref]
        lib, n = c['fp'].split(':')
        f = P.FootprintLoad(str(A / 'DRANT.pretty' if lib == 'DRANT' else FPS / f'{lib}.pretty'), n)
        f.SetReference(ref); f.SetValue(c['val']); f.SetFPID(P.LIB_ID(lib, n)); f.SetPath(P.KIID_PATH('/' + UU(ref)))
        b.Add(f)
        f.SetPosition(V(x, y))
        if abajo:
            f.Flip(V(x, y), P.FLIP_DIRECTION_LEFT_RIGHT)
        f.SetOrientationDegrees(ang)
        f.Reference().SetVisible(ref[0] in 'UJ')
        if ref[:2] == 'TP':
            f.Value().SetVisible(True); f.Value().SetTextSize(P.VECTOR2I(mm(.8), mm(.8))); f.Value().SetTextThickness(mm(.12)); f.Value().SetLayer(P.B_SilkS if abajo else P.F_SilkS)
        f.Value().SetVisible(ref[:2] == 'TP')
        if c['mpn']:
            f.SetField('MPN', c['mpn'])
            f.GetField('MPN').SetVisible(False)
        hu[ref] = f

    def extra(ref, lib, n, x, y):
        f = P.FootprintLoad(str(FPS / f'{lib}.pretty'), n)
        f.SetReference(ref); f.SetFPID(P.LIB_ID(lib, n)); b.Add(f); f.SetPosition(V(x, y))
        f.Flip(V(x, y), P.FLIP_DIRECTION_LEFT_RIGHT)
        f.SetAttributes(f.GetAttributes() | P.FP_BOARD_ONLY)
        f.Reference().SetVisible(False); f.Value().SetVisible(False)
        hu[ref] = f

    # ejes locales de cada varilla: v hacia afuera, u tangencial
    def loc(k, u, v):
        t = math.radians(60 * k)
        r = RA + DS + v
        return r * math.cos(t) - u * math.sin(t), r * math.sin(t) + u * math.cos(t)
    for k in range(6):
        t, n = 60 * k, k + 1
        poner(f'A{n}', *loc(k, 0, -DS), 0)
        poner(f'U{n}', *loc(k, 0, 0), t - 90)
    lr = lambda k, x, u: loc(k, SG * u, x - DS)                          # x: desde la varilla hacia afuera; u: hacia el lado de RF2 y RF3
    pad = lambda ref, q: next(p for p in hu[ref].Pads() if p.GetNumber() == str(q))
    pxy = lambda p: (P.ToMM(p.GetPosition().x) - CX, CY - P.ToMM(p.GetPosition().y))

    def giro(ref, q, xy):
        """Gira el componente de dos patas para que la pata q quede lo mas cerca de xy."""
        f = hu[ref]
        o = min(range(0, 360, 1), key=lambda a: (f.SetOrientationDegrees(a), math.dist(pxy(pad(ref, q)), xy))[1])
        x, y = pxy(f)
        b.Delete(f)                                                      # se coloca de nuevo: girar muchas veces acumula redondeos
        poner(ref, x, y, o)
    def giro_arriba(ref, xy):
        f = hu[ref]
        o = min((0, 90, 180, 270), key=lambda a: (f.SetOrientationDegrees(a), math.dist(pxy(pad(ref, 1)), xy))[1])
        f.SetOrientationDegrees(o)

    # sentido real de las columnas del interruptor ya volteado: +1 si RF2 y RF3 quedan hacia +u
    a8 = pxy(pad('U1', 8))
    SG = 1 if a8[1] > 0 else -1
    r10 = math.hypot(*pxy(pad('U1', 10)))
    assert r10 < RA + DS, 'RFC debe mirar a la varilla'
    for k in range(6):
        n = k + 1
        poner(f'C{n}', *lr(k, .75, 1.57), 0); giro(f'C{n}', 1, lr(k, .75, 0))
        poner(f'L{n}', *lr(k, 1.69, 1.725), 0); giro(f'L{n}', 1, lr(k, 1.69, 0))
        for ref, x, u in ((f'R{3 * k + 1}', 3.61, 1.), (f'R{3 * k + 2}', 3.61, 0.), (f'R{3 * k + 3}', 3.61, -2.5), (f'C{n + 10}', 3.44, -1.05)):
            poner(ref, *lr(k, x, u), 0); giro(ref, 1, lr(k, 0, u))
        poner(f'R{19 + k}', *lr(k, 5.75, -1.05), 0); giro(f'R{19 + k}', 2, lr(k, 0, -1.05))
        q = hu[f'U{n}'].Reference()
        q.SetPosition(V(*lr(k, .1, -2.3))); q.SetTextSize(P.VECTOR2I(mm(1.), mm(1.))); q.SetTextThickness(mm(.15))
    pol = lambda r, g: (r * math.cos(math.radians(g)), r * math.sin(math.radians(g)))
    for i, g in enumerate((30, 150, 270)):
        poner(f'U{i + 7}', *pol(20.3, g), g)
        if math.hypot(*pxy(pad(f'U{i + 7}', 4))) > 20.3:                 # las salidas miran a los interruptores
            hu[f'U{i + 7}'].SetOrientationDegrees(g + 180)
        x, y = pxy(pad(f'U{i + 7}', 16)); s_ = 1 if (math.degrees(math.atan2(y, x)) - g + 180) % 360 - 180 > 0 else -1
        poner(f'C{i + 17}', *pol(math.hypot(x, y), math.degrees(math.atan2(y, x)) + s_ * 4.2), g)
        giro(f'C{i + 17}', 1, (x, y))
        if i < 2:                                                        # 470 ohm junto a la salida serie (pata 9), al otro extremo de la fila
            x, y = pxy(pad(f'U{i + 7}', 9))
            poner(f'R{31 + i}', *pol(math.hypot(x, y), math.degrees(math.atan2(y, x)) - s_ * 4.2), g); giro(f'R{31 + i}', 1, (x, y))
    poner('J1', 0, 0, 0)
    for q in hu['J1'].Pads():
        q.SetLocalZoneConnection(P.ZONE_CONNECTION_FULL)
    poner('J2', 0, 20.6, 0)
    if pxy(pad('J2', 3))[1] > 20.6:                                      # las patas miran al centro
        hu['J2'].SetOrientationDegrees(180)
    X = lambda q: pxy(pad('J2', q))[0]
    sg = 1 if X(5) > X(3) else -1
    for i, q in enumerate((3, 4, 5)):
        x = X(4) + (i - 1) * 1.3 * sg
        poner(f'R{25 + i}', x, 16.75, 0); giro(f'R{25 + i}', 1, (x, 20))
        x = X(4) + (3.0 + i * 1.3) * sg
        poner(f'R{28 + i}', x, 16.75, 0); giro(f'R{28 + i}', 1, (x, 20))
    poner('C24', X(1) - .6 * sg, 16.75, 0); giro('C24', 1, (X(1), 20))
    poner('C23', X(1) - 3.7 * sg, 19.0, 0); giro('C23', 1, (0, 19.0))
    poner('U10', *pol(20.5, 210), 210 - 90)
    e1, e5 = pxy(pad('U10', 1)), pxy(pad('U10', 5))
    for ref, e in (('C20', e1), ('C21', e5)):                            # entrada junto a la entrada, salida junto a la salida
        cx, cy = pol(20.5, 210)
        t = (-math.sin(math.radians(210)), math.cos(math.radians(210)))
        s_ = 1 if (e[0] - cx) * t[0] + (e[1] - cy) * t[1] > 0 else -1
        rr = (e[0] * cx + e[1] * cy) / 20.5
        poner(ref, rr * cx / 20.5 + s_ * 3.65 * t[0], rr * cy / 20.5 + s_ * 3.65 * t[1], 0); giro(ref, 1, e)
    poner('D1', *pol(15.3, 210), 210 - 90)
    for i, (r_, g) in enumerate(((21.9, 317), (21.9, 330), (21.9, 343), (17.2, 317), (17.2, 330), (17.2, 343))):
        poner(f'TP{i + 1}', *pol(r_, g), 0)
    poner('C22', 0, 2.05, 0, False); giro_arriba('C22', (0, 0))
    hu['C22'].SetDNP(True)
    for i, g in enumerate((0, 120, 240)):
        extra(f'H{i + 1}', 'MountingHole', 'MountingHole_2.2mm_M2', *pol(23.15, g))
    for i, g in enumerate((48, 170, 292)):
        extra(f'FID{i + 1}', 'Fiducial', 'Fiducial_1mm_Mask2mm', *pol(23.4, g))

    # asignacion de salidas del registro sin cruces: la de menor recorrido total
    sal = {}
    for i in range(3):
        reg, q = hu[f'U{i + 7}'], {k: pxy(pad(f'U{i + 7}', netlist.QPIN[k])) for k in range(1, 8)}
        o = [0] * 6
        for m in (0, 1):                                                 # la linea mas cercana del interruptor va a la salida mas lejana de su trio
            d = {j: pxy(pad(f'R{3 * (2 * i + m) + j + 1}', 2)) for j in range(3)}
            cen = pxy(pad(f'U{2 * i + 1 + m}', 5))
            trio = sorted(q, key=lambda k: math.dist(q[k], cen))[:3]
            cr = pol(20.3, 60 * (2 * i + m) + (30 if m == 0 else -30))
            t = lambda p: math.dist(p, cr)
            for j, k in zip(sorted(d, key=lambda j: t(d[j])), trio[::-1]):
                o[3 * m + j] = k
        sal[str(i)] = o
    if sal != netlist.SAL:
        (A / 'salidas.json').write_text(json.dumps(sal))
        netlist.SAL = sal
        comp = {c['ref']: c for c in netlist.componentes()}
        print('salidas nuevas; volver a generar el esquema', sal)

    M = Mapa()
    pads = {}
    for ref, f in hu.items():
        for p in f.Pads():
            q = p.GetNumber()
            if ref not in comp or not q:
                if ref not in comp:                                      # tornillo (con sitio para la cabeza) o marca de montaje
                    x, y = pxy(p); M.seg('_' + ref, (0, 1), x, y, x, y, 4.2 if ref[0] == 'H' else 2.)
                continue
            nom = comp[ref]['pin'].get(q)
            etiqueta = nom
            if nom is None:
                fn = {'1': 'RF4-'} if ref in ('U1', 'U2', 'U3', 'U4', 'U5', 'U6') else {'4': 'NC-'} if ref == 'U10' else {'9': "QH'-", **{str(k): f'Q{"ABCDEFGH"[i]}-' for i, k in enumerate(netlist.QPIN)}} if ref in ('U7', 'U8', 'U9') else {}
                etiqueta = f'unconnected-({ref}-{fn.get(q, "")}Pad{q})'
            if q:
                p.SetNet(net(etiqueta if nom is None else nom if nom in ('GND', '+3V3', '+2V5') else '/' + nom))
            x, y = pxy(p)
            capas = (0, 1) if p.GetAttribute() == P.PAD_ATTRIB_PTH else (0,) if ref == 'C22' else (1,)
            sx, sy = P.ToMM(p.GetSize().x), P.ToMM(p.GetSize().y)
            if p.GetShape() == P.PAD_SHAPE_CIRCLE:
                M.seg(etiqueta, capas, x, y, x, y, sx)
            else:
                M.rect(etiqueta, capas, x, y, sx, sy, p.GetOrientation().AsRadians())
            if nom:
                pads.setdefault(nom, []).append((ref, q, x, y, capas))
    capa = {0: P.F_Cu, 1: P.B_Cu}
    nn = lambda n: n if n in ('GND', '+3V3', '+2V5') else '/' + n
    nv = [0]

    def pista(n, c, x1, y1, x2, y2, w=AN):
        t = P.PCB_TRACK(b)
        t.SetStart(V(x1, y1)); t.SetEnd(V(x2, y2)); t.SetWidth(mm(w)); t.SetLayer(capa[c]); t.SetNet(net(nn(n)))
        b.Add(t)
        M.seg(n, (c,), x1, y1, x2, y2, w)

    def via(n, x, y, mapa=True):
        t = P.PCB_VIA(b)
        t.SetPosition(V(x, y)); t.SetWidth(mm(VD)); t.SetDrill(mm(VH)); t.SetNet(net(nn(n)))
        b.Add(t)
        nv[0] += 1
        if mapa:
            M.seg(n, (0, 1), x, y, x, y, VD)
    # enlaces cortos de radiofrecuencia, iguales en las seis varillas
    for k in range(6):
        n, P_ = k + 1, f'P{k + 1}_'
        U = lambda q: pxy(pad(f'U{n}', q))
        G = lambda q, w: ([pista('GND', 1, *lr(k, *i), *lr(k, *j), w) for i, j in zip(q, q[1:])], via('GND', *lr(k, *q[-1])))
        def senal(red_, q, w):
            for i, j in zip(q, q[1:]):
                pista(red_, 1, *lr(k, *i), *lr(k, *j), w)
        senal(P_ + 'ROD', [(1.02, 0), (0, 0)], .25)
        senal(P_ + 'C', [(1.02, .4), (.75, 1.09)], .25)
        senal(P_ + 'L', [(1.42, .4), (1.5, .75), (1.69, 1.24)], .2)
        G([(.75, 2.05), (.75, 2.68)], .4); G([(.75, 2.05), (.08, 2.07)], .4)
        G([(1.69, 2.21), (1.69, 2.86)], .4); G([(1.69, 2.21), (2.36, 2.21)], .4)
        G([(1.42, -.4), (1.36, -.98)], .25)
        G([(1.82, .4), (1.88, .73), (2.25, .73), (2.42, .98)], .15)
        for g in range(110, 286, 25):                                    # cerca de vias alrededor de la varilla, igual en los seis brazos
            via('GND', *lr(k, 2.2 * math.cos(math.radians(g)), 2.2 * math.sin(math.radians(g))))
        G([(3.92, -1.05), (4.54, -1.05)], .3)

    pista('FEED', 0, 0, 0, *pxy(pad('C22', 1)), .5)
    # cada pata de tierra de los demas baja al plano con su propia via, sin depender del relleno
    for ref, q, l in [(u, q, 1.2) for u in ('U7', 'U8', 'U9') for q in (8, 13)] + [('J2', 2, 1.25), ('J2', 6, 1.25), ('U10', 2, 1.25), ('C20', 2, .8), ('C21', 2, .8), ('C23', 2, .8), ('C24', 2, .7), ('R28', 2, .7), ('R29', 2, .7), ('R30', 2, .7), ('C17', 2, .8), ('C18', 2, .8), ('C19', 2, .8)]:
        p = pad(ref, q)
        x, y = pxy(p)
        a_ = p.GetOrientation().AsRadians() + (math.pi / 2 if p.GetSize().y > p.GetSize().x else 0)
        cx, cy = P.ToMM(hu[ref].GetPosition().x) - CX, CY - P.ToMM(hu[ref].GetPosition().y)
        if ref[0] in 'CR':
            a_ = math.atan2(y - cy, x - cx)
        ux, uy = math.cos(a_), math.sin(a_)
        if (x - cx) * ux + (y - cy) * uy < 0:
            ux, uy = -ux, -uy
        pista('GND', 1, x, y, x + l * ux, y + l * uy, .25)
        via('GND', x + l * ux, y + l * uy)
        p.SetLocalZoneConnection(P.ZONE_CONNECTION_NONE if ref[0] in 'U' else P.ZONE_CONNECTION_INHERITED)

    for p in hu['J2'].Pads():                                            # las dos patas de sujecion del conector, cada una con su via
        if p.GetNumber() == 'MP':
            x, y = pxy(p)
            pista('GND', 1, x, y, x, y + 1.35, .4); via('GND', x, y + 1.35)

    # todo lo demas
    R = np.hypot(M.X, M.Y)
    rod = np.min([np.hypot(M.X - x, M.Y - y) for x, y in [loc(k, 0, -DS) for k in range(6)]], 0)
    base = 1 + 4 * (rod < 2.6) + .6 * (R < 13) + 1. * ((rod < 5) & (R < 15))   # el centro de la placa queda para la antena: las senales van por fuera
    lejos = rod >= 4.                                                    # ni pistas ni vias de senal en la tierra de la antena cerca de una varilla
    redes = [n for n in pads if n not in ('GND', 'FEED') and not n.endswith(('_ROD', '_L', '_C'))]

    # zona de radio de cada brazo: varilla, bobina y condensador. Por ahi solo pasa el control de ese interruptor
    radio = np.stack([np.hypot(M.X - x, M.Y - y) for x, y in [lr(k, .9, .9) for k in range(6)]])

    # obstaculos fijos de cada red: patas, enlaces de radiofrecuencia y sus vias
    duro = {}
    for n in redes:
        L = M.libre(n)
        okv = (L.min(0) >= VD / 2 + CL - 1e-3) & (R < RB - 2.25)
        okv &= M.d[n].min(0) >= VD / 2 + .1
        okv &= lejos
        ok = (L >= AN / 2 + CL - .006) & (R < RB - 2.05)[None]
        ok[0] &= lejos
        propio = int(n[1]) - 1 if n[0] == 'P' and n[1].isdigit() else -1
        for k in range(6):
            zona = radio[k] > (4.2 if k != propio else 3. if 'CTL' in n else 0.)
            if k != propio:
                zona &= np.hypot(M.X - lr(k, 0, 0)[0], M.Y - lr(k, 0, 0)[1]) > 3.6
            ok[1] &= zona; okv &= zona
        ok[1] &= (abs(M.X) > 4.8) | (abs(M.Y) > 4.8)                     # nada bajo el cuerpo metalico del SMA
        ok = ok.astype(np.uint8) + (ok & (L >= AN / 2 + .25))             # 2 = holgado, 1 = cabe pero cerca de otra pata
        for p in pads[n]:
            for c in p[4]:
                ok[(c, *M.ij(p[2], p[3]))] = 2
        duro[n] = ok, okv
    dll = Path(os.environ.get('TRAZADOR', A / 'trazador.dll'))
    N2 = M.N * M.N
    pr, pq, pg = [], [], []
    for a, n in enumerate(redes):
        for k, p in enumerate(pads[n]):
            for c in p[4]:
                i, j = M.ij(p[2], p[3])
                pr.append(a); pq.append(c * N2 + i * M.N + j); pg.append(k)
    libre = np.stack([np.concatenate([duro[n][0], duro[n][1][None]]) for n in redes]).astype(np.uint8)
    C = lambda v, t: np.ascontiguousarray(v, t).ctypes.data_as(ctypes.c_void_p)
    keep = [libre, base.astype(np.float32), np.array(pr, np.int32), np.array(pq, np.int32), np.array(pg, np.int32), np.zeros(2_000_000, np.int32)]
    fl = ctypes.c_float
    rc = ctypes.CDLL(str(dll)).trazar(M.N, len(redes), C(keep[0], np.uint8), C(keep[1], np.float32), len(pr), C(keep[2], np.int32), C(keep[3], np.int32), C(keep[4], np.int32),
                                      fl((AN + float(os.environ.get('SEP', .30))) / M.PASO), fl((VD / 2 + CL + AN / 2) / M.PASO), fl((VD + CL) / M.PASO), fl(30), int(os.environ.get('VUELTAS', 45)), C(keep[5], np.int32), len(keep[5]))
    print('trazador', rc, dict(enumerate(redes)) if rc < 0 else '', flush=True)
    # -500: queda algun tramo con menos separacion que SEP, junto a las patas de 0.4 mm del interruptor; el DRC confirma que cumple 0.127 mm
    if rc < 0 and rc != -500:
        raise SystemExit(1)
    sol, a, cam = {n: [] for n in redes}, 0, []
    for q in keep[5].tolist():
        if q == -2:
            a += 1
            if a == len(redes):
                break
        elif q == -1:
            sol[redes[a]].append(cam); cam = []
        else:
            cam.append((q // N2, q % N2 // M.N, q % M.N))

    # camino de cada red en trozos: se cortan en patas, vias y bifurcaciones, que no se mueven
    trozos, vias = [], []
    for n in redes:
        exact = {(c, *M.ij(p[2], p[3])): (p[2], p[3]) for p in pads[n] for c in p[4]}
        fijo = set(exact) | {q for cam in sol[n] for q in (cam[0], cam[-1])}
        for cam in sol[n]:
            pt = [exact.get(q, M.xy(q[1], q[2])) for q in cam]
            i = 0
            while i < len(cam) - 1:
                if cam[i][0] != cam[i + 1][0]:
                    vias.append((n, *pt[i])); i += 1; continue
                j = i + 1
                while j < len(cam) - 1 and cam[j + 1][0] == cam[i][0] and cam[j] not in fijo:
                    j += 1
                trozos.append([n, cam[i][0], pt[i:j + 1], pt[i:j + 1]]); i = j
    dl = ctypes.CDLL(str(dll)); dl.alisar.restype = ctypes.c_int
    fd = ctypes.c_double
    lim = -(M.N // 2) * M.PASO
    mapas = {(n, c): np.ascontiguousarray(duro[n][0][c].T, np.uint8) for n in redes for c in (0, 1)}
    for pasada in range(4):                                              # varias pasadas: al enderezarse una red deja sitio a las vecinas
        for t in sorted(trozos, key=lambda t: -len(t[2])):
            n, c, ori, act = t
            o = [(*p, *q, AN + CL) for u in trozos if u[0] != n and u[1] == c for p, q in zip(u[3], u[3][1:])]
            o += [(x, y, x, y, VD / 2 + AN / 2 + CL) for m, x, y in vias if m != n]
            o = np.array(o, float)
            esq = [k for k in range(1, len(ori) - 1) if abs(ori[k + 1][0] - 2 * ori[k][0] + ori[k - 1][0]) + abs(ori[k + 1][1] - 2 * ori[k][1] + ori[k - 1][1]) > 1e-6]
            paso = max(3, len(ori) // 60)
            ks = sorted({0, len(ori) - 1, *range(0, len(ori), paso), *esq}) if pasada == 0 else range(len(ori))
            p = np.array([ori[k] for k in ks], float)
            # el paso de reserva une puntos seguidos del camino actual: solo es seguro si van en linea recta
            sal_ = np.zeros((4 * len(p) + 8, 2))
            m = dl.alisar(len(p), p.ctypes.data_as(ctypes.c_void_p), M.N, fd(M.PASO), fd(lim), fd(lim), fd(M.PASO), mapas[n, c].ctypes.data_as(ctypes.c_void_p), len(o), o.ctypes.data_as(ctypes.c_void_p), fd(float(os.environ.get('SEP', .30)) - CL), sal_.ctypes.data_as(ctypes.c_void_p))
            q = [tuple(v) for v in sal_[:m][::-1]]
            f = [q[0]]
            for v in q[1:]:
                if math.dist(v, f[-1]) > 1e-6:
                    if len(f) > 1 and abs((f[-1][0] - f[-2][0]) * (v[1] - f[-1][1]) - (f[-1][1] - f[-2][1]) * (v[0] - f[-1][0])) < 1e-7 and (f[-1][0] - f[-2][0]) * (v[0] - f[-1][0]) + (f[-1][1] - f[-2][1]) * (v[1] - f[-1][1]) > 0:
                        f[-1] = v
                    else:
                        f.append(v)
            t[3] = f
            d = [f[0]]                                                   # la siguiente pasada parte del camino ya recto, con mas puntos donde girar
            for u, v in zip(f, f[1:]):
                k = max(1, int(math.dist(u, v) / .35))
                d += [(u[0] + (v[0] - u[0]) * i / k, u[1] + (v[1] - u[1]) * i / k) for i in range(1, k + 1)]
            t[2] = d
    for n, c, _, f in trozos:
        for u, v in zip(f, f[1:]):
            pista(n, c, *u, *v)
    for v in vias:
        via(*v)
    print('giros', sum(len(t[3]) - 2 for t in trozos), 'trozos', len(trozos))

    for g in (20, 70, 110, 160, 200, 250, 290, 340):                     # tierra simetrica alrededor del pin central del SMA
        via('GND', *pol(2.35, g))
    for g in range(0, 360, 8):                                           # une las dos caras en el propio anillo del faldon, cada 3.7 mm
        via('GND', *pol(26.35, g + 4))
    # tierra: vias de cosido donde quepan, borde para soldar el faldon y relleno en las dos capas
    L = M.libre('GND').min(0)
    L = np.minimum(L, M.d['GND'].min(0) - .8)
    cand = [pol(5., g) for g in range(0, 360, 45)] + [pol(25.25, g) for g in np.arange(0, 360, 6)] + [(x + (y / 1.3) % 1.5, y) for y in np.arange(-24.7, 24.8, 1.3) for x in np.arange(-26, 26, 1.5)]
    hechasv = []
    fino = [(x, y) for y in np.arange(-25.2, 25.3, .4) for x in np.arange(-25.2, 25.3, .4)]
    for lista, sep in ((cand, 1.9), (fino, 2.4)):                        # la segunda vuelta solo llena los huecos
        for x, y in lista:
            i, j = M.ij(x, y)
            if math.hypot(x, y) <= 25.3 and L[i, j] > VD / 2 + .2 and all(math.dist((x, y), q) > sep for q in hechasv):
                via('GND', x, y, False); hechasv.append((x, y))
    c = P.PCB_SHAPE(b, P.SHAPE_T_CIRCLE)
    c.SetCenter(V(0, 0)); c.SetEnd(V(RB, 0)); c.SetLayer(P.Edge_Cuts); c.SetWidth(mm(.1)); b.Add(c)
    for l in (P.F_Mask, P.B_Mask):
        c = P.PCB_SHAPE(b, P.SHAPE_T_CIRCLE)
        c.SetCenter(V(0, 0)); c.SetEnd(V(26.3, 0)); c.SetLayer(l); c.SetWidth(mm(1.4)); b.Add(c)

    for l in (P.F_Cu, P.B_Cu):                                           # el relleno se queda a 0.5 mm del filo: este anillo lleva la tierra hasta 0.2 mm para soldar el faldon
        c = P.PCB_SHAPE(b, P.SHAPE_T_CIRCLE)
        c.SetCenter(V(0, 0)); c.SetEnd(V(26.4, 0)); c.SetLayer(l); c.SetWidth(mm(.7)); c.SetNet(net('GND')); b.Add(c)

    def poli(z, r, x=0, y=0, n=180):
        o = z.Outline(); o.NewOutline()
        for g in range(n):
            o.Append(V(x + r * math.cos(2 * math.pi * g / n), y + r * math.sin(2 * math.pi * g / n)))
    for l in (P.F_Cu, P.B_Cu):
        z = P.ZONE(b)
        z.SetLayer(l); z.SetNet(net('GND')); poli(z, 26.75, n=360)
        z.SetLocalClearance(mm(.2)); z.SetMinThickness(mm(.2)); z.SetThermalReliefGap(mm(.2)); z.SetThermalReliefSpokeWidth(mm(.3)); z.SetIslandRemovalMode(P.ISLAND_REMOVAL_MODE_ALWAYS)
        z.SetPadConnection(P.ZONE_CONNECTION_THERMAL)
        b.Add(z)
    for x, y in [(0, 0)] + [loc(k, 0, -DS) for k in range(6)]:           # holgura de 1.5 mm de radio en las dos caras (openEMS usa tierra continua: falta igualarlos)
        z = P.ZONE(b)
        z.SetIsRuleArea(True); z.SetDoNotAllowZoneFills(True); z.SetDoNotAllowTracks(False); z.SetDoNotAllowVias(False); z.SetDoNotAllowPads(False); z.SetDoNotAllowFootprints(False)
        z.SetLayerSet(P.LSET([P.F_Cu, P.B_Cu] if x or y else [P.F_Cu])) if False else z.SetLayer(P.F_Cu)
        poli(z, HUECO if x or y else 1.5, x, y, 60); b.Add(z)
        if x or y:                                                       # tambien en la cara de abajo
            w = P.ZONE(b); w.SetIsRuleArea(True); w.SetDoNotAllowZoneFills(True)
            for g in (w.SetDoNotAllowTracks, w.SetDoNotAllowVias, w.SetDoNotAllowPads, w.SetDoNotAllowFootprints):
                g(False)
            w.SetLayer(P.B_Cu); poli(w, HUECO, x, y, 60); b.Add(w)
    for t, x, y, l, m in (('DR-ANT 5.5 GHz  rev B1', 0, 8.6, P.F_SilkS, 1.), ('0 deg', 9.2, 0, P.F_SilkS, 1.), ('PRELIMINARY', 0, -8.6, P.F_SilkS, 1.), ('3V3', X(1) - 1.9 * sg, 23.6, P.B_SilkS, 1.), ('GND', X(6) + 1.9 * sg, 23.6, P.B_SilkS, 1.), ('rev B1', 0, -9, P.B_SilkS, 1.)):
        s = P.PCB_TEXT(b)
        s.SetText(t); s.SetPosition(V(x, y)); s.SetLayer(l); s.SetTextSize(P.VECTOR2I(mm(m), mm(m))); s.SetTextThickness(mm(.15)); s.SetMirrored(l == P.B_SilkS); b.Add(s)
    P.SaveBoard(str(A / 'DR-ANT_antenna.kicad_pcb'), b)
    b = P.LoadBoard(str(A / 'DR-ANT_antenna.kicad_pcb'))                 # con las conexiones ya leidas, el relleno quita las islas
    b.BuildConnectivity()
    P.ZONE_FILLER(b).Fill(b.Zones())
    b.BuildConnectivity()
    P.SaveBoard(str(A / 'DR-ANT_antenna.kicad_pcb'), b)
    print('componentes', len(hu), 'vias', nv[0], 'sin conectar', b.GetConnectivity().GetUnconnectedCount(False))


if __name__ == '__main__':
    main()
