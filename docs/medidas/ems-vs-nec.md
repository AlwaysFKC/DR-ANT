# Full-wave (openEMS) frente a NEC-2

Generado por `sim/ems/post_ems.py`. Mismos estados de antena y mismo modelo del conmutador; cambia el solver.

| Magnitud | NEC-2 | openEMS |
|---|---|---|
| States with RL > 6 dB on channels 1, 7, 13 | 789 | 523 |
| Beam gain range (dBi) | 5.3 to 5.7 | 4.2 to 5.7 |
| All-off horizon gain (dBi) | 0.7 | 0.4 |
| All-off Zin (ohm) | 24 +24j | 21 +30j |
| Median beam-null contrast, 60 deg apart (dB) | 13.9 | 11.2 |
| Median beam-null contrast, 90 deg apart (dB) | 18.2 | 14.2 |
| Median beam-null contrast, 120 deg apart (dB) | 17.7 | 15.2 |
| Median beam-null contrast, 150 deg apart (dB) | 17.6 | 16.0 |
| Median beam-null contrast, 180 deg apart (dB) | 16.9 | 15.8 |

## Calidad de la corrida

```json
{
 "freq_ghz": [
  2.412,
  2.442,
  2.472
 ],
 "cells": [
  815850,
  815850
 ],
 "run_seconds": [
  408.2808699607849,
  266.77576446533203
 ],
 "reciprocity_max_abs_S_minus_ST": [
  0.1036752605286242,
  0.10091022010943489,
  0.09802086835437646
 ],
 "max_singular_value": [
  1.087426567788201,
  1.078760910789822,
  1.0708372583546792
 ],
 "port0_power_budget": [
  {
   "absorbed_fraction": 0.27239546789436675,
   "radiated_fraction": 0.27028165951440003,
   "dielectric_loss_fraction": 0.0021138083799667196
  },
  {
   "absorbed_fraction": 0.26338735093036636,
   "radiated_fraction": 0.261662115587998,
   "dielectric_loss_fraction": 0.0017252353423683475
  },
  {
   "absorbed_fraction": 0.2539761689129081,
   "radiated_fraction": 0.253383152862389,
   "dielectric_loss_fraction": 0.0005930160505190907
  }
 ]
}
```

Lectura:
- `port0_power_budget`: la potencia radiada que sale de integrar el campo lejano coincide con la absorbida que sale de la matriz S (diferencia = pérdida en el FR4, menos de 1%). Es la comprobación de que campos y parámetros S son coherentes entre sí.
- `reciprocity_max_abs_S_minus_ST` (≈ 0.10) y `max_singular_value` (≈ 1.08) **no** son pequeños y **no mejoran** al refinar la malla (2 mm → 1.5 mm). La causa más probable es que la rejilla cartesiana no respeta la simetría de 60° del anillo: la matriz S se reconstruye a partir de solo 2 excitaciones por esa simetría, y la discretización la rompe en un ~10%. Por eso las cifras de onda completa se usan como cota aproximada (unos pocos dB) y no como exactas.
- Mejora posible: simular las 7 excitaciones (7 corridas) y promediar S y los campos, o orientar la malla con rejilla cilíndrica.
