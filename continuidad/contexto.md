# Contexto completo del proyecto DR-ANT

> **Aviso (30 dic 2026):** este documento describe la versión anterior a 2.4 GHz. Lo vigente es `spec/design.md` v1.0 (5.5 GHz); si algo no coincide, manda ese archivo. La propuesta y el diseño anteriores están en `archivo/v0.2_2.4GHz/`.

Fecha de corte: **2026-12-27**. Este documento basta para retomar el trabajo sin la conversación original. Explica qué es el proyecto, por qué se tomaron las decisiones, qué existe ya (archivos, cifras, herramientas), qué falta y qué trampas hay. El plan detallado está en `continuidad/plan-de-trabajo.md`. Los prompts para seguir trabajando con un asistente de IA están en `continuidad/prompts.md`.

---

## 1. El concurso

**2027 IEEE AP-S Student Design Contest: "Reconfigurable Receiving Antennas for Integrated Sensing and Communications (ISAC)".** Bases: https://ieeeaps.org/education/2027-ieee-ap-s-student-design-contest

Hay que diseñar una antena **receptora** reconfigurable con dos modos que cambian dinámicamente. Usa como fuentes transmisores comerciales **sin modificar** (routers Wi-Fi, balizas BLE, celular en hotspot):

- **Sensing:** las señales ambientales son "iluminadores de oportunidad". La antena optimiza sus características para detectar o seguir cambios del entorno, como movimiento humano o posición de objetos.
- **Comunicación:** enlace robusto con un TX comercial dado. Haz principal hacia ese TX y nulos (o desadaptación de polarización) hacia los interferentes.
- Puede mostrarse la operación simultánea.

**Reglas duras:**
- El hardware del equipo **solo recibe**. En Japón, todo TX debe estar certificado allí.
- Métricas en tiempo real, con visualización fácil.
- Montaje comprensible para no especialistas y reproducible en un aula.
- Teoría explicada para no ingenieros e instrucciones paso a paso.
- Costo total de producción **< US$1,500**. El software comercial que no sea de la universidad cuenta en el costo.
- Equipo de 2 a 5 estudiantes, ≥ 50% de pregrado a fin de mayo de 2027. Un mentor **miembro de IEEE AP-S**. Nadie puede estar en dos equipos.

**Criterios, con el mismo peso:**
1. Creatividad y justificación del diseño y su aplicación.
2. Capacidad de mostrar la reconfigurabilidad y los dos modos.
3. Calidad del montaje experimental y de los resultados.
4. Valor educativo y claridad de las instrucciones.

**Fechas:**

| Fecha | Qué |
|---|---|
| **2026-12-31 23:59 GMT-10** (= 2027-01-01 04:59 en Colombia) | Propuesta PDF de ≤ 4 págs en Times New Roman 12: montaje y magnitudes, antena, BOM. Va con la **carta del mentor** (número AP-S, acepta supervisar, adelanta costos, verifica que son estudiantes). La sube un estudiante en https://ieeeaps.wizehive.app/program/ieee-aps-sdc/info |
| 2027-01-22 | Se eligen 6 semifinalistas, que reciben US$1,500 para construir |
| 2027-05-24 | Video ≤ 10 min, instrucciones ≤ 5 págs (PDF ≤ 5 MB), reporte ≤ 5 págs en formato IEEE TAP de dos columnas (capacidades ISAC, teoría simple, partes y costos con proveedores, fotos, simulación y medición, biografías ≤ 100 palabras con foto) |
| 2027-06-20 a 25 | Simposio en Kioto. Estipendio de hasta US$10,000 para dos representantes (al menos uno de pregrado) |

Consultas: correo al comité con el asunto `2027 IEEE AP-S Design Contest DR-ANT`.

**Lo que ya ganó antes** (fuente: https://ieeeaps.org/awards/ap-s-student-awards/ap-s-student-design-contest-winners):
- 2026: niños olvidados en autos (1.º).
- 2025: dos sistemas de seguimiento de haz (1.º UC3M, 2.º ECHO de la Universidad Nacional de Colombia).
- 2020: detección de drones con radar activo (2.º, Michigan State).
- 2019: sistemas DIY de medición de antenas.

Conclusión: apuntar un haz ya no diferencia. La diferencia está en la parte ISAC y en la aplicación.

## 2. Equipo y personas

- **Martin Acevedo**, estudiante de pregrado. Dueño de esta carpeta. Git: `martinacevedo0811@outlook.es`. Habla español.
- **Compañero**, estudiante de pregrado. Su nombre todavía no está en `proposal/team.json`. Fue quien propuso la idea del dron.
- **Mentor:** un docente ya asignado. **Falta confirmar** que sea miembro de AP-S y obtener su número.
- Universidad: sin dato todavía. No tiene licencias de CST ni HFSS.

Reparto propuesto (sin confirmar): **M** = antena y RF (NEC, openEMS, KiCad, mediciones); **P** = receptor y aplicación (firmware ESP32, procesado, panel, banco del rotor).

## 3. De la idea original al diseño actual

**Idea original del compañero:**
- Un dron pequeño controlado por fibra óptica como "carnada".
- Detectar drones "salvajes" que no emiten RF (en Ucrania y en Colombia se usan drones guiados por fibra).
- Usar las "perturbaciones tipo peine" en las señales Wi-Fi que capta la antena, y que el sistema sea autoadaptable.
- También se había considerado la placa u-blox C099-F9P.

Qué se cambió y por qué (detalle en `docs/evaluacion.md`):

| Original | Actual | Motivo |
|---|---|---|
| Dron cebo con fibra, que vuela | El dron es el **blanco**. En la demo es un **banco de rotor** (motor y hélice con protector, a red). No vuela | Volar no puntúa, y la fibra, las baterías y la logística en Japón son un riesgo |
| "Peine por el aire que mueve el dron" | **Micro-Doppler**: las palas modulan el eco con líneas a N·f_rot | Es el mecanismo físico documentado (Costa 2024) |
| Antena sin definir | **ESPAR** de 7 monopolos con conmutadores SP4T y faldón | Dos de los cuatro criterios exigen una antena reconfigurable medida |
| "Autoadaptable" | Lazos cerrados con costos medibles y un **supervisor ISAC** sobre un frente de Pareto | Se puede demostrar y medir |
| u-blox C099-F9P | Descartada. El ZED-F9P no recibe 2.4 GHz y su Wi-Fi trae firmware AT. Se usa ESP32-S3 | |

## 4. El diseño actual (v0.2)

Especificación completa en `spec/design.md`. Fundamentos con fuentes en `docs/fundamentos.md`.

### 4.1 Concepto

DR-ANT significa *Dual-Role ANTenna*. Es una antena de un solo puerto conectada a un ESP32-S3 que **solo escucha**.

- **Modo comunicación:** haz al router A y nulo al interferente B. La métrica es la SIR (RSSI_A − RSSI_B), más la pérdida de tramas de A calculada por huecos en los números de secuencia 802.11 (van en claro incluso con WPA2) y la carga útil de una baliza BLE.
- **Modo sensing:** nulo al router (el iluminador) y haz al sector vigilado. Tiene dos efectos:
  1. Libera el rango dinámico del CSI de 8 bits y del AGC.
  2. Cambia el vector estático del canal **físicamente**. Es el "multitrayecto virtual" de Niu 2018, que en software no funciona con una antena y fase aleatoria.

  Detecta personas (mapa angular de actividad) y la firma armónica de un rotor (detector de peine con Lomb-Scargle).
- **Supervisor ISAC:** los óptimos de los dos modos se oponen. Recorre el frente de Pareto con un control "más comunicación ↔ más sensing", o intercala estados paquete a paquete.

### 4.2 Antena (simulada con NEC-2)

| Parámetro | Valor |
|---|---|
| Elementos | 1 monopolo alimentado en el centro y 6 parásitos a 60° |
| Radio del anillo | 30.7 mm (0.25 λ a 2.442 GHz) |
| Monopolos | 28.8 mm (0.235 λ), varilla de latón de Ø2 mm |
| Tierra | disco de Ø122.8 mm (0.5 λ de radio) en FR4 de 1.6 mm, con **faldón** de 30.7 mm bajo el borde |
| Conmutador por parásito | Infineon **BGSA143GL10**, SP4T, 3 GPIO, R_ON 1.15 Ω, C_OFF 140 fF, TSLP-10 de 1.1 × 1.5 mm |
| Estados por parásito | vía a tierra, 4.7 nH, 1.0 pF, todo apagado. El "todo apagado" es ≈ −j105 Ω, no un abierto |
| Estados totales | 4⁶ = 4096 |

### 4.3 Receptor

- ESP32-S3-DevKitC-1U (u.FL) en `WIFI_MODE_NULL` y modo promiscuo, con CSI.
- BLE en escaneo pasivo.
- **Nunca transmite.** Los ejemplos oficiales de esp-csi hacen ping o ESP-NOW: prohibidos aquí. El tráfico lo genera un portátil o celular a través del router.
- Cada trama se etiqueta con el estado de antena vigente. El estado se cambia entre tramas.

## 5. Lo que ya está hecho

| Qué | Dónde | Estado |
|---|---|---|
| Evaluación de la idea original | `docs/evaluacion.md` | hecho |
| Lectura profunda de la literatura | `docs/fundamentos.md` (síntesis), `docs/referencias.md` (estado por fuente: C/P/R/D) | hecho. Textos en `refs/raw/`, fuera de git |
| Requisitos | `spec/requirements.md` (R1 a R14 del reto, P1 a P6 propios) | hecho |
| Diseño v0.2 | `spec/design.md` | hecho |
| Plan con casillas | `spec/tasks.md` | vigente |
| Modelo analítico de primer orden | `sim/espar_model.py` (tierra infinita; solo orientativo) | hecho |
| Estudio NEC-2 | `sim/espar_nec.py`: compara tierra infinita, disco con y sin faldón, 2 frente a 4 estados, búsqueda de L y C | hecho. `sim/out/espar_nec_report.json` |
| Punto de diseño NEC-2 | `sim/espar_design.py`: Y de 7 puertos y patrones en 3 frecuencias, libro de códigos | hecho. `sim/out/espar_design.{npz,json}`, `codebook.json` |
| Modelo de escena ISAC | `sim/isac_scene.py`: sala, routers, rotor, defectos del ESP32, frente de Pareto, detector de peine | hecho. `sim/out/isac_scene.json` |
| Figuras de la propuesta | `sim/proposal_figs.py` → `proposal/figs/fig1.png`, `fig2.png` | hecho |
| **Propuesta** | `proposal/content.md` (texto), `team.json` (portada), `build.py` (DOCX y PDF con verificación) → `proposal/out/DR-ANT_proposal.pdf` | **borrador de 4 págs que pasa las verificaciones. Falta la portada** |
| Plantilla de la carta del mentor | `docs/carta-mentor-plantilla.md` | lista para llenar y firmar |
| BOM | `docs/bom.md` (US$1,366 estimados) | precios parcialmente verificados |
| Software | `docs/software.md` | NEC, openEMS y KiCad listos. ESP-IDF pendiente |

### 5.1 Cifras de simulación vigentes

Todas son de modelo, no de medición.

**NEC-2** (`sim/out/espar_design.json`):
- 789 de 4096 estados con RL > 6 dB en los canales 1, 7 y 13.
- Ganancia del haz: 5.3 a 5.7 dBi, en 12 direcciones cada 30°.
- Estado "todo apagado": 0.7 dBi en el horizonte, pico a 85° desde el cenit.
- Haz a 0°: HPBW 85°, frente/espalda 14.4 dB, RL 7.0 / 6.6 / 6.2 dB en los canales 1 / 7 / 13. **El RL es justo; hace falta una red de adaptación.**
- Contraste haz/nulo, peor canal, mediana: 13.9 dB (60° de separación), 18.2 (90°), 17.7 (120°), 17.6 (150°), 16.9 (180°).

**Estudio NEC** (`sim/out/espar_nec_report.json`):
- Disco de 0.75 λ sin faldón: pico a 35° desde el cenit y −1.1 dBi en el horizonte.
- Con 2 estados (SPDT) el contraste a 120° es 12.7 dB; con el SP4T real, 22.3 dB.

**Escena** (`sim/out/isac_scene.json`):
- 963 estados adaptados a 2.442 GHz.
- SIR: todo apagado −0.9 dB; mejor estado de comunicación **+17.2 dB**.
- Eco/directo: todo apagado −13.5 dB re 1 m²; mejor estado de sensing **+8.1 dB**, es decir +21.6 dB.
- Rotor de 10" a 2400 rpm (línea a 80 Hz), 500 paquetes/s, ganancia fija. Estadística de peine en dB; sin blanco da entre 5.6 y 7.4:

| RCS de pala | Todo apagado | Comunicación | Sensing |
|---|---|---|---|
| −20 dBsm | 19.8 | 18.0 | 22.6 |
| −30 dBsm | 12.9 | 9.7 | 21.7 |
| −40 dBsm | 6.4 (no detecta) | 7.1 (no detecta) | 17.9 |

- Con el AGC normalizando cada paquete, solo el estado de sensing detecta −20 dBsm y nadie detecta −30 ni −40. **Fijar la ganancia es crítico, y se mide en F0.**
- Supuestos de la escena: EIRP 20 dBm, piso de −95 dBm, AGC con 0.3 dB rms (normalizado) o 0.1 dB (fijo), int8, llegadas de Poisson, paredes con |Γ| = 0.5, RCS de pala supuestas.

### 5.2 Hallazgos de la literatura que fijan el diseño

Detalle y fuentes en `docs/fundamentos.md`.

1. La ESPAR (Harrington, ATR/Ohira) tiene un puerto y los parásitos cargados. El anillo de λ/4 es el compromiso. ATR midió nulos de ~19 dB y SINR de 13 a 15 dB con desviación de ±5.4 dB.
2. Una tierra finita inclina el haz (Gdańsk mide 46° a 56° desde el cenit). El faldón lo corrige.
3. Un parásito abierto a λ/4 casi no influye. Los 4 estados ganan unos 10 dB de nulo frente a 2.
4. Sin señal de referencia se usa RSSI: maximización de potencia, PPCC y ascenso por coordenadas.
5. Niu 2018: modelo de vector estático y dinámico, puntos ciegos, y multitrayecto virtual imposible con CFO aleatorio.
6. Radar pasivo: la señal directa se atenúa primero con la antena.
7. Costa 2024: líneas a N·f_rot, extensión 2v·cos(β/2)/λ, que se reduce con el ángulo biestático. El rotor no va en la línea router–receptor.
8. ESP32: CSI en int8; el modo AUTO de antenas múltiples no se recomienda; `esp_csi_gain_ctrl` puede fijar la ganancia; lecciones prácticas de 14sea (USB 3.0 añade ~4 dB de ruido, un proceso por puerto serie, uint32 que da la vuelta).

### 5.3 Avance del 27 al 28 de diciembre (trabajo de enero adelantado, sin hardware)

| Qué | Dónde | Estado verificado |
|---|---|---|
| Protocolo serie con CRC y COBS | `firmware/PROTOCOL.md`, `dr_ant/frames.py`, `firmware/csi-probe/main/protocol.c` | El código C del firmware **reproduce byte a byte** las tramas del decodificador Python (compilado con `zig cc`; `tests/test_firmware_host.py`) |
| Control de antena (3 × 74HC595) y comandos de texto | `firmware/csi-probe/main/ant_ctrl.c`, `cmd.c` | Compilan sin avisos y pasan sus pruebas en el PC con cabeceras simuladas de FreeRTOS |
| Captura Wi-Fi y CSI pasiva | `firmware/csi-probe/main/capture.c`, `serial_out.c` | **Compila** con ESP-IDF 5.5.7 para ESP32-S3 (sin errores ni avisos, binario 0xBC9B0 bytes, 26% libre). **Sin probar en placa**: no hay hardware. Lista de comprobaciones en `firmware/csi-probe/README.md` |
| Compilación del firmware | `tools/idf_build.ps1`, `docs/software-firmware.md` | Build en `C:\esp-build\csi-probe` (fuera de OneDrive). Software necesario y problemas resueltos en `docs/software-firmware.md` |
| DoA de un dron con Remote ID | `sim/rid_doa.py`, `sim/out/rid_doa_{nec,ems_15}.{json,png}` | Estudio de modelo (sección 5.6). **No está en la propuesta todavía** |
| Diagrama 3D de steering | `sim/beam_steering_3d.py`, `sim/out/beam_steering_3d.{png,json}` | Hecho con NEC-2 (sección 5.6). **No está en la propuesta todavía** |
| Herramientas del PC | `tools/capture.py`, `tools/traffic_gen.py`, `dr_ant/serialrx.py`, `dr_ant/fakeserial.py` | Probadas contra un ESP32 simulado |
| Pérdida de tramas por secuencia | `dr_ant/seq.py` | Con pruebas de propiedades |
| Modo comunicación | `dr_ant/comm.py` | **En simulación (modelo): ganancia mediana de SIR 18.5 dB sobre el modo omni, 90% de 10 colocaciones aleatorias por encima de 10 dB, 3.2 s por ejecución.** Falla de forma visible cuando el PPCC se equivoca (un caso de 10, error de 89°) |
| Modo sensing y detector de peine | `dr_ant/sense.py` | Probado con señales sintéticas; Pfa calibrable. Falta calibrar con datos reales |
| Supervisor ISAC | `dr_ant/supervisor.py` | Pareto, intercalado y transiciones con histéresis, con pruebas |
| Panel en tiempo real | `dashboard/` (PySide6 y pyqtgraph) | Funciona con la escena simulada (`dashboard/out/smoke.png`). Falta conectarlo al receptor real |
| openEMS completo | `sim/ems/` (`espar_ems.py`, `waves.py`, `assemble.py`, `post_ems.py`, `convergence.py`, `run_all.ps1`, `run_fine.ps1`) | **Hecho y ejecutado**: ESPAR con FR4 y faldón a 2 mm y a 1.5 mm, y convergencia con un monopolo. La formulación de ondas reproduce NEC a 0.15 dB. Resultados en la sección 5.5 y en `docs/medidas/` |
| Material educativo | `docs/edu/theory.md`, `docs/edu/build-guide.md` | Borradores en inglés. Faltan pruebas con lectores y los pasos marcados [verify] |

**Pruebas:** `.venv\Scripts\python.exe -m pytest` (68 pruebas, todas pasan). Las que usan el simulador necesitan `sim/out/espar_design.npz`; las de C necesitan `pip install ziglang`.

### 5.5 Resultados de onda completa (openEMS, modelo, no medición)

Generados por `sim/ems/post_ems.py`; tablas en `docs/medidas/ems-vs-nec.md` (2 mm) y `ems-vs-nec_15.md` (1.5 mm); convergencia en `docs/medidas/ems-convergencia.md`.

| Magnitud | NEC-2 | openEMS 2 mm | openEMS 1.5 mm |
|---|---|---|---|
| Celdas | n/a | 0.82 M | 1.21 M |
| Estados con RL > 6 dB en canales 1, 7, 13 | 789 | 523 | **504** |
| Ganancia del haz (dBi) | 5.3 a 5.7 | 4.2 a 5.7 | **4.1 a 5.2** |
| Zin de "todo apagado" (Ω) | 24 + 24j | 21 + 30j | 20 + 29j |
| Contraste haz/nulo mediano, 60° / 90° / 120° / 150° (dB) | 13.9 / 18.2 / 17.7 / 17.6 | 11.2 / 14.2 / 15.2 / 16.0 | **13.4 / 16.1 / 16.6 / 16.1** |
| Tiempo por corrida (este PC) | segundos | 4 a 7 min | 12 a 14 min |

- **Convergencia de malla (monopolo solo):** Zin cambia 7.1% de 3 a 2 mm y 3.3% de 2 a 1.5 mm; el criterio de 5% se cumple.
- **Coherencia interna:** la potencia radiada por integración del campo coincide con la absorbida por la matriz S (diferencia 0.2%, pérdida del FR4).
- **Limitación conocida:** la reciprocidad de S falla en ~0.10 y el valor singular máximo es 1.08, y **no mejoran con la malla**. Causa probable: la rejilla cartesiana rompe la simetría de 60° con la que se reconstruyó S (solo 2 excitaciones). Hay que leer las cifras de onda completa como aproximadas (unos pocos dB). Mejora posible: las 7 excitaciones.
- **Lazo de comunicación con los patrones de onda completa (1.5 mm), 3 series de 20 colocaciones aleatorias:** ganancia mediana de SIR de 15.9, 18.1 y 17.3 dB sobre el modo omni; 95%, 100% y 95% de las colocaciones sobre 10 dB; 3.2 s (`sim/out/explore_ems15_s*.log`, `tools/explore_comm.py`). Con NEC (20 colocaciones): 17.6 dB y 95%.
- Estos números ya están en `proposal/content.md` (marcados como simulación).

### 5.4 Cambios de enfoque que salieron de este trabajo

1. **Mapa de actividad.** Con ventanas de 200 ms por haz no se pueden resolver 0.5 a 3 Hz. El mapa usa la desviación estándar de la amplitud **dentro** de cada ventana respecto a una línea base con la sala vacía (el rasgo "ΔH" de Santoboni 2022). La relación de bandas 0.5–3 Hz frente a 10–20 Hz (`motion_snr_db`) se queda para series largas con un solo estado de antena (E5).
2. **Tiempo de espera por evaluación.** `comm.py` usa 0.1 s por evaluación (no 0.2 s): con 400 y 200 tramas por segundo salen 40 y 20 tramas, y la convergencia queda en 3.2 s. En el hardware real hay que confirmar que la tasa de tramas lo permite (T0.3).
3. **Tráfico para la medición.** Para que el ESP32 oiga tramas **del router** (no del portátil), el portátil va por **Ethernet** y el tráfico UDP se dirige a **otro cliente Wi-Fi** (un celular). Está explicado en `tools/traffic_gen.py`.
4. **Marco de tiempo del paso de openEMS.** Una línea de malla a 0.1 mm (el espesor del cobre) bajaba el paso de tiempo unas 4 veces. Se quitó; el cobre queda como lámina en la línea de malla. Con 2 mm de celda en la antena la malla tiene unas 830 mil celdas.
5. **No era una inestabilidad.** Una primera prueba mostró energía creciente; era el pulso de excitación cortado por un límite de pasos demasiado bajo.
6. **Bits del conmutador.** El estado "todo apagado" (CTL = 100) es el que aísla el puerto común: coincide con el modelo del "abierto capacitivo" de NEC. El cableado de los 74HC595 está en `firmware/PROTOCOL.md` y debe respetarse en la PCB.

### 5.6 Caso de un dron que sí emite RF, y diagrama de steering (modelo; fuera de la propuesta por ahora)

**Decisión (2026-12-28):** nada de esta sección se incluye todavía en `proposal/content.md`. Queda estudiado y guardado para decidirlo después.

**Qué ve DR-ANT según el dron.** El micro-Doppler del rotor vale para todos. Lo que cambia es la capa cooperativa:

| Dron | Qué emite | Qué ve el ESP32-S3 |
|---|---|---|
| Con Remote ID (Wi-Fi beacon/NAN o BLE) | Tramas de identificación y posición | Decodifica ASTM F3411 y mide RSSI por haz: DoA con PPCC |
| Enlace Wi-Fi (juguete) | Tráfico Wi-Fi normal | MAC y RSSI: DoA y seguimiento |
| Enlace propietario o FHSS sin Remote ID | Energía no demodulable por el ESP32 | Nada directo: solo micro-Doppler |
| Fibra óptica | Nada | Solo micro-Doppler |

- Japón exige Remote ID a drones registrados de 100 g o más desde 2022-06-20. El portal del MLIT indica receptor con Bluetooth 5 LE Long Range, Wi-Fi NAN o Wi-Fi Beacon. Hay receptores ESP32-S3 de código abierto (por ejemplo `andylee77/RID_Scanner`); su código no se ha revisado ni probado aquí.
- Idea de fusión (por validar): el rumbo medido con el ESPAR más el peine armónico del rotor permiten comprobar la posición declarada en Remote ID y detectar uno falso.
- Límites: un dron hostil puede no emitir Remote ID. El ESP32 en modo promiscuo no ve energía FHSS. Un solo radio reparte tiempo entre el canal del router, el de Remote ID y el escaneo BLE, y eso le quita tiempo al CSI. No se transmitirá un emulador de Remote ID en Japón (exige equipo certificado).

**Resultados de `sim/rid_doa.py`** (200 posiciones aleatorias a 1.0–1.8 m, 12 haces del libro de códigos, jitter de RSSI 1.5 dB, sala con |Γ| = 0.5; NEC y openEMS 1.5 mm coinciden):

| Tasa de Remote ID | Dwell por haz | Barrido | Error mediano (NEC / openEMS) | Percentil 90 |
|---|---|---|---|---|
| 1 trama/s | 1 s | 12 s | 7.0° / 5.9° | 18° / 21° |
| 2 tramas/s | 1 s | 12 s | 5.0° / 5.5° | 12° / 14° |
| 5 tramas/s | 1 s | 12 s | 4.4° / 4.4° | 12° / 11° |
| 10 tramas/s | 0.25 s | 3 s | 4.9° / 5.4° | 12° / 15° |

- El error se estabiliza en 4–5° (mediana) y 10–12° (p90) a partir de unas 5 tramas/s. Ese piso lo marca el multipath y la forma de los patrones, no el ruido.
- PPCC supera a "el haz más fuerte" a tasas bajas (7° frente a 17° a 1 trama/s) y se parece a tasas altas.
- Con 1 trama/s y 0.25 s por haz, el 74% de los barridos no recibe suficientes haces (la mediana solo cuenta los que funcionan).
- **No modelado:** elevación del dron (los patrones guardados son cortes al horizonte), tasa real de Remote ID (supuesto 1–10 tramas/s, a medir), reparto de canal, varias fuentes a la vez, dron en movimiento.

**Diagrama 3D de steering** (`sim/beam_steering_3d.py`, NEC-2 a 2.442 GHz):

- DR-ANT dirige en **azimut**. La elevación del pico queda fija por el disco de tierra y el faldón: **θ = 85°** (0° = cenit) en los 12 haces. No hay steering en θ.
- Ganancia pico 5.5–5.7 dBi; ancho a −3 dB de 89–94° en azimut y 73–75° en elevación.
- **Los haces "impares" no apuntan a su etiqueta:** el nominal 30° pica en 20–25°, el 90° en 80°, y así (5 a 10° de desvío). Los de 0°, 60°, 120°… coinciden. La ganancia en el ángulo nominal queda a 0.2 dB del pico. El DoA debe usar el ángulo de pico real, no la etiqueta. Si se cita "haces cada 30°" en la propuesta, es cobertura, no rejilla exacta.

### 5.7 Figura del prototipo conceptual (para la propuesta, aún sin incluir)

`sim/prototype_concept.py` genera `sim/out/prototype_concept.png` (7 × 3 in, 300 dpi): (a) vista 3D de la antena tal como se construiría, con 9 piezas numeradas, y (b) diagrama de bloques del sistema solo receptor. Las medidas salen de `sim/out/espar_design.json`. La disposición física es una **decisión de diseño por confirmar**, no un resultado de simulación:

| Detalle | Supuesto |
|---|---|
| Conmutadores SP4T y sus cargas | Cara inferior del disco, junto a la base de cada parásito |
| 3 × 74HC595 | Cara inferior, entre el anillo y el borde |
| RF | SMA en el centro, bajo el monopolo alimentado; coax hasta el u.FL del ESP32-S3 |
| Control | Cinta de 5 hilos (3.3 V, GND, DATA, CLK, LATCH) |
| ESP32-S3 | Caja en la base del mástil de 30 cm, fuera del campo de la antena |
| Alimentación | USB del portátil; los conmutadores toman 3.3 V del ESP32 |

Pedida por el compañero para la propuesta. Antes de meterla en `proposal/content.md` hay que confirmar los supuestos y comprobar que el PDF sigue en 4 páginas.

## 6. Entorno y herramientas

| Elemento | Detalle |
|---|---|
| Carpeta local | `C:\Users\marti\OneDrive\Documentos\competicion-antena` (dentro de OneDrive) |
| Repo | https://github.com/AlwaysFKC/DR-ANT, rama `main`, público. Identidad git local: Martin Acevedo |
| PC | i5-10300H (4 núcleos y 8 hilos), 11.8 GB de RAM, Windows, MS Word instalado |
| `.venv` (Python 3.12) | numpy 2.5, scipy 1.18, matplotlib 3.11, PyNEC 2.4.1, necpp, python-docx 1.2, pypdf, beautifulsoup4, pymupdf |
| `.venv-ems` (Python 3.13) | openEMS 0.37.0, CSXCAD 0.7.0, numpy, h5py, scipy, matplotlib |
| openEMS | `C:\openEMS`. Cada script fija `CSXCAD_INSTALL_PATH=C:\openEMS` antes de importar. Prueba con el tutorial del parche: 103,635 celdas, 136 s, 8.3 MCeldas/s |
| KiCad | 10.0.9 en `D:\KiCad\10.0` (`bin\kicad-cli.exe`) |
| ESP-IDF | **5.5.7 instalado** en `D:\Espressif` (Python 3.11 propio). Compilar con `tools\idf_build.ps1`. Detalles y problemas en `docs/software-firmware.md` |

Comandos clave (desde la raíz):

```powershell
.venv\Scripts\python.exe sim\espar_design.py        # NEC: diseño y libro de códigos (~2 min)
.venv\Scripts\python.exe sim\isac_scene.py          # escena, Pareto y rotor
.venv\Scripts\python.exe sim\proposal_figs.py       # figuras de la propuesta
.venv\Scripts\python.exe proposal\build.py          # propuesta (borrador)
.venv\Scripts\python.exe proposal\build.py --final  # antes de subir: debe decir READY FOR SUBMISSION
```

## 7. Trampas conocidas

- **OneDrive:** los archivos son *reparse points*. A veces la herramienta de edición falla al guardar ("Failed to save"). Reintentar o reescribir el archivo completo.
- **Saltos de línea:** algunos archivos quedaron con CRLF y otros con LF. Los reemplazos de PowerShell con `` `n `` o `` `r`n `` fallan en silencio si no coinciden. Usar la herramienta de edición o `[IO.File]::ReadAllText`.
- **Terminal:** a veces devuelve salida mezclada o vacía. Los trabajos largos van en segundo plano escribiendo a un log, y el log se lee después.
- **Python 3.12 frente a 3.13:** openEMS solo en `.venv-ems`. Entre entornos se pasan archivos.
- **Word por COM:** `proposal/build.py` necesita Word instalado y sin diálogos abiertos.
- **NanoVNA-H4:** llega solo a 1.5 GHz. No sirve. Hace falta un VNA hasta 6 GHz (clase LiteVNA-64).
- **Repo público:** la propuesta es visible antes del cierre. Se puede poner privado hasta el 1 de enero.
- **Regla de honestidad:** toda cifra de `sim/` se presenta como modelo. Si un modelo cambia, se actualizan `proposal/content.md`, `design.md` y este documento.

## 8. Lo que falta, por urgencia

**Antes del cierre de la propuesta** (meta: 30 de diciembre):
1. Carta del mentor firmada, con número AP-S.
2. `proposal/team.json` completo (compañero, universidad, país, mentor, número).
3. Revisión del texto por el equipo y el mentor.
4. `build.py --final` y envío en Wizehive.

**Enero (F0, viabilidad, antes del 22):** comprar el ESP32-S3, el motor y las hélices; flashear el firmware pasivo (ya compila); medir la tasa de CSI, la ganancia fija y el rotor. Es la puerta G0.

**Si salen semifinalistas** (después del 22 de enero): openEMS, red de adaptación, PCB, construcción, mediciones, firmware completo, panel, experimentos E1 a E9, material educativo, entrega del 24 de mayo y viaje.

## 9. Preguntas abiertas

| Pregunta | Para quién |
|---|---|
| ¿El mentor es miembro de AP-S? ¿Cuál es su número? | Mentor |
| ¿Cuenta el equipo propio (portátil, impresora 3D) en el costo? | Comité |
| ¿Se permite un rotor de banco con protector y fuente de red en el recinto? | Comité |
| ¿Se aceptan mediciones de patrón hechas en el laboratorio propio? | Comité |
| ¿Entrega el ESP32-S3 CSI en `WIFI_MODE_NULL`, o hace falta STA sin conectar? ¿Cuál es la tasa máxima pasiva? | F0 |
| ¿Es estable la ganancia fija (`esp_csi_gain_ctrl`) y cuánto ruido queda? | F0 |
| ¿Cuál es la RCS real de las palas de carbono y de plástico a 2.4 GHz? | F0 / E6 |
| ¿Cuál es la tasa real de tramas de Remote ID y en qué canal Wi-Fi? ¿Se puede conseguir un dron con Remote ID para el banco? | Equipo / F0 |
| ¿Se incluye el caso de dron con RF (Remote ID) en la propuesta o se deja para la fase final? (hoy: fuera) | Equipo |
| ¿Tiene la universidad un VNA de 3 GHz o más? (Ahorra ~US$230) | Equipo |
| ¿Hay disponibilidad del BGSA143GL10 en un servicio PCBA, o hace falta otro SP4T? | F2 |
| Requisitos de visa para Japón con pasaporte colombiano | Equipo (F9) |
