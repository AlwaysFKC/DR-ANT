# Referencias

Columna "leído" (estado al 2026-12-27):
- **C:** leído completo.
- **P:** leídas las secciones indicadas.
- **R:** solo resumen o fragmento (en general, por muro de pago).
- **D:** descargado y sin leer.

Los textos descargados están en `refs/raw/`, que es local y está fuera de git por derechos de autor. Se regeneran con `refs/tools/fetch.ps1` y `fetch2.ps1`. La síntesis está en `docs/fundamentos.md`.

## ESPAR y antenas de patrón reconfigurable

| Fuente | Qué respalda | Leído |
|---|---|---|
| C. Sun, A. Hirata, T. Ohira, N. C. Karmakar, "Fast beamforming of ESPAR antennas: theory and experiment," IEEE TAP 52(7), 2004 ([PDF NICT](https://www2.nict.go.jp/promotion/ktr/kiban/patent-article/article/self-controlled3.pdf)) | Teoría del vector de pesos equivalente, SPSA, prototipo a 2.484 GHz con nulo medido de ~19 dB y SINR de 13 a 15 dB | C (las ecuaciones se perdieron al extraer el PDF: se usó la forma de Taromaru 2005) |
| M. Taromaru, T. Ohira, "ESPAR antenna: principle, control theory and its applications," URSI GA 2005 ([PDF](https://www.ursi.org/proceedings/procGA05/pdf/C02.1(01431).pdf)) | w = 2z_s(Y⁻¹+X)⁻¹u₀, propiedades bilineales, PM/PPCC, dominio de reactancias, especificaciones RL > 6 dB y F/B > 10 dB | C |
| M. Rzymowski, K. Nyka, L. Kulas, "DoA estimation based on RSS using two-row ESPAR," Sensors 22:2034, 2022 ([MDPI](https://www.mdpi.com/1424-8220/22/5/2034)) | ESPAR de 2.44 GHz con SPDT NJG1681MD7 en FR4. ~8 dBi medidos, inclinación de 46° a 56°, HPBW de 88° a 100°, PPCC solo con RSSI | P (secciones 1 y 2; el detalle del algoritmo PPCC-MCP no) |
| J. Sun, Y. Ning, W. Jiang, "Influence of parasitic elements on ESPAR," URSI GA 2014 ([PDF](https://www.ursi.org/proceedings/procGA14/papers/ursi_paper2421.pdf)) | Un parásito abierto a λ/4 apenas influye | C |
| R. Schlub, J. Lu, T. Ohira, "Seven-element ground skirt monopole ESPAR…," IEEE TAP 51(11), 2003 | Faldón de tierra que baja el haz al horizonte, 7.3 dBi simulados | R (muro de pago; el resultado propio lo da `sim/espar_nec.py`) |
| λ/16 ESPAR con conmutadores analógicos y ESPAR a 2.4 GHz, ISAP 2016 ([POS2-65](https://www.ieice.org/cs/isap/ISAP_Archives/2016/pdf/POS2-65.pdf), [POS1-62](https://www.ieice.org/~isap/ISAP_Archives/2016/pdf/POS1-62.pdf)) | Conmutadores en vez de varactores; ganancias de 3.75 a 4.5 dBi | R (el servidor rechazó la descarga) |
| Downhill simplex para antena dirigible ([JPIER](https://www.jpier.org/ac_api/download.php?id=11042712)) | Búsqueda de reactancias para nulo | D |
| Infineon BGSA143GL10, hoja de datos v2.2 ([PDF](https://www.infineon.com/dgdl/Infineon-BGSA143GL10-DataSheet-v02_01-EN.pdf?fileId=5546d4626da6c043016dde5887c33cb9)) | R_ON 1.15 Ω, C_OFF 140 fF, tabla lógica de 3 GPIO, puertos apagados en derivación a tierra, IL de 0.5 dB a 2.4 GHz | P (características, RF, tabla lógica) |

## Wi-Fi sensing, multitrayecto y radar pasivo

| Fuente | Qué respalda | Leído |
|---|---|---|
| K. Niu, F. Zhang, J. Xiong, X. Li, E. Yi, D. Zhang, "Boosting fine-grained activity sensing by embracing wireless multipath effects," ACM CoNEXT 2018 ([PDF](http://www-public.imtbs-tsp.eu/~zhang_da/pub/conext.pdf)) | Modelo de vector estático y dinámico, capacidad de sensing, puntos ciegos, multitrayecto virtual. Límite con CFO en hardware comercial | C (salvo trabajos relacionados) |
| M. Santoboni, R. Bersan, S. Savazzi et al., "Wireless LAN sensing with smart antennas," EuCAP 2022 ([arXiv](https://arxiv.org/abs/2205.00973)) | Antecedente directo: antenas de patrón reconfigurable en un AP para detectar movimiento | C |
| R. Bersan et al., "WiFi-based people counting using beam-steerable antennas," UbiComp Companion 2025 ([arXiv](https://arxiv.org/abs/2606.23710)) | Dos patrones por división de tiempo mejoran ~10% el conteo; CSI a 4 Hz | C |
| M. Villano, F. Colone, P. Lombardo, "Antenna array for passive radar…," Int. J. Antennas Propag. 2013 ([PDF](https://elib.dlr.de/84092/1/920639.pdf)) | La señal directa se atenúa primero con la antena (F/B o nulo) y después con cancelación temporal | P (introducción, sección 4) |
| CIRSense, arXiv 2510.11374 | Efecto de la tasa de muestreo (100 a 500 Hz) en sensing con CSI | P (implementación y sección VII-A) |
| PowerSense, "Bistatic passive tracking via CSI power," arXiv 2511.22144 | Sensing solo con potencia del CSI; micro-Doppler con CSI a 1 kHz (LTE con SDR) | P (resumen e implementación) |
| Arreglo circular conmutado para sensing pasivo, arXiv 2611.02378 | Conmutación de haces para AoA en sensing pasivo | R |

## Micro-Doppler de hélices y drones

| Fuente | Qué respalda | Leído |
|---|---|---|
| H. C. Alves Costa et al., "Modelling micro-Doppler signature of drone propellers in distributed ISAC," arXiv 2401.14287, 2024 | Modelo biestático de pala. Líneas a N·f_rot, extensión 2v·cos(β/2)/λ, hélice de carbono medida a 1500 rpm | C |
| J. Yan et al., "Exploring radar micro-Doppler signatures for recognition of drone types," Drones 7:280, 2023 | Las palas de sustentación dan micro-Doppler más fuerte; *blade flash* | P (secciones 1 a 3) |
| Micro-Doppler multi-hélice en ISAC distribuido, arXiv 2504.05168 | Extensión multirrotor | D |
| DroSonic, "Micro-Doppler: telling drones from birds" | Ecos de pala 20 a 40 dB por debajo del cuerpo (divulgación) | R |

## Aplicación: drones sin enlace RF

| Fuente | Qué respalda | Leído |
|---|---|---|
| Unmanned Systems Technology, "The growing challenge of fiber-optic drones in modern C-UAS operations," 2026 | Los drones de fibra eluden los detectores RF | R |
| drone-warfare.com, "Counter-UAS radar detection"; Airsight; Skylark Labs | Lo mismo, fuentes comerciales | R |

## ESP32 (documentación y práctica)

| Fuente | Qué respalda | Leído |
|---|---|---|
| ESP-IDF v5.5.4, guía Wi-Fi ESP32-S3: secciones *Sniffer*, *CSI*, *CSI configure* | Formato del CSI, `first_word_invalid`, tramas entregadas en modo promiscuo, `WIFI_MODE_NULL` | C (esas secciones) |
| ESP-IDF, guía PHY, *Multiple antennas* | Hasta 16 antenas con 4 GPIO, solo 2 habilitadas, AUTO no recomendado | C |
| [espressif/esp-csi](https://github.com/espressif/esp-csi) y su ejemplo *get-started* | Los métodos oficiales transmiten (ping, ESP-NOW): prohibidos aquí. Formato de salida | C |
| [esp_csi_gain_ctrl](https://components.espressif.com/components/espressif/esp_csi_gain_ctrl) | Compensación y fijación de AGC y FFT gain | C |
| [14sea/esp32-wifi-sensing](https://github.com/14sea/esp32-wifi-sensing) | 16 lecciones prácticas, ~98 Hz con un TX de 100 Hz, ruido de USB 3.0 | C |

## Concurso

| Fuente | Leído |
|---|---|
| [Bases 2027](https://ieeeaps.org/education/2027-ieee-ap-s-student-design-contest) (entrega por Wizehive; consultas con el asunto "2027 IEEE AP-S Design Contest TeamName") | C |
| [Ganadores 2015 a 2026](https://ieeeaps.org/awards/ap-s-student-awards/ap-s-student-design-contest-winners) | C |
| [Bases 2026](https://2026.apsursi.org/sdc.php) (comparación: estipendio de US$6,000 frente a US$10,000 en 2027) | C |

## Citadas en la propuesta v1.0

- [1] UNMAS Colombia, "Flash Update: Uncrewed Aircraft System (UAS) Attacks carrying Explosive Ordnance in Colombia, 2026", 1 ene–30 nov 2026: 376 incidentes, 497 víctimas, 5 drones guiados por fibra.
- [2] T. Martelli et al., "Detection and 3D localization of ultralight aircrafts and drones with a WiFi-based passive radar", Int. Conf. Radar Systems, 2017.
- [3] C. Sun et al., IEEE TAP 52(7), 2004. [4] R. Schlub, J. Lu y T. Ohira, IEEE TAP 51(11), 2003.
- Interruptor: hoja de datos Infineon BGSA143GL10, rev. 2.2 (2025-04-22). A 5–6 GHz: 2.05 dB de inserción típica (3.2 máx.) y 7.3 dB de retorno.

## Cálculos propios

- `sim/espar_model.py`: modelo analítico de primer orden (tierra infinita), solo para orientarse.
- `sim/espar_nec.py`, `sim/espar_design.py`: NEC-2 con tierra finita, faldón y conmutador real. Diseño, libro de códigos, `sim/out/espar_design.json`.
- `sim/isac_scene.py`: escena, frente de Pareto y detección del rotor. `sim/out/isac_scene.json`.


## Remote ID (caso de dron con RF, 2026-12-28)

Estado: solo páginas de resumen consultadas (no leídas a fondo); no se citan en la propuesta.

- MLIT Japón, portal de UAS: registro y Remote ID para drones de 100 g o más. https://www.mlit.go.jp/koku/info/en/
- MLIT, DIPS: el receptor debe soportar Bluetooth 5 LE Long Range, Wi-Fi NAN o Wi-Fi Beacon. https://www.dips-reg.mlit.go.jp/app/page/manual_5_1_en.html
- Receptor Remote ID para ESP32-S3 (código abierto, no revisado): https://github.com/andylee77/RID_Scanner
