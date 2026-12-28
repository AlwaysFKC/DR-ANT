# Convergencia de malla de openEMS (monopolo central solo)

Generado por `sim/ems/convergence.py`. Un monopolo de 28.8 mm sobre el disco de Ø122.8 mm con FR4 y faldón, puerto de 50 Ω en la base; resultados a 2.442 GHz.

| Celda en la antena (mm) | Celdas | Tiempo (s) | Zin (Ω) | \|S11\| (dB) | Dmax (dBi) | Cambio de Zin frente a la malla anterior |
|---|---|---|---|---|---|---|
| 3.0 | 368,219 | 207 | 54.2 +28.2j | -11.6 | 1.54 | - |
| 2.0 | 714,070 | 527 | 51.3 +25.0j | -12.4 | 1.58 | 7.1% |
| 1.5 | 1,171,280 | 498 | 50.1 +23.5j | -12.8 | 1.64 | 3.3% |

Criterio: Zin estable al 5% entre las dos mallas más finas: **cumplido** (cambio de 3.3%).

Lectura: si el criterio no se cumple, la malla de las corridas de la ESPAR (2.0 mm) no basta para afirmar cifras con más de unos pocos dB de exactitud. Usar 1.5 mm (unas 1.2 M celdas, alrededor de 15 min por corrida en este PC) o mantener los resultados como cota aproximada.
