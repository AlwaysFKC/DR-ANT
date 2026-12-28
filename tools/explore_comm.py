"""Run the communication controller on randomized simulated placements and print the outcome.

    .venv\\Scripts\\python.exe tools\\explore_comm.py [n_placements] [seed]

Used to set honest acceptance numbers for tests/test_comm_sim.py (E7 in simulation).
"""
from __future__ import annotations

import sys
import time
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from dr_ant.antenna import Codebook, angdiff, state_to_index, OMNI  # noqa: E402
from dr_ant.comm import CommController  # noqa: E402
from dr_ant.simsrc import SimScene, MAC_A, MAC_B  # noqa: E402


def main(n: int = 10, seed: int = 0, model: str = 'nec') -> None:
    rng = np.random.default_rng(seed)
    sim = SimScene(seed=seed, model=model)
    cb = Codebook.load(Path(__file__).resolve().parents[1] / 'sim' / 'out' / (f'codebook_ems{model[3:]}.json' if model.startswith('ems') else 'codebook.json'))
    bank = sim.pattern_bank([state_to_index(s) for s in cb.beams().values()])
    omni = state_to_index(OMNI)
    rows = []
    t0 = time.time()
    for i in range(n):
        while True:
            a, b = rng.uniform(0, 360, 2)
            if angdiff(a, b) >= 60:
                break
        sim.place('A', a, rng.uniform(1.5, 4.0))
        sim.place('B', b, rng.uniform(1.0, 3.0))
        ctl = CommController(sim, cb, bank, MAC_A, MAC_B)
        r = ctl.run(passes=1)
        sir_omni = sim.true_sir_db(omni)
        sir_cb = sim.true_sir_db(state_to_index(cb.beam_null(r.doa_a, r.doa_b)[1]))
        sir_fin = sim.true_sir_db(r.final_state)
        # best achievable over all matched states (oracle)
        ok = np.where(sim.ant.ok)[0]
        oracle = max(sim.true_sir_db(int(k)) for k in ok[::7])
        rows.append((a, b, angdiff(r.doa_a, sim.azimuth('A')), angdiff(r.doa_b, sim.azimuth('B')),
                     sir_omni, sir_cb, sir_fin, oracle, r.elapsed_s, r.evaluations))
        print(f'{i:2d} A={a:5.0f} B={b:5.0f} dDoA=({rows[-1][2]:4.0f},{rows[-1][3]:4.0f}) '
              f'SIR omni {sir_omni:6.1f} codebook {sir_cb:6.1f} final {sir_fin:6.1f} '
              f'oracle~{oracle:6.1f} time {r.elapsed_s:4.1f}s evals {r.evaluations}')
    R = np.array(rows)
    print('median gain over omni: codebook %.1f dB, final %.1f dB' %
          (np.median(R[:, 5] - R[:, 4]), np.median(R[:, 6] - R[:, 4])))
    print('fraction with final gain >= 10 dB: %.2f' % np.mean((R[:, 6] - R[:, 4]) >= 10))
    print('max elapsed %.1f s; wall %.0f s' % (R[:, 8].max(), time.time() - t0))


if __name__ == '__main__':
    main(int(sys.argv[1]) if len(sys.argv) > 1 else 10, int(sys.argv[2]) if len(sys.argv) > 2 else 0,
         sys.argv[3] if len(sys.argv) > 3 else 'nec')
