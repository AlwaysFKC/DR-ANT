# Onda completa de la placa (openEMS)

Simula la antena con las tierras, vías, varillas, faldón y contactos reales de la placa de KiCad, y calcula sus 4096 estados. Resultado: `hardware/pcb_revB1`, con varillas de 12.0 mm. **Todo es simulación; no hay mediciones.**

## Resultados a 5.5 GHz

Bobina, condensador y holgura: 1.8 nH, 0.7 pF y 1.5 mm, salvo donde se indica.

| Caso | Bajo -6 dB (de 4096) | Bajo -10 dB | Haz más débil (dBi) | Diferencia a 90° / 180° (dB) |
|---|---|---|---|---|
| 12.8 mm (rev. B) | 1560 | 0 | 4.2 | 16.4 / 13.6 |
| 12.8 mm, 2.2 nH y 1.0 pF | 703 | 0 | 3.2 | 13.8 / 15.3 |
| 12.4 mm | 3636 | 290 | 4.9 | 15.9 / 14.1 |
| **12.0 mm (rev. B1)** | **4082** | **653** | **5.0** | **14.5 / 11.0** |
| 12.0 mm, malla fina | 4052 | 446 | 4.9 | 14.5 / 10.8 |
| 11.7 mm (error de -0.3 mm) | 4043 | 214 | 4.6 | 13.5 / 8.8 |
| 12.3 mm (error de +0.3 mm) | 3935 | 467 | 5.0 | 15.3 / 14.0 |
| 12.0 mm, permitividad 4.1 | 4058 | 521 | 5.0 | 13.6 / 11.1 |
| 12.0 mm, permitividad 4.7 | 4088 | 830 | 5.0 | 14.2 / 12.7 |
| 12.0 mm, holgura de 1.3 mm | 4076 | 623 | 5.1 | 14.1 / 12.9 |
| 12.0 mm, holgura de 1.8 mm | 4094 | 710 | 4.6 | 11.7 / 11.8 |

El haz más débil es la menor ganancia realizada entre 12 direcciones del horizonte, eligiendo en cada una el mejor estado bajo -6 dB. Las diferencias son medianas de esas 12 direcciones.

Al variar de uno en uno la bobina (±0.1 nH), el condensador (±0.1 pF), el interruptor (±20 %) y la unión de modelos, el peor caso en malla fina es 3840 estados y 4.6 dBi. No se probaron varios errores a la vez.

**Fuera de 5.5 GHz se degrada.** En malla fina, a 5.18 GHz quedan 288 estados y 2.3 dBi; a 5.825 GHz, 1348 y 3.9 dBi. Los tres puntos están en `resultados/tolerancias.txt`.

## Cómo se comprobó

- Las seis varillas dan lo mismo al girar 60°: diferencia de 0.008 en el parámetro S.
- La antena y el circuito de un brazo se simulan aparte y se unen. Frente a una simulación conjunta de un brazo con una varilla corta, la diferencia es 0.009, después de ajustar una inductancia de -0.292 nH que quedaba contada dos veces. Los 4096 estados salen de esa unión; no se simularon uno a uno.
- Reciprocidad y conservación de energía dentro de los límites de `ciclo.py`.
- La malla fina cambia 0.1 dBi y 30 estados.

## Qué se supuso

FR4 con permitividad 4.4 y pérdidas 0.02; SMA genérico; interruptor con valores típicos de la hoja de datos; sin plástico, cables ni la caja del equipo.

## Repetir

Requiere openEMS 0.37 en `C:\openEMS` con sus módulos de Python, NumPy, SciPy y KiCad 10. El ciclo necesita `trazador.dll` compilada en la carpeta de la placa (ver su README).

```powershell
python tolera.py                          # recalcula la tabla con lo ya simulado, segundos
python ciclo.py ..\..\hardware\pcb_revB1 trabajo --huecos 1.5 1.3 1.8 --varillas 12.0:12.0   # unos 15 min por caso
```

`ciclo.py` regenera la placa en una copia, corre ERC, DRC y `revisa_placa.py`, simula, compara y conserva la mejor. Solo cambia un diseño si mejora más que el error de la malla. La holgura y las cargas llegan a la placa; el largo de varilla solo a la simulación, y se escribe a mano en `netlist.py`.

En `resultados/`: `12.0_0` es la excitación por el SMA y `12.0_1` por la varilla 1; `f` es malla fina; `e4.1` y `e4.7`, otra permitividad; `b`, `c` y `v`, el brazo, su cierre y la comprobación de la unión.
