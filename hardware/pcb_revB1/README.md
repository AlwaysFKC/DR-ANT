# Placa de la antena, rev. B1 (KiCad 10)

**Diseño preliminar: simulado, no fabricado ni medido. No pedir todavía.** Dos capas, FR4 de 0.8 mm. ERC: 0 avisos. DRC con comparación contra el esquema: 0 avisos y 0 conexiones pendientes. `revisa_placa.py`: todo bien (31 dic 2026).

## Qué cambia frente a la rev. B

**Solo el largo de las siete varillas: de 12.8 a 12.0 mm.** Las pistas, vías, tierras y componentes son los mismos. La rev. B fue un paso intermedio y no está en el repo. La propuesta describe el modelo anterior (12.8 mm, 2.2 nH y 1.0 pF) y cita esta simulación aparte.

El cambio sale de simular la placa completa con openEMS (`sim/onda_completa_revB`). A 5.5 GHz, con 1.8 nH y 0.7 pF:

| Varillas | Estados bajo -6 dB (de 4096) | Bajo -10 dB | Haz más débil | Diferencia a 90° | Diferencia a 180° |
|---|---|---|---|---|---|
| 12.8 mm (rev. B) | 1560 | 0 | 4.2 dBi | 16.4 dB | 13.6 dB |
| **12.0 mm, malla media** | **4082** | **653** | **5.0 dBi** | **14.5 dB** | **11.0 dB** |
| 12.0 mm, malla fina | 4052 | 446 | 4.9 dBi | 14.5 dB | 10.8 dB |

A cambio de más estados útiles y más ganancia, el rechazo a los lados y hacia atrás baja unos 2 a 3 dB. También se probaron 1.3 y 1.8 mm de holgura entre la varilla y la tierra: 1.3 mm empata con 1.5 mm y 1.8 mm es peor, así que se conserva 1.5 mm.

**Límite:** la antena está ajustada a 5.5 GHz. A 5.18 GHz quedan 288 estados bajo -6 dB y a 5.825 GHz, 1348 (malla fina).

## Antes de pedirla

1. Elegir el SMA y su unión con la varilla central. Se simuló un SMA genérico; la huella es la Amphenol 132134.
2. Medir un interruptor suelto. El modelo usa valores típicos de la hoja de datos.
3. Confirmar con el proveedor los códigos de L y C, y la permitividad del FR4 (se supuso 4.4).
4. Las varillas deben sobresalir 12.0 mm sobre el cobre de arriba; al cortarlas hay que sumar lo que entra en la placa. Un error de ±0.3 mm deja al menos 3935 estados y 4.6 dBi a 5.5 GHz. Usar una guía para soldarlas derechas.
5. Cambiar el orden de los bits en `ant_ctrl.c` y `dr_ant/antenna.py`: `<< (4*k + 1)`.
6. Que alguien con experiencia en RF revise la placa.
7. Con la primera placa, medir la reflexión con el VNA y ajustar el largo de las varillas o C22.

## Repetir

```powershell
$k='C:\Program Files\KiCad\10.0\bin'
python -m ziglang cc -O2 -shared -o trazador.dll trazador.c
& "$k\python.exe" genera_placa.py        # cerca de 1 min
& "$k\python.exe" genera_esquema.py
& "$k\kicad-cli.exe" sch erc --severity-all DR-ANT_antenna.kicad_sch
& "$k\kicad-cli.exe" pcb drc --schematic-parity --severity-all DR-ANT_antenna.kicad_pcb
& "$k\python.exe" revisa_placa.py
```

`trazador` puede avisar «en conflicto» (-500): son los tramos junto a las patas de 0.4 mm del interruptor. El DRC confirma que cumplen el mínimo de 0.127 mm.
