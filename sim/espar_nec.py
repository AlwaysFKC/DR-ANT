"""Method-of-moments (NEC-2) design study of the 7-element ESPAR.

What it does
  1. Builds the antenna in NEC-2 (PyNEC): 7 monopoles on a wire-grid ground disk,
     optionally with a ground skirt (cylinder hanging from the rim).
  2. Runs 7 excitations (1 V on port j, other ports shorted) and stores the 7x7
     short-circuit admittance matrix Y and the embedded short-circuit patterns E_j.
  3. Any set of lumped terminations on the 6 parasitic ports is then solved exactly
     (for lumped loads at the ports) by network algebra, so all configurations are
     evaluated in milliseconds instead of one NEC run each.

Limits: thin perfectly conducting wires, wire-grid ground (equal-area rule), no
dielectric (FR4 is not modelled), no feed connector, ideal port gaps. openEMS
(full-wave, with the PCB) is the next step; see docs/software.md.

Usage:  python sim/espar_nec.py [out_dir]
"""
from __future__ import annotations

import itertools
import json
import sys
from dataclasses import dataclass, asdict
from pathlib import Path

import numpy as np
from PyNEC import nec_context

C0 = 299_792_458.0
ETA = 376.730313
F0 = 2.442e9  # centre of the 2.4 GHz ISM band


@dataclass
class Geometry:
    f0: float = F0
    ring_lambda: float = 0.25    # radius of the parasitic ring / lambda
    height_lambda: float = 0.235  # monopole height / lambda (tuned for the grid)
    rod_radius: float = 1.0e-3   # 2 mm brass rod
    ground_lambda: float = 0.75  # ground disk radius / lambda (0 = infinite ground)
    skirt_lambda: float = 0.0    # skirt height / lambda (0 = no skirt)
    spokes: int = 48             # radial grid lines (multiple of 6)
    grid_radius: float = 0.6e-3

    @property
    def lam(self):
        return C0 / self.f0


def _seg(length, lam, per_lambda=20, minimum=1):
    return max(minimum, int(np.ceil(length / lam * per_lambda)))


def build(ctx, g: Geometry):
    """Create geometry; returns tag numbers of the 7 monopoles (port segment = 1)."""
    lam = g.lam
    geo = ctx.get_geometry()
    d = g.ring_lambda * lam
    h = g.height_lambda * lam
    tag = 1
    mono_tags = []
    # monopoles: element 0 at the centre, 1..6 on the ring at 0, 60, ... deg
    pos = [(0.0, 0.0)] + [(d * np.cos(np.deg2rad(60 * k)), d * np.sin(np.deg2rad(60 * k))) for k in range(6)]
    for (x, y) in pos:
        geo.wire(tag, 7, x, y, 0.0, x, y, h, g.rod_radius, 1.0, 1.0)
        mono_tags.append(tag)
        tag += 1
    if g.ground_lambda <= 0:
        return mono_tags, pos
    # wire-grid ground: rings at multiples of d/2 out to the rim; the parasitic
    # bases fall on ring 2 (radius d) at spoke angles that are multiples of 60 deg.
    rim = g.ground_lambda * lam
    n_ring = int(round(rim / (d / 2)))
    radii = np.linspace(d / 2, rim, n_ring)
    if not np.any(np.isclose(radii, d)):
        radii = np.sort(np.append(radii, d))
    ns = g.spokes
    ang = np.deg2rad(np.arange(ns) * 360.0 / ns)
    gr = g.grid_radius
    # inner spokes (centre to first ring): only 12, to avoid crowding at the centre
    inner = [k for k in range(ns) if k % (ns // 12) == 0]
    for k in inner:
        geo.wire(tag, _seg(radii[0], lam), 0, 0, 0, radii[0] * np.cos(ang[k]), radii[0] * np.sin(ang[k]), 0, gr, 1, 1)
        tag += 1
    for i, r in enumerate(radii):
        # spokes used at this ring: 12 on the first ring, all from ring 2 on
        use = inner if i == 0 else range(ns)
        if i > 0:
            r0 = radii[i - 1]
            for k in use:
                if i == 1 and k not in inner:
                    continue  # spokes between ring 1 and 2 only where inner spokes exist
                geo.wire(tag, _seg(r - r0, lam), r0 * np.cos(ang[k]), r0 * np.sin(ang[k]), 0,
                         r * np.cos(ang[k]), r * np.sin(ang[k]), 0, gr, 1, 1)
                tag += 1
        nodes = inner if i == 0 else list(range(ns))
        for a, b in zip(nodes, nodes[1:] + nodes[:1]):
            pa = (r * np.cos(ang[a]), r * np.sin(ang[a]))
            pb = (r * np.cos(ang[b]), r * np.sin(ang[b]))
            geo.wire(tag, _seg(np.hypot(pa[0] - pb[0], pa[1] - pb[1]), lam), pa[0], pa[1], 0, pb[0], pb[1], 0, gr, 1, 1)
            tag += 1
    # ring 2 (radius d) gets all spokes from ring 1? spokes between ring1 and ring2 exist only
    # on inner angles; the other ring-2 nodes are fed by spokes outward. That is valid NEC.
    if g.skirt_lambda > 0:
        hs = g.skirt_lambda * lam
        levels = np.linspace(0, -hs, max(2, _seg(hs, lam, 20) + 1))
        sk = range(0, ns, 2)  # every second spoke to keep the count reasonable
        for k in sk:
            x, y = rim * np.cos(ang[k]), rim * np.sin(ang[k])
            geo.wire(tag, _seg(hs, lam), x, y, 0, x, y, -hs, gr, 1, 1)
            tag += 1
        # bottom ring of the skirt
        nodes = list(sk)
        for a, b in zip(nodes, nodes[1:] + nodes[:1]):
            pa = (rim * np.cos(ang[a]), rim * np.sin(ang[a]))
            pb = (rim * np.cos(ang[b]), rim * np.sin(ang[b]))
            geo.wire(tag, _seg(np.hypot(pa[0] - pb[0], pa[1] - pb[1]), lam), pa[0], pa[1], -hs, pb[0], pb[1], -hs, gr, 1, 1)
            tag += 1
    return mono_tags, pos


TH = np.arange(0, 181, 5.0)   # theta, deg (0 = zenith)
PH = np.arange(0, 360, 5.0)   # phi, deg


def characterise(g: Geometry, freqs=(F0,)):
    """Return dict f -> (Y 7x7, E_theta[j, th, ph], E_phi[j, th, ph])."""
    out = {}
    for f in freqs:
        Y = np.zeros((7, 7), complex)
        Et = np.zeros((7, len(TH), len(PH)), complex)
        Ep = np.zeros_like(Et)
        for j in range(7):
            ctx = nec_context()
            tags, _ = build(ctx, g)
            ctx.geometry_complete(1 if g.ground_lambda <= 0 else 0)
            if g.ground_lambda <= 0:
                ctx.gn_card(1, 0, 0, 0, 0, 0, 0, 0)
            ctx.ex_card(0, tags[j], 1, 0, 1.0, 0, 0, 0, 0, 0)
            ctx.fr_card(0, 1, f / 1e6, 0)
            ctx.rp_card(0, len(TH), len(PH), 0, 0, 0, 0, TH[0], PH[0], 5.0, 5.0, 0, 0)
            sc = ctx.get_structure_currents(0)
            cur = np.array(sc.get_current())
            stag = np.array(sc.get_current_segment_tag())
            snum = np.array(sc.get_current_segment_number())
            for i, t in enumerate(tags):
                # current at the port segment (segment 1 of each monopole)
                idx = np.where((stag == t))[0][0]
                Y[i, j] = cur[idx]
            rp = ctx.get_radiation_pattern(0)
            et = np.array(rp.get_e_theta()).reshape(len(PH), len(TH)).T
            ep = np.array(rp.get_e_phi()).reshape(len(PH), len(TH)).T
            Et[j], Ep[j] = et, ep
        out[f] = (Y, Et, Ep)
    return out


def power_matrix(Et, Ep, lower_half=True):
    """M[j,l] such that P_rad = V^H M V (W), integrating r^2 |E|^2 /(2 eta) over the sphere."""
    th = np.deg2rad(TH)
    w = np.sin(th) * np.deg2rad(5.0) * np.deg2rad(5.0)
    if not lower_half:
        w = np.where(TH > 90, 0, w)
    W = w[:, None] * np.ones(len(PH))[None, :]
    M = (np.einsum('jab,lab,ab->jl', Et.conj(), Et, W) + np.einsum('jab,lab,ab->jl', Ep.conj(), Ep, W)) / (2 * ETA)
    return M


def solve(Y, loads, zs=0.0):
    """loads: (..., 6) complex terminations. Returns port voltages V (..., 7) for 1 V source
    in series with zs at port 0, and the input impedance seen by the source."""
    Z = np.linalg.inv(Y)
    n = loads.shape[0]
    A = np.broadcast_to(Z, (n, 7, 7)).copy()
    A[:, 0, 0] += zs
    A[:, np.arange(1, 7), np.arange(1, 7)] += loads
    rhs = np.zeros((n, 7), complex)
    rhs[:, 0] = 1.0
    I = np.linalg.solve(A, rhs[..., None])[..., 0]
    V = np.einsum('ij,nj->ni', Z, I)
    zin = V[:, 0] / I[:, 0]
    return V, I, zin


def gains(V, I, zin, loads, Et, Ep, M, th_idx):
    """Realized gain (dBi) on the azimuth cut at theta index th_idx, plus |Gamma| and peak data."""
    p_in = 0.5 * np.real(V[:, 0] * I[:, 0].conj())
    et = np.einsum('nj,jp->np', V, Et[:, th_idx, :])
    ep = np.einsum('nj,jp->np', V, Ep[:, th_idx, :])
    u = (np.abs(et) ** 2 + np.abs(ep) ** 2) / (2 * ETA)
    g = 4 * np.pi * u / p_in[:, None]
    gam = np.abs((zin - 50) / (zin + 50))
    g_real = g * (1 - gam[:, None] ** 2)
    p_rad = np.real(np.einsum('nj,jl,nl->n', V.conj(), M, V))
    eff = p_rad / p_in
    return 10 * np.log10(np.maximum(g_real, 1e-6)), gam, eff


def full_gain(V, I, zin, Et, Ep):
    p_in = 0.5 * np.real(V[0] * np.conj(I[0]))
    et = np.einsum('j,jab->ab', V, Et)
    ep = np.einsum('j,jab->ab', V, Ep)
    u = (np.abs(et) ** 2 + np.abs(ep) ** 2) / (2 * ETA)
    gam = abs((zin - 50) / (zin + 50))
    return 10 * np.log10(np.maximum(4 * np.pi * u / p_in * (1 - gam ** 2), 1e-6))


# -------------------------------------------------------------- terminations
def termination_set(name, f=F0):
    """Return list of complex impedances for each switch state.

    'ideal4' : short, open, +j25, -j100 (state set B of the first-order model)
    'spdt'   : short / open (two-state SPDT, as in the Gdansk ESPAR designs)
    'sp4t'   : realistic SP4T aperture-tuning switch (RON 1.15 ohm, COFF 140 fF per OFF
               throw, 0.8 nH via + bond) with RF1 = via short, RF2 = L, RF3 = C, RF4 = open pad,
               plus the 'all isolated' state. Values from the switch data sheet; L and C chosen
               below. 5 states.
    """
    w = 2 * np.pi * f
    if name == 'ideal4':
        return [0j + 0.5, 1e5 + 0j, 0.5 + 25j, 0.5 - 100j]
    if name == 'ideal2':
        return [0.5 + 0j, 1e5 + 0j]
    lv = 0.8e-9   # via/lead inductance in series with the switch common port
    ron = 1.15
    coff = 140e-15
    zl_via = 1j * w * lv

    def par(*zs):
        return 1 / sum(1 / z for z in zs)

    def zc(c, esr=0.3):
        return esr - 1j / (w * c)

    def zlq(l, q=35):
        x = w * l
        return x / q + 1j * x

    if name == 'spdt':
        # SPDT: ON = short through RON; OFF = one COFF to ground
        return [zl_via + ron, zl_via + zc(coff, 0.0)]
    if name.startswith('sp4t'):
        # name = sp4t:L_nH:C_pF
        _, l_nh, c_pf = name.split(':')
        l, c = float(l_nh) * 1e-9, float(c_pf) * 1e-12
        off = zc(coff, 0.0)
        throws = [0.0 + 0j, zlq(l), zc(c), None]  # RF4 left as an open pad
        states = []
        for k in range(4):  # one throw on, three off (OFF throws shunted to GND -> COFF to GND)
            on = ron + (throws[k] if throws[k] is not None else 1e6)
            others = [off] * 3
            states.append(zl_via + par(on, *others))
        states.append(zl_via + par(off, off, off, off))  # all isolated
        # RF4 is open, so state 4 equals 'RF4 on' = open pad: nearly the same as isolated; drop it
        states = [states[0], states[1], states[2], states[4]]
        return states
    raise ValueError(name)


def evaluate(char, g: Geometry, term_name, th_deg, rl_min_db=6.0):
    f = g.f0
    Y, Et, Ep = char[f]
    M = power_matrix(Et, Ep)
    zs = termination_set(term_name, f)
    combos = np.array(list(itertools.product(range(len(zs)), repeat=6)))
    loads = np.array(zs)[combos]
    V, I, zin = solve(Y, loads)
    th_idx = int(np.argmin(np.abs(TH - th_deg)))
    G, gam, eff = gains(V, I, zin, loads, Et, Ep, M, th_idx)
    ok = gam < 10 ** (-rl_min_db / 20)
    return dict(G=G, gam=gam, eff=eff, ok=ok, combos=combos, zin=zin, V=V, I=I)


def beam_null_table(ev, floor_db=-25.0):
    G = np.maximum(ev['G'], floor_db)
    ok = ev['ok']
    res = {}
    if ok.sum() == 0:
        return {'n_ok': 0}
    Gk = G[ok]
    res['n_ok'] = int(ok.sum())
    res['n_total'] = int(len(ok))
    best_beam = []
    for pb in range(0, 360, 30):
        i = pb // 5
        best_beam.append(float(Gk[:, i].max()))
    res['beam_gain_min_max'] = [min(best_beam), max(best_beam)]
    for delta in (60, 90, 120, 180):
        vals = []
        for pb in range(0, 360, 30):
            i, j = pb // 5, ((pb + delta) % 360) // 5
            vals.append(float((Gk[:, i] - Gk[:, j]).max()))
        res[f'contrast_{delta}'] = [float(np.min(vals)), float(np.median(vals)), float(np.max(vals))]
    return res


L_SERIES = (1.0, 1.5, 2.2, 3.3, 4.7, 6.8)   # nH, E6 values
C_SERIES = (0.5, 0.8, 1.0, 1.5, 2.2, 3.3)   # pF, E6 values


def best_sp4t(chars_entry, g, th_op):
    """Search the E6 grid of L and C for the SP4T terminations; score = median contrast at 120 deg
    separation among matched configurations, tie-break on number of matched configurations."""
    best = None
    for l in L_SERIES:
        for c in C_SERIES:
            tn = f'sp4t:{l}:{c}'
            ev = evaluate(chars_entry, g, tn, th_op)
            t = beam_null_table(ev)
            if t.get('n_ok', 0) < 50:
                continue
            score = (t['contrast_120'][1], t['n_ok'])
            if best is None or score > best[0]:
                best = (score, tn, t)
    return best


def main(out: Path):
    out.mkdir(parents=True, exist_ok=True)
    report = {}

    # 1) validation: infinite ground vs first-order analytic model
    g_inf = Geometry(ground_lambda=0.0, height_lambda=0.24)
    ch = characterise(g_inf)
    Y, Et, Ep = ch[g_inf.f0]
    zin0 = 1 / Y[0, 0]
    print(f"[infinite ground] central element alone (parasitics shorted) Zin = {zin0:.1f}")
    V, I, zin = solve(Y, np.full((1, 6), 1e5 + 0j))
    G3 = full_gain(V[0], I[0], zin[0], Et, Ep)
    print(f"  all open: Zin = {zin[0]:.1f}, peak {G3[TH <= 90].max():.2f} dBi "
          f"(analytic model 5.34, ideal 5.16)")
    for tn in ('ideal4', 'ideal2'):
        ev = evaluate(ch, g_inf, tn, 90)
        t = beam_null_table(ev)
        report[f'inf_{tn}'] = t
        print(f"  {tn}: {t}")

    # 2) finite ground, with and without skirt: where does the beam point in elevation?
    cases = {
        'disk0.75': Geometry(ground_lambda=0.75),
        'disk0.75_skirt0.25': Geometry(ground_lambda=0.75, skirt_lambda=0.25),
        'disk0.5_skirt0.25': Geometry(ground_lambda=0.5, skirt_lambda=0.25),
    }
    chars = {}
    for name, g in cases.items():
        chars[name] = characterise(g)
        Y, Et, Ep = chars[name][g.f0]
        M = power_matrix(Et, Ep)
        # reference: all parasitics 'open' (ideal) -> near-omni monopole on the finite ground
        V, I, zin = solve(Y, np.full((1, 6), 1e5 + 0j))
        G3 = full_gain(V[0], I[0], zin[0], Et, Ep)
        th_pk = TH[np.unravel_index(np.argmax(G3), G3.shape)[0]]
        print(f"[{name}] omni ref: Zin={zin[0]:.1f}  peak {G3.max():.1f} dBi at theta={th_pk:.0f} deg, "
              f"horizon {G3[TH == 90].mean():.1f} dBi")
        report[name] = {'omni_zin': [zin[0].real, zin[0].imag], 'omni_peak_dbi': float(G3.max()),
                        'omni_peak_theta': float(th_pk), 'omni_horizon_dbi': float(G3[TH == 90].mean())}
        print(f"  omni flatness over phi at theta=90: std {G3[TH == 90].std():.2f} dB (should be ~0)")
        for th_op in (90, 70):
            for tn in ('ideal4', 'ideal2', 'spdt'):
                ev = evaluate(chars[name], g, tn, th_op)
                t = beam_null_table(ev)
                report[name][f'{tn}@theta{th_op}'] = t
                print(f"  {tn:13s} theta={th_op}: ok {t.get('n_ok')}  beam {t.get('beam_gain_min_max')}  "
                      f"c60 {t.get('contrast_60')}  c120 {t.get('contrast_120')}  c180 {t.get('contrast_180')}")
            b = best_sp4t(chars[name], g, th_op)
            if b:
                report[name][f'sp4t_best@theta{th_op}'] = {'term': b[1], **b[2]}
                t = b[2]
                print(f"  {b[1]:13s} theta={th_op}: ok {t.get('n_ok')}  beam {t.get('beam_gain_min_max')}  "
                      f"c60 {t.get('contrast_60')}  c120 {t.get('contrast_120')}  c180 {t.get('contrast_180')}")

    (out / 'espar_nec_report.json').write_text(json.dumps(report, indent=1))

    # 3) figure: elevation cut of the best 0-deg beam for each ground option, and
    #    azimuth cut at theta=70 with beam 0 / null 120 for the skirt case (ideal4)
    try:
        import matplotlib
        matplotlib.use('Agg')
        import matplotlib.pyplot as plt
        fig = plt.figure(figsize=(11, 4.6))
        ax = fig.add_subplot(1, 2, 1, projection='polar')
        for name, g in cases.items():
            ev = evaluate(chars[name], g, 'ideal4', 70)
            i0 = 0
            idx = np.where(ev['ok'])[0][np.argmax(ev['G'][ev['ok']][:, i0])]
            Y, Et, Ep = chars[name][g.f0]
            G3 = full_gain(ev['V'][idx], ev['I'][idx], ev['zin'][idx], Et, Ep)
            # elevation cut in the phi=0 / 180 plane
            cut = np.concatenate([G3[:, 0], G3[::-1, PH == 180][:, 0]])
            ang = np.deg2rad(np.concatenate([90 - TH, 90 + TH[::-1]]))
            ax.plot(ang, np.maximum(cut, -20), label=name)
        ax.set_rlim(-20, 12)
        ax.set_title('Elevation cut, beam at 0 deg (NEC-2)', fontsize=9)
        ax.legend(fontsize=6, loc='lower left')
        ax2 = fig.add_subplot(1, 2, 2, projection='polar')
        name = 'disk0.75_skirt0.25'
        g = cases[name]
        best = report[name].get('sp4t_best@theta70', {}).get('term', 'sp4t:6.8:1.0')
        for tn, ls in (('ideal4', '-'), (best, '--')):
            ev = evaluate(chars[name], g, tn, 70)
            Gk = np.maximum(ev['G'], -25)
            c = np.where(ev['ok'], Gk[:, 0] - Gk[:, 24], -99)
            idx = int(np.argmax(c))
            ax2.plot(np.deg2rad(PH), Gk[idx], ls, label=f'{tn}: beam 0 / null 120')
        ax2.axvline(np.deg2rad(120), color='r', lw=0.8, ls=':')
        ax2.set_rlim(-25, 12)
        ax2.set_title('Azimuth cut at 20 deg elevation (skirt case)', fontsize=9)
        ax2.legend(fontsize=6, loc='lower left')
        fig.tight_layout()
        fig.savefig(out / 'espar_nec_patterns.png', dpi=140)
    except Exception as exc:
        print('plot skipped:', exc)


if __name__ == '__main__':
    main(Path(sys.argv[1]) if len(sys.argv) > 1 else Path(__file__).parent / 'out')

