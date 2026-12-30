# Plan de trabajo detallado: DR-ANT

> **Aviso (30 dic 2026):** este documento describe la versión anterior a 2.4 GHz. Lo vigente es `spec/design.md` v1.0 (5.5 GHz); si algo no coincide, manda ese archivo. Tareas y fechas nuevas: primera tabla de `spec/tasks.md`.

Fecha de corte: **2026-12-27**. Las casillas de estado están en `spec/tasks.md`: es la lista de control y usa los mismos identificadores. Este documento explica **cómo** se hace cada tarea. El contexto completo está en `continuidad/contexto.md` y los prompts para un asistente de IA en `continuidad/prompts.md`.

Dueños: **M** = Martin (antena y RF), **P** = compañero (receptor y aplicación), **M+P** = los dos, **IA** = lo puede hacer el asistente con revisión humana. El reparto está pendiente de confirmar.

---

## 0. Cómo usar este plan

Cada tarea tiene: objetivo, entradas, pasos, entregables (archivos), criterio de aceptación, dueño, fecha y plan B. Una tarea está **terminada** cuando:

1. su criterio de aceptación se cumple y está verificado (no supuesto);
2. sus entregables están en el repo;
3. la casilla de `tasks.md` está marcada y, si cambió algo del diseño o una cifra, se actualizaron `design.md`, `continuidad/contexto.md` y `proposal/content.md` o el reporte;
4. hay un commit (Conventional Commits, por ejemplo `feat(fw): passive CSI capture`) con `git push` a `main`.

Reglas permanentes:
- El ESP32 **nunca transmite**.
- Toda cifra de simulación se marca como modelo.
- Los entregables al comité van en inglés.
- Se trabaja con la especificación primero (`spec/`).

## 1. Calendario

| Semana | Fechas | Fase | Hitos |
|---|---|---|---|
| 0 | 27 a 31 dic 2026 | **F1 Propuesta** | Carta del mentor, portada, revisión, **envío el 30** |
| 1 a 3 | 2 a 21 ene 2027 | **F0 Viabilidad** | Compras, ESP-IDF, firmware pasivo, mediciones, **G0** |
| 3 | 22 ene | | Anuncio de semifinalistas |
| 4 a 7 | 23 ene a 20 feb | F2 Diseño, F5 firmware (inicio) | openEMS, adaptación, PCB, **G2**, pedido PCBA |
| 8 a 11 | 21 feb a 20 mar | F3 Construcción, F5 | Montaje, banco del rotor, giratoria |
| 12 a 15 | 21 mar a 15 abr | F4 Caracterización, F5 | E1 a E3, recalibración, **G3** |
| 14 a 19 | 1 abr a 10 may | F6 Sistema | Panel, E4 a E8, **G4** |
| 16 a 19 | 15 abr a 15 may | F7 Educativo | Guías, prueba con usuario (E9) |
| 19 a 20 | 10 a 24 may | **F8 Entrega final** | Reporte, instrucciones, video, **G5** |
| 21 a 25 | 25 may a 25 jun | F9 Viaje | Visas, envío, demo en Kioto (20 a 25 jun) |

**Ruta crítica:** carta del mentor → envío → F0 (tasa de CSI y ganancia fija) → openEMS → PCB → PCBA (2 a 3 semanas de fabricación y envío) → mediciones → experimentos → video. El cuello de botella es la **fabricación de la PCB**: el pedido debe salir **antes del 20 de febrero**.

**Compras en el tiempo:**

| Cuándo | Qué | Costo aprox. | Quién paga |
|---|---|---|---|
| Ya (F0) | 1 ESP32-S3-DevKitC-1U, motor sin escobillas con ESC y probador de servo, hélices de 10" de carbono y de plástico | US$70 | propio |
| 23 ene a 5 feb | VNA de 6 GHz, routers, balizas BLE, 2 ESP32 más, latón, conectores | US$520 | presupuesto del concurso |
| ≤ 20 feb | PCBA de la iteración 1 | US$150 | presupuesto |
| mar | Giratoria, fuente, mástil, protector | US$140 | presupuesto |
| abr | PCBA de la iteración 2, si G3 lo pide | US$150 | presupuesto |
| may a jun | Maletas, routers en Japón | US$140 | presupuesto o estipendio |

---

## F1. Propuesta (27 a 30 de diciembre)

### T1.3 Carta del mentor (M+P, **27 a 28 dic**)
- **Objetivo:** carta firmada que cumpla el punto 1b de las bases.
- **Pasos:**
  1. Preguntar al docente si es miembro de **IEEE AP-S**, no solo de IEEE. Si no lo es, puede afiliarse a la sociedad en línea (requiere ser miembro de IEEE), o hay que buscar otro mentor que sí lo sea.
  2. Enviarle `docs/carta-mentor-plantilla.md` con los datos.
  3. Recibir el PDF firmado en papel membretado.
- **Entregable:** `docs/carta-mentor.pdf`. Si contiene datos personales que no se quieren publicar, no se sube al repo.
- **Aceptación:** la carta contiene los 6 puntos de la plantilla y el número de membresía.
- **Plan B:** si el mentor no es de AP-S y no puede afiliarse a tiempo, otro docente o un ingeniero de la industria que sí lo sea.

### T1.6 Portada (M, 28 dic)
- **Pasos:** completar `proposal/team.json` (`student2`, `university`, `country`, `mentor`, `aps_number`).
- **Aceptación:** `build.py --final` deja de quejarse de la portada.

### T1.4c Revisión del texto (M+P y mentor, 28 a 29 dic)
- **Pasos:**
  1. Leer `proposal/out/DR-ANT_proposal.docx` y comentar con control de cambios.
  2. Pasar los cambios a `proposal/content.md`. **El DOCX se regenera y no se edita.**
  3. Revisar que cada cifra coincida con `proposal/README.md`, sección "De dónde salen las cifras".
  4. Pedir a alguien no técnico que lea la sección 1.
  5. Reconstruir y revisar `out/preview/`.
- **Aceptación:** sin comentarios abiertos, 4 páginas, `build.py` en OK.
- **IA:** una revisión crítica "como jurado" (prompt P03) antes de cerrar.

### T1.5 Precios (P, 28 dic)
- **Pasos:** cotizar en proveedores con envío a Colombia el ESP32-S3-DevKitC-1U, el LiteVNA-64 o un equivalente de 6 GHz, el BGSA143GL10 (Mouser o DigiKey) y una estimación de PCBA (JLCPCB: subir un BOM aproximado al cotizador). Ajustar la Tabla II en `content.md` y `docs/bom.md`.
- **Aceptación:** total < US$1,500, y suma y total coinciden (`build.py` lo verifica).

### T1.7 Envío (un estudiante, **30 dic**)
- **Pasos:**
  1. `build.py --final` hasta que diga `READY FOR SUBMISSION`.
  2. Entrar en Wizehive con la cuenta del estudiante.
  3. Subir la propuesta y la carta, ambas en PDF.
  4. Guardar la captura o el correo de confirmación en `docs/envio-propuesta.md`.
  5. Marcar T1.7.
- **Margen:** el sistema cierra el 1 de enero a las 04:59 hora de Colombia. No dejarlo para el 31 por la noche.

### Después del envío (31 dic)
Enviar al comité las preguntas abiertas (`design.md` §10) con el asunto `2027 IEEE AP-S Design Contest DR-ANT`.

---

## F0. Viabilidad (2 a 21 de enero) — puerta G0

Objetivo de la fase: medir los dos supuestos más fuertes del modelo, la tasa de CSI pasiva y la ganancia fija, y si el rotor se ve. Se trabaja con antena comercial, todavía sin ESPAR.

### T0.1 Compras (P, 2 a 5 ene)
- 1 ESP32-S3-DevKitC-1U, o una placa S3 equivalente con conector u.FL. Mouser marca la DevKitC-1U con "fin de vida programado".
- 1 antena de 2.4 GHz con pigtail u.FL–SMA.
- Motor sin escobillas de clase 2212 (~900 a 1000 KV), ESC de 30 A, probador de servo y fuente de 12 V / 5 A.
- Hélices de 10": un juego de **fibra de carbono** y uno de **plástico**.
- Protector: malla metálica o tubo de PVC alrededor de la hélice, con el motor atornillado a una base pesada.
- Para medir rpm: tacómetro óptico barato o una app de estroboscopio o de audio en el celular.

### T0.2 Firmware de captura pasiva (P con IA, 5 a 12 ene)
- **Requisito previo:** VS Code con la extensión ESP-IDF 5.5.x (`docs/software.md`).
- **Estructura:** `firmware/csi-probe/` (proyecto ESP-IDF): `main/main.c`, `main/capture.c/.h`, `main/serial_out.c/.h`, `sdkconfig.defaults`, `README.md`.
- **Configuración:**
  - `CONFIG_ESP_WIFI_CSI_ENABLED=y`.
  - Consola por UART del puente USB a la mayor velocidad estable (probar 2 000 000 baudios).
  - `WIFI_MODE_NULL`, `esp_wifi_start()`, `esp_wifi_set_promiscuous(true)`, filtro de gestión y datos, `esp_wifi_set_channel(ch, WIFI_SECOND_CHAN_NONE)`.
  - CSI: `lltf_en=1`, `htltf_en=1`, `stbc_htltf2_en=0`, `ltf_merge_en=0`, `channel_filter_en=0`.
  - `esp_wifi_set_csi_rx_cb()` y `esp_wifi_set_csi(true)`.
- **Si en `WIFI_MODE_NULL` no llega CSI:** usar `WIFI_MODE_STA` **sin** conectar y **sin** escanear, y verificarlo con T0.5.
- **Callbacks:**
  - El de CSI copia los metadatos (MAC origen, `rx_ctrl.rssi`, `noise_floor`, `timestamp`, `channel`, `sig_mode`, `cwb`, `rx_state`, `len`, `first_word_invalid`, `agc_gain` y `fft_gain` vía `esp_csi_gain_ctrl_get_rx_gain`) y el buffer a una **cola**. Nada pesado en el callback.
  - El callback promiscuo extrae del encabezado MAC el número de secuencia (bytes 22 y 23) y el TA. Si `wifi_csi_info_t` no trae el encabezado, se correlaciona con la marca de tiempo de `rx_ctrl`.
- **Formato de salida:** tramas binarias con COBS y CRC16:
  `[magic, versión, t_us(uint32), mac(6), seq(uint16), rssi(int8), nf(int8), agc(uint8), fft(int8), estado_antena(uint16), n(uint8), iq(int8×2n)]`.
  Ancho de banda: ~150 B por trama; a 1000 tramas/s son 150 kB/s, más de lo que da 921 600 baudios. Hay un modo "solo amplitud" (52 B) como alternativa.
- **Filtro por MAC:** lista configurable desde el PC por comandos de texto (`mac add AA:BB:..`), para no saturar la salida.
- **Lado PC:** `tools/capture.py`, un proceso por puerto, que guarda en `.npz` o `.parquet` las tramas decodificadas con la marca de tiempo del dispositivo. Hay que desenrollar el uint32 que da la vuelta.
- **Aceptación:** 10 minutos de captura sin tramas corruptas (CRC) y con la tasa por MAC calculada con el reloj del dispositivo.

### T0.2b Generador de tráfico (P con IA, 8 ene)
- `tools/traffic_gen.py`: el portátil, conectado al router A, envía UDP de 100 bytes a N paquetes por segundo (100 a 2000) hacia un celular o un segundo PC de la misma red. El router reenvía cada paquete, así que hay **tramas del router a N por segundo**.
- Es tráfico normal de equipos comerciales sin modificar. Registrar la MAC del router.

### T0.3 Mediciones base (P, 12 a 16 ene)
- **Montaje:** router a 3 m, ESP32 en un trípode lejos del portátil (USB 3.0 añade ruido; usar un cable USB 2.0 largo).
- **Medir:**
  - tasa de CSI por MAC del router frente a N, con las pérdidas y su distribución;
  - estabilidad de amplitud sin blanco, con el AGC libre y con **ganancia fija** (`esp_csi_gain_ctrl_set_rx_force_gain` en la línea base);
  - piso de la estadística de peine sin blanco, para fijar el umbral.
- **Entregables:** `data/f0/*.npz` y `docs/medidas/f0-tasa-ganancia.md`, con histogramas y tablas.
- **Aceptación:** tasa sostenida medida y desviación de amplitud en dB por subportadora, en los dos modos de ganancia.

### T0.4 Rotor (P+M, 16 a 20 ene)
- **Montaje:** el banco a 1 m y luego a 2 m del ESP32, **fuera** de la línea router–ESP32 (ángulo biestático < 120°).
- **Velocidades:** 1200, 2400 y 3600 rpm. Hélice de carbono y luego de plástico. Más controles: persona caminando, ventilador y sala vacía.
- **Procesado:** aplicar a los datos reales las funciones `comb_snr` y la componente principal de `sim/isac_scene.py`, en `analysis/f0_rotor.py`.
- **Entregables:** espectrogramas, tabla de estadística y f₀ estimada frente a la real, y `docs/medidas/f0-rotor.md`.

### T0.5 Verificación de "solo recepción" (M, 20 ene)
- Un segundo ESP32 (o el mismo firmware en otra placa) en modo sniffer en todos los canales, durante 10 minutos con el receptor funcionando, filtrando la MAC del receptor. **No debe aparecer ninguna trama.**
- **Entregable:** `docs/medidas/f0-solo-recepcion.md`.

### Puerta G0 (21 ene)

| Resultado | Decisión |
|---|---|
| Tasa ≥ 250 tramas/s **y** carbono a 1 m con estadística ≥ 12 dB en 3 de 3 tomas | El rotor es el blanco central, como en la propuesta |
| El rotor solo se ve a menos de 1 m, o solo con carbono | Rotor como demostración de corto alcance; la persona como blanco principal |
| Tasa < 250 o no se ve | Rotor a menor rpm (líneas a 40 Hz). Si tampoco, ventilador y persona; el dron queda como motivación |
| La ganancia fija no es estable | Normalizar por estado con el RSSI y actualizar la escena con el ruido medido |

Siempre: recalibrar `sim/isac_scene.py` con el ruido medido y regenerar las cifras.

---

## F2. Diseño y simulación (23 de enero a 20 de febrero) — puerta G2

### T2.0 Convergencia de openEMS (M con IA, 23 a 26 ene)
- Monopolo solo de 28.8 mm sobre el disco de Ø122.8 mm con faldón, sin FR4. Barrido de malla (λ/15, λ/20, λ/30 en aire; 0.5 y 0.25 mm en la varilla).
- Comparar Zin y el patrón con NEC (`sim/espar_nec.py` con un solo elemento).
- **Entregable:** `sim/ems/monopole_convergence.py` y `docs/medidas/ems-convergencia.md`.
- **Aceptación:** Zin estable al 5% entre las dos mallas más finas. Elegir la malla.

### T2.1 ESPAR en openEMS (M con IA, 26 ene a 6 feb)
- **Modelo** (`sim/ems/espar_ems.py`, se corre con `.venv-ems`):
  - disco de cobre en la cara superior del FR4 (εr 4.4, tanδ 0.02, 1.6 mm);
  - faldón de cobre de 30.7 mm;
  - 7 varillas de Ø2 mm;
  - un **puerto concentrado de 50 Ω** en la base de cada varilla, entre la varilla y la tierra;
  - caja NF2FF;
  - frecuencias de 2.3 a 2.6 GHz.
- **Corridas:** por la simetría de 60°, puerto 0 excitado (los demás en 50 Ω) y puerto 1 excitado. Las columnas de los puertos 2 a 6 salen por rotación. Una a dos horas por corrida; correr de noche.
- **Formulación de ondas** (los puertos quedan en 50 Ω, no en corto):
  - matriz S (7 × 7) y patrones embebidos con adaptación F_k(θ, φ);
  - para cargas con coeficientes Γ_k: a = (I − Γ·S)⁻¹·u₀, con Γ = diag(0, Γ₁…Γ₆);
  - patrón total = Σ a_k F_k, y Γ_in = (S·a)₀.
- **Exportar** `sim/out/espar_ems.npz` (S, F, frecuencias, TH, PH) y adaptar `sim/espar_design.py` y `sim/isac_scene.py` para leerlo (opción `--model ems`).
- **Entregables:** el npz, `docs/medidas/ems-vs-nec.md` (ganancia, inclinación, RL, contraste y diferencias).
- **Aceptación:** la comparación está hecha y documentada. Las diferencias de más de 2 dB o 10° están explicadas.

### T2.2 Red de adaptación y reoptimización (M con IA, 6 a 10 feb)
- Red L o π fija en el puerto central. Su objetivo es la mediana de Zin de los estados útiles del libro de códigos. Usar valores E12 y modelos con Q de los componentes 0402.
- Reoptimizar L y C de las terminaciones con la matriz S de openEMS y el modelo del conmutador (R_ON, C_OFF; un S2P del fabricante si existe).
- **Aceptación:** ≥ 300 estados con RL > 6 dB en los canales 1 a 13, y la mediana del RL del libro de códigos ≥ 10 dB.

### T2.3 Sensibilidad (M con IA, 10 a 12 feb)
- Monte Carlo con ±5% en L y C, ±0.5 mm de altura y ±0.3 mm de posición, sobre el modelo de red. Da la profundidad de nulo esperada (percentiles 10, 50 y 90).
- **Entregable:** `docs/medidas/sensibilidad.md`. Esa cifra pasa a ser el objetivo de E2.

### T2.4 PCB en KiCad (M, 10 a 20 feb)
- **Proyecto** `hardware/dr-ant-espar/` (KiCad 10):
  - **Cara superior:** cobre completo (es la tierra de la antena), con 7 pads con taladro para las varillas.
  - **Cara inferior:**
    - 6 × BGSA143GL10, cada uno **junto** a la base de su parásito, con la vía más corta posible a la varilla;
    - por conmutador, L y C de 0402 a tierra y una vía de corto;
    - **3 × 74HC595 en cadena** (24 salidas, se usan 18). Por SPI del ESP32 y con **latch común**, así los 6 cambian **a la vez**;
    - un filtro RC por línea de control (100 Ω y 100 pF) junto a cada conmutador;
    - regulador o desacoplo de 3.3 V;
    - conector SMA de borde o inferior al puerto central, con la red de T2.2 en línea coplanar o microstrip;
    - conector de cabecera al ESP32 (SPI, latch, 3.3 V, GND);
    - LEDs de estado opcionales (con resistencias altas, lejos de RF).
  - **Faldón:** tira de latón o cobre de 30.7 mm soldada al borde inferior. Además hace de blindaje de la electrónica.
- **Salidas** con `kicad-cli` (script `hardware/export.ps1`): Gerber, taladros, BOM y CPL para PCBA.
- **Antes de pedir**, revisar:
  1. el BGSA143GL10 está en la biblioteca del servicio PCBA (si no, se envía el componente o se elige otro SP4T compatible con GPIO);
  2. las reglas de diseño (DRC);
  3. la altura de las varillas;
  4. la orientación de la marca de 0°.

### T2.5 Libro de códigos final (M con IA, 18 a 20 feb)
- Regenerar `sim/out/codebook.json` con el modelo de openEMS y la red de adaptación. Exportar los patrones de los 12 haces para el PPCC (`sim/out/ppcc_patterns.npz`).

### Puerta G2 (20 feb)
≥ 300 estados con RL > 6 dB y contraste ≥ 15 dB a 120° en openEMS. Si no se cumple:
1. ajustar la altura y el anillo;
2. o aceptar menos estados con nulo y mantener los 12 haces.

**El pedido de PCBA sale el 20 de febrero en cualquier caso.**

---

## F5. Firmware y algoritmos (23 de enero a 30 de abril)

Se construye sobre `firmware/csi-probe/`, en el proyecto `firmware/dr-ant-rx/`.

| Tarea | Detalle | Aceptación |
|---|---|---|
| T5.1 Captura etiquetada | Control de la antena por SPI y latch. Cada trama lleva `estado_antena`. Al cambiar de estado se descartan las tramas cuya marca de tiempo cae en la ventana de cambio (≤ 50 µs) | Prueba: intercalar 2 estados y verificar el etiquetado con un estado de "nulo" conocido |
| T5.2 Modo comunicación | En el PC, `dr_ant/comm.py`: barrido de 12 haces, PPCC con los patrones calibrados (T2.5 o E2), carga del libro de códigos y ascenso por coordenadas (6 parásitos × 4 estados, ventana de 200 ms por evaluación, histéresis de 3 dB). Pérdida de tramas por huecos en la secuencia (contando el bit Retry). BLE pasivo: contador de anuncios y carga útil | Converge en < 5 s en simulación con `sim/isac_scene.py` como generador |
| T5.3 Modo sensing | `dr_ant/sense.py`: estado de sensing (máximo eco/directo con calibración de 10 s), mapa angular (6 haces × 200 ms, banda de 0.5 a 3 Hz frente a una de control de 10 a 20 Hz) y detector de peine (componente principal, Lomb-Scargle, suma de 4 armónicos, umbral fijado con la Pfa medida en F0) | Pfa ≤ 0.1 sin blanco con datos de F0. Detección con los datos del rotor |
| T5.4 Supervisor ISAC | `dr_ant/supervisor.py`: máquina de estados C, S e ISAC; frente de Pareto medido (barrido de estados con SIR y SNR de movimiento); control "comunicación ↔ sensing"; intercalado con proporción configurable; disparadores | Las transiciones se ven en una prueba sintética |
| T5.5 Pruebas | `tests/`: unitarias del decodificador serie, de la secuencia y del detector. Propiedades: el detector no supera la Pfa con ruido blanco; el decodificador no falla con tramas cortadas | `pytest` en verde |

---

## F3. Construcción (21 de febrero a 20 de marzo)

| Tarea | Detalle |
|---|---|
| T3.1 | Recibir la PCBA. Cortar las varillas a 28.8 mm (con plantilla de altura). Hacer el faldón. Registro fotográfico de cada paso (sirve para las instrucciones y el video) |
| T3.2 | Soldar las varillas perpendiculares (plantilla impresa en 3D) y el faldón. Mástil impreso de 30 cm con la marca de 0° |
| T3.3 | Prueba eléctrica: 3.3 V, SPI, cada conmutador cambia (medir S11 en 3 estados con el VNA) |
| T3.4 | Banco del rotor definitivo: base pesada, protector, fuente de 12 V a red, sin batería. Marca de rpm |
| T3.5 | Giratoria: motor paso a paso NEMA 17 con su controlador y piezas impresas, 1.8° por paso. Script `tools/turntable.py` sincronizado con la captura |

---

## F4. Caracterización (21 de marzo a 15 de abril) — puerta G3

| Tarea | Procedimiento | Entregable |
|---|---|---|
| T4.1 / E1 | Calibrar el VNA (SOL) en el plano del SMA y medir S11 de los estados del libro de códigos y de una muestra aleatoria de 200 estados, en 2.40 a 2.50 GHz | `data/e1/*.s1p`, tabla en `docs/medidas/e1-s11.md` |
| T4.2 / E2 | La ESPAR en la giratoria y una baliza BLE o router fijo a ≥ 3 m a la misma altura. Para cada estado del libro de códigos, girar 360° en pasos de 5° y promediar RSSI y amplitud de CSI. Repetir en otra sala para estimar los reflejos | `data/e2/`, `docs/medidas/e2-patrones.md` |
| T4.3 / E3 | Comparar con openEMS y NEC (ángulo del haz y del nulo, F/B, profundidad). Recalibrar el libro de códigos con los patrones medidos | `docs/medidas/e3-comparacion.md`, `codebook.json` medido |
| T4.4 | Incertidumbre: resolución del RSSI (1 dB), posición, reflexiones, repetibilidad (3 repeticiones) | sección en E2 |

**G3 (15 abr):** ≥ 12 haces utilizables y un nulo medido ≥ 10 dB. Si no, PCB 2 con los ajustes. Hay presupuesto y queda el tiempo justo.

---

## F6. Sistema y experimentos (1 de abril a 10 de mayo) — puerta G4

### T6.1 Panel (P con IA)
Aplicación de escritorio en Python con PyQtGraph (rápida para tiempo real) en `dashboard/`. Paneles:
1. modo y estado de antena;
2. patrón polar calibrado del estado vigente;
3. SIR y pérdida de tramas en el tiempo;
4. mapa angular de actividad;
5. espectrograma con el peine marcado y la f₀ estimada;
6. frente de Pareto con el punto actual y el control "comunicación ↔ sensing".

Botones: C, S, ISAC y "autoadaptable". Grabación de sesiones para el video.

### T6.2 Experimentos (P+M)

| ID | Procedimiento | Métrica | Objetivo |
|---|---|---|---|
| E4 | Router A en el canal 6, B en el 8 o 9, cerca del receptor, con tráfico (`traffic_gen.py`). 10 posiciones de A y B. Comparar todo apagado, solo libro de códigos y libro de códigos con refinamiento | ΔSIR, pérdida de tramas de A, recepción de anuncios BLE | ΔSIR mediana ≥ 10 dB |
| E5 | Misma posición, estado de sensing frente a todo apagado, con persona y con rotor | eco/directo (estimado), SNR de movimiento | ≥ 5 dB |
| E6 | Rotor de carbono y de plástico a 1, 2 y 3 m frente a persona, ventilador y vacío. 20 tomas de 2 s por condición | ROC, Pd y Pfa | Pd ≥ 0.9 con Pfa ≤ 0.1 hasta 2 m (carbono) |
| E7 | Mover el TX A y medir el tiempo hasta que J se estabiliza. 10 repeticiones | tiempo de convergencia | < 5 s |
| E8 | Barrer estados y medir SIR y SNR de movimiento. Intercalado 30/70 y 70/30 | frente medido y degradación por intercalado | se muestra en vivo |

### T6.3 Ensayo portátil
Montaje completo en < 30 min, todo en dos maletas, con una lista de verificación impresa.

**G4 (10 may):** E4 y E7 cumplen. E5, E6 y E8 se reportan tal como salgan, con honestidad.

---

## F7. Material educativo (15 de abril a 15 de mayo)

| Tarea | Detalle |
|---|---|
| T7.1 | Teoría para no ingenieros (1 a 2 págs, en inglés): qué es una antena; acoplamiento (las varillas "vecinas" como espejos y lentes, la idea de Yagi); haz y nulo; eco; por qué el nulo al router ayuda a "ver"; qué es el peine de una hélice. Figuras simples. Probar con 2 lectores no técnicos |
| T7.2 | Instrucciones paso a paso (≤ 5 págs, PDF ≤ 5 MB): partes con proveedores, pedido de PCBA con los archivos del repo, montaje de varillas y faldón, firmware (VS Code y ESP-IDF), panel, calibración y prácticas B1 a B3 de 15 minutos |
| T7.3 / E9 | Un estudiante ajeno sigue las instrucciones. Anotar dónde se traba y corregir |

---

## F8. Entrega final (10 a 24 de mayo) — puerta G5

| Tarea | Detalle |
|---|---|
| T8.1 | Reporte de 5 páginas en formato **IEEE TAP de dos columnas** (Overleaf): capacidades ISAC; teoría simple; partes con proveedores y costos; fotos; **simulación y medición** (NEC, openEMS, E1 a E8); biografías ≤ 100 palabras con foto. PDF ≤ 5 MB |
| T8.2 | Video ≤ 10 min. Guion: problema de 1 min, idea de 1 min, construcción de 2 min, demo en vivo de los dos modos e ISAC de 4 min, resultados de 1.5 min, aula de 0.5 min. Sin música con derechos ni marcas de terceros |
| T8.3 | Instrucciones de T7.2 en PDF |
| T8.4 | Entrega según las instrucciones que publique el comité |

**G5:** revisión cruzada contra `requirements.md` (R1 a R14, P1 a P6) y contra las bases.

---

## F9. Viaje (25 de mayo a 25 de junio)

| Tarea | Detalle |
|---|---|
| T9.1 | Visas: verificar los requisitos para Japón con pasaporte colombiano. El estipendio exige cartas de confirmación de solicitud de visa. Pedir la carta de invitación al comité |
| T9.2 | Envío o equipaje: la antena, los ESP32 y el banco del rotor **sin baterías**. Repuestos (segunda PCB y conmutadores). Factura proforma para aduana |
| T9.3 | Transmisores certificados en Japón: comprar 2 routers allá o usar celulares en hotspot. Probar el día anterior |
| T9.4 | Plan B: video de respaldo y datos grabados que el panel pueda reproducir |

---

## Riesgos principales y respuesta

| Riesgo | Señal temprana | Respuesta |
|---|---|---|
| El mentor no es de AP-S | T1.3 | Otro mentor el mismo día |
| La tasa de CSI pasiva es baja | T0.3 | Menor rpm; persona como blanco |
| La ganancia fija no funciona | T0.3 | Normalización por estado; recalibrar la escena |
| El conmutador no está disponible en PCBA | T2.4 | Otro SP4T por GPIO, o enviar el componente |
| Nulos medidos poco profundos | E2 | Libro de códigos medido, lazo cerrado, PCB 2 |
| El RL no se mantiene | E1 | Red de adaptación ajustable con dos opciones de componentes |
| CSMA oculta el efecto del nulo | E4 | Canal solapado o caso BLE |
| Retraso de fabricación | T3.1 | Pedido el 20 de febrero como máximo, con envío exprés |
| Equipo de 2 personas | permanente | IA para código y redacción; tareas en paralelo M y P |
