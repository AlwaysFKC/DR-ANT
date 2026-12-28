"""Direction finding of a Remote ID emitter with the ESPAR (model study, RSSI only).

A drone that broadcasts Remote ID sends a few short frames per second (Wi-Fi beacon or BLE advertising).
The receiver sweeps the 12 codebook beams, dwelling T seconds in each, averages the RSSI of the frames it
hears per beam, and estimates the azimuth with power-pattern cross-correlation (PPCC, dr_ant.antenna).

Questions answered here:
  * How accurate is the bearing as a function of the frame rate and the dwell per beam?
  * How long does a full sweep take (the drone moves meanwhile) and how much sensing time is lost?
  * Does PPCC beat the trivial "strongest beam" rule?

Everything is model output (NEC-2 or openEMS patterns, room with reflections |G|=0.5, 1.5 dB RSSI jitter,
1 dB quantization). Elevation is not modelled: the stored patterns are horizon cuts.

Run:  .venv\\Scripts\\python.exe sim\\rid_doa.py [nec|ems_15] [n_placements]
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from dr_ant.antenna import ANGLES, Codebook, PatternBank, angdiff, state_to_index  # noqa: E402
from dr_ant.simsrc import SimScene  # noqa: E402

OUT = Path(__file__).parent / 'out'
SIGMA_DB = 1.5
RATES = (1.0, 2.0, 5.0, 10.0)      # Remote ID frames per second (beacon/advert rate to be measured)
DWELLS = (0.25, 0.5, 1.0, 2.0)     # seconds per beam
MIN_STATES = 4                      # PPCC needs at least 4 beams with data


def mean_db(r):
    r = np.asarray(r, dtype=float)
    return float(10 * np.log10(np.mean(10 ** (r / 10))))


def build(model: str):
    sim = SimScene(seed=0, model=model)
    cbp = ROOT / 'sim' / 'out' / (f'codebook_ems{model[3:]}.json' if model.startswith('ems') else 'codebook.json')
    cb = Codebook.load(cbp)
    beams = cb.beams()
    degs = sorted(beams)
    idx = [state_to_index(beams[d]) for d in degs]
    return sim, degs, idx, sim.pattern_bank(idx)


def placements(sim, idx, n, rng):
    """True azimuth and the mean received power (dBm) in each beam state, for n random drone positions."""
    az = rng.uniform(0, 360, n)
    out = []
    for a in az:
        r = rng.uniform(1.0, 1.8)           # inside the 6 m x 5 m room model
        sim.place('A', a, r)
        out.append([sim.mean_power_dbm(k, 'A') for k in idx])
    return az, np.array(out)


def measure(base, rate, dwell, rng):
    """Per-beam RSSI estimate (dBm) from Poisson frame arrivals; NaN where no frame was heard."""
    est = np.full(base.shape, np.nan)
    n = rng.poisson(rate * dwell, base.shape)
    for i in np.ndindex(base.shape):
        if n[i] > 0:
            est[i] = mean_db(np.round(base[i] + rng.normal(0, SIGMA_DB, n[i])))
    return est


def run(model='nec', n=200, seed=1):
    rng = np.random.default_rng(seed)
    sim, degs, idx, bank = build(model)
    az, base = placements(sim, idx, n, rng)
    res = {}
    for rate in RATES:
        for dwell in DWELLS:
            err_ppcc, err_max, fails = [], [], 0
            est_az = []
            for t in range(n):
                m = measure(base[t:t + 1], rate, dwell, rng)[0]
                ok = ~np.isnan(m)
                if ok.sum() < MIN_STATES:
                    fails += 1
                    est_az.append(np.nan)
                    continue
                e, _ = bank.estimate_doa({idx[j]: m[j] for j in range(len(idx)) if ok[j]})
                err_ppcc.append(angdiff(e, az[t]))
                est_az.append(e)
                err_max.append(angdiff(degs[int(np.nanargmax(m))], az[t]))
            e = np.array(err_ppcc)
            res[f'{rate:g}Hz_{dwell:g}s'] = dict(
                rate=rate, dwell=dwell, sweep_s=dwell * len(idx), fail=fails / n,
                med=float(np.median(e)) if e.size else None,
                p90=float(np.percentile(e, 90)) if e.size else None,
                med_max=float(np.median(err_max)) if err_max else None,
                est=est_az)
    return az, res, degs


def plot(az, res, degs, model, path):
    import matplotlib
    matplotlib.use('Agg')
    import matplotlib.pyplot as plt
    fig, ax = plt.subplots(1, 3, figsize=(15, 4.3))
    for dwell in DWELLS:
        ax[0].plot(RATES, [res[f'{r:g}Hz_{dwell:g}s']['med'] or np.nan for r in RATES], 'o-',
                   label=f'dwell {dwell:g} s (sweep {dwell * len(degs):g} s)')
    ax[0].set_xscale('log'); ax[0].set_xlabel('Remote ID frame rate (frames/s)')
    ax[0].set_ylabel('median bearing error (deg)'); ax[0].grid(alpha=.3); ax[0].legend(fontsize=7)
    ax[0].set_title('(a) PPCC error vs frame rate')
    k = '5Hz_1s'
    est = np.array(res[k]['est'])
    ax[1].plot([0, 360], [0, 360], 'k:', lw=1)
    ax[1].scatter(az, est, s=8, c='tab:blue')
    ax[1].set_xlabel('true azimuth (deg)'); ax[1].set_ylabel('estimated azimuth (deg)')
    ax[1].set_title(f'(b) 5 frames/s, 1 s per beam: med {res[k]["med"]:.1f} deg, p90 {res[k]["p90"]:.1f} deg')
    ax[1].grid(alpha=.3)
    width = 0.35
    x = np.arange(len(RATES))
    ax[2].bar(x - width / 2, [res[f'{r:g}Hz_1s']['med'] for r in RATES], width, label='PPCC')
    ax[2].bar(x + width / 2, [res[f'{r:g}Hz_1s']['med_max'] for r in RATES], width, label='strongest beam')
    ax[2].set_xticks(x); ax[2].set_xticklabels([f'{r:g}' for r in RATES])
    ax[2].set_xlabel('frame rate (frames/s), dwell 1 s'); ax[2].set_ylabel('median error (deg)')
    ax[2].set_title('(c) PPCC vs strongest beam'); ax[2].legend(); ax[2].grid(alpha=.3, axis='y')
    fig.suptitle(f'Remote ID bearing with the ESPAR, model: {model}', fontsize=10)
    fig.tight_layout(); fig.savefig(path, dpi=130)


def main():
    model = sys.argv[1] if len(sys.argv) > 1 else 'nec'
    n = int(sys.argv[2]) if len(sys.argv) > 2 else 200
    az, res, degs = run(model, n)
    print(f'model {model}, {n} placements, {len(degs)} beams, sigma {SIGMA_DB} dB')
    print(f'{"rate":>6} {"dwell":>6} {"sweep":>6} {"fail%":>6} {"med":>6} {"p90":>6} {"med(max)":>9}')
    for v in res.values():
        f = lambda x: '   n/a' if x is None else f'{x:6.1f}'
        print(f'{v["rate"]:6g} {v["dwell"]:6g} {v["sweep_s"]:6g} {100 * v["fail"]:6.0f} {f(v["med"])} {f(v["p90"])} {f(v["med_max"]):>9}')
    slim = {k: {kk: vv for kk, vv in v.items() if kk != 'est'} for k, v in res.items()}
    OUT.mkdir(exist_ok=True)
    (OUT / f'rid_doa_{model}.json').write_text(json.dumps(slim, indent=1))
    plot(az, res, degs, model, OUT / f'rid_doa_{model}.png')


if __name__ == '__main__':
    main()
