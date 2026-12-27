# Diseño: DR-ANT (Dual-Role ANTenna)

Estado: v0.2 (2026-12-27). Sustituye la v0.1. Cifras marcadas **NEC** = modelo de momentos `sim/espar_design.py`; **escena** = `sim/isac_scene.py`. Ambas son simulaciones con supuestos declarados; nada está medido todavía. Fundamentos y fuentes: `docs/fundamentos.md`.

## 1. Qué se propone

Un receptor de 2.4 GHz de un solo puerto con una antena ESPAR reconfigurable, que escucha tráfico de routers Wi-Fi y balizas BLE comerciales sin modificar. Tiene dos papeles que la física pone en conflicto:

- **Comunicación (C):** haz hacia el TX deseado y nulo hacia el interferente. Se mide la SIR, la pérdida de tramas por número de secuencia y la carga útil decodificada.
- **Sensing (S):** el router es el iluminador de oportunidad. La antena pone el nulo sobre él y el haz sobre el sector vigilado. Así recupera el rango dinámico del CSI de 8 bits y cambia el vector estático (multitrayecto físico) para salir de los puntos ciegos. Detecta movimiento humano (mapa angular) y la firma armónica de un rotor (blanco: dron sin enlace RF).
- **Supervisor ISAC:** recorre el frente de Pareto entre los dos objetivos, o intercala estados paquete a paquete para operar ambos modos a la vez.

## 2. Antena

### 2.1 Geometría (NEC, `sim/out/espar_design.json`)

| Parámetro | Valor | Origen |
|---|---|---|
| Frecuencia | 2.412 a 2.472 GHz (canales 1 a 13), centro 2.442 GHz | ISM 2.4 GHz |
| Elementos | 1 monopolo activo central y 6 parásitos a 60° | ATR (Sun 2004) |
| Radio del anillo | 0.25 λ = 30.7 mm | Harrington, ATR |
| Altura de monopolo | 0.235 λ = 28.8 mm, varilla de latón de Ø2 mm | ajuste NEC |
| Plano de tierra | disco de radio 0.5 λ = 61.4 mm (Ø123 mm) | compacto |
| Faldón | cilindro de 0.25 λ = 30.7 mm bajo el borde | haz al horizonte (Schlub 2003) |
| Conmutador por parásito | SP4T de sintonía de apertura (BGSA143GL10: R_ON 1.15 Ω, C_OFF 140 fF, 3 GPIO) | hoja de datos |
| Estados por parásito | vía a tierra (corto), 4.7 nH, 1.0 pF, todo apagado (≈ −j105 Ω) | búsqueda E6 en NEC |
| Configuraciones | 4⁶ = 4096; **789 con RL > 6 dB en los canales 1, 7 y 13** | NEC |

La placa es FR4 de 1.6 mm, cobre superior como tierra, conmutadores y control en la cara inferior. El faldón es una tira de latón o un tubo de cobre soldado al borde. El modelo NEC no incluye el FR4 ni el conector: los verifica openEMS en F2.

### 2.2 Desempeño simulado (NEC)

| Magnitud | Valor |
|---|---|
| Ganancia realizada del haz en el horizonte | 5.3 a 5.7 dBi en las 12 direcciones de 30° |
| Estado "todo apagado" (casi omni) | 0.7 dBi en el horizonte, pico a 85° desde el cenit |
| Haz a 0°: HPBW, frente/espalda, RL (canales 1/7/13) | 85°, 14.4 dB, 7.0 / 6.6 / 6.2 dB |
| Contraste haz − nulo (peor caso en la banda), mediana por separación | 60°: 13.9 dB · 90°: 18.2 · 120°: 17.7 · 150°: 17.6 · 180°: 16.9 |
| Sin faldón (disco 0.75 λ) | pico a 35° desde el cenit, −1.1 dBi en el horizonte |
| Con 2 estados (SPDT) en vez de 4 | contraste a 120° de 12.7 dB en lugar de 22.3 dB |

Lectura honesta: el RL de ~6 dB es el mínimo aceptable (la especificación de ATR para su ESPAR de TV es RL > 6 dB). En F2 se agrega una red de adaptación fija en el puerto central, centrada en la impedancia típica del libro de códigos. Se esperan nulos medidos de 10 a 15 dB (ATR midió unos 19 dB con varactores en cámara anecoica).

### 2.3 Libro de códigos

`sim/out/codebook.json`: para cada par (haz, nulo) en una rejilla de 30° (12 haces y 108 pares con separación ≥ 60°), la configuración que maximiza el contraste en el peor canal manteniendo el haz a ≤ 3 dB del máximo. Se recalibra con medición (F4) y el lazo cerrado lo refina en línea.

## 3. Receptor (solo recepción)

- **ESP32-S3** (DevKitC-1U, conector u.FL) en `WIFI_MODE_NULL` y modo promiscuo, con CSI activado (LLTF y HT-LTF). BLE en escaneo **pasivo**. Nunca se llama a funciones de transmisión: no hay ping, ESP-NOW, sondas ni escaneo activo.
- Cada paquete lleva: MAC origen, número de secuencia, RSSI, `agc_gain` y `fft_gain`, marca de tiempo, CSI y **estado de antena vigente**. El estado se cambia entre paquetes, y los paquetes cuya recepción cruza un cambio se descartan.
- Control de la antena: 18 líneas (6 × 3 GPIO) mediante dos expansores de E/S o registros de desplazamiento, alimentados a 3.3 V. Cambio de estado en microsegundos.
- Ganancia: se prueba con AGC libre y con ganancia fija por estado (`esp_csi_gain_ctrl`). En el modelo de escena la ganancia fija es lo que permite detectar blancos de −30 dBsm (sección 5.3).
- PC (Python): captura en un proceso por puerto serie, procesado y panel en tiempo real.
- Verificación de R1: un segundo receptor (otro ESP32 en modo sniffer o un analizador) confirma que nunca aparece la MAC del receptor. Queda registrado en el video.

## 4. Modo comunicación

1. **Descubrimiento:** se recorren los 12 haces y se registra el RSSI de cada MAC. PPCC (correlación con los patrones calibrados) estima la DoA del TX deseado A y del interferente B (Taromaru y Ohira; Rzymowski 2022).
2. **Libro de códigos:** se carga el estado (haz A, nulo B).
3. **Refinamiento en línea:** ascenso por coordenadas sobre los 6 parásitos (4 estados cada uno) con el costo J = RSSI_A − RSSI_B, promediado en una ventana. Se repite si J cae 3 dB o si cambia la DoA.
4. **Métricas en pantalla:** J (SIR), tasa de pérdida de tramas de A por huecos en el número de secuencia (sin descifrar), y para BLE la tasa de recepción de anuncios y la carga útil decodificada.

Para que la interferencia esté limitada por SINR y no por CSMA, B se pone en un canal parcialmente solapado (A en el 6, B en el 8 o el 9) y cerca del receptor. Hay un caso BLE: baliza en el canal 37, solapado por un Wi-Fi con tráfico en el canal 1.

## 5. Modo sensing

### 5.1 Física (detalle en fundamentos §3)

- El AGC y los 8 bits del CSI se reparten según la potencia total, dominada por el trayecto directo. El ruido de ganancia por paquete es multiplicativo, así que la cifra que importa es eco/directo = |H_d|/|H_s|.
- Cada estado de antena cambia H_s antes de la fase aleatoria del receptor. Es el "multitrayecto virtual" de Niu 2018 hecho en hardware, válido con una antena y solo amplitud.

### 5.2 Algoritmos

- **Estado de sensing:** maximiza eco/directo hacia el sector vigilado. Si no se conoce el sector, se maximiza en línea el **SNR de movimiento** = potencia en la banda de movimiento / potencia en una banda de control, durante una calibración de 10 s.
- **Mapa angular de actividad:** se recorren 6 haces con 200 ms por haz. Para cada uno se calcula la energía de la primera componente principal de las subportadoras en 0.5 a 3 Hz (movimiento de extremidades) frente a la banda de 10 a 20 Hz. Resultado: diagrama polar de dónde hay movimiento, actualizado cada 1.2 s.
- **Detector de rotor:** amplitud de subportadoras (excluyendo DC y bordes), primera componente principal, periodograma de **Lomb-Scargle** (muestreo no uniforme), suma armónica en f₀ … 4f₀ y búsqueda de f₀ entre 20 y 200 Hz. Umbral fijado con datos sin blanco para una Pfa dada.

### 5.3 Resultados de la escena (supuestos en `sim/isac_scene.py`)

Escena: sala de 6 × 5 m. TX A a 0° y 3 m (20 dBm EIRP), TX B a 120° y 1.5 m, rotor a 60° y 1.2 m. Hélice de 10" a 2400 rpm (línea esperada a 80 Hz). Paquetes de A con llegada de Poisson. Ventana de 2 s.

Frente de Pareto (963 estados adaptados):

| Estado | SIR A/B | Eco/directo (dB re 1 m²) |
|---|---|---|
| Todo apagado (referencia) | −0.9 dB | −13.5 dB |
| Mejor comunicación | **+17.2 dB** | −12.5 dB |
| Mejor sensing | −18.3 dB | **+8.1 dB** |

Detección del rotor con ganancia fija por estado, 500 paquetes/s (estadística de peine en dB; sin blanco da entre 5.6 y 7.4 dB; "sí" = f₀ estimada dentro de ±2 Hz de 80 Hz):

| RCS de pala (pico) | Todo apagado | Comunicación | Sensing |
|---|---|---|---|
| −20 dBsm (carbono) | 19.8 sí | 18.0 sí | 22.6 sí |
| −30 dBsm | 12.9 sí | 9.7 sí | 21.7 sí |
| −40 dBsm (plástico, supuesto) | 6.4 no | 7.1 no | **17.9 sí** |

Con el AGC normalizando cada paquete (caso pesimista), solo el estado de sensing detecta el blanco de −20 dBsm (23.2 dB) y ninguno detecta los de −30 o −40 dBsm. Hay dos lecciones: la ganancia fija se mide en F0, y el estado de antena decide la detección de blancos débiles.

Lo que la escena no modela: la variación del AGC real del ESP32, el ruido de fase del oscilador, el movimiento de personas y la vibración del banco. Las RCS de pala son supuestos.

## 6. Supervisor ISAC

- Modo C, modo S y modo **ISAC**:
  - (a) un estado del frente de Pareto elegido con un control "más comunicación ↔ más sensing";
  - (b) intercalado de los estados C y S paquete a paquete con una proporción configurable, por ejemplo 30/70. Cada flujo queda a una fracción de la tasa, y Lomb-Scargle tolera el muestreo irregular.
- Disparadores automáticos: J por debajo del umbral pasa a C. Una detección en el mapa de actividad pasa a S, enfocando el sector.
- El panel muestra el modo, el patrón polar del estado vigente (calibrado), J, la pérdida de tramas, el mapa de actividad, el espectrograma con el peine marcado y la posición actual en el frente de Pareto.

## 7. Montaje de demostración y magnitudes medidas

Mesa de 2 × 1.5 m. ESPAR en un mástil de 30 cm. Router A, hotspot o router B, banco del rotor fuera de la línea A-receptor (dependencia biestática), una persona que camina y un portátil con el panel. Todo cabe en dos maletas.

| ID | Experimento | Magnitud | Objetivo |
|---|---|---|---|
| E1 | S11 por estado (VNA de 6 GHz) | \|S11\| en canales 1 a 13 | RL > 6 dB en el libro de códigos |
| E2 | Patrón con giratoria y baliza o router como fuente, RSSI | ganancia relativa, F/B, profundidad de nulo, inclinación | 12 haces, nulo ≥ 10 dB |
| E3 | NEC/openEMS frente a medición | error de ángulo de haz y de nulo | ≤ 15° |
| E4 | Comunicación con interferente, 10 posiciones | ΔSIR, pérdida de tramas, carga BLE | ΔSIR mediana ≥ 10 dB frente a la referencia |
| E5 | A/B de eco/directo y SNR de movimiento | estado S frente a todo apagado | mejora ≥ 5 dB |
| E6 | Rotor: carbono y plástico, 1/2/3 m | ROC de la estadística de peine, frente a persona, ventilador y vacío | Pd ≥ 0.9 con Pfa ≤ 0.1 a 1 a 2 m (carbono) |
| E7 | Convergencia del lazo | tiempo hasta J estable | < 5 s |
| E8 | Frente de Pareto medido | SIR y SNR de movimiento por estado | existe el compromiso y se recorre en vivo |
| E9 | Reproducibilidad | un estudiante ajeno repite B1 | lo logra en una sesión |

## 8. Material educativo

Tres prácticas de 15 minutos con una página de teoría cada una:

- **B1 "Encuentra el router":** girar el haz y ver el RSSI. Se explica el acoplamiento y la idea de Yagi.
- **B2 "Escóndete del router":** poner un nulo y ver caer la señal. Se explica la interferencia.
- **B3 "Ve sin cámara":** el mapa de actividad y la hélice. Se explican el eco, los vectores estático y dinámico y por qué el nulo ayuda.

Se publican el proyecto KiCad, los archivos para el ensamblaje por un servicio PCBA, el firmware, el panel, el libro de códigos y los scripts NEC.

## 9. Riesgos

| Riesgo | Prob. | Mitigación |
|---|---|---|
| Tasa de CSI pasiva < 250 paquetes/s o caídas del controlador | media | F0 lo mide. Rotor a menor rpm (líneas a 40 Hz). Plan B: persona y ventilador |
| Ganancia fija no disponible o inestable | media | Normalización por estado con el RSSI. El estado S sigue siendo necesario (escena) |
| Nulos medidos poco profundos | alta | Libro de códigos calibrado con medición y lazo cerrado. Segunda PCB prevista |
| RL bajo en algunos estados | media | Red de adaptación fija en el puerto central. Se filtra el libro de códigos |
| Encapsulado TSLP-10 difícil | alta | Ensamblaje por servicio PCBA. Alternativa: SPDT, con 2 estados y menos contraste |
| CSMA oculta el efecto del nulo | media | Canal solapado o caso BLE (sección 4) |
| Reglas de Japón (TX certificados, rotor, baterías) | media | Routers comprados en Japón o celulares en hotspot. Rotor con fuente de red y protector, sin baterías |
| Equipo de 2 personas | cierta | Plan con reparto de roles y pocas dependencias (tasks.md) |

## 10. Preguntas al comité

- ¿Se declara el valor del equipo propio (portátil, impresora 3D) en el costo?
- ¿Se permite un rotor de banco con protector y fuente de red en el recinto?
- ¿Se aceptan mediciones de patrón hechas en el laboratorio propio antes del viaje?
