# Full-wave (openEMS) frente a NEC-2

Generado por `sim/ems/post_ems.py`. Mismos estados de antena y mismo modelo del conmutador; cambia el solver.

| Magnitud | NEC-2 | openEMS |
|---|---|---|
| States with RL > 6 dB on channels 1, 7, 13 | 789 | 504 |
| Beam gain range (dBi) | 5.3 to 5.7 | 4.1 to 5.2 |
| All-off horizon gain (dBi) | 0.7 | -0.0 |
| All-off Zin (ohm) | 24 +24j | 20 +29j |
| Median beam-null contrast, 60 deg apart (dB) | 13.9 | 13.4 |
| Median beam-null contrast, 90 deg apart (dB) | 18.2 | 16.1 |
| Median beam-null contrast, 120 deg apart (dB) | 17.7 | 16.6 |
| Median beam-null contrast, 150 deg apart (dB) | 17.6 | 16.1 |
| Median beam-null contrast, 180 deg apart (dB) | 16.9 | 17.5 |

## Calidad de la corrida

```json
{
 "freq_ghz": [
  2.412,
  2.442,
  2.472
 ],
 "cells": [
  1210320,
  1210320
 ],
 "run_seconds": [
  738.2093713283539,
  850.0147597789764
 ],
 "reciprocity_max_abs_S_minus_ST": [
  0.11176149392116773,
  0.0989605843812871,
  0.0958183550245326
 ],
 "max_singular_value": [
  1.0882797040206613,
  1.0779326076043596,
  1.0705575781958376
 ],
 "port0_power_budget": [
  {
   "absorbed_fraction": 0.25862778286861954,
   "radiated_fraction": 0.24802219259462094,
   "dielectric_loss_fraction": 0.0106055902739986
  },
  {
   "absorbed_fraction": 0.2629047112033396,
   "radiated_fraction": 0.25980803719601475,
   "dielectric_loss_fraction": 0.003096674007324829
  },
  {
   "absorbed_fraction": 0.25621884408060047,
   "radiated_fraction": 0.25382217758604175,
   "dielectric_loss_fraction": 0.002396666494558719
  }
 ]
}
```

Lectura:
- `port0_power_budget`: la potencia radiada que sale de integrar el campo lejano coincide con la absorbida que sale de la matriz S (diferencia = pérdida en el FR4, menos de 1%). Es la comprobación de que campos y parámetros S son coherentes entre sí.
- `reciprocity_max_abs_S_minus_ST` (≈ 0.10) y `max_singular_value` (≈ 1.08) **no** son pequeños y **no mejoran** al refinar la malla (2 mm → 1.5 mm). La causa más probable es que la rejilla cartesiana no respeta la simetría de 60° del anillo: la matriz S se reconstruye a partir de solo 2 excitaciones por esa simetría, y la discretización la rompe en un ~10%. Por eso las cifras de onda completa se usan como cota aproximada (unos pocos dB) y no como exactas.
- Mejora posible: simular las 7 excitaciones (7 corridas) y promediar S y los campos, o orientar la malla con rejilla cilíndrica.
