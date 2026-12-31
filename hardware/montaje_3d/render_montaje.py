"""Render fotorrealista del montaje (Blender, Cycles). Genera vista_montaje.png y rotulos.json para la figura 1 de la propuesta.
Posiciones, distancias y angulos: los mismos de montaje_3d.py (mm; origen en la base del mastil). La antena va a escala real, salvo el grosor de las varillas.
Los demas equipos tienen medidas tipicas y no reproducen una marca.
Uso: python pantallas.py ; blender -b --factory-startup -P render_montaje.py -- [escala 0-1] [muestras]"""
import json
import math
import random
import sys
from pathlib import Path

import bpy
from bpy_extras.object_utils import world_to_camera_view
from mathutils import Matrix, Vector

O = Path(__file__).resolve().parent
arg = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
ESC, MUE = float(arg[0]) if arg else 1, int(arg[1]) if len(arg) > 1 else 300
ANCHO, ALTO = 3400, 1000
bpy.ops.wm.read_factory_settings(use_empty=True)
S = bpy.context.scene
K = .001
random.seed(4)
rad = math.radians
pol = lambda r, g: (r * math.cos(rad(g)), r * math.sin(rad(g)))


def hexa(c):
    return [((v / 12.92) if v <= .04045 else ((v + .055) / 1.055) ** 2.4) for v in (int(c[i:i + 2], 16) / 255 for i in (1, 3, 5))] + [1]


MAT = {}


def mat(n, c, rug=.45, met=0., emi=0., barniz=0.):
    if n in MAT:
        return MAT[n]
    m = bpy.data.materials.new(n); m.use_nodes = True
    b = next(q for q in m.node_tree.nodes if q.type == 'BSDF_PRINCIPLED')
    b.inputs['Base Color'].default_value = hexa(c); b.inputs['Roughness'].default_value = rug; b.inputs['Metallic'].default_value = met
    b.inputs['Coat Weight'].default_value = barniz
    if emi:
        b.inputs['Emission Color'].default_value = hexa(c); b.inputs['Emission Strength'].default_value = emi
    if not emi and rug > .1:                                               # brillo irregular: ninguna superficie real es uniforme
        N, L = m.node_tree.nodes, m.node_tree.links
        co, no, ra = (N.new('ShaderNode' + k) for k in ('TexCoord', 'TexNoise', 'MapRange'))
        no.inputs['Scale'].default_value = 28; no.inputs['Detail'].default_value = 6
        ra.inputs['To Min'].default_value, ra.inputs['To Max'].default_value = max(.05, rug - .13), min(1, rug + .13)
        L.new(co.outputs['Object'], no.inputs['Vector']); L.new(no.outputs[0], ra.inputs[0]); L.new(ra.outputs[0], b.inputs['Roughness'])
    MAT[n] = m
    return m


def imagen(n, f, emi):
    m = mat(n, '#000000', .25); t = m.node_tree; b = next(q for q in t.nodes if q.type == 'BSDF_PRINCIPLED')
    i = t.nodes.new('ShaderNodeTexImage'); i.image = bpy.data.images.load(str(O / 'texturas' / f)) if (O / 'texturas' / f).exists() else bpy.data.images.new(f, 640, 400); i.image.name = f
    t.links.new(i.outputs[0], b.inputs['Emission Color']); b.inputs['Emission Strength'].default_value = emi
    return m


def madera():
    m = mat('madera', '#C9A077', .5); t = m.node_tree; N, L = t.nodes, t.links; b = next(q for q in N if q.type == 'BSDF_PRINCIPLED')
    co, mp, no, ra, bu = (N.new('ShaderNode' + k) for k in ('TexCoord', 'Mapping', 'TexNoise', 'ValToRGB', 'Bump'))
    mp.inputs['Scale'].default_value = (.55, 21, 21); no.inputs['Scale'].default_value = 2.2; no.inputs['Detail'].default_value = 13; no.inputs['Roughness'].default_value = .68; no.inputs['Distortion'].default_value = .25
    ra.color_ramp.elements[0].position, ra.color_ramp.elements[1].position = .3, .72
    ra.color_ramp.elements[0].color, ra.color_ramp.elements[1].color = hexa('#A98660'), hexa('#C7A982')
    L.new(co.outputs['Object'], mp.inputs[0]); L.new(mp.outputs[0], no.inputs['Vector']); L.new(no.outputs[0], ra.inputs[0]); L.new(ra.outputs[0], b.inputs['Base Color'])
    bu.inputs['Strength'].default_value = .04; L.new(no.outputs[0], bu.inputs['Height']); L.new(bu.outputs[0], b.inputs['Normal'])
    return m


BL = mat('blanco', '#EEF0F1', .4); GO = mat('grafito', '#22282D', .42); NEG = mat('negro', '#0F1214', .5); TEC = mat('tecla', '#30373D', .55)
AL = mat('aluminio', '#C3C9CD', .28, 1); AC = mat('acero', '#DDE1E4', .16, 1); ORO = mat('oro', '#E2B354', .22, 1); COB = mat('cobre', '#C98660', .3, 1)
NAR = mat('naranja', '#C9552B', .4); AZU = mat('azul', '#1E5F86', .4, barniz=.2); PCB = mat('pcb', '#0F5A3C', .35, barniz=.5); PCN = mat('pcb negra', '#15191C', .35, barniz=.5)
VE = mat('led', '#7BE0A0', emi=2.2); LAZ = mat('led azul', '#9CC8F0', emi=2.2); CAB = mat('cable', '#1B1F23', .5); TAP = mat('tapete', '#46535C', .9); ESP = mat('espuma', '#17191B', .95)


def fin(o, m, bis=0, seg=3, suave=True):
    o.data.materials.clear(); o.data.materials.append(m)
    if bis:
        q = o.modifiers.new('b', 'BEVEL'); q.width = bis * K; q.segments = seg; q.limit_method = 'ANGLE'; q.angle_limit = rad(35)
    if suave and hasattr(o.data, 'polygons'):
        for p in o.data.polygons:
            p.use_smooth = True
        if bis:
            q = o.modifiers.new('n', 'WEIGHTED_NORMAL'); q.keep_sharp = True
    return o


def malla(n, v, c, m, bis=0, suave=False):
    d = bpy.data.meshes.new(n); d.from_pydata([[a * K for a in p] for p in v], [], c); d.update()
    o = bpy.data.objects.new(n, d); S.collection.objects.link(o)
    return fin(o, m, bis, suave=suave or bool(bis))


def caja(a, b, h, x, y, z, m, bis=2., g=0, seg=3):
    v = [(sx * a / 2, sy * b / 2, sz * h) for sz in (0, 1) for sx, sy in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
    o = malla('caja', v, [(3, 2, 1, 0), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)], m, min(bis, .45 * min(a, b, h)))
    o.location = (x * K, y * K, z * K); o.rotation_euler = (0, 0, rad(g))
    return o


def torno(perfil, x, y, z, m, n=64, eje=None, bis=0):
    """Solido de revolucion: perfil [(r, z)...] cerrado con tapas."""
    v = [(r * math.cos(2 * math.pi * i / n), r * math.sin(2 * math.pi * i / n), h) for r, h in perfil for i in range(n)]
    c = [(j * n + i, j * n + (i + 1) % n, (j + 1) * n + (i + 1) % n, (j + 1) * n + i) for j in range(len(perfil) - 1) for i in range(n)]
    c += [tuple(range(n))[::-1], tuple((len(perfil) - 1) * n + i for i in range(n))]
    o = malla('torno', v, c, m, bis or .5, True)
    o.location = (x * K, y * K, z * K)
    if eje:
        o.rotation_euler = Vector(eje).to_track_quat('Z', 'Y').to_euler()
    return o


cil = lambda r, h, x, y, z, m, eje=None, bis=.6: torno([(r, 0), (r, h)], x, y, z, m, eje=eje, bis=min(bis, .4 * r, .4 * h))


def hilo(pts, r, m, cerrado=False, suave=True):
    d = bpy.data.curves.new('hilo', 'CURVE'); d.dimensions = '3D'; d.bevel_depth = r * K; d.bevel_resolution = 4; d.resolution_u = 16; d.use_fill_caps = True
    s = d.splines.new('BEZIER' if suave else 'POLY')
    q = s.bezier_points if suave else s.points
    q.add(len(pts) - 1)
    for i, (a, p) in enumerate(zip(q, pts)):
        a.co = [c * K for c in p] + ([] if suave else [1])
        if suave:                                                          # tangentes propias: un cable no baja de la mesa
            v, u = Vector(pts[max(i - 1, 0)]), Vector(pts[min(i + 1, len(pts) - 1)]); e = (u - v).normalized(); p = Vector(p)
            a.handle_left_type = a.handle_right_type = 'FREE'
            for lado, z in (('handle_left', p - e * (p - v).length / 3), ('handle_right', p + e * (u - p).length / 3)):
                if p.z < 30:
                    z.z = max(z.z, min(p.z, r + 1))
                setattr(a, lado, z * K)
    s.use_cyclic_u = cerrado
    o = bpy.data.objects.new('hilo', d); S.collection.objects.link(o); d.materials.append(m)
    return o


def aro(R, r, x, y, z, m, eje='z', n=72):
    p = [pol(R, 360 * i / n) for i in range(n)]
    return hilo([(x + a, y + b, z) if eje == 'z' else (x + a, y, z + b) for a, b in p], r, m, True, False)


def grupo(antes, x, y, z=0, g=0, inc=None):
    """Mueve juntos los objetos creados desde la marca `antes`."""
    M = Matrix.Translation((x * K, y * K, z * K)) @ Matrix.Rotation(rad(g), 4, 'Z')
    for o in [o for o in S.collection.objects if o.name not in antes]:
        o.matrix_world = M @ o.matrix_basis


marca = lambda: {o.name for o in S.collection.objects}


def sma(x, y, z, eje, largo=11):
    e = Vector(eje).normalized()
    cil(3.1, largo, x, y, z, ORO, eje=eje); p = Vector((x, y, z)) + e * largo * .45
    torno([(4.6, 0), (4.6, 5.5)], *p, ORO, n=6, eje=eje, bis=.3)


# ------------------------------------------------------------- sala y mesa
pared = mat('pared', '#DADCDA', .93)
caja(9000, 40, 4000, -740, 640, -1500, pared, 0)
caja(9000, 6000, 20, -740, -2300, -760, mat('piso', '#9AA3A8', .6), 0)
caja(3080, 900, 28, -740, 0, -28, madera(), 4)
for x in (-2200, 720):
    for y in (-380, 380):
        caja(45, 45, 700, x, y, -728, AL, 3)
caja(2980, 20, 70, -740, -390, -100, AL, 3)
for x in (-1290, -1200, -330, -240):                                       # canaleta con tomas en la pared
    caja(70, 8, 70, x, 617, 40, mat('toma', '#F7F8F8', .35), 5)
    for d in (-12, 12):
        cil(3.2, 2, x + d, 613.6, 78, NEG, (0, -1, 0))
caja(4200, 26, 12, -740, 608, 122, AL, 2)
caja(760, 560, 3, 335, -75, 0, TAP, 1.2)                                   # tapete antiestatico del puesto de medida

# ------------------------------------------------------------- antena (medidas reales) y mastil
H = 330
torno([(62, 0), (62, 7), (56, 11), (14, 13), (11, 20)], 0, 0, 3, GO)
cil(8, H - 44, 0, 0, 15, AL)
torno([(8, 0), (13, 8), (22, 14), (22, 16)], 0, 0, H - 31, GO)
torno([(27.25, 0), (27.25, 13.6), (26.8, 14.4)], 0, 0, H - 14.4, COB)
for i in range(6):
    a = pol(13.6, 60 * i)
    cil(2.1, .5, *a, H, PCB); cil(.9, 12.8, *a, H, ORO)
cil(2.4, .5, 0, 0, H, PCB); cil(.9, 12.8, 0, 0, H, NAR)

# ------------------------------------------------------------- routers
A, B, D = pol(1450, 163), pol(680, 213), pol(2050, 189)


def router(x, y, cu, det, led):
    q = marca()
    caja(130, 95, 6, 0, 0, 0, GO, 2.5); cil(13, 84, 0, 0, 6, AL); caja(110, 80, 5, 0, 0, 87, GO, 2)
    caja(205, 135, 30, 0, 0, 92, cu, 9, seg=5); caja(150, 84, 3, 0, -4, 121, det, 1.4)
    for k in range(9):
        caja(3, 62, 1.2, -56 + 14 * k, -4, 123.6, NEG, .4)
    for k in range(5):
        cil(2.3, 1.6, -40 + 14 * k, -67, 107, led, (0, -1, 0), .3)
    for d in (-82, 0, 82):
        cil(6.5, 16, d, 70, 107, NEG, (0, 1, 0)); cil(6.8, 18, d, 82, 101, NEG)
        caja(17, 8, 158, d, 82, 117, det, 3.5, seg=4)
    grupo(q, x, y)


router(*A, BL, mat('blanco sucio', '#DDDFDF', .45), VE)
router(*B, mat('negro router', '#1B1E21', .42), NEG, LAZ)
cha = mat('chapa', '#CDD3D7', .33, 1)
caja(310, 3, 300, B[0], B[1] + 128, 0, cha, 1); caja(3, 250, 300, B[0] - 155, B[1] + 4, 0, cha, 1)
for z in (0, 296):
    caja(310, 10, 4, B[0], B[1] + 126, z, AL, 1); caja(10, 250, 4, B[0] - 153, B[1] + 4, z, AL, 1)

# ------------------------------------------------------------- helice de 5 pulgadas en su jaula
zd = 330
cil(11, zd - 125, D[0], D[1], 20, GO); cil(17, 20, D[0], D[1], 95, GO, bis=3)
for g in (90, 210, 330):
    a = pol(125, g); e = pol(12, g)
    hilo([(D[0] + e[0], D[1] + e[1], 112), (D[0] + a[0], D[1] + a[1], 7)], 6, GO, suave=False)
    torno([(9, 0), (9, 6), (5, 11)], D[0] + a[0], D[1] + a[1], 0, NEG)
cil(24, 8, D[0], D[1], zd - 106, AL); cil(14, 9, D[0], D[1], zd - 70, AC)
torno([(14, 0), (15, 3), (15, 21), (12, 25)], D[0], D[1], zd - 61, GO); cil(12, 28, D[0], D[1], zd - 98, NEG)
cil(3, 14, D[0], D[1], zd - 36, AC); torno([(6.5, 0), (6.5, 6), (3.5, 12)], D[0], D[1], zd - 31, NAR)
for g in (20, 140, 260):                                                   # pala con cuerda y torsion variables
    v, c, n = [], [], 16
    for i in range(n + 1):
        r = 5 + 58.5 * i / n; s = i / n
        w = (5 + 17 * math.sin(math.pi * min(1, .18 + .72 * s)) ** 1.1) * (1 if s < .9 else math.sqrt(max(.04, 1 - ((s - .9) / .1) ** 2)))
        t = rad(34 - 22 * s)
        for u, gr in ((-.5, 0), (-.1, 1.1), (.5, 0), (-.1, -.6)):
            v.append((r, u * w * math.cos(t) - gr * math.sin(t) + 4 * s * s, u * w * math.sin(t) + gr * math.cos(t)))
    c = [(4 * i + k, 4 * i + (k + 1) % 4, 4 * i + 4 + (k + 1) % 4, 4 * i + 4 + k) for i in range(n) for k in range(4)] + [(3, 2, 1, 0), (4 * n, 4 * n + 1, 4 * n + 2, 4 * n + 3)]
    o = malla('pala', v, c, NAR, 0, True); o.location = (D[0] * K, D[1] * K, (zd - 27) * K); o.rotation_euler = (0, 0, rad(g))
    q = o.modifiers.new('s', 'SUBSURF'); q.levels = q.render_levels = 2
R = 125
for z, k in ((zd - 104, .8), (zd - 78, .97), (zd - 27, 1), (zd + 24, .97), (zd + 50, .8)):
    aro(R * k, 1.4, D[0], D[1], z, AC)
for g in range(0, 360, 24):
    hilo([(D[0] + pol(R * k, g)[0], D[1] + pol(R * k, g)[1], z) for z, k in ((zd - 104, .8), (zd - 78, .97), (zd - 27, 1), (zd + 24, .97), (zd + 50, .8), (zd + 58, .5), (zd + 60, .16))], .8, AC)
aro(R * .5, 1, D[0], D[1], zd + 58, AC); aro(R * .16, 1.4, D[0], D[1], zd + 60, AC)
for g in (45, 135, 225, 315):
    a = pol(R * .8, g); hilo([(D[0], D[1], zd - 102), (D[0] + a[0], D[1] + a[1], zd - 104)], 3, AL, suave=False)


# ------------------------------------------------------------- portatiles
def portatil(x, y, im):
    q = marca()
    caja(345, 238, 13, 0, 0, 3, AL, 5, seg=4); caja(292, 104, .8, 0, 38, 15.6, NEG, .3)
    for f in range(5):
        for c in range(14):
            if f == 0 and 3 < c < 10:
                continue
            caja(17.4, 16.6, 2, -133 + 20.5 * c, -1 + 19.6 * f, 16, TEC, 1)
    caja(118, 16.6, 2, 0, -1, 16, TEC, 1); caja(112, 66, .5, 0, -66, 15.9, mat('panel tactil', '#AEB5BA', .35, .8), .2)
    i = rad(-14); T = Matrix.Translation((0, .119, .012)) @ Matrix.Rotation(i, 4, 'X')
    p = marca()
    caja(345, 6, 226, 0, 0, 0, AL, 2.8); caja(337, 1, 218, 0, -3.2, 4, NEG, .4)
    o = malla('pantalla', [(-160, -4, 14), (160, -4, 14), (160, -4, 214), (-160, -4, 214)], [(0, 1, 2, 3)], im)
    u = o.data.uv_layers.new()
    for k, c in enumerate(((0, 0), (1, 0), (1, 1), (0, 1))):
        u.data[k].uv = c
    for o in [o for o in S.collection.objects if o.name not in p]:
        o.matrix_basis = T @ o.matrix_basis
    cil(5, 250, -125, 118, 13, GO, (1, 0, 0))
    grupo(q, x, y)


portatil(640, 60, imagen('panel', 'panel.png', .62)); portatil(-1830, 190, imagen('video', 'video.png', .8))
# camara web en su soporte, mirando a la helice
cx, cy = -1635, D[1] + 20
torno([(42, 0), (42, 5), (36, 9), (8, 11)], cx, cy, 0, GO); cil(6, 300, cx, cy, 9, AL); cil(9, 14, cx, cy, 300, GO)
o = caja(62, 44, 40, cx - 8, cy, 311, GO, 7, seg=5)
cil(15, 14, cx - 38, cy, 331, NEG, (-1, 0, 0)); cil(11, 1.5, cx - 51.5, cy, 331, mat('lente', '#16324A', .05, .4, barniz=1), (-1, 0, 0))
# celular
q = marca()
caja(74, 156, 8, 0, 0, 0, NEG, 3.5, seg=5)
malla('pc', [(-34, -74, 8.1), (34, -74, 8.1), (34, 74, 8.1), (-34, 74, 8.1)], [(0, 1, 2, 3)], mat('pantalla celular', '#0B0D0F', .08))
grupo(q, -1230, -250, 0, 12)

# ------------------------------------------------------------- dron real sujeto a la mesa (cuadricoptero generico, helices de 5 pulgadas)
X, Y = -985, -215
q = marca(); du, dk = mat('dron', '#565F67', .38, barniz=.3), mat('dron claro', '#8B959D', .4)
caja(150, 110, 8, 0, 0, 0, AL, 3); caja(44, 60, 46, 0, 0, 8, GO, 4)
caja(78, 150, 34, 0, 0, 54, du, 13, seg=6); caja(58, 96, 12, 0, 10, 84, dk, 5, seg=4); caja(40, 12, 16, 0, -77, 60, GO, 4)
cil(8, 9, 0, -82, 68, NEG, (0, -1, 0)); cil(5.5, 1, 0, -91.5, 68, MAT['lente'], (0, -1, 0))
for s in (-1, 1):
    caja(3, 22, 92, s * 41, 0, 6, NEG, 1)
caja(85, 22, 3, 0, 0, 97, NEG, 1)
for sx, sy, g in ((-1, -1, 35), (1, -1, 100), (-1, 1, 70), (1, 1, 10)):
    mx, my = sx * 108, sy * 92
    hilo([(sx * 30, sy * 48, 74), (mx, my, 80)], 7, du, suave=False)
    cil(13, 26, mx, my, 68, GO, bis=2); cil(14, 3, mx, my, 90, AL); cil(5, 8, mx, my, 94, NEG)
    for d in (0, 180):
        v = []
        for i in range(13):
            a = i / 12; e = 5 + 58.5 * a; b = (6 + 11 * math.sin(math.pi * min(1, .2 + .7 * a))) * math.sqrt(max(.05, 1 - a ** 8)); u = rad(24 - 14 * a)
            v += [(e, -b / 2 * math.cos(u), -b / 2 * math.sin(u)), (e, b / 2 * math.cos(u), b / 2 * math.sin(u))]
        o = malla('pala', v, [(2 * i, 2 * i + 1, 2 * i + 3, 2 * i + 2) for i in range(12)], GO, 0, True)
        o.location = (mx * K, my * K, 99 * K); o.rotation_euler = (0, 0, rad(g + d)); z = o.modifiers.new('g', 'SOLIDIFY'); z.thickness = 1.3 * K
grupo(q, X, Y, 0, -18)

# ------------------------------------------------------------- ventilador
fx, fy, fz = -900, 250, 300
plv = mat('plastico ventilador', '#DCE3E6', .38)
torno([(92, 0), (92, 8), (80, 18), (22, 26), (15, 40)], fx, fy, 0, plv); cil(11, 215, fx, fy + 6, 30, plv)
torno([(20, 0), (42, 8), (46, 30), (40, 72), (22, 86)], fx, fy + 4, fz, plv, eje=(0, 1, 0))
for k in range(5):
    v, n = [], 10
    for i in range(n + 1):
        r = 22 + 90 * i / n; w = rad(24 + 12 * math.sin(math.pi * i / n))
        for u in (-1, 0, 1):
            a = rad(72 * k) + u * w + .25 * i / n
            v.append((r * math.cos(a), u * 11 - 14, r * math.sin(a)))
    o = malla('aspa', v, [(3 * i + j, 3 * i + j + 1, 3 * i + 4 + j, 3 * i + 3 + j) for i in range(n) for j in (0, 1)], mat('aspa', '#AEBBC2', .28), 0, True)
    o.location = (fx * K, fy * K, fz * K); q = o.modifiers.new('g', 'SOLIDIFY'); q.thickness = 2.2 * K
torno([(24, 0), (24, 14), (15, 24)], fx, fy - 8, fz, plv, eje=(0, -1, 0))
aro(132, 4, fx, fy - 18, fz, plv, 'y')
for r in (44, 74, 104):
    aro(r, 1.1, fx, fy - 40 + 14 * (r / 132) ** 2, fz, AC, 'y')
for g in range(0, 360, 10):
    a = [(s, pol(132 * s, g)) for s in (.18, .5, .8, 1)]
    hilo([(fx + p[0], fy - 41 + 22 * s ** 3, fz + p[1]) for s, p in a], .9, AC)
torno([(25, 0), (25, 3), (20, 6)], fx, fy - 40, fz, plv, eje=(0, -1, 0))

# ------------------------------------------------------------- receptor
Z = 3
caja(62, 44, 18, 150, -60, Z, AL, 1.5); caja(46, 28, .6, 150, -60, Z + 17.8, mat('rotulo', '#F3EBD3', .6), .2)
sma(119, -60, Z + 9, (-1, 0, 0)); sma(181, -60, Z + 9, (1, 0, 0)); sma(150, -82, Z + 9, (0, -1, 0))
caja(172, 122, 36, 330, -60, Z, mat('caja sdr', '#2A2E32', .42, .6), 4, seg=4); caja(120, 66, .7, 330, -56, Z + 35.8, mat('placa sdr', '#B9BEC1', .5), .3)
for k in range(8):
    caja(172.6, 2, 2.2, 330, -60 - 122 / 2 - .2, Z + 6 + 3.4 * k, NEG, .3) if k in (0, 7) else None
for y in (-92, -28):
    sma(244, y, Z + 18, (-1, 0, 0), 13)
for k, m in enumerate((VE, LAZ, VE)):
    cil(2.4, 1.6, 285 + 14 * k, -121, Z + 24, m, (0, -1, 0), .3)
caja(112, 72, 3, 330, -290, Z + 4, PCB, .4); caja(46, 40, 5, 345, -290, Z + 7, AL, 1); caja(14, 26, 8, 380, -290, Z + 7, AC, 1); caja(16, 16, 2.5, 302, -272, Z + 7, NEG, .4); caja(22, 10, 2.5, 300, -308, Z + 7, NEG, .4)
for a in (-50, 50):
    for b in (-30, 30):
        cil(2.6, 4, 330 + a, -290 + b, Z, ORO)
sma(274, -278, Z + 8, (-1, 0, 0)); sma(274, -304, Z + 8, (-1, 0, 0))
caja(74, 32, 2.4, 200, 160, Z + 8, PCN, .4); caja(27, 19, 4, 180, 160, Z + 10.4, AL, .7); caja(9, 10, 4, 234, 160, Z + 10.4, AC, 1); caja(6, 6, 2, 215, 160, Z + 10.4, VE, .5)
for k in range(18):
    for d in (-13.5, 13.5):
        caja(1.4, 1.4, 10, 168 + 3.6 * k, 160 + d, Z, ORO, .2)
torno([(40, 0), (40, 6), (34, 10), (7, 12)], 330, 240, 0, GO); cil(5, 172, 330, 240, 10, AL); cil(9, 34, 330, 240, 178, GO)
torno([(3, -19), (13, -16), (19, -7), (20, 1), (17, 11), (9, 18), (2, 20)], 330, 240, 222, ESP)
# antena de referencia: panel pequeno dirigido al router A
q = marca()
torno([(48, 0), (48, 6), (42, 10), (9, 12)], 0, 0, 0, GO); cil(6, 190, 0, 0, 10, AL); caja(20, 26, 24, 8, 0, 226, GO, 3)
caja(12, 78, 96, -6, 0, 190, BL, 4, seg=4); caja(2, 50, 58, -13, 0, 209, COB, .6)
grupo(q, -230, 250, 0, math.degrees(math.atan2(A[1] - 250, A[0] + 230)) + 180)

# ------------------------------------------------------------- cables
hilo([(0, 0, H - 32), (14, -20, 250), (46, -60, 110), (70, -72, 24), (92, -62, 13), (108, -60, Z + 9)], 2.2, CAB)
hilo([(192, -60, Z + 9), (212, -72, 9), (231, -92, Z + 18)], 2.2, CAB)
hilo([(150, -93, Z + 9), (156, -130, 6), (188, -226, 6), (236, -274, 8), (263, -278, Z + 8)], 2.2, CAB)
hilo([(-228, 252, 205), (-214, 236, 110), (-190, 200, 12), (-90, 120, 4), (90, 40, 6), (196, 0, 8), (231, -28, Z + 18)], 2.2, CAB)
hilo([(416, -60, Z + 14), (440, -64, 7), (456, -40, 6), (468, 0, 9)], 2.6, CAB)
hilo([(388, -290, Z + 11), (430, -284, 5), (500, -200, 4), (560, -130, 4), (540, -90, 3), (480, 40, 6), (470, 30, 9)], 2.6, CAB)
hilo([(239, 160, Z + 12), (300, 158, 4), (400, 110, 4), (468, 70, 9)], 2.6, CAB)
hilo([(330, 246, 12), (290, 262, 4), (246, 200, 5), (222, 178, Z + 10)], 1.8, CAB)
hilo([(cx + 20, cy, 325), (cx + 40, cy + 20, 200), (cx + 40, cy + 60, 8), (-1600, 0, 4), (-1590, 120, 5), (-1658, 170, 9)], 2.2, CAB)
hilo([(-1657, 215, 9), (-1610, 260, 4), (-1520, 420, 4), (-1420, 470, 5), (A[0] - 40, A[1] + 72, 100)], 2.6, mat('red', '#8E979D', .5))
hilo([(D[0] + 10, D[1] + 10, zd - 90), (D[0] + 26, D[1] + 60, 150), (D[0] - 60, D[1] + 200, 5), (D[0] - 150, 300, 4), (D[0] - 170, 445, 4), (D[0] - 160, 470, -60)], 3, CAB)
hilo([(fx + 60, fy + 70, 8), (fx + 120, 390, 4), (fx + 150, 452, 4), (fx + 200, 600, -60)], 2.8, CAB)
hilo([(A[0] + 40, A[1] + 72, 100), (A[0] + 70, 480, 4), (A[0] + 90, 600, 60)], 2.4, CAB)

# ------------------------------------------------------------- luz, camara y salida
w = bpy.data.worlds.new('w'); S.world = w; w.use_nodes = True
fo = next(n for n in w.node_tree.nodes if n.type == 'BACKGROUND'); fo.inputs[0].default_value = (.86, .93, 1, 1); fo.inputs[1].default_value = .33


def luz(t, e, p, a, tam, col=(1, 1, 1)):
    d = bpy.data.lights.new('l', t); d.energy = e; d.color = col
    if t == 'AREA':
        d.shape = 'RECTANGLE'; d.size, d.size_y = tam
    else:
        d.angle = tam
    o = bpy.data.objects.new('l', d); S.collection.objects.link(o); o.location = p; o.rotation_euler = (Vector(a) - Vector(p)).to_track_quat('-Z', 'Y').to_euler()


luz('AREA', 95, (-4.3, -1.5, 1.9), (-.5, .15, .1), (1.6, 1.9), (1, .97, .92))           # ventana a la izquierda
luz('AREA', 16, (1.2, -2.2, 2.6), (0, .1, .1), (2.4, 1.2), (.9, .95, 1))
foco = Vector((-.74, 0, .235)); el, di = rad(20), 4.6
c = bpy.data.cameras.new('c'); cam = bpy.data.objects.new('c', c); S.collection.objects.link(cam); S.camera = cam
cam.location = foco + Vector((.03 * di, -math.cos(el) * di, math.sin(el) * di)); cam.rotation_euler = (foco - cam.location).to_track_quat('-Z', 'Y').to_euler()
c.sensor_width = 36; c.lens = 36 * di / 3.36; c.dof.use_dof = True; c.dof.focus_distance = di - .02; c.dof.aperture_fstop = 5.6
r = S.render; r.engine = 'CYCLES'; r.resolution_x, r.resolution_y = ANCHO, ALTO; r.resolution_percentage = round(100 * ESC)
S.cycles.samples = MUE; S.cycles.use_denoising = True; S.cycles.max_bounces = 8
try:
    pr = bpy.context.preferences.addons['cycles'].preferences; pr.compute_device_type = 'OPTIX'; pr.get_devices()
    for d in pr.devices:
        d.use = d.type == 'OPTIX'
    S.cycles.device = 'GPU'
except Exception as e:
    print('sin GPU:', e)
S.view_settings.view_transform = 'AgX'; S.view_settings.look = 'AgX - Medium High Contrast'; S.view_settings.exposure = .62
bpy.context.view_layer.update()
Q = dict(A=(*A, 200), B=(*B, 200), jaula=(D[0] + R, D[1], zd - 27), jaula_arriba=(D[0], D[1], zd + 60), antena=(0, 0, H + 5), sdr=(330, -121, 20), divisor=(150, -82, 12), wifi=(330, -326, 8), esp=(200, 160, 14), mic=(330, 240, 240),
         ref=(-230, 250, 288), portatil=(640, 232, 232), portatil2=(-1830, 362, 232), celular=(-1230, -250, 9), ventilador=(fx, fy, fz + 135), pantalla=(B[0] - 155, B[1] - 100, 150), camara=(cx, cy, 351), dron=(X, Y - 95, 40))
o = {}
for k, q in Q.items():
    p = world_to_camera_view(S, cam, Vector(q) * K); o[k] = (round(p.x * ANCHO), round((1 - p.y) * ALTO))
r.filepath = str(O / ('vista_montaje.png' if ESC == 1 else 'previa.png')); r.image_settings.file_format = 'PNG'; r.image_settings.color_mode = 'RGB'
json.dump(o, open(O / 'rotulos.json', 'w'), indent=1)
# primero, lo que ve la camara web: es la imagen del portatil de video
d = bpy.data.cameras.new('web'); d.lens = 27; web = bpy.data.objects.new('web', d); S.collection.objects.link(web)
web.location = Vector((cx - 56, cy, 331)) * K; web.rotation_euler = (Vector((D[0], D[1], zd - 32)) * K - web.location).to_track_quat('-Z', 'Y').to_euler()
sal = r.filepath; S.camera = web; r.resolution_x, r.resolution_y, r.resolution_percentage = 960, 600, 100; S.cycles.samples = 48; r.filepath = str(O / 'texturas' / 'video.png')
bpy.ops.render.render(write_still=True)
n = next(q for q in MAT['video'].node_tree.nodes if q.type == 'TEX_IMAGE'); n.image = bpy.data.images.load(r.filepath, check_existing=False)
S.camera = cam; r.resolution_x, r.resolution_y, r.resolution_percentage = ANCHO, ALTO, round(100 * ESC); S.cycles.samples = MUE; r.filepath = sal
bpy.ops.render.render(write_still=True)
