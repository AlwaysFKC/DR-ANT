"""Smoke test of PyNEC: quarter-wave monopole over perfect ground at 2.45 GHz."""
import numpy as np
from PyNEC import nec_context

C0 = 299_792_458.0
F0 = 2.45e9
LAM = C0 / F0
h = 0.24 * LAM
ctx = nec_context()
geo = ctx.get_geometry()
geo.wire(1, 11, 0, 0, 0, 0, 0, h, 0.001, 1.0, 1.0)
ctx.geometry_complete(1)
ctx.gn_card(1, 0, 0, 0, 0, 0, 0, 0)
ctx.ex_card(0, 1, 1, 0, 1.0, 0, 0, 0, 0, 0)
ctx.fr_card(0, 1, F0 / 1e6, 0)
# rp_card(calc, n_theta, n_phi, X, N, D, A, theta0, phi0, dtheta, dphi, radial, gain_norm)
ctx.rp_card(0, 19, 1, 0, 0, 0, 0, 0, 0, 5, 0, 0, 0)
z = ctx.get_input_parameters(0).get_impedance()
rp = ctx.get_radiation_pattern(0)
g = np.array(rp.get_gain()).reshape(-1)
th = np.array(rp.get_theta_angles())
print("Zin =", z, " max gain dBi =", g.max(), " at theta =", th[np.argmax(g)])
