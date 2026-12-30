"""Oir controles de dron que NO son Wi-Fi con la radio de dos canales, a 2.4 GHz. MODELO, NO MEDICION.
La AD9361 tiene un solo sintonizador para sus dos canales: mientras escucha 2.4 GHz NO sensa a 5.5 GHz. Se le da 1 s de cada 10.
Se simula la lista de rafagas en tiempo-frecuencia (80 MHz vistos en 2 mitades de 40 MHz, 0.5 s cada una) y un clasificador por reglas:
  a) rafaga estrecha (<1.5 MHz) de mas de 1.2 ms; b) salta de frecuencia; c) reloj periodico que no sea el de Bluetooth (multiplos de 0.625 ms).
Enlaces de control tipo ExpressLRS 2.4 GHz (LoRa 0.8 MHz): 500, 250, 150 y 50 paquetes/s. Tiempos en el aire por la formula LoRa, aproximados.
Estorbos: Wi-Fi (3 canales, 30% de ocupacion cada uno), Bluetooth de audio, balizas BLE. Uso: python radio_control.py"""
import json
import numpy as np

T = 0.5
CTRL = {'500 Hz': (2.0, 1.5), '250 Hz': (4.0, 3.2), '150 Hz': (6.667, 5.9), '50 Hz': (20.0, 10.8)}      # periodo, duracion (ms)
SLOT = 0.625


def rafagas(r, control, bt, wifi):
    """Lista (inicio ms, duracion ms, centro MHz, ancho MHz) en 0-80 MHz, dentro de una ventana de T segundos."""
    e = []
    tt = T * 1e3
    if control:
        P, d = CTRL[control]
        t = r.uniform(0, P)
        f, i = r.uniform(1, 79), 0
        salto = 4 if P < 15 else 2                                              # cambia de canal cada pocos paquetes
        while t < tt:
            if i % salto == 0:
                f = r.uniform(1, 79)
            e.append((t, d, f, .8))
            t += P
            i += 1
    if bt:                                                                      # audio: paquetes de 5 ranuras, respuesta de 1, reintentos
        t = r.uniform(0, 4)
        while t < tt:
            e.append((t, 2.87, r.integers(1, 79), 1.0))
            t += SLOT * (6 + 2 * r.integers(0, 6))
    for _ in range(r.poisson(8 * T * 10)):                                      # BLE: rafagas cortas
        e.append((r.uniform(0, tt), r.uniform(.1, .38), r.choice([2, 26, 79]), 1.0))
    if wifi:
        for c in (11, 36, 61):
            t = 0
            while t < tt:
                d = r.uniform(.2, 2.5)
                e.append((t, d, c, 20.))
                t += d + r.exponential(d * (1 - wifi) / wifi + .05)
    return e


def oye(r, e, snr_db, mitad):
    """Rafagas estrechas que la radio ve limpias en su mitad de banda. El Wi-Fi encima tapa la rafaga con probabilidad 70%."""
    W = [(a, a + d, c) for a, d, c, b in e if b > 10]
    o = []
    for a, d, c, b in e:
        if b > 10 or not (40 * mitad <= c < 40 * (mitad + 1)):
            continue
        if any(x < a + d and a < y and abs(c - w) < 9 for x, y, w in W) and r.random() < .7:
            continue
        if snr_db + r.normal(0, 4) < 8 or d < 1.2:                              # hacen falta 8 dB en 1 MHz; las BLE son mas cortas
            continue
        o.append((a + r.normal(0, .02), d + r.normal(0, .05), c))
    return o


def fase(t, P):
    return abs(np.exp(2j * np.pi * np.asarray(t) / P).mean())


def decide(o):
    """Prueba cada enlace conocido solo con las rafagas de SU duracion (+-0.15 ms); asi el Bluetooth (2.87 ms) no se mezcla."""
    for P, d in CTRL.values():
        q = [x for x in o if abs(x[1] - d) < .15]
        if len(q) < 5 or np.std([x[2] for x in q]) < 2:
            continue
        t = [x[0] for x in q]
        c = fase(t, P)
        if c > max(.75, 2.6 / len(t) ** .5) and (d > 3 or c > fase(t, 2 * SLOT) + .15):      # ninguna rafaga Bluetooth dura mas de 3 ms
            return True
    return False


def prueba(r, control, bt, wifi, snr, n=200):
    k = 0
    for _ in range(n):
        k += any(decide(oye(r, rafagas(r, control, bt, wifi), snr, m)) for m in (0, 1))
    return round(100 * k / n)


if __name__ == '__main__':
    r = np.random.default_rng(24)
    out = {}
    for nom, bt, wifi in (('banda tranquila', 0, .1), ('sala con Wi-Fi 30%', 0, .3), ('Wi-Fi 30% y audio Bluetooth', 1, .3), ('Wi-Fi 60% y audio Bluetooth', 1, .6)):
        out[nom] = {'sin control (falsas)': prueba(r, None, bt, wifi, 40, 500), **{c: prueba(r, c, bt, wifi, 40) for c in CTRL}}
        print(f'{nom:30s}', out[nom])
    out['senal debil (10 dB), Wi-Fi 30%'] = {c: prueba(r, c, 0, .3, 10) for c in CTRL}
    print('senal debil (10 dB), Wi-Fi 30%', out['senal debil (10 dB), Wi-Fi 30%'])
    json.dump(out, open('resultados_radio_control.json', 'w'), indent=1, ensure_ascii=False)
