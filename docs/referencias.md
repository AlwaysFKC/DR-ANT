# Referencias

Columna "leído": **R** resumen o fragmento visto, **N** no leído. A 2026-12 ninguna se ha leído completa. T1.1 es leerlas antes de escribir la propuesta. Las referencias de arXiv con identificador 26xx son recientes y hay que confirmar si ya tienen versión publicada.

## Aplicación: drones sin enlace de radio

| Fuente | Qué respalda | Leído |
|---|---|---|
| [Counter-UAS Radar Detection, drone-warfare.com](https://drone-warfare.com/counter-uas/radar-detection/) | Los drones FPV con fibra óptica no emiten radio y eluden la alerta por RF | R |
| [Skylark Labs, VIPER-S FIBER](https://skylarklabs.ai/use-cases/viper-fiber-drad-kepler.html) | Los detectores basados en RF no ven drones guiados por fibra | R |
| [Fiber optic drone, Wikipedia](https://en.wikipedia.org/wiki/Fiber_optic_drone) | Descripción general. Usar solo como punto de partida | R |
| [Airsight, anti-drone radar](https://www.airsight.com/blog/anti-drone-radar-non-emitting-drones) | Drones sin firma de radio no se pueden oír ni interferir | R |

Son fuentes comerciales y de divulgación. En la propuesta conviene citar además artículos revisados por pares.

## Micro-Doppler de hélices y detección pasiva

| Fuente | Qué respalda | Leído |
|---|---|---|
| [Modelado de la firma micro-Doppler de hélices de dron en ISAC distribuido (arXiv 2401.14287)](https://arxiv.org/abs/2401.14287) | Modelo matemático de la firma de hélices validado con medidas | R |
| [Micro-Doppler multi-hélice en ISAC distribuido (arXiv 2504.05168)](https://arxiv.org/pdf/2504.05168) | Efecto micro-Doppler biestático con OFDM | R |
| [DroSonic, Micro-Doppler: telling drones from birds](https://osint.drosonic.com/assessments/drone-micro-doppler-radar.html) | Ecos de pala 20 a 40 dB por debajo del cuerpo, hélices del orden de 100 vueltas por segundo (fuente comercial) | R |
| [Passive WiFi radar for ultralight aircraft and drones (academia.edu)](https://www.academia.edu/172344657/Detection_and_3D_localization_of_ultralight_aircrafts_and_drones_with_a_WiFi_based_Passive_Radar) | Hay radares pasivos de Wi-Fi contra drones | N (solo título) |
| [ajisrawi/passive-radar-counter-drone](https://github.com/ajisrawi/passive-radar-counter-drone) | Radar pasivo con TV digital y 4G/5G contra drones | R |

## Antenas reconfigurables y ESPAR

| Fuente | Qué respalda | Leído |
|---|---|---|
| [ESPAR en la asamblea URSI 2005](https://www.ursi.org/proceedings/procGA05/pdf/C02.1(01431).pdf) | Definición de ESPAR: un elemento activo y parásitos con cargas reactivas | R |
| [λ/16 ESPAR con conmutadores RF analógicos (ISAP 2016)](https://www.ieice.org/cs/isap/ISAP_Archives/2016/pdf/POS2-65.pdf) | ESPAR con conmutadores analógicos en vez de varactores | R |
| [ESPAR a 2.4 GHz (ISAP 2016, POS1-62)](https://www.ieice.org/~isap/ISAP_Archives/2016/pdf/POS1-62.pdf) | Realización a 2.4 GHz y ganancia medida de 3.75 dBi | R |
| [Adaptive beamforming of ESPAR based on stochastic approximation](https://www.researchgate.net/publication/3937195_Adaptive_beamforming_of_ESPAR_antenna_based_on_stochastic_approximation_theory) | Haz y nulos con control adaptativo de reactancias y una sola salida | R |
| [Steerable antenna using downhill simplex](https://www.jpier.org/ac_api/download.php?id=11042712) | Algoritmo de búsqueda para dirigir el haz y anular un interferente | R |
| [Pattern-reconfigurable antenna with five switchable beams](https://scispace.com/pdf/pattern-reconfigurable-antenna-with-five-switchable-beams-in-2p96gwh2jp.pdf) | Ejemplo de referencia de antena de patrón conmutable | R |
| Balanis, *Antenna Theory*, capítulo de impedancia mutua (método de la fem inducida) | Fórmulas usadas en `sim/espar_model.py` | N (de memoria, verificar) |

## Wi-Fi sensing con antenas reconfigurables

| Fuente | Qué respalda | Leído |
|---|---|---|
| [Wireless LAN sensing with smart antennas (arXiv 2205.00973)](https://arxiv.org/abs/2205.00973) | Detección de movimiento con Wi-Fi sin modificar y antenas de patrón reconfigurable. **Antecedente directo** | R |
| [Wi-Fi people counting with beam-steerable antennas (arXiv 2606.23710)](https://arxiv.org/abs/2606.23710v1) | Conteo de personas con antenas dirigibles y Wi-Fi sin modificar | R |
| [Beam-switched sparse circular array for passive Wi-Fi sensing (arXiv 2611.02378)](https://arxiv.org/abs/2611.02378) | Matriz circular conmutada para AoA en sensing pasivo (enviado a EuCAP 2027) | R |

## CSI en ESP32

| Fuente | Qué respalda | Leído |
|---|---|---|
| [ESP32-CSI-Tool](https://github.com/bachejames/ESP32-CSI-Tool) | Hay modo pasivo de captura de CSI | R |
| [esp-csi (Espressif)](https://github.com/espressif/esp-csi) | Soporte oficial. Verificar S3 y tasas | N |
| [non-magical-csi](https://github.com/Retr0Kr0dy/non-magical-csi) | Nota práctica: tasas bajas para no agotar el límite de tramas del punto de acceso | R |

## Cálculos propios

- `sim/espar_model.py`: modelo de primer orden. Resultados en `sim/out/`. Limitaciones en `design.md` §4.3.
