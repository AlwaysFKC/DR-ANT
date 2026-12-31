# Prompts para continuar DR-ANT con un asistente de IA

> **Aviso (30 dic 2026):** este documento describe la versión anterior a 2.4 GHz. Lo vigente es `spec/design.md` v1.0 (5.5 GHz); si algo no coincide, manda ese archivo. La propuesta se edita en `proposal/DR-ANT_proposal.tex` y se comprueba con `proposal/check.py`.

Para retomar el trabajo si se cierra la conversación. Cada prompt va en un bloque para copiar y pegar. Los textos entre `<…>` se reemplazan antes de enviar.

**Cómo usarlos:**
1. En Kiro, abre como espacio de trabajo la carpeta del repositorio. El repo ya no tiene carpeta `.kiro`, así que **nada se carga solo**: el prompt P00 hace que el asistente lea la guía y los documentos.
2. En cada sesión nueva, envía primero **P00**. Después, el prompt de la tarea.
3. Al terminar una tarea, envía **P90** para dejar todo registrado y subido.
4. El orden recomendado sigue `continuidad/plan-de-trabajo.md`. Los identificadores (T1.3, T0.2…) son los de `spec/tasks.md`.

---

## Qué prompts cambiaron tras el avance del 28 de diciembre

El código de varias tareas ya existe (ver `continuidad/contexto.md` §5.3). Estos prompts **ya no deben pedir crear** lo que existe: P11, P12, P30 a P34 y P50. Use en su lugar estas variantes.

### P11b Compilar y depurar el firmware con la placa (T0.2)

```text
Sigue las reglas de P00. Ya existe firmware/csi-probe/ (protocolo y control de antena verificados en el PC; todo compila con ESP-IDF 5.5.7). Con ESP-IDF 5.5 instalado: compila (idf.py set-target esp32s3, build), corrige los errores de compilación sin cambiar el protocolo (firmware/PROTOCOL.md), y ayúdame a grabarlo y a comprobar, con tools/capture.py, la lista de verificaciones de firmware/csi-probe/README.md: CSI en WIFI_MODE_NULL (o en STA sin conectar), número de secuencia desde info->hdr, tasa real y contadores drop_queue/drop_serial. Registra cada resultado en docs/medidas/f0-tasa-ganancia.md. Si hay que tocar protocol.c, regenera los vectores con tools/gen_vectors.py y corre pytest.
```

### P12b Primera captura real (T0.3)

```text
Sigue las reglas de P00. Tengo el firmware grabado. Guíame para la primera sesión con tools/traffic_gen.py (portátil por Ethernet, celular como destino) y tools/capture.py, primero con --gain auto y luego con --gain force. Después analiza los .npz en data/f0/ (tasa por el reloj del dispositivo, jitter, pérdida por secuencia, desviación de amplitud por subportadora, estadística de peine sin blanco con dr_ant.sense.CombDetector), compara con los supuestos de sim/isac_scene.py y escribe docs/medidas/f0-tasa-ganancia.md.
```

### P31b Modo comunicación con hardware real (T5.2)

```text
Sigue las reglas de P00. dr_ant/comm.py ya funciona en simulación (continuidad/contexto.md §5.3). Conéctalo al receptor real: crea un script tools/run_comm.py que use dr_ant.serialrx.SerialReceiver con el firmware dr-ant-rx y los patrones medidos (sim/out/ppcc_patterns.npz, o los de E2 cuando existan), mida SIR y pérdida de tramas con y sin adaptación, y guarde los resultados en data/e4/. Añade BLE pasivo en el firmware solo si no compromete el protocolo existente.
```

### P50b Panel con el receptor real (T6.1)

```text
Sigue las reglas de P00. dashboard/ ya existe con SimBackend (dashboard/backend.py). Crea un RealBackend con la misma salida de tick() que usa dr_ant.serialrx.SerialReceiver, el supervisor y los patrones calibrados; añade --port a dashboard/app.py, un modo de grabación y uno de reproducción de sesiones (plan B de la demo), y sincroniza las casillas de la barra con los flags del backend. Mantén la etiqueta "Simulated room" solo cuando la fuente sea simulada.
```

## Prompts base

### P00 Arranque de sesión (siempre el primero)

```text
Vamos a continuar el proyecto DR-ANT para el 2027 IEEE AP-S Student Design Contest. Antes de hacer nada, lee en este orden:
0. continuidad/guia-rapida.md (reglas y datos clave en una página)
1. spec/design.md (diseño vigente, v1.0) y sim/final_5g5/README.md (resultados)
2. spec/tasks.md (casillas de estado) y spec/requirements.md
3. docs/bom.md (materiales y presupuesto)
Historia de la versión de 2.4 GHz, solo si hace falta: continuidad/contexto.md, continuidad/plan-de-trabajo.md y docs/fundamentos.md. Si contradicen a spec/design.md, manda spec/design.md.

Reglas permanentes:
- Respóndeme en español. Lo que se entregue al comité va en inglés.
- El SDR, la tarjeta Wi-Fi y el ESP32 nunca transmiten (nada de ping, ESP-NOW, sondas ni escaneo activo).
- Toda cifra de simulación se presenta como modelo; nada se declara medido sin datos.
- Spec primero: si cambia el diseño, actualiza spec/design.md antes de implementar.
- Python del proyecto: .venv (3.12). openEMS solo en .venv-ems (3.13) y cada script fija CSXCAD_INSTALL_PATH=C:\openEMS antes de importar.
- La carpeta está en OneDrive: si una edición falla al guardar, reintenta o reescribe el archivo completo. Los trabajos largos van en segundo plano escribiendo a un log, y el log se lee después.
- Al terminar: casilla en tasks.md, documentos afectados actualizados, commit con Conventional Commits y push a main.

Luego dime: la fecha de hoy, cuántos días faltan para el siguiente plazo duro, qué tareas están abiertas según tasks.md y cuál es la siguiente que recomiendas. No empieces a trabajar hasta que yo confirme.
```

### P01 Estado rápido

```text
Sigue las reglas de P00. Revisa git log, git status, tasks.md y continuidad/contexto.md, y dame en una tabla: qué está hecho, qué está en curso, qué está bloqueado y por qué, y qué acciones humanas están pendientes con su fecha límite.
```

---

## F1 Propuesta (antes del 30 de diciembre de 2026)

### P02 Completar la portada y construir

```text
Sigue las reglas de P00. Tarea T1.6. Estos son los datos de la portada:
- compañero: <nombre completo>
- universidad: <nombre>
- país: <país>
- mentor: <nombre completo>
- número IEEE / AP-S: <número>
Ponlos solo en la copia que se envía, nunca en este repo (es público). Compila proposal/DR-ANT_proposal.tex, ejecuta .venv\Scripts\python.exe proposal\check.py y muéstrame el resumen. Si algo falla (páginas, fuente, presupuesto, campos), corrígelo sin cambiar el contenido técnico y explícame qué cambiaste. Revisa el PDF de proposal/out/ y dime si la portada se ve bien.
```

### P03 Revisión crítica como jurado

```text
Sigue las reglas de P00. Actúa como revisor del comité del AP-S Student Design Contest. Lee proposal/DR-ANT_proposal.tex y las bases (continuidad/contexto.md §1). Califica de 1 a 10 cada uno de los 4 criterios (creatividad y justificación; reconfigurabilidad y dos modos; montaje experimental y resultados; valor educativo) y también la "probabilidad de lograr el objetivo". Para cada criterio, dame las 3 debilidades más serias y una corrección concreta que quepa en 4 páginas. Verifica que cada cifra coincida con sim/final_5g5/README.md y sus resultados_*.json. No edites nada todavía: dame la lista priorizada.
```

### P04 Aplicar los cambios de revisión

```text
Sigue las reglas de P00. Aplica en proposal/DR-ANT_proposal.tex estos cambios de revisión: <pegar la lista o los comentarios>. Mantén el texto en inglés claro, sin exagerar cifras. Compila el .tex, ejecuta check.py, confirma 4 páginas y que todo esté en Times New Roman 12, y muéstrame un resumen de lo que cambió. Si un cambio no cabe, propón qué recortar.
```

### P05 Verificación final y envío

```text
Sigue las reglas de P00. Tarea T1.7. Compila el .tex y ejecuta check.py. Recorre la lista de envío de proposal/README.md punto por punto y dime cuáles están cumplidos y cuáles dependen de mí (carta del mentor, subida a Wizehive). Recuérdame la hora límite en hora de Colombia. Cuando te confirme que se envió, crea docs/envio-propuesta.md con la fecha, la hora y quién lo subió, marca T1.7 y haz commit.
```

### P06 Correo de preguntas al comité

```text
Sigue las reglas de P00. Redacta en inglés un correo breve al comité del contest con el asunto "2027 IEEE AP-S Design Contest DR-ANT". Debe preguntar lo de design.md §8: si el equipo propio cuenta en el costo, si se permite un rotor de banco con protector y fuente de red, y si se aceptan mediciones de patrón hechas en el laboratorio propio. Tono formal y corto. Déjalo en docs/correo-comite.md para que yo lo envíe.
```

---

## F0 Viabilidad (2 a 21 de enero de 2027)

### P10 Preparar ESP-IDF

```text
Sigue las reglas de P00. Necesito instalar ESP-IDF 5.5.x con VS Code y la extensión de Espressif (docs/software.md). Dame los pasos exactos para Windows y una lista para verificar que quedó bien (compilar y grabar el ejemplo hello_world en un ESP32-S3-DevKitC-1U). Después verifica tú en el PC lo que puedas (rutas, versión de idf.py) y anota el resultado en docs/software.md.
```

### P11 Firmware de captura pasiva (T0.2)

```text
Sigue las reglas de P00. Tarea T0.2: crea el proyecto ESP-IDF firmware/csi-probe/ según continuidad/plan-de-trabajo.md (F0, T0.2):
- WIFI_MODE_NULL y promiscuo (si en NULL no llega CSI, STA sin conectar ni escanear);
- CSI LLTF + HT-LTF; callbacks que solo encolan;
- número de secuencia y TA desde el encabezado MAC;
- agc_gain y fft_gain con esp_csi_gain_ctrl, con un comando para fijar la ganancia;
- salida binaria con COBS y CRC16, y un modo "solo amplitud";
- comandos por serie: canal, filtro de MAC, modo de ganancia.
Prohibido cualquier envío por radio: revisa que no haya llamadas de transmisión ni de escaneo. Incluye un README con cómo compilar y grabar. Si ESP-IDF está instalado, compílalo; si no, déjalo listo y dime qué falta.
```

### P12 Herramientas del PC: captura y tráfico (T0.2, T0.2b)

```text
Sigue las reglas de P00. Crea tools/capture.py (un proceso por puerto serie, decodifica COBS y CRC, desenrolla el uint32 del tiempo, guarda .npz por sesión con metadatos) y tools/traffic_gen.py (UDP de 100 B a N paquetes/s hacia una IP de la misma red, para que el router reenvíe tramas). Agrega pruebas en tests/ para el decodificador, con tramas cortadas y corruptas. Explícame cómo usar los dos en la medición de T0.3.
```

### P13 Análisis de tasa y ganancia (T0.3)

```text
Sigue las reglas de P00. Tarea T0.3. Tengo capturas en data/f0/: <lista de archivos y condiciones: N paquetes/s, ganancia libre o fija, distancia>. Calcula con el reloj del dispositivo la tasa por MAC del router, las pérdidas, el jitter, la desviación de amplitud por subportadora y la estadística de peine sin blanco. Excluye las subportadoras de DC y de los bordes. Escribe docs/medidas/f0-tasa-ganancia.md con tablas y figuras. Compara con los supuestos de sim/isac_scene.py (jitter de 0.3 y 0.1 dB) y dime si hay que recalibrar la escena.
```

### P14 Análisis del rotor (T0.4)

```text
Sigue las reglas de P00. Tarea T0.4. Capturas del rotor en data/f0/rotor/: <archivos con distancia, rpm, tipo de hélice, controles>. Aplica la componente principal, Lomb-Scargle y el detector de peine de sim/isac_scene.py (en analysis/f0_rotor.py). Para cada condición da la estadística, la f₀ estimada frente a 2·rpm/60, y un espectrograma. Con los controles (vacío, persona, ventilador) estima la Pfa para el umbral. Escribe docs/medidas/f0-rotor.md.
```

### P15 Verificación de "solo recepción" (T0.5)

```text
Sigue las reglas de P00. Tarea T0.5. Tengo la captura del sniffer de control en <archivo>. Verifica que la MAC del receptor <MAC> no aparece en ningún canal durante la sesión, y documéntalo en docs/medidas/f0-solo-recepcion.md con el método, la duración y el resultado. Ese documento se citará en el reporte final como evidencia de R1.
```

### P16 Puerta G0 y recalibración

```text
Sigue las reglas de P00. Con docs/medidas/f0-*.md, aplica la tabla de la puerta G0 de continuidad/plan-de-trabajo.md y dime qué decisión corresponde. Luego:
1. actualiza sim/isac_scene.py con el ruido y la tasa medidos y regenera sim/out/isac_scene.json y las figuras;
2. actualiza design.md, continuidad/contexto.md §5.1 y cualquier cifra afectada;
3. si cambia la aplicación central, propón el texto nuevo para el reporte.
Marca T0.x y G0 en tasks.md y haz commit.
```

---

## F2 Diseño y simulación (23 de enero a 20 de febrero)

### P20 Convergencia de openEMS (T2.0)

```text
Sigue las reglas de P00. Tarea T2.0. Crea sim/ems/monopole_convergence.py (se corre con .venv-ems): monopolo de 28.8 mm y Ø2 mm sobre un disco de Ø122.8 mm con faldón de 30.7 mm, sin FR4, puerto concentrado de 50 Ω en la base y NF2FF, en 2.3 a 2.6 GHz. Barrido de 3 mallas. Corre las simulaciones en segundo plano con log y sin interfaz gráfica, y compara Zin y el patrón con NEC (usa sim/espar_nec.py con un solo elemento). Escribe docs/medidas/ems-convergencia.md con la malla elegida y el tiempo por corrida en este PC.
```

### P21 ESPAR completa en openEMS (T2.1)

```text
Sigue las reglas de P00. Tarea T2.1. Crea sim/ems/espar_ems.py con la malla de T2.0: FR4 (εr 4.4, tanδ 0.02, 1.6 mm), disco y faldón de cobre, 7 varillas y 7 puertos concentrados de 50 Ω. Haz 2 corridas (puerto 0 y puerto 1 excitados), aprovechando la simetría de 60°. Obtén la matriz S de 7×7 y los patrones embebidos F_k(θ, φ) en la rejilla TH/PH de sim/espar_nec.py, rotando para los puertos 2 a 6. Exporta sim/out/espar_ems.npz. Antes de correr, dime el número de celdas y el tiempo estimado; luego lánzalo en segundo plano y avísame cómo seguir el log.
```

### P22 Integrar openEMS en el diseño (formulación de ondas)

```text
Sigue las reglas de P00. Adapta sim/espar_design.py y sim/isac_scene.py para aceptar --model ems. Con espar_ems.npz usa la formulación de ondas: a = (I − Γ·S)⁻¹·u₀ con Γ = diag(0, Γ₁…Γ₆) de las terminaciones de termination_set(); patrón = Σ a_k F_k; Γ_in = (S·a)₀. Valida que con un modelo NEC convertido a S (Y → S con 50 Ω) se reproduzcan los resultados actuales. Luego genera el libro de códigos y la escena con openEMS y escribe docs/medidas/ems-vs-nec.md comparando ganancia, inclinación, RL, contraste y Pareto.
```

### P23 Red de adaptación y reoptimización (T2.2)

```text
Sigue las reglas de P00. Tarea T2.2. Con el modelo de openEMS, diseña una red L o π fija en el puerto central con valores E12 de 0402 (con Q realista), apuntando a la mediana de Zin de los estados útiles. Reoptimiza L y C de las terminaciones (incluye R_ON y C_OFF del BGSA143GL10). Objetivo: ≥ 300 estados con RL > 6 dB en los canales 1 a 13 y mediana del libro de códigos ≥ 10 dB. Reporta los valores finales y actualiza design.md §2.
```

### P24 Sensibilidad (T2.3)

```text
Sigue las reglas de P00. Tarea T2.3. Monte Carlo (≥ 500 muestras) con ±5% en L y C, ±0.5 mm de altura de varilla y ±0.3 mm de posición, sobre el modelo de red. Da los percentiles 10, 50 y 90 de la profundidad de nulo y del RL para los estados del libro de códigos. Escribe docs/medidas/sensibilidad.md y propón el objetivo realista para E2.
```

### P25 PCB en KiCad (T2.4)

```text
Sigue las reglas de P00. Tarea T2.4, KiCad 10 en D:\KiCad\10.0. Guíame para crear hardware/dr-ant-espar/ según continuidad/plan-de-trabajo.md (T2.4): cara superior de tierra con 7 pads; 6 BGSA143GL10 junto a cada parásito; L, C y vía de corto por conmutador; 3 × 74HC595 con latch común; RC en cada línea de control; SMA y red de adaptación al puerto central; cabecera al ESP32. Primero dame el esquema por bloques y la lista de huellas. Verifica si el BGSA143GL10 está en la biblioteca de un servicio PCBA y, si no, propón un SP4T alternativo controlado por GPIO. Crea hardware/export.ps1 con kicad-cli para Gerber, taladros, BOM y CPL. Cuando yo tenga el diseño, revisa el DRC y la lista de verificación antes de pedir.
```

### P26 Libro de códigos final y patrones para PPCC (T2.5)

```text
Sigue las reglas de P00. Tarea T2.5. Regenera sim/out/codebook.json con openEMS, la red de adaptación y las terminaciones finales. Exporta sim/out/ppcc_patterns.npz con los 12 haces (amplitud en el horizonte, rejilla de 5°). Comprueba la puerta G2 y dime si se cumple.
```

---

## F5 Firmware y algoritmos

### P30 Firmware del receptor con control de antena (T5.1)

```text
Sigue las reglas de P00. Tarea T5.1. Crea firmware/dr-ant-rx/ a partir de firmware/csi-probe/: control de los 3 × 74HC595 por SPI con latch, comando "state <c0..c5>" e intercalado programado (lista de estados y proporción). Cada trama lleva estado_antena, y se descartan las que caen en la ventana de cambio (≤ 50 µs). Mantén la prohibición de transmitir. Incluye una prueba de etiquetado con dos estados.
```

### P31 Modo comunicación (T5.2)

```text
Sigue las reglas de P00. Tarea T5.2. Crea dr_ant/comm.py: barrido de 12 haces, DoA con PPCC usando sim/out/ppcc_patterns.npz, carga del libro de códigos, ascenso por coordenadas (6 × 4 estados, ventana de 200 ms, histéresis de 3 dB), pérdida de tramas por número de secuencia (con el bit Retry) y contador y carga útil BLE. Pruébalo contra un simulador de tramas construido con sim/isac_scene.py. Criterio: convergencia < 5 s en 10 de 10 reubicaciones simuladas.
```

### P32 Modo sensing (T5.3)

```text
Sigue las reglas de P00. Tarea T5.3. Crea dr_ant/sense.py:
- estado de sensing con calibración de 10 s (máximo eco/directo o SNR de movimiento);
- mapa angular (6 haces × 200 ms, banda de 0.5 a 3 Hz frente a 10 a 20 Hz);
- detector de peine (componente principal, Lomb-Scargle, 4 armónicos, umbral desde la Pfa de F0).
Valida con los datos de data/f0/ y con la escena. Reporta Pd y Pfa.
```

### P33 Supervisor ISAC (T5.4)

```text
Sigue las reglas de P00. Tarea T5.4. Crea dr_ant/supervisor.py con la máquina de estados C, S e ISAC: frente de Pareto medido (barrido de estados), control "comunicación ↔ sensing", intercalado con proporción configurable y disparadores (caída de J, actividad detectada). Escribe pruebas que verifiquen las transiciones.
```

### P34 Pruebas y propiedades (T5.5)

```text
Sigue las reglas de P00. Tarea T5.5. Completa tests/ con pytest: decodificador serie (tramas cortadas y corruptas), cálculo de pérdida por secuencia (vueltas a 4096 y Retry), y propiedades con hypothesis (el detector no supera la Pfa fijada con ruido blanco; el ascenso por coordenadas nunca empeora J en el modelo). Ejecuta todo y dame el resultado.
```

---

## F3 y F4 Construcción y caracterización

### P40 Lista de montaje (T3.x)

```text
Sigue las reglas de P00. Escribe docs/montaje.md: lista paso a paso para montar la ESPAR (corte de varillas a 28.8 mm con plantilla, soldadura perpendicular, faldón, mástil con la marca de 0°) y el banco del rotor (base, protector, fuente sin batería), con controles de calidad y fotos sugeridas para las instrucciones y el video. Incluye el diseño de las plantillas impresas en 3D (medidas) y las pruebas eléctricas de T3.3.
```

### P41 Giratoria y medición de patrón (T3.5, E2)

```text
Sigue las reglas de P00. Crea tools/turntable.py (control del paso a paso por serie o por un microcontrolador) sincronizado con tools/capture.py: para cada estado del libro de códigos, giro de 360° en pasos de 5°, promedio de RSSI y amplitud de CSI de una fuente fija (baliza o router). Escribe el procedimiento de E2 en docs/medidas/e2-procedimiento.md, incluyendo cómo estimar la incertidumbre por reflexiones (repetir en otra sala).
```

### P42 Análisis de S11 (E1)

```text
Sigue las reglas de P00. Tengo archivos .s1p del VNA en data/e1/: <lista>. Calcula el RL en 2.412, 2.442 y 2.472 GHz para cada estado, compáralo con el modelo (openEMS y NEC), y lista los estados del libro de códigos que no cumplen RL > 6 dB. Escribe docs/medidas/e1-s11.md.
```

### P43 Patrones medidos y recalibración (E2, E3)

```text
Sigue las reglas de P00. Datos de E2 en data/e2/. Calcula los patrones medidos por estado, la profundidad de nulo, el F/B y el ángulo del haz y del nulo, compáralos con openEMS y NEC (E3) y recalibra el libro de códigos con los patrones medidos. Evalúa G3. Escribe docs/medidas/e2-patrones.md y e3-comparacion.md, y actualiza codebook.json y ppcc_patterns.npz.
```

---

## F6 Sistema

### P50 Panel en tiempo real (T6.1)

```text
Sigue las reglas de P00. Tarea T6.1. Crea dashboard/ en Python con PyQtGraph: los paneles de continuidad/plan-de-trabajo.md (T6.1), botones C / S / ISAC / autoadaptable, el control "comunicación ↔ sensing", grabación de sesiones y un modo de reproducción de datos grabados (plan B para la demo). Que funcione primero con datos simulados de sim/isac_scene.py y después con el receptor real.
```

### P51 Experimentos E4 a E8 (T6.2)

```text
Sigue las reglas de P00. Tarea T6.2, experimento <E4|E5|E6|E7|E8>. Primero escribe el protocolo en docs/medidas/<id>-protocolo.md (montaje, posiciones, repeticiones, métricas, criterio). Cuando te dé los datos en data/<id>/, analízalos, calcula intervalos de confianza y escribe docs/medidas/<id>-resultados.md. Si un resultado es negativo, repórtalo tal cual y propón cómo presentarlo en el reporte.
```

---

## F7 y F8 Educativo y entrega final

### P60 Teoría para no ingenieros (T7.1)

```text
Sigue las reglas de P00. Tarea T7.1. Escribe en inglés 1 a 2 páginas de teoría para no ingenieros: qué es una antena, acoplamiento (las varillas vecinas como espejos y lentes, la idea de Yagi), haz y nulo, eco, por qué poner el nulo en el router ayuda a "ver", y qué es el peine de una hélice. Sin fórmulas en el texto principal; propón 3 figuras simples. Déjalo en docs/edu/theory.md. Luego dame 5 preguntas para comprobar con 2 lectores no técnicos si se entiende.
```

### P61 Instrucciones paso a paso (T7.2)

```text
Sigue las reglas de P00. Tarea T7.2. Redacta en inglés las instrucciones de ≤ 5 páginas para replicar DR-ANT en un aula: partes con proveedores y costos (de docs/bom.md), pedido de PCBA con los archivos de hardware/, montaje, firmware, panel, calibración y las prácticas B1 a B3 de 15 minutos. Genera el PDF con un script parecido a proposal/check.py, que verifique ≤ 5 páginas y ≤ 5 MB.
```

### P70 Reporte final IEEE TAP (T8.1)

```text
Sigue las reglas de P00. Tarea T8.1. Prepara el reporte final de ≤ 5 páginas en formato IEEE Transactions on Antennas and Propagation de dos columnas (LaTeX IEEEtran, para Overleaf) en report/. Debe tener: capacidades ISAC, teoría simple, partes con proveedores y costos, fotos (dime cuáles faltan), simulación y medición (NEC, openEMS, E1 a E8, desde docs/medidas/), y biografías ≤ 100 palabras con foto. Cada cifra debe salir de un archivo de datos o de un documento de medición; indícame la fuente de cada una.
```

### P71 Guion del video (T8.2)

```text
Sigue las reglas de P00. Tarea T8.2. Escribe en inglés el guion del video de ≤ 10 minutos: problema 1 min, idea 1 min, construcción 2 min, demo en vivo de C, S e ISAC 4 min, resultados 1.5 min, aula 0.5 min. Incluye la lista de tomas, qué pantalla del panel se muestra en cada momento y la prueba de "solo recepción". Sin música con derechos ni marcas de terceros.
```

### P72 Revisión final contra requisitos (G5)

```text
Sigue las reglas de P00. Puerta G5. Revisa reporte, instrucciones y video contra spec/requirements.md (R1 a R14, P1 a P6) y contra las bases (continuidad/contexto.md §1). Dame una tabla con requisito, evidencia (archivo o sección) y estado. Señala cualquier cifra sin fuente y cualquier afirmación que exagere lo medido.
```

---

## F9 Viaje

### P80 Logística del viaje

```text
Sigue las reglas de P00. Fase F9. Ayúdame a planear el viaje a Kioto (20 a 25 de junio de 2027): requisitos de visa para Japón con pasaporte colombiano (verifica en fuentes oficiales), cartas que exige el estipendio, lista de equipaje y repuestos sin baterías, compra de transmisores certificados en Japón, factura proforma para aduana y plan B de la demo. Déjalo en docs/viaje.md con fechas límite.
```

---

## Utilidades

### P90 Cerrar una tarea

```text
Sigue las reglas de P00. Terminé la tarea <ID>. Verifica que se cumple su criterio de aceptación en continuidad/plan-de-trabajo.md y dime cómo lo comprobaste. Luego: marca la casilla en spec/tasks.md; actualiza continuidad/contexto.md (§5, §8 y §9 si aplica), design.md si cambió el diseño, y las cifras afectadas en proposal/DR-ANT_proposal.tex o en el reporte; haz commit con Conventional Commits y push a main; y dime cuál es la siguiente tarea.
```

### P91 Un modelo cambió: propagar cifras

```text
Sigue las reglas de P00. Cambié <modelo o parámetro>. Vuelve a ejecutar los scripts afectados de sim/final_5g5/, compara las cifras nuevas con las de sim/final_5g5/README.md y la propuesta, y actualiza todos los documentos donde aparezcan. Dame una tabla de antes y después.
```

### P92 Auditoría de honestidad

```text
Sigue las reglas de P00. Revisa <proposal/DR-ANT_proposal.tex | report/ | docs/edu/> y lista cada cifra o afirmación técnica con su fuente (archivo de datos, documento de medición o referencia). Marca las que no tienen fuente, las que presentan como medido algo simulado y las que exageran. Propón correcciones.
```

### P93 Retomar tras un error del terminal o del entorno

```text
Sigue las reglas de P00. La sesión anterior se cortó mientras <describe qué se hacía>. Revisa git status, los logs en sim/out/ y los archivos modificados recientemente. Dime qué quedó a medias y si los resultados están completos, y propón cómo terminar sin perder trabajo. No borres nada sin preguntarme.
```
