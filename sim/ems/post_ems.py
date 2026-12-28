"""After the openEMS runs: assemble, design the codebook with the full-wave data and compare with NEC.

    .venv\\Scripts\\python.exe sim\\ems\\post_ems.py

Needs sim/out/ems/centre.npz and ring1.npz (sim/ems/espar_ems.py, .venv-ems) and the NEC results
(sim/espar_design.py). Writes sim/out/espar_ems.npz, espar_ems_design.json, codebook_ems.json,
espar_ems_vs_nec.png and docs/medidas/ems-vs-nec.md.
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(HERE.parent))
from assemble import assemble  # noqa: E402
from ems_antenna import EmsAntenna  # noqa: E402

OUT = ROOT / 'sim' / 'out'
FLOOR = -25.0


def design(ants):
    """Same selection rule as sim/espar_design.py, for any list of antenna objects (3 channels)."""
    combos = ants[1].combos
    gam = np.stack([a.gam for a in ants])
    G = np.maximum(np.stack([20 * np.log10(np.maximum(np.abs(a.g), 1e-6)) for a in ants]), FLOOR)
    ok = np.all(gam < 0.5, axis=0)
    Gc = G[1]
    best = {pb: float(Gc[ok][:, pb // 5].max()) for pb in range(0, 360, 30)} if ok.any() else {}
    book, by_sep = [], {}
    for pb in best:
        ib = pb // 5
        book.append({'beam': pb, 'null': None, 'config': combos[ok][np.argmax(Gc[ok][:, ib])].tolist(),
                     'g_beam': best[pb]})
        for pn in range(0, 360, 30):
            sep = abs((pn - pb + 180) % 360 - 180)
            if sep < 60:
                continue
            cand = ok & (Gc[:, ib] >= best[pb] - 3.0)
            if not cand.any():
                continue
            contrast = np.where(cand, np.min(G[:, :, ib] - G[:, :, pn // 5], axis=0), -99)
            k = int(np.argmax(contrast))
            book.append({'beam': pb, 'null': pn, 'config': combos[k].tolist(), 'g_beam': float(Gc[k, ib]),
                         'g_null': float(Gc[k, pn // 5]), 'contrast_band_min': float(contrast[k]),
                         'rl_db_min': float(-20 * np.log10(gam[:, k].max()))})
            by_sep.setdefault(sep, []).append(float(contrast[k]))
    summ = {'n_ok_band': int(ok.sum()),
            'beam_gain_dbi': [min(best.values()), max(best.values())] if best else None,
            'contrast_band_min_by_sep': {str(s): [float(np.min(v)), float(np.median(v)), float(np.max(v))]
                                         for s, v in sorted(by_sep.items())}}
    return summ, book, combos, ok, G, gam


def main():
    d = OUT / 'ems'
    cen = sys.argv[1] if len(sys.argv) > 1 else 'centre'
    rng = sys.argv[2] if len(sys.argv) > 2 else 'ring1'
    sfx = sys.argv[3] if len(sys.argv) > 3 else ''   # e.g. _15 keeps the 1.5 mm products apart
    m = assemble(d / f'{cen}.npz', d / f'{rng}.npz', OUT / f'espar_ems{sfx}.npz')
    (OUT / f'espar_ems_quality{sfx}.json').write_text(json.dumps(m, indent=1))
    ants = [EmsAntenna(npz=OUT / f'espar_ems{sfx}.npz', fi=i) for i in range(3)]
    summ, book, combos, ok, G, gam = design(ants)
    omni = ants[1].index([3] * 6)
    b = ants[1].b[omni, 0]
    summ['omni_all_off'] = {'zin': [float((50 * (1 + b) / (1 - b)).real), float((50 * (1 + b) / (1 - b)).imag)],
                            'horizon_dbi': float(np.mean(20 * np.log10(np.abs(ants[1].g[omni]))))}
    (OUT / f'espar_ems_design{sfx}.json').write_text(json.dumps(summ, indent=1))
    (OUT / f'codebook_ems{sfx}.json').write_text(json.dumps(book))
    nec = json.loads((OUT / 'espar_design.json').read_text())

    # ---- markdown report
    def sep_row(s, tag):
        v = tag['contrast_band_min_by_sep'].get(str(s))
        return f'{v[1]:.1f}' if v else '-'
    rows = [
        ('States with RL > 6 dB on channels 1, 7, 13', f"{nec['n_ok_band']}", f"{summ['n_ok_band']}"),
        ('Beam gain range (dBi)', '%.1f to %.1f' % tuple(nec['beam_gain_dbi']),
         ('%.1f to %.1f' % tuple(summ['beam_gain_dbi'])) if summ['beam_gain_dbi'] else '-'),
        ('All-off horizon gain (dBi)', f"{nec['omni_all_off']['horizon_dbi']:.1f}", f"{summ['omni_all_off']['horizon_dbi']:.1f}"),
        ('All-off Zin (ohm)', '%.0f %+.0fj' % tuple(nec['omni_all_off']['zin']),
         '%.0f %+.0fj' % tuple(summ['omni_all_off']['zin'])),
    ] + [(f'Median beam-null contrast, {s} deg apart (dB)', sep_row(s, nec), sep_row(s, summ)) for s in (60, 90, 120, 150, 180)]
    md = ['# Full-wave (openEMS) frente a NEC-2', '',
          'Generado por `sim/ems/post_ems.py`. Mismos estados de antena y mismo modelo del conmutador; cambia el solver.', '',
          '| Magnitud | NEC-2 | openEMS |', '|---|---|---|'] + [f'| {a} | {b_} | {c} |' for a, b_, c in rows]
    md += ['', '## Calidad de la corrida', '', '```json', json.dumps(m, indent=1), '```', '',
           'Lectura:',
           '- `port0_power_budget`: la potencia radiada que sale de integrar el campo lejano coincide con la absorbida que sale de la matriz S '
           '(diferencia = pérdida en el FR4, menos de 1%). Es la comprobación de que campos y parámetros S son coherentes entre sí.',
           '- `reciprocity_max_abs_S_minus_ST` (≈ 0.10) y `max_singular_value` (≈ 1.08) **no** son pequeños y **no mejoran** al refinar la malla (2 mm → 1.5 mm). '
           'La causa más probable es que la rejilla cartesiana no respeta la simetría de 60° del anillo: la matriz S se reconstruye a partir de solo 2 excitaciones '
           'por esa simetría, y la discretización la rompe en un ~10%. Por eso las cifras de onda completa se usan como cota aproximada (unos pocos dB) y no como exactas.',
           '- Mejora posible: simular las 7 excitaciones (7 corridas) y promediar S y los campos, o orientar la malla con rejilla cilíndrica.']
    (ROOT / 'docs' / 'medidas').mkdir(parents=True, exist_ok=True)
    (ROOT / 'docs' / 'medidas' / f'ems-vs-nec{sfx}.md').write_text('\n'.join(md) + '\n', encoding='utf-8')

    # ---- figure: same best beam-0 state in both models
    try:
        import matplotlib
        matplotlib.use('Agg')
        import matplotlib.pyplot as plt
        sys.path.insert(0, str(ROOT / 'sim'))
        import isac_scene as sc
        nec_ant = sc.Antenna(fi=1)
        cfg = next(e for e in book if e['beam'] == 0 and e['null'] is None)['config']
        fig = plt.figure(figsize=(8, 3.5))
        for i, (name, a) in enumerate((('NEC-2', nec_ant), ('openEMS', ants[1]))):
            ax = fig.add_subplot(1, 2, i + 1, projection='polar')
            k = a.index(cfg)
            g = np.maximum(20 * np.log10(np.maximum(np.abs(a.g[k]), 1e-6)), FLOOR)
            ang = np.deg2rad(np.arange(0, 360, 5.0))
            ax.plot(np.r_[ang, ang[0]], np.r_[g, g[0]])
            ax.set_rlim(-25, 10)
            ax.set_title(f'{name}: state {cfg}', fontsize=8)
        fig.tight_layout()
        fig.savefig(OUT / f'espar_ems_vs_nec{sfx}.png', dpi=140)
    except Exception as exc:  # the report is the main output
        print('figure skipped:', exc)
    print('\n'.join(md[:20]))


if __name__ == '__main__':
    main()
