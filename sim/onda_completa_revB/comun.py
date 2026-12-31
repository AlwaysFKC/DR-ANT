"""Piezas comunes de los modelos openEMS de la placa. Unidades: mm. z = 0 en el cobre de arriba; la placa va de -espesor a 0."""
import json
import os
import time
from pathlib import Path

os.environ.setdefault('CSXCAD_INSTALL_PATH', r'C:\openEMS')
import numpy as np
from CSXCAD import ContinuousStructure
from openEMS import openEMS
from openEMS.physical_constants import C0, EPS0

FREC = np.array([5.18e9, 5.5e9, 5.825e9])
ER, TAND = float(os.environ.get('FR4_ER', 4.4)), .02                                                       # FR4 generico a 5.5 GHz: dato supuesto, no medido
RV, HV, RA, RB, HF = .45, 12.8, 13.6, 26.95, 13.6                          # varilla, anillo, borde, faldon


def lineas(fijas, zonas, a, b, hmax, crece=.35):
    """Lineas de malla de a hasta b. zonas: (desde, hasta, paso). El paso crece poco a poco fuera de cada zona."""
    f = sorted({round(float(x), 5) for x in [a, b, *fijas] if a - 1e-9 <= x <= b + 1e-9})
    hmin = min([z[2] for z in zonas] + [hmax])
    g = [f[0]]
    for x in f[1:]:
        if x - g[-1] > .45 * hmin:
            g.append(x)
    g[-1] = b
    paso = lambda x: min([hmax] + [h + crece * max(p - x, x - q, 0) for p, q, h in zonas])
    o = [g[0]]
    for p, q in zip(g, g[1:]):
        t = np.linspace(p, q, 400)
        d = np.concatenate([[0], np.cumsum(np.diff(t) / np.array([paso(v) for v in (t[1:] + t[:-1]) / 2]))])
        n = max(1, int(np.ceil(d[-1] - .15)))
        o += list(np.interp(np.linspace(0, d[-1], n + 1)[1:], d, t))
    return np.array(o)


class Modelo:
    def __init__(self, geo, f0, fc, borde, pasos=200000, fin=1e-4):
        self.g = geo
        self.H = geo['espesor']
        self.f = openEMS(NrTS=pasos, EndCriteria=fin)
        self.f.SetGaussExcite(f0, fc)
        self.f.SetBoundaryCond([borde] * 6)
        self.c = ContinuousStructure()
        self.f.SetCSX(self.c)
        self.m = self.c.GetGrid()
        self.m.SetDeltaUnit(1e-3)
        self.cu = self.c.AddMetal('cobre')
        self.fr4 = self.c.AddMaterial('fr4', epsilon=ER, kappa=2 * np.pi * 5.5e9 * EPS0 * ER * TAND)
        self.puertos, self.np = [], 0

    def malla(self, x, y, z):
        self.L = dict(x=x, y=y, z=z)
        for k, v in self.L.items():
            self.m.AddLine(k, list(v))
        self.celdas = len(x) * len(y) * len(z)

    def cerca(self, d, v):
        q = self.L[d]
        return float(q[np.argmin(abs(q - v))])

    def poli(self, p, z, pr=10):
        p = np.array(p, float)
        self.cu.AddPolygon([p[:, 0], p[:, 1]], 'z', z, priority=pr)

    def disco(self, x, y, r, z, pr=10, n=48):
        t = np.arange(n) * 2 * np.pi / n
        self.poli(np.c_[x + r * np.cos(t), y + r * np.sin(t)], z, pr)

    def via(self, x, y, z0, z1):
        x, y = self.cerca('x', x), self.cerca('y', y)
        self.cu.AddBox([x, y, z0], [x, y, z1], priority=10)

    def lumped(self, grupo, a, b, d, r, exc, signo=1):
        self.np += 1
        return self.f.AddLumpedPort(self.np, r, a, b, d, excite=signo * float(exc), priority=20)

    def radial(self, x, y, r0, r1, z, exc, w=.3):
        """Puerto de 50 ohm entre un circulo y la tierra que lo rodea: cuatro resistencias de 200 en cruz."""
        q, e = [], .01                                                    # margen: un borde justo sobre una linea de malla contaria o no segun el redondeo
        self.disco(x, y, r0 + e, z, 13)
        for d, s in (('x', 1), ('x', -1), ('y', 1), ('y', -1)):
            if d == 'x':
                a, b = [x + s * r1, y - w / 2, z], [x + s * r0, y + w / 2, z]
                self.cu.AddBox([x + s * (r1 - e), y - w / 2 - e, z], [x + s * (r1 + .25), y + w / 2 + e, z], priority=12)
            else:
                a, b = [x - w / 2, y + s * r1, z], [x + w / 2, y + s * r0, z]
                self.cu.AddBox([x - w / 2 - e, y + s * (r1 - e), z], [x + w / 2 + e, y + s * (r1 + .25), z], priority=12)
            q.append(self.lumped(None, a, b, d, 200, exc))
        self.puertos.append(q)

    def vertical(self, x, y, w, z0, z1, exc):
        self.puertos.append([self.lumped(None, [x - w / 2, y - w / 2, z0], [x + w / 2, y + w / 2, z1], 'z', 50, exc)])

    def corre(self, carpeta, hilos=0):
        t = time.time()
        Path(carpeta).mkdir(parents=True, exist_ok=True)
        self.f.Run(str(carpeta), cleanup=True, numThreads=hilos, verbose=1)
        return time.time() - t

    def ondas(self, carpeta, exc, frec=FREC):
        """(columna S, onda incidente) con 50 ohm en todos los puertos."""
        v = []
        for q in self.puertos:
            for p in q:
                p.CalcPort(str(carpeta), frec)
            u, i = np.mean([p.uf_tot for p in q], 0), np.sum([p.if_tot for p in q], 0)
            v.append(((u + 50 * i) / 2, (u - 50 * i) / 2))
        inc = v[exc][0]
        return np.array([b / inc for a, b in v]).T, inc, max(float(abs(a / inc).max()) for k, (a, b) in enumerate(v) if k != exc) if len(v) > 1 else 0.


def geometria(p):
    return json.load(open(p))
