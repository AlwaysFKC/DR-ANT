"""Full-wave (FDTD) model of the DR-ANT ESPAR in openEMS. Run with .venv-ems (Python 3.13).

    .venv-ems\\Scripts\\python.exe sim\\ems\\espar_ems.py --excite 0 --tag centre
    .venv-ems\\Scripts\\python.exe sim\\ems\\espar_ems.py --excite 1 --tag ring1
    .venv-ems\\Scripts\\python.exe sim\\ems\\espar_ems.py --excite 0 --only-center --tag mono --divisor 15

Geometry (mm), same as sim/espar_design.py:
  * ground: copper disk of radius 61.4 at z in [-0.1, 0] on FR4 (z in [-1.6, 0], eps_r 4.4, tan d 0.02),
  * skirt: copper tube of radius 61.4 hanging 30.7 below the FR4,
  * 7 monopoles of radius 1.0 and height 28.8 above the ground: centre + 6 on a 30.7 ring (0, 60, ... deg),
  * a 50-ohm lumped port in a 1 mm gap at the base of every monopole.

One run excites one port (the others are matched 50-ohm ports). Because of the 60-degree symmetry,
excitations of port 0 and of port 1 are enough to rebuild the whole 7x7 S-matrix and all patterns
(sim/ems/assemble.py). Output: sim/out/ems/<tag>.npz.
"""
from __future__ import annotations

import argparse
import json
import os
import time
from pathlib import Path

os.environ.setdefault('CSXCAD_INSTALL_PATH', r'C:\openEMS')

import numpy as np  # noqa: E402
from CSXCAD import ContinuousStructure  # noqa: E402
from openEMS import openEMS  # noqa: E402
from openEMS.physical_constants import C0, EPS0  # noqa: E402

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / 'sim' / 'out' / 'ems'
UNIT = 1e-3

F0, FC = 2.45e9, 0.25e9
FREQS = np.array([2.412e9, 2.442e9, 2.472e9])
R_GND = 61.4
FR4_T = 1.6
SKIRT_H = 30.7
RING = 30.7
H_MONO = 28.8
R_ROD = 1.0
GAP = 1.0
EPS_R, TAND = 4.4, 0.02
THETA = np.arange(0.0, 181.0, 5.0)
PHI = np.arange(0.0, 360.0, 5.0)


def positions(only_center: bool):
    pos = [(0.0, 0.0)]
    if not only_center:
        pos += [(RING * np.cos(np.deg2rad(60 * k)), RING * np.sin(np.deg2rad(60 * k))) for k in range(6)]
    return pos


def build(args):
    lam_min = C0 / (F0 + FC) / UNIT                      # mm, shortest wavelength in the band
    max_res = lam_min / args.divisor
    pos = positions(args.only_center)

    fdtd = openEMS(NrTS=args.max_steps, EndCriteria=args.end_criteria)
    fdtd.SetGaussExcite(F0, FC)
    fdtd.SetBoundaryCond(['PML_8'] * 6)
    csx = ContinuousStructure()
    fdtd.SetCSX(csx)
    mesh = csx.GetGrid()
    mesh.SetDeltaUnit(UNIT)

    # ---- mesh: fine lines on the rods, then the air box, then smooth to max_res
    # Stage 1: the antenna region (rods, ground disk, skirt) at `near_mm`. Stage 2: grow to max_res
    # towards the PML. Smoothing at a fine size over the whole range would fill every gap.
    xs = sorted({round(c + d, 4) for (x, y) in pos for c in (x,) for d in (-R_ROD, 0.0, R_ROD)}
                | {-R_GND, R_GND})
    ys = sorted({round(c + d, 4) for (x, y) in pos for c in (y,) for d in (-R_ROD, 0.0, R_ROD)}
                | {-R_GND, R_GND})
    mesh.AddLine('x', xs)
    mesh.AddLine('y', ys)
    mesh.SmoothMeshLines('x', args.near_mm)
    mesh.SmoothMeshLines('y', args.near_mm)
    margin = 0.4 * lam_min + 8 * max_res                  # free space + PML cells
    for d in ('x', 'y'):
        mesh.AddLine(d, [-(R_GND + margin), R_GND + margin])
        mesh.SmoothMeshLines(d, max_res, ratio=1.4)
    z_skirt = -FR4_T - SKIRT_H
    mesh.AddLine('z', [z_skirt, -FR4_T, 0.0, GAP, H_MONO])  # no line at -0.1: a 0.1 mm cell would cut dt 4x
    mesh.SmoothMeshLines('z', args.near_mm)
    mesh.AddLine('z', [z_skirt - margin, H_MONO + margin])
    mesh.SmoothMeshLines('z', max_res, ratio=1.4)

    # ---- structures
    cu = csx.AddMetal('copper')
    if not args.no_fr4:
        kappa = 2 * np.pi * F0 * EPS0 * EPS_R * TAND
        fr4 = csx.AddMaterial('fr4', epsilon=EPS_R, kappa=kappa)
        fr4.AddCylinder([0, 0, -FR4_T], [0, 0, 0], radius=R_GND, priority=1)
    cu.AddCylinder([0, 0, -0.1], [0, 0, 0], radius=R_GND, priority=10)
    if not args.no_skirt:
        cu.AddCylindricalShell([0, 0, z_skirt], [0, 0, -0.1], radius=R_GND, shell_width=0.5, priority=10)

    ports = []
    for n, (x, y) in enumerate(pos):
        ports.append(fdtd.AddLumpedPort(n + 1, 50, [x, y, 0.0], [x, y, GAP], 'z',
                                        excite=1.0 if n == args.excite else 0, priority=5))
        cu.AddCylinder([x, y, GAP], [x, y, H_MONO], radius=R_ROD, priority=10)

    nf2ff = fdtd.CreateNF2FFBox()
    return fdtd, csx, ports, nf2ff, mesh


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('--excite', type=int, default=0, help='port to excite (0 = centre, 1..6 = ring)')
    ap.add_argument('--tag', default=None)
    ap.add_argument('--divisor', type=float, default=20.0, help='air cells per shortest wavelength')
    ap.add_argument('--near-mm', type=float, default=2.0, help='cell size in the antenna region')
    ap.add_argument('--only-center', action='store_true', help='single monopole (mesh convergence)')
    ap.add_argument('--no-fr4', action='store_true')
    ap.add_argument('--no-skirt', action='store_true')
    ap.add_argument('--max-steps', type=int, default=60000)
    ap.add_argument('--end-criteria', type=float, default=1e-4)
    ap.add_argument('--post-only', action='store_true', help='skip the FDTD run, reuse the stored fields')
    ap.add_argument('--dry-run', action='store_true', help='build the mesh, print its size and exit')
    args = ap.parse_args()
    tag = args.tag or f'excite{args.excite}'
    work = OUT / 'work' / tag
    work.mkdir(parents=True, exist_ok=True)

    fdtd, csx, ports, nf2ff, mesh = build(args)
    nx, ny, nz = (len(mesh.GetLines(d)) for d in 'xyz')
    cells = nx * ny * nz
    print(f'[{tag}] mesh {nx} x {ny} x {nz} = {cells:,} cells', flush=True)
    if args.dry_run:
        return

    t0 = time.time()
    if not args.post_only:
        fdtd.Run(str(work), cleanup=True)
    t_run = time.time() - t0

    k = args.excite
    for p in ports:
        p.CalcPort(str(work), FREQS)
    inc = ports[k].uf_inc
    s_col = np.array([p.uf_ref / inc for p in ports]).T          # (nf, nports): S[j, k]
    zin = ports[k].uf_tot / ports[k].if_tot
    res = nf2ff.CalcNF2FF(str(work), FREQS, THETA, PHI, center=[0, 0, 0], read_cached=args.post_only,
                          verbose=0)
    et = np.array(res.E_theta)                                    # (nf, ntheta, nphi)
    ep = np.array(res.E_phi)
    # normalize to a unit incident voltage wave at the excited port
    et = et / inc[:, None, None]
    ep = ep / inc[:, None, None]
    OUT.mkdir(parents=True, exist_ok=True)
    np.savez_compressed(OUT / f'{tag}.npz', freq=FREQS, theta=THETA, phi=PHI, E_theta=et, E_phi=ep,
                        s_col=s_col, zin=zin, excite=k, cells=cells, run_seconds=t_run,
                        prad=np.array(res.Prad), dmax=np.array(res.Dmax),
                        params=json.dumps(vars(args)))
    s_kk = s_col[:, k]
    print(f'[{tag}] run {t_run:.0f} s; |S{k}{k}| dB at {FREQS / 1e9} GHz: {20 * np.log10(np.abs(s_kk)).round(1)}; '
          f'Zin {np.round(zin, 1)}; Dmax {np.round(np.array(res.Dmax), 2)}', flush=True)


if __name__ == '__main__':
    main()
