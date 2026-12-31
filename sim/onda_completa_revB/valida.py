"""Comprueba la union de modelos: varilla corta + brazo en una sola simulacion, contra las mismas piezas por separado."""
import sys
import tempfile

from brazo import *
from une import s_a_y

SALIDA = os.path.abspath(sys.argv[6] if len(sys.argv) > 6 else 'valida.npz')
g = geometria(sys.argv[1]); F = np.array([5.18e9, 5.5e9, 5.825e9]); hr = 8.; H1 = float(sys.argv[5]) if len(sys.argv) > 5 else .1; N = int(sys.argv[4]) if len(sys.argv) > 4 else 16000  # queda carga estatica en el cobre suelto: se corta por pasos, no por energia


def corre(exc, **k):
    M = arma(g, exc, H1, varilla=hr, pasos=N, **k)
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as t:
        M.corre(t + '/w'); return M.ondas(t + '/w', 0 if k.get('directo') else exc, F)[0]


b, c = np.load(os.path.abspath(sys.argv[2])), np.load(os.path.abspath(sys.argv[3]))
d, u = corre(1, directo=True), corre(0, cierre=True)
np.savez(SALIDA, d=d, u=u, F=F)
y1 = lambda s: (1 - s) / (1 + s) / 50
for n, f in enumerate(F):
    i = int(np.argmin(abs(b['freq'] - f)))
    Y = s_a_y((b['S'][i] + b['S'][i].T) / 2)
    R = Y[1:, 1:] - np.outer(Y[1:, 0], Y[0, 1:]) / (Y[0, 0] + y1(u[n, 0]) - y1(c['S'][i, 0, 0]))
    S = np.linalg.solve(np.eye(7) + 50 * R, np.eye(7) - 50 * R)
    print(f'{f/1e9:.3f} GHz  directo', np.round(d[n], 3), '\n           unido  ', np.round(S[:, 0], 3), '\n   diferencia maxima %.3f' % abs(S[:, 0] - d[n]).max(), flush=True)
    zd, zu = (50 * (1 + x) / (1 - x) for x in (d[n, 0], S[0, 0]))
    print('   impedancia vista por el interruptor: directo', np.round(zd, 1), 'unido', np.round(zu, 1))
