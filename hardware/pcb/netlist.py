"""Componentes y conexiones de la placa. Lo usan genera_esquema.py y genera_placa.py: una sola fuente para los dos.
Pines, tensiones y huella del BGSA143GL10: hoja de datos Infineon, rev. 2.2 (2025-04-22)."""
import json
from pathlib import Path

AQUI = Path(__file__).resolve().parent
# salida del registro que mueve CTL0, CTL1 y CTL2 de cada interruptor; la elige genera_placa.py para no cruzar pistas
SAL = json.loads((AQUI / 'salidas.json').read_text()) if (AQUI / 'salidas.json').exists() else {str(r): [0, 1, 2, 3, 4, 5] for r in range(3)}
QPIN = [15, 1, 2, 3, 4, 5, 6, 7]                                         # QA..QH del 74xx595


def componentes():
    c = []
    a = lambda ref, sim, val, fp, pin, mpn='', x=0, y=0, rot=0: c.append(dict(ref=ref, sim=sim, val=val, fp=fp, pin={str(k): v for k, v in pin.items()}, mpn=mpn, x=x, y=y, rot=rot))
    C4, L4 = 'Capacitor_SMD:C_0402_1005Metric', 'Inductor_SMD:L_0402_1005Metric'
    for k in range(6):
        x, y = 50 + 95 * (k % 3), 50 + 65 * (k // 3)
        n = k + 1
        a(f'U{n}', 'DRANT:BGSA143GL10', 'BGSA143GL10', 'DRANT:TSLP-10-2', {1: None, 2: 'GND', 3: f'P{n}_CTL2', 4: '+3V3', 5: f'P{n}_CTL1', 6: f'P{n}_CTL0', 7: 'GND', 8: f'P{n}_L', 9: f'P{n}_C', 10: f'P{n}_ROD'}, 'Infineon BGSA143GL10E6327XTSA1', x, y)
        a(f'A{n}', 'DRANT:Rod', 'Brass 0.9 x 12.8 mm', 'DRANT:Rod_0.9mm', {1: f'P{n}_ROD'}, 'Varilla de laton 0.9 mm', x - 28, y - 10.16)
        a(f'L{n}', 'Device:L', '2.2nH', L4, {1: f'P{n}_L', 2: 'GND'}, 'Murata LQW15AN2N2 (SRF >= 14 GHz)', x + 32, y - 2)
        a(f'C{n}', 'Device:C', '1.0pF', C4, {1: f'P{n}_C', 2: 'GND'}, 'Murata GJM1555C1H1R0 (C0G, alto Q)', x + 45, y - 2)
        a(f'C{n + 10}', 'Device:C', '100nF', C4, {1: '+3V3', 2: 'GND'}, 'X7R 16 V 0402', x - 30, y + 14)
    for r in range(3):
        p = {8: 'GND', 9: f'SER{r + 1}' if r < 2 else None, 10: '+2V5', 11: 'SCLK', 12: 'LATCH', 13: 'GND', 14: 'MOSI' if r == 0 else f'SER{r}', 16: '+2V5'}
        p.update({q: None for q in QPIN})
        for j, s in enumerate(SAL[str(r)]):
            p[QPIN[s]] = f'P{2 * r + 1 + j // 3}_CTL{j % 3}'
        a(f'U{r + 7}', '74xx:74HC595', '74LVC595APW', 'Package_SO:TSSOP-16_4.4x5mm_P0.65mm', p, 'Nexperia 74LVC595APW', 50 + 95 * r, 190)
        a(f'C{r + 17}', 'Device:C', '100nF', C4, {1: '+2V5', 2: 'GND'}, 'X7R 16 V 0402', 85 + 95 * r, 190)
    a('U10', 'Regulator_Linear:AP2127K-2.5', 'AP2127K-2.5', 'Package_TO_SOT_SMD:SOT-23-5', {1: '+3V3', 2: 'GND', 3: '+3V3', 4: None, 5: '+2V5'}, 'Diodes AP2127K-2.5TRG1', 150, 240)
    a('C20', 'Device:C', '1uF', C4, {1: '+3V3', 2: 'GND'}, 'X5R 10 V 0402', 125, 242)
    a('C21', 'Device:C', '1uF', C4, {1: '+2V5', 2: 'GND'}, 'X5R 10 V 0402', 175, 242)
    a('J2', 'Connector_Generic_MountingPin:Conn_01x06_MountingPin', 'ESP32-S3', 'Connector_JST:JST_SH_SM06B-SRSS-TB_1x06-1MP_P1.00mm_Horizontal',
      {1: '+3V3', 2: 'GND', 3: 'SCLK', 4: 'MOSI', 5: 'LATCH', 6: 'GND', 'MP': 'GND'}, 'JST SM06B-SRSS-TB', 60, 240)
    a('J1', 'Connector:Conn_Coaxial', 'SMA', 'Connector_Coaxial:SMA_Amphenol_132134_Vertical', {1: 'FEED', 2: 'GND'}, 'Amphenol 132134', 225, 240)
    a('A7', 'DRANT:Rod', 'Fed rod 0.9 x 12.8 mm', '', {1: 'FEED'}, 'Se suelda al pin del SMA', 255, 240)
    return c
