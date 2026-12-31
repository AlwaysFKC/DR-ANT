"""Pruebas del diseno vigente (v1.0, 5.5 GHz). Corren en otro proceso porque GHZ se lee al importar."""
import json
import os
import re
import subprocess
import sys
from pathlib import Path

D = Path(__file__).resolve().parents[1] / 'sim' / 'final_5g5'


def corre(codigo):
    e = {**os.environ, 'GHZ': '5.5', 'ECO_DB': '11', 'PYTHONUTF8': '1', 'PYTHONDONTWRITEBYTECODE': '1'}
    r = subprocess.run([sys.executable, '-c', codigo], cwd=D, env=e, capture_output=True, text=True, timeout=300)
    assert r.returncode == 0, r.stderr[-1500:]
    return json.loads(r.stdout.strip().splitlines()[-1])


def test_antena_es_fisica_y_coincide_con_lo_publicado():
    o = corre("""
import json,numpy as np,antena_5ghz as A
a=A.antena();S=a.S;g=20*np.log10(abs(a.g)+1e-9)
print(json.dumps(dict(sv=float(np.linalg.svd(S,compute_uv=0).max()),rec=float(abs(S-S.T).max()),gam=float(a.gam.max()),gmax=float(g.max()),res=A.resumen(a))))""")
    assert o['sv'] < 1 and o['rec'] < 1e-9 and o['gam'] < 1          # pasiva y reciproca
    assert o['gmax'] < 8                                              # directividad posible para este tamano
    assert o['res'] == json.loads((D / 'resultados_antena_5ghz.json').read_text())['nominal']


def test_interruptor_disipa_como_la_hoja_de_datos():
    """2.05 dB de insercion y 7.3 dB de retorno a 5-6 GHz (BGSA143GL10): 1 - 0.624 - 0.186 = 19 %"""
    import numpy as np
    ron = float(re.search(r"RON = float\(os.environ.get\('RON_OHM', ([\d.]+)", (D / 'modelo_antena.py').read_text(encoding='utf8'))[1])
    w, r = 2 * np.pi * 5.5e9, ron
    m = np.array([[1, 0], [3j * w * 140e-15, 1]]) @ np.array([[1, r + 1j * w * .4e-9], [0, 1]])
    (a, b), (c, d) = m
    den = a + b / 50 + c * 50 + d
    perdida = 1 - abs(2 / den) ** 2 - abs((a + b / 50 - c * 50 - d) / den) ** 2
    dato = 1 - 10 ** -.205 - 10 ** -.73
    assert abs(perdida - dato) < .02


def test_relleno_de_pausas():
    """el eco del ventilador (hasta 1100 Hz) se reconstruye con error menor de -80 dB en huecos de hasta 4 muestras"""
    e = corre("""
import json,numpy as np,sensado_final as F
x=sum(np.exp(2j*np.pi*f*F.t) for f in(-1100,-430,300,1100))/2;y=F.huecos(np.random.default_rng(1),x.copy())
print(json.dumps(float(np.mean(abs(y-x)**2))))""")
    assert e < 1e-8
