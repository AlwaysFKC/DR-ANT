"""Modelo 3D del montaje completo de la demostracion (mm). Genera STEP, vista PNG y rotulos.json (puntos para las etiquetas).
La antena usa sus medidas reales. Lo demas son cajas con medidas tipicas: muestra que va y donde, no es plano de fabricacion.
Origen: base del mastil, sobre la mesa. Visto desde la antena: A a 163 grados y 1.45 m, B a 213 y 0.68 m (50 grados entre los dos), helice a 189 y 2.05 m.
Requiere cadquery y pyvista. Uso: python montaje_3d.py"""
import json
import math
from pathlib import Path

import cadquery as cq
import numpy as np
import pyvista as pv

O = Path(__file__).resolve().parent
P = {}
W = cq.Workplane


def pon(n, s, c):
    P.setdefault(n, [None, c])
    P[n][0] = s if P[n][0] is None else P[n][0].union(s)


caja = lambda a, b, h, x, y, z, g=0: W('XY').box(a, b, h, centered=(True, True, False)).rotate((0, 0, 0), (0, 0, 1), g).translate((x, y, z))
cil = lambda r, h, x, y, z: W('XY').circle(r).extrude(h).translate((x, y, z))


def cable(n, pts, r=4, c='#3B4650'):
    s = W('XY').add(cq.Wire.assembleEdges([cq.Edge.makeSpline([cq.Vector(*p) for p in pts])]))
    t = cq.Edge.makeSpline([cq.Vector(*p) for p in pts]).tangentAt(0)
    pon(n, W(cq.Plane(origin=pts[0], normal=t.toTuple())).circle(r).sweep(s), c)


H = 330                                                                  # altura de la antena sobre la mesa
# mesa
pon('mesa', caja(3080, 900, 25, -740, 0, -25), '#E9E3D8')
for x in (-2200, 720):
    for y in (-380, 380):
        pon('patas', caja(45, 45, 700, x, y, -725), '#C9C1B2')
# antena a escala real sobre el mastil
pon('mastil', cil(60, 12, 0, 0, 0).union(cil(9, H - 14, 0, 0, 0)), '#8A949C')
pon('antena', cil(27.25, 14.4, 0, 0, H - 14.4), '#C98B5E')
v = cil(.8, 12.8, 0, 0, H)
for i in range(6):
    v = v.union(cil(.8, 12.8, 13.6 * math.cos(i * math.pi / 3), 13.6 * math.sin(i * math.pi / 3), H))
pon('varillas', v, '#C8501E')


def router(n, x, y, c):
    r = caja(190, 130, 32, x, y, 90, 0).union(caja(120, 90, 90, x, y, 0))
    for d in (-80, 0, 80):
        r = r.union(cil(6, 165, x + d, y + 55, 110))
    pon(n, r, c)


pol = lambda r, g: (r * math.cos(math.radians(g)), r * math.sin(math.radians(g)))
A, B, D = pol(1450, 163), pol(680, 213), pol(2050, 189)
router('router_A', *A, '#2C6E91')
router('router_B', *B, '#7A858E')
# pantalla metalica en L alrededor de B: deja libre el lado de la antena
pon('pantalla', caja(300, 6, 300, B[0], B[1] + 120, 0).union(caja(6, 240, 300, B[0] - 150, B[1], 0)), '#AEB8C0')
# helice de 5 pulgadas en su jaula, sobre un tripode de mesa
zd = 330
t = cil(12, zd - 85, D[0], D[1], 0)
for g in (90, 210, 330):
    a = pol(120, g)
    t = t.union(W(cq.Plane(origin=(D[0] + a[0], D[1] + a[1], 4), normal=(-a[0], -a[1], 150))).circle(6).extrude(math.hypot(120, 150)))
pon('tripode', t, '#5B6770')
pon('motor', cil(16, 45, D[0], D[1], zd - 85).union(cil(4, 40, D[0], D[1], zd - 50)), '#2B333A')
h = None
for g in (20, 140, 260):
    b = W('XY').ellipse(32, 8).extrude(3).translate((32, 0, 0)).rotate((0, 0, 0), (0, 0, 1), g).translate((D[0], D[1], zd - 22))
    h = b if h is None else h.union(b)
pon('helice', h, '#C8501E')
R = 125
j = None
for z in (zd - 100, zd - 20, zd + 60):
    q = W('XY').circle(R).circle(R - 5).extrude(5).translate((D[0], D[1], z))
    j = q if j is None else j.union(q)
for g in range(0, 360, 20):
    a = pol(R - 2.5, g)
    j = j.union(cil(1.8, 165, D[0] + a[0], D[1] + a[1], zd - 100))
j = j.union(caja(2 * R, 8, 5, D[0], D[1], zd - 100)).union(caja(8, 2 * R, 5, D[0], D[1], zd - 100))
pon('jaula', j, '#97A2AB')
# receptor: caja con SDR, divisor y ESP32-S3; tarjeta Wi-Fi; antena de referencia hacia A
pon('divisor', caja(60, 45, 20, 150, -60, 0), '#D4B25A')
pon('sdr', caja(170, 120, 40, 330, -60, 0), '#2F6B4F')
pon('wifi', caja(110, 70, 22, 330, -290, 0), '#2C6E91')
pon('esp32', caja(75, 40, 16, 200, 210, 0), '#1F262C')
pon('microfono', cil(7, 190, 330, 260, 0).union(W('XY').sphere(17).translate((330, 260, 200))), '#1F262C')
pon('referencia', cil(45, 10, -230, 250, 0).union(cil(6, 200, -230, 250, 0)).union(caja(12, 34, 95, -230, 250, 190)), '#D4B25A')


def portatil(n, x, y, g, c='#3B4650'):
    b = caja(340, 235, 16, 0, 0, 0).union(caja(340, 8, 225, 0, 0, 0).rotate((0, 0, 0), (1, 0, 0), -14).translate((0, 122, 10)))
    pon(n, b.rotate((0, 0, 0), (0, 0, 1), g).translate((x, y, 0)), c)
    s = caja(312, 2, 198, 0, 0, 0).rotate((0, 0, 0), (1, 0, 0), -14).translate((0, 114, 24))
    pon(n + '_pantalla', s.rotate((0, 0, 0), (0, 0, 1), g).translate((x, y, 0)), '#DDEBF3')


portatil('portatil', 640, 60, 0)
portatil('portatil_camara', -1830, 190, 0)
pon('camara', W('YZ').circle(17).extrude(50).translate((-1660, D[1] + 20, 330)).union(cil(7, 320, -1635, D[1] + 20, 0)).union(cil(45, 8, -1635, D[1] + 20, 0)), '#1F262C')
pon('celular', caja(75, 155, 9, -1230, -250, 0, 12), '#1F262C')
# ventilador de mesa: prueba de falsas alarmas
f = cil(85, 16, -900, 250, 0).union(cil(11, 210, -900, 250, 0))
f = f.union(W('XZ').circle(135).circle(127).extrude(50).translate((-900, 250, 300)))
for g in range(0, 180, 30):
    f = f.union(caja(260, 4, 5, 0, 0, 0).rotate((0, 0, 0), (0, 1, 0), g).translate((-900, 225, 300)))
pon('ventilador', f, '#8FA3AF')
# cables
cable('cables', [(0, -20, H - 20), (20, -75, 180), (70, -80, 25), (120, -60, 12)])
cable('cables', [(180, -60, 10), (210, -62, 14), (245, -60, 18)])
cable('cables', [(150, -82, 10), (190, -200, 6), (275, -290, 11)])
cable('cables', [(-230, 210, 8), (-60, 130, 6), (150, 60, 6), (300, 0, 18)])
cable('cables', [(415, -60, 18), (450, -50, 6), (475, -40, 8)])
cable('cables', [(385, -290, 10), (480, -220, 6), (560, -60, 8)])
cable('cables', [(237, 210, 8), (400, 160, 6), (480, 40, 10)])
cable('cables', [(-1660, 200, 8), (-1590, 230, 6), (A[0] - 60, A[1] - 40, 20)], 4, '#C8501E')

M = {}
for n, (s, c) in P.items():
    v, t = (s.val() if len(s.vals()) == 1 else cq.Compound.makeCompound(s.vals())).tessellate(.6, .15)
    M[n] = (pv.PolyData(np.array([q.toTuple() for q in v]), np.hstack([[3, *q] for q in t])), c)
As = cq.Assembly(name='DR-ANT_montaje')
for n, (s, c) in P.items():
    As.add(s, name=n, color=cq.Color(*(int(c[i:i + 2], 16) / 255 for i in (1, 3, 5))))
As.export(str(O / 'DR-ANT_montaje.step'))

p = pv.Plotter(off_screen=True, window_size=(3400, 960), lighting='three lights')
p.set_background('white')
for n, (m, c) in M.items():
    p.add_mesh(m, color=c, smooth_shading=True, split_sharp_edges=True, specular=.15, ambient=.32, diffuse=.72)
    if n not in ('cables', 'varillas'):
        p.add_mesh(m.extract_feature_edges(40), color='#3A3F44', line_width=1.8 if n != 'jaula' else 1)
foco = (-735, 0, 110)
p.camera_position = [(foco[0] + 250, foco[1] - 5200, foco[2] + 2700), foco, (0, 0, 1)]
p.camera.parallel_projection = True
p.camera.parallel_scale = 458
p.enable_anti_aliasing('ssaa')
p.show(auto_close=False)
p.screenshot(str(O / 'vista_montaje.png'))
Q = dict(A=(*A, 270), A0=(*A, 60), B=(*B, 270), B0=(*B, 60), helice=(D[0], D[1], zd - 20), jaula=(D[0] + R, D[1], zd), antena=(0, 0, H + 5), mastil=(0, 0, 150), pantalla=(B[0] - 150, B[1] + 110, 300), sdr=(330, -60, 40), divisor=(150, -60, 20),
         wifi=(330, -325, 10), esp=(200, 210, 16), mic=(330, 260, 215), ref=(-230, 250, 285), portatil=(640, 200, 235), camara=(-1635, D[1] + 20, 330), portatil2=(-1830, 330, 235), motor=(D[0], D[1] - R, zd), celular=(-1230, -250, 9), ventilador=(-900, 250, 435))
r = p.renderer
o = {}
for k, q in Q.items():
    r.SetWorldPoint(*q, 1); r.WorldToDisplay(); d = r.GetDisplayPoint(); o[k] = (round(d[0]), round(960 - d[1]))
json.dump(o, open(O / 'rotulos.json', 'w'), indent=1)
print(o)
