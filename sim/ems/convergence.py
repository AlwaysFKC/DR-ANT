"""Mesh-convergence summary of the single-monopole openEMS runs (numpy only, runs in .venv).

    .venv\\Scripts\\python.exe sim\\ems\\convergence.py

Reads sim/out/ems/mono_3p0.npz, mono_2p0.npz, mono_1p5.npz (sim/ems/run_all.ps1) and writes
docs/medidas/ems-convergencia.md. Acceptance (continuidad/plan-de-trabajo.md, T2.0): Zin stable to
5% between the two finest meshes.
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[2]
D = ROOT / 'sim' / 'out' / 'ems'
RUNS = [('mono_3p0', 3.0), ('mono_2p0', 2.0), ('mono_1p5', 1.5)]
FI = 1  # 2.442 GHz


def main() -> None:
    rows = []
    for tag, near in RUNS:
        f = D / f'{tag}.npz'
        if not f.exists():
            continue
        d = np.load(f)
        zin = complex(d['zin'][FI])
        s00 = abs(complex(d['s_col'][FI, 0]))
        rows.append(dict(tag=tag, near_mm=near, cells=int(d['cells']), seconds=float(d['run_seconds']),
                         zin=zin, s00_db=20 * np.log10(s00), dmax_dbi=float(np.array(d['dmax'])[FI])))
    if len(rows) < 2:
        raise SystemExit('need at least two finished runs')
    md = ['# Convergencia de malla de openEMS (monopolo central solo)', '',
          'Generado por `sim/ems/convergence.py`. Un monopolo de 28.8 mm sobre el disco de Ø122.8 mm con FR4 y faldón, '
          'puerto de 50 Ω en la base; resultados a 2.442 GHz.', '',
          '| Celda en la antena (mm) | Celdas | Tiempo (s) | Zin (Ω) | \\|S11\\| (dB) | Dmax (dBi) | Cambio de Zin frente a la malla anterior |',
          '|---|---|---|---|---|---|---|']
    prev = None
    changes = []
    for r in rows:
        ch = ''
        if prev is not None:
            c = abs(r['zin'] - prev['zin']) / abs(prev['zin'])
            changes.append(c)
            ch = f'{100 * c:.1f}%'
        md.append(f"| {r['near_mm']} | {r['cells']:,} | {r['seconds']:.0f} | {r['zin'].real:.1f} {r['zin'].imag:+.1f}j | "
                  f"{r['s00_db']:.1f} | {r['dmax_dbi']:.2f} | {ch or '-'} |")
        prev = r
    ok = changes[-1] <= 0.05
    md += ['', f'Criterio: Zin estable al 5% entre las dos mallas más finas: **{"cumplido" if ok else "NO cumplido"}** '
               f'(cambio de {100 * changes[-1]:.1f}%).', '',
           'Lectura: si el criterio no se cumple, la malla de las corridas de la ESPAR (2.0 mm) no basta para '
           'afirmar cifras con más de unos pocos dB de exactitud. Usar 1.5 mm (unas 1.2 M celdas, alrededor de 15 min por corrida en este PC) '
           'o mantener los resultados como cota aproximada.']
    out = ROOT / 'docs' / 'medidas' / 'ems-convergencia.md'
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text('\n'.join(md) + '\n', encoding='utf-8')
    sys.stdout.reconfigure(encoding='utf-8')
    print('\n'.join(md))
    (D / 'convergence.json').write_text(json.dumps(
        [{**r, 'zin': [r['zin'].real, r['zin'].imag]} for r in rows], indent=1))


if __name__ == '__main__':
    main()
