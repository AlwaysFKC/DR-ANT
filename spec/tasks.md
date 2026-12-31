# Plan de trabajo: DR-ANT

Actualizado: **2026-12-30** (v1.0). Equipo: 2 estudiantes de pregrado (elegibles: 2 a 5 integrantes, ≥ 50% de pregrado) y un docente mentor asignado.

Roles propuestos, a confirmar:
- **M (Martin):** antena y RF. Simulación NEC/openEMS, KiCad, mediciones de S11 y patrón.
- **H (Helmut), "P" en las tablas:** receptor y aplicación. Firmware ESP32, procesado, panel, banco del rotor.
- **Ambos:** propuesta, material educativo, video, viaje.

Convenciones: `[x]` hecho, `[ ]` pendiente. **Puerta** = decisión con criterio escrito. Esta es la lista de control. El detalle de cada tarea (pasos, entregables, criterios) está en `continuidad/plan-de-trabajo.md`, con los mismos identificadores.

## Versión final v1.0: qué cambia en este plan

El diseño vigente es `spec/design.md` (5.5 GHz). Las tareas de abajo conservan sus identificadores; donde digan 2.4 GHz, ESP32-S3 como receptor principal o detector de peine, manda esta tabla. **Fechas de la propuesta:** 7 feb, 7 mar, 11 abr y 10 may.

| Hasta | Tarea nueva | Si falla |
|---|---|---|
| 31 dic | [ ] **V1.** Número IEEE (ya puesto en la copia que se envía), carta firmada y envío por un estudiante | |
| 10 ene | [ ] **V2.** Cotizar todo con envío e impuestos y **pedir el SDR** (USB 3.0, tipo B210 con AD9361): importado tarda semanas. Los routers deben ofrecer el canal 100 y estar certificados en Japón. El total no puede llegar a US$1,500 | ESP32-C5 en vez de tarjeta Wi-Fi |
| 7 feb | [ ] **V3.** Dos antenas simples y el SDR ven una hélice real a 1–2 m. No se pide ninguna placa antes. Reemplaza la puerta G0 | Hélice de carbono o de 10", menos distancia |
| 31 ene | [ ] **V4.** Simulación de onda completa a 5.5 GHz con placa de 0.8 mm, e interruptor con la pérdida de la hoja de datos | Ajustar medidas y cargas |
| 7 feb | [ ] **V5.** Placa lista para pedir el mismo día en que pase V3. **Hecho 2026-12-30:** esquema y trazado rev. A en `hardware/pcb/`, 0 avisos de ERC y DRC. Falta ajustarla con V4 y pedir precio | |
| 31 ene | [ ] **V5b.** Medir **un interruptor solo** a 5.5 GHz: es la mayor duda de la antena y define las cargas de la placa | Hacer la primera placa con las cargas del modelo |
| 7 mar | [ ] **V6.** Primera placa: adaptación, haces y nulos. Medir una vez los 4096 estados (VNA y plataforma giratoria) y compararlos con `sim/final_5g5/estados_4096.csv` | Corregir cargas; hay segunda versión |
| 11 abr | [ ] **V7.** Captura con SDR, tarjeta Wi-Fi y control de la antena; los dos modos en lazo cerrado, con video, personas y ventilador. **Antes:** comprobar que las tramas de A y B se enciman; curva de compromiso con unos 20 estados medidos y el resto predicho | Menos sectores; tramas en vez de video |
| 10 may | [ ] **V8.** Todas las pruebas contadas de `spec/design.md`, sección 5; un estudiante externo repite la guía | Quitar funciones, nunca agregar |

## Plazos duros

| Fecha | Hito |
|---|---|
| **2026-12-31, 23:59 GMT-10** (hora supuesta: las bases solo dan el día y la zona) (= 2027-01-01, 04:59 en Colombia, UTC−5) | Propuesta de 4 páginas y carta del mentor, en el portal Wizehive. La sube un estudiante. **Meta interna: 31 de diciembre antes del mediodía de Bogotá** |
| 2027-01-22 | Semifinalistas (reciben US$1,500) |
| 2027-05-24 | Video ≤ 10 min, instrucciones ≤ 5 págs, reporte ≤ 5 págs IEEE TAP |
| 2027-06-20 a 25 | Simposio en Kioto (viajan los dos) |

## Línea de tiempo

| Etapa | Ventana | Dueño | Resultado | Puerta |
|---|---|---|---|---|
| F1 Propuesta | 27 a 31 dic | M + P | PDF y carta enviados | G1 |
| F0 Viabilidad | 2 ene a 7 feb | P (M apoya) | Hélice real vista con el SDR (V3) | V3 |
| F2 Diseño y simulación | 2 ene a 7 feb | M | PCB lista | G2 |
| F5 Firmware y algoritmos | 23 ene a 30 abr | P | Captura, control, lazos, detectores | |
| F3 Construcción | 7 feb a 7 mar | M | Primera placa (V6) | |
| F4 Caracterización | 7 mar a 11 abr | M | E1 a E3 | G3 |
| F6 Sistema y experimentos | 1 abr a 10 may | P + M | E4 a E8, panel | G4 |
| F7 Material educativo | 15 abr a 15 may | M + P | Guía, teoría, prueba con usuario | |
| F8 Entrega final | 10 a 24 may | M + P | Video, instrucciones, reporte | G5 |
| F9 Viaje | 1 a 25 jun | M + P | Demo en Kioto | |

## F1. Propuesta (urgente)

- [x] **T1.1a** Lectura completa de las fuentes y síntesis en `docs/fundamentos.md`.
- [ ] **T1.1b** El equipo lee `docs/fundamentos.md` y, completos, Sun 2004, Niu 2018, Costa 2024 y Rzymowski 2022. Están en `refs/raw/`, local y fuera de git.
- [x] **T1.2** Equipo: 2 estudiantes de pregrado.
- [ ] **T1.3** Carta del mentor (**hoy**). Confirmar que el mentor es miembro de **AP-S** (no solo de IEEE) y obtener su número. La carta firmada debe incluir: acuerdo de supervisar, el trabajo lo hacen los estudiantes, compromiso de adelantar costos iniciales si hace falta, seguimiento regular, número de membresía y verificación de que los dos son estudiantes. Plantilla en `docs/carta-mentor-plantilla.md`.
- [x] **T1.4a** Diseño simulado: NEC (antena) y escena (ISAC). `sim/`.
- [x] **T1.4b** Propuesta final en inglés: `proposal/DR-ANT_proposal.tex`.
- [ ] **T1.4c** Revisión del borrador por el equipo y el mentor (lista en `proposal/README.md`).
- [ ] **T1.5** Confirmar precios de la lista de materiales con los proveedores reales de Colombia (envío incluido). `docs/bom.md`.
- [x] **T1.6** Portada completa en `proposal/DR-ANT_proposal.tex`, salvo el número IEEE (V1).
- [ ] **T1.7** Reemplazada por V1. Comprobar con `proposal/check.py` y guardar el acuse.

**Puerta G1:** PDF de ≤ 4 páginas, toda cifra con fuente o marcada como simulada u objetivo, carta firmada con número AP-S.

## F0. Viabilidad

> Las tareas T0.x son del receptor ESP32-S3 a 2.4 GHz. Las reemplaza V3, con el SDR.

- [ ] **T0.1** Comprar un ESP32-S3-DevKitC-1U, un motor sin escobillas con ESC y probador de servo, y una hélice de carbono de 10".
- [ ] **T0.2** Firmware de captura pasiva: `WIFI_MODE_NULL`, promiscuo, CSI y marca de tiempo. Tráfico generado por un portátil que hace streaming por el router. Medir paquetes por segundo, jitter y pérdidas durante 10 min. Registrar `agc_gain` y `fft_gain`. **Avance 2026-12-28:** firmware `firmware/csi-probe/` escrito. Protocolo, control de antena y comandos verificados en el PC. **Compila** con ESP-IDF 5.5.7 para ESP32-S3 (`tools/idf_build.ps1`, `docs/software-firmware.md`); falta flashearlo y probar la captura Wi-Fi/CSI con la placa. Herramientas del PC en `tools/capture.py` y `tools/traffic_gen.py`.
- [ ] **T0.3** Repetir con la ganancia fija (`esp_csi_gain_ctrl`) y comparar la estabilidad de amplitud sin blanco.
- [ ] **T0.4** Rotor a 1 y 2 m, a 1200, 2400 y 3600 rpm, con hélice de carbono y de plástico. Aplicar el detector de `sim/isac_scene.py` a los datos reales.
- [ ] **T0.5** Verificar que no se transmite nada, con un segundo ESP32 en modo sniffer filtrando la MAC del receptor.

**Puerta G0:** ¿tasa ≥ 250 paquetes/s y línea a 2·f_rot con estadística ≥ 12 dB a 1 m en 3 de 3 tomas, con carbono? Sí: el rotor es el blanco central. No: rotor a menor rpm o ventilador, y persona como blanco principal. La narrativa de dron pasa a motivación.

## F2. Diseño y simulación (M)

- [ ] **T2.1** openEMS (instalado: v0.37.0 en `C:\openEMS`, entorno `.venv-ems`): ESPAR sobre FR4 con conector y faldón. Se hacen 7 corridas, una por puerto excitado con los demás en carga, para obtener la matriz S de 7 puertos y los patrones embebidos. Con esos datos el mismo álgebra de red de `sim/espar_design.py` evalúa los 4096 estados sin 4096 corridas. Comparar con NEC (ganancia, inclinación, RL). Primero hay que hacer una prueba de convergencia de la malla con un monopolo solo. Por la simetría de 60° de la geometría ideal bastan 2 corridas (puerto central y un parásito), de una a dos horas cada una en este portátil según la prueba del 2026-12-27 (`docs/software.md`). **Hecho 2026-12-28 (primera versión):** ESPAR con FR4 y faldón simulada a 2 mm y a 1.5 mm; formulación de ondas validada contra NEC (0.15 dB); convergencia de malla cumplida (Zin 3.3%). Resultado: 504 estados con RL > 6 dB, haz de 4.1 a 5.2 dBi, contraste mediano de 13 a 17 dB (`docs/medidas/ems-vs-nec_15.md`). **Pendiente:** las 7 excitaciones (la rejilla cartesiana rompe la simetría de 60°: reciprocidad de S de 0.10) y repetir con el conector SMA y la red de adaptación (T2.2).
- [ ] **T2.2** Red de adaptación fija en el puerto central. Reoptimizar L y C de los estados con el modelo S2P del conmutador.
- [ ] **T2.3** Sensibilidad: ±5% en componentes y ±0.5 mm en la altura. Estimar la profundidad de nulo esperada.
- [ ] **T2.4** KiCad (instalado: 10.0.9): tierra, 6 SP4T con vías cortas, expansores, conector al ESP32, LEDs de estado. Archivos para PCBA, exportados con `kicad-cli` para que sean reproducibles.
- [ ] **T2.5** Libro de códigos final y patrones exportados para el PPCC.

**Puerta G2 (v0.2, 2.4 GHz; no aplica a la v1.0. En la v1.0 decide V4: al menos 250 estados bajo −6 dB y 10 dB de contraste mediano a 120°):** RL > 6 dB en ≥ 300 estados y contraste ≥ 15 dB a 120° en openEMS.

## F5. Firmware y algoritmos (P)

- [ ] **T5.1** Captura etiquetada por estado de antena. Cambio entre paquetes y descarte de los que cruzan el cambio. **Avance 2026-12-28:** etiquetado y descarte de la trama de guarda implementados en el firmware y en `dr_ant/serialrx.py`; probado con un ESP32 simulado (`dr_ant/fakeserial.py`). Falta hardware.
- [ ] **T5.2** Modo C: barrido, PPCC, libro de códigos, ascenso por coordenadas, pérdida de tramas por secuencia, BLE pasivo. **Avance 2026-12-28:** `dr_ant/comm.py` hecho y probado en simulación: ganancia mediana de SIR de 18.5 dB sobre el modo omni, 90% de las colocaciones por encima de 10 dB, 3.2 s por ejecución (modelo, no medido). Falta BLE y la prueba con hardware.
- [ ] **T5.3** Modo S: estado de sensing, mapa angular, detector de peine con Lomb-Scargle. **Avance 2026-12-28:** `dr_ant/sense.py` hecho (mapa por beam, detector de peine con Lomb-Scargle, calibración de Pfa); probado con señales sintéticas. Falta calibrar con datos reales de F0.
- [ ] **T5.4** Supervisor ISAC: frente de Pareto, intercalado y disparadores. **Avance 2026-12-28:** `dr_ant/supervisor.py` hecho (frente de Pareto, intercalado, transiciones con histéresis) con pruebas.
- [ ] **T5.5** Pruebas con señales sintéticas (`sim/isac_scene.py` como generador) y de propiedades del detector (Pfa sin blanco). **Avance 2026-12-28:** 68 pruebas en `tests/` (incluye propiedades con hypothesis y los tests en C del firmware).

- [ ] **T5.6** (opcional, fuera de la propuesta por ahora) Capa cooperativa para drones con RF: receptor de Remote ID (Wi-Fi beacon/NAN y BLE, ASTM F3411) y DoA por haz. **Avance 2026-12-28:** estudio de modelo en `sim/rid_doa.py` (error mediano 4–5° con 5 tramas/s y 1 s por haz; p90 10–12°; ver `continuidad/contexto.md` 5.6). Falta: medir la tasa real de Remote ID, módulo `dr_ant/rid.py`, decodificador, elevación y reparto de canal con el CSI.
- [ ] **T5.7** Usar el ángulo de pico real de cada haz y no su etiqueta en el DoA (los haces de 30°, 90°… pican 5–10° desplazados). **Avance 2026-12-28:** diagrama y tabla en `sim/beam_steering_3d.py` y `sim/out/beam_steering_3d.json`. Falta aplicarlo en `dr_ant/antenna.py`.
## F3. Construcción (M)

- [ ] **T3.1** Pedido de PCBA (2 unidades más 1 de repuesto), latón, faldón y conectores.
- [ ] **T3.2** Montaje y registro fotográfico.
- [ ] **T3.3** Prueba de cada estado con el VNA.
- [ ] **T3.4** Banco del rotor con protector y fuente.

## F4. Caracterización (M)

- [ ] **T4.1** E1: S11 por estado.
- [ ] **T4.2** E2: giratoria motorizada y RSSI de una baliza fija como fuente. Patrón de 12 haces y de los nulos.
- [ ] **T4.3** E3: comparación con la simulación y recalibración del libro de códigos.

**Puerta G3:** ≥ 12 haces utilizables y nulo medido ≥ 10 dB. Si no, segunda PCB con los ajustes.

## F6. Sistema (P + M)

- [ ] **T6.1** Panel en tiempo real. **Avance 2026-12-28:** `dashboard/` hecho con datos simulados (PySide6 y pyqtgraph). Falta conectarlo al receptor real.
- [ ] **T6.2** E4 comunicación, E5 sensing A/B, E6 rotor y ROC, E7 convergencia, E8 frente de Pareto.
- [ ] **T6.3** Ensayo portátil: instalación < 30 min.

## F7, F8, F9

- [ ] **T7.1** Teoría para no ingenieros: antena, acoplamiento, haz, nulo, eco, Doppler. **Avance 2026-12-28:** borrador en `docs/edu/theory.md` (falta la prueba con lectores no técnicos).
- [ ] **T7.2** Guía de ≤ 5 páginas con las prácticas B1 a B3. **Avance 2026-12-28:** esqueleto en `docs/edu/build-guide.md`; los pasos marcados [verify] se completan al construir el prototipo.
- [ ] **T7.3** Prueba con un estudiante ajeno.
- [ ] **T8.1** Reporte IEEE TAP de 5 páginas con simulación y medición.
- [ ] **T8.2** Video ≤ 10 min.
- [ ] **T8.3** Entrega.
- [ ] **T9.1** Visas y cartas.
- [ ] **T9.2** Envío del equipo sin baterías sueltas.
- [ ] **T9.3** Fuentes certificadas en Japón.
- [ ] **T9.4** Demo de respaldo grabada.

## Acciones humanas (no automatizables)

- Carta firmada del mentor con número AP-S (**hoy o mañana**).
- Datos de portada: nombre de equipo, universidad y correos.
- Subir la propuesta en Wizehive (un estudiante).
- Compras de F0.
- Preguntas al comité (design §8) por correo con el asunto "2027 IEEE AP-S Design Contest DR-ANT".
