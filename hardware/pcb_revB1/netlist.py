"""Componentes y conexiones de la placa. Rev. B1. Lo usan genera_esquema.py y genera_placa.py: una sola fuente para los dos.
Pines, tensiones y huella del BGSA143GL10: hoja de datos Infineon, rev. 2.2 (2025-04-22)."""
import json
from pathlib import Path

AQUI = Path(__file__).resolve().parent
# salida del registro que mueve CTL0, CTL1 y CTL2 de cada interruptor; la elige genera_placa.py para no cruzar pistas
SAL = json.loads((AQUI / 'salidas.json').read_text()) if (AQUI / 'salidas.json').exists() else {str(r): [0, 1, 2, 3, 4, 5] for r in range(3)}
QPIN = [15, 1, 2, 3, 4, 5, 6, 7]                                         # QA..QH del 74xx595


LNH, CPF = 1.8, 0.7                                                       # bobina (nH) y condensador (pF) de cada varilla: los ajusta sim/onda_completa
MPN_L = f'Murata LQW15AN{str(LNH).replace(".", "N")} (provisional)'
MPN_C = f'Murata GJM1555C1H{f"R{round(CPF * 10)}0" if CPF < 1 else str(CPF).replace(".", "R")} (provisional)'

def componentes():
    c = []
    a = lambda ref, sim, val, fp, pin, mpn='', x=0, y=0, rot=0: c.append(dict(ref=ref, sim=sim, val=val, fp=fp, pin={str(k): v for k, v in pin.items()}, mpn=mpn, x=x, y=y, rot=rot))
    R4, C6 = 'Resistor_SMD:R_0402_1005Metric', 'Capacitor_SMD:C_0603_1608Metric'
    res = lambda n, v, p, q, x, y: a(f'R{n}', 'Device:R', v, R4, {1: p, 2: q}, f'{v} 1% 0402', x, y)
    C4, L4 = 'Capacitor_SMD:C_0402_1005Metric', 'Inductor_SMD:L_0402_1005Metric'
    for k in range(6):
        x, y = 85 + 125 * (k % 3), 50 + 75 * (k // 3)
        n = k + 1
        a(f'U{n}', 'DRANT:BGSA143GL10', 'BGSA143GL10', 'DRANT:TSLP-10-2', {1: None, 2: 'GND', 3: f'P{n}_SW2', 4: f'P{n}_VDD', 5: f'P{n}_SW1', 6: f'P{n}_SW0', 7: 'GND', 8: f'P{n}_L', 9: f'P{n}_C', 10: f'P{n}_ROD'}, 'Infineon BGSA143GL10E6327XTSA1', x, y)
        a(f'A{n}', 'DRANT:Rod', 'Brass 0.9 x 12.0 mm', 'DRANT:Rod_0.9mm', {1: f'P{n}_ROD'}, 'Varilla de laton 0.9 mm', x - 28, y - 10.16)
        a(f'L{n}', 'Device:L', f'{LNH}nH', L4, {1: f'P{n}_L', 2: 'GND'}, MPN_L, x + 32, y - 2)
        a(f'C{n}', 'Device:C', f'{CPF}pF', C4, {1: f'P{n}_C', 2: 'GND'}, MPN_C, x + 45, y - 2)
        a(f'C{n + 10}', 'Device:C', '100nF', C4, {1: f'P{n}_VDD', 2: 'GND'}, 'X7R 16 V 0402', x - 36, y + 18)
        for j in range(3):
            res(3 * k + j + 1, '1k', f'P{n}_SW{j}', f'P{n}_CTL{j}', x - 14 + 18 * j, y + 36)
        res(19 + k, '100', '+3V3', f'P{n}_VDD', x - 54, y + 18)
    for r in range(3):
        p = {8: 'GND', 9: f'SER{r + 1}_Q' if r < 2 else None, 10: '+2V5', 11: 'SCLK', 12: 'LATCH', 13: 'GND', 14: 'MOSI' if r == 0 else f'SER{r}', 16: '+2V5'}
        p.update({q: None for q in QPIN})
        for j, s in enumerate(SAL[str(r)]):
            p[QPIN[s]] = f'P{2 * r + 1 + j // 3}_CTL{j % 3}'
        a(f'U{r + 7}', '74xx:74HC595', '74LVC595APW', 'Package_SO:TSSOP-16_4.4x5mm_P0.65mm', p, 'Nexperia 74LVC595APW', 75 + 105 * r, 222)
        a(f'C{r + 17}', 'Device:C', '100nF', C4, {1: '+2V5', 2: 'GND'}, 'X7R 16 V 0402', 112 + 105 * r, 222)
    for r in range(2):
        res(31 + r, '470', f'SER{r + 1}_Q', f'SER{r + 1}', 128 + 105 * r, 222)
    for i, m in enumerate(('SCLK', 'MOSI', 'LATCH')):
        res(25 + i, '100', m + '_IN', m, 395 + 24 * i, 235)
        res(28 + i, '100k', m + '_IN', 'GND', 395 + 24 * i, 268)
        a(f'TP{i + 1}', 'Connector:TestPoint', m, 'TestPoint:TestPoint_Pad_D1.0mm', {1: m}, '', 395 + 24 * i, 205)
    for i, m in enumerate(('+3V3', '+2V5', 'GND')):
        a(f'TP{i + 4}', 'Connector:TestPoint', m, 'TestPoint:TestPoint_Pad_D1.0mm', {1: m}, '', 467 + 24 * i, 205)
    a('D1', 'Diode:BAT54J', 'BAT54J', 'Diode_SMD:D_SOD-323F', {1: '+3V3', 2: '+2V5'}, 'Nexperia BAT54J', 480, 240)
    a('C22', 'Device:C', 'DNP', C4, {1: 'FEED', 2: 'GND'}, 'Ajuste de la entrada, sin montar', 375, 290)
    a('C23', 'Device:C', '10uF', C6, {1: '+3V3', 2: 'GND'}, 'X5R 10 V 0603', 112, 292)
    a('C24', 'Device:C', '100nF', C4, {1: '+3V3', 2: 'GND'}, 'X7R 16 V 0402', 128, 292)
    a('U10', 'Regulator_Linear:AP2127K-2.5', 'AP2127K-2.5', 'Package_TO_SOT_SMD:SOT-23-5', {1: '+3V3', 2: 'GND', 3: '+3V3', 4: None, 5: '+2V5'}, 'Diodes AP2127K-2.5TRG1', 195, 290)
    a('C20', 'Device:C', '2.2uF', C6, {1: '+3V3', 2: 'GND'}, 'X5R 10 V 0603', 165, 292)
    a('C21', 'Device:C', '2.2uF', C6, {1: '+2V5', 2: 'GND'}, 'X5R 10 V 0603', 225, 292)
    a('J2', 'Connector_Generic_MountingPin:Conn_01x06_MountingPin', 'ESP32-S3', 'Connector_JST:JST_SH_BM06B-SRSS-TB_1x06-1MP_P1.00mm_Vertical',
      {1: '+3V3', 2: 'GND', 3: 'SCLK_IN', 4: 'MOSI_IN', 5: 'LATCH_IN', 6: 'GND', 'MP': 'GND'}, 'JST BM06B-SRSS-TB', 75, 290)
    a('J1', 'Connector:Conn_Coaxial', 'SMA', 'Connector_Coaxial:SMA_Amphenol_132134_Vertical', {1: 'FEED', 2: 'GND'}, 'Amphenol 132134', 290, 290)
    a('A7', 'DRANT:Rod', 'Fed rod 0.9 x 12.0 mm', '', {1: 'FEED'}, 'Se suelda al pin del SMA', 330, 290)
    return c
