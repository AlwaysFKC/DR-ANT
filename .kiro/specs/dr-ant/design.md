# Diseño: DR-ANT

Estado: borrador v0.1. Todo número de desempeño es un **objetivo** salvo los marcados como "modelo", que vienen de `sim/espar_model.py` (primer orden, optimista).

## 1. Qué se propone

Un receptor de 2.4 GHz con una antena reconfigurable de un solo puerto. Escucha el tráfico de routers Wi-Fi y balizas BLE comerciales sin modificar y trabaja en dos modos:

- **Comunicación (C):** recibe de un TX elegido (por MAC) con el haz hacia él y un nulo hacia el interferente.
- **Sensing (S):** usa los routers como iluminadores de oportunidad. Pone un nulo sobre el iluminador para que el eco no quede enterrado bajo la señal directa, detecta movimiento y busca la firma periódica de un rotor.

Un supervisor decide el modo y la configuración con un lazo cerrado.

Aplicación: un dron guiado por fibra óptica no emite radio, así que un detector de RF no lo ve. Sus rotores sí dispersan señales Wi-Fi ambientales con una modulación periódica. La demostración usa un rotor de banco como blanco controlado y movimiento humano como segundo blanco.

## 2. Qué cambia respecto a la propuesta inicial

| Propuesta inicial | Diseño actual | Motivo |
|---|---|---|
| Dron cebo con fibra óptica | El dron es el **blanco**. No se vuela nada | La fibra y el vuelo no puntúan. Llevar baterías y volar en Japón es un riesgo |
| "Perturbaciones tipo peine por el aire del dron" | Firma micro-Doppler: líneas armónicas separadas por la frecuencia de paso de pala | Es el mecanismo físico documentado (ver referencias) |
| La antena no estaba definida | ESPAR de 7 monopolos con terminaciones conmutables | Un criterio entero del concurso es la reconfigurabilidad |
| "Autoadaptable" sin definir | Lazo cerrado con costo medible y algoritmo concreto | Se puede medir y demostrar |
| Sensing y comunicación como ideas separadas | El mismo nulo sirve en ambos modos | Es el argumento de creatividad |

## 3. Arquitectura

```
 COTS TX (router, hotspot, baliza BLE)  ──aire──►  ESPAR 7 monopolos (1 puerto)
                                                     │ cable coaxial / u.FL
                                                     ▼
                                        ESP32-S3 (u.FL), 1 cadena RF
                                        modo promiscuo + CSI + RSSI por MAC
                                          │ I2C                  │ USB serie
                                          ▼                      ▼
                           expansor GPIO ─► 6 × SP4T         PC (Python)
                           (estado de cada parásito)          dashboard + supervisor
```

Una sola cadena RF significa que solo se ve un patrón a la vez. Eso condiciona todo el diseño (sección 6).

## 4. Antena

### 4.1 Geometría

| Parámetro | Valor | Nota |
|---|---|---|
| Frecuencia central | 2.45 GHz (λ = 122.4 mm) | Banda ISM, canales Wi-Fi 1 a 13 y BLE |
| Elementos | 1 activo en el centro y 6 parásitos en un hexágono | Configuración ESPAR clásica |
| Radio del hexágono | λ/4 ≈ 30.6 mm | Punto de partida del modelo. Se optimiza en F2 |
| Altura de monopolo | ≈ 0.24 λ ≈ 29 mm | Se ajusta por simulación (efecto del grosor) |
| Plano de tierra | disco o cuadrado de ≥ 150 mm sobre PCB FR4 | Los monopolos son varilla de latón soldada a la PCB |
| Polarización | vertical lineal | |

### 4.2 Reconfiguración

Cada parásito se conecta con un conmutador SP4T (u otro equivalente) a una de 4 terminaciones a tierra: corto, abierto, reactancia inductiva o reactancia capacitiva. Son 4⁶ = 4096 configuraciones, todas digitales (sin tensiones altas, sin curva de varactor por calibrar, conmutación en microsegundos).

Antecedentes: la ESPAR clásica (un activo y parásitos con reactancias variables) forma haz y nulos con un solo puerto y sin red de alimentación. Hay trabajo con conmutadores RF analógicos en lugar de varactores y trabajo con algoritmos adaptativos que solo usan potencia recibida (ver `docs/referencias.md`). Lo que se propone es usar una terminación discreta de 4 estados y un código preoptimizado más ajuste en línea.

### 4.3 Resultado del modelo (sim/out_model.txt)

Modelo de impedancias mutuas de monopolos sobre plano infinito, 2 Ω de pérdida por elemento cargado, nulo con piso de −25 dBi, condición de pérdida de retorno > 6 dB. La comprobación de cordura (todos abiertos) da 5.34 dBi frente a 5.16 dBi de la teoría.

| Juego de 4 estados (reactancia, Ω) | Configs con RL > 6 dB | Ganancia pico (modelo) | G(haz) − G(nulo) mediana, separación 60° / 120° / 180° |
|---|---|---|---|
| A: corto, abierto, +j50, −j50 | 192 de 4096 | 9.2 dBi | 12 / 16 / 17 dB |
| **B: corto, abierto, +j25, −j100** | 1040 de 4096 | 9.6 dBi | **21 / 25 / 25 dB** |
| C: +j100, +j30, −j30, −j100 | 394 de 4096 | 9.1 dBi | 18 / 21 / 22 dB |
| Reactancia continua (cota, varactores) | | | 31 a 34 dB (con piso de −25 dBi) |

Lectura: con 4 estados discretos por elemento se obtiene la mayor parte de lo que daría un varactor continuo. El juego B es el candidato. Los 9 dBi de ganancia son optimistas: una ESPAR de λ/4 trabaja cerca de la superdirectividad, con alto Q y mucha sensibilidad a tolerancias. Se espera menos (5 a 7 dBi) y nulos de 10 a 15 dB tras la fabricación. El lazo cerrado (sección 6) existe para compensar esa diferencia.

Forma de los haces (juego B, modelo): pico 9.6 dBi, ancho a −3 dB de unos 111°, relación frente/atrás 12 dB, mínimo −7.6 dBi. Los haces son anchos: el sistema distingue 6 sectores, no apunta con precisión. El nulo de la figura (`sim/out/espar_model_patterns.png`) es una muesca angosta, de pocos grados, así que un error de ángulo o de fabricación lo desplaza y lo hace menos profundo. Por eso el ajuste en línea es parte del diseño.

Lo que el modelo **no** incluye: PCB finita, acoplamiento a las pistas de control, pérdidas reales de los conmutadores, tolerancia de los componentes. Se cubre en F2 con simulación de onda completa.

## 5. Modos y algoritmos

### 5.1 Observables

El ESP32-S3 en modo promiscuo entrega, por cada trama recibida: MAC transmisor, RSSI, canal, número de secuencia y CSI (amplitud y fase por subportadora, unas 52 a 64 en 20 MHz). BLE en escaneo pasivo entrega MAC, RSSI y carga útil de la baliza.

### 5.2 Modo comunicación

- **Costo:** J = RSSI(MAC objetivo) − RSSI(MAC interferente más fuerte), medido con tramas de ambos en la misma ventana de configuración.
- **Búsqueda:** (1) barrido de las 6 direcciones del libro de códigos; (2) ascenso coordenada a coordenada sobre los 6 parásitos (4 estados cada uno), partiendo del mejor haz; (3) repetición cuando J cae más de 3 dB.
- **Métricas visibles:** J antes y después, tasa de tramas recibidas del objetivo (por número de secuencia) y para BLE la carga útil decodificada de la baliza.
- **Comparación:** antena de referencia (monopolo con parásitos abiertos) en el mismo lugar y en la misma ventana de tiempo.

### 5.3 Modo sensing

1. **Nulo sobre el iluminador.** Se busca la configuración que minimiza la potencia directa del router manteniendo cobertura del área. La hipótesis es que la profundidad de modulación (varianza de la amplitud de CSI sobre su media) del eco aumenta frente a la antena omni. **Se mide con un experimento A/B (E5).**
2. **Mapa angular de actividad.** Se recorren los 6 haces. Para cada uno se calcula la varianza temporal de la amplitud de CSI en una ventana corta. El resultado es un diagrama polar de "dónde se mueve algo". Hay antecedentes de detección de movimiento con antenas de patrón reconfigurable y Wi-Fi sin modificar.
3. **Firma de rotor.** Con el haz en el sector más activo se recoge CSI a la máxima tasa posible, se reduce a una serie (primera componente principal de las subportadoras), se calcula la STFT y se busca un peine armónico: una frecuencia fundamental f₀ con picos en 2f₀, 3f₀, con f₀ en la banda de paso de pala del rotor. El movimiento humano ocupa por debajo de unos 20 Hz, así que la banda separa ambos.

### 5.4 Presupuesto de muestreo (verificar en la puerta G0)

Frecuencia de paso de pala = rpm / 60 × número de palas. Un rotor de banco de 2 palas entre 3000 y 6000 rpm da 100 a 200 Hz. Se necesita una tasa de CSI de al menos 2.5 veces ese valor, es decir ~500 a 1000 tramas/s. Un router en reposo solo emite beacons a ~10 Hz, así que hace falta tráfico: un portátil que haga streaming o `iperf` a otro cliente de la misma red genera tramas que el ESP32 solo escucha. La tasa real de CSI en modo promiscuo del ESP32-S3 **no está verificada**. Esa es la primera medición del proyecto.

El micro-Doppler de dron a escala pequeña es débil: reportes comerciales dan ecos de pala 20 a 40 dB por debajo del cuerpo en radar dedicado. Con Wi-Fi y un ESP32 el alcance esperado es de 1 a 3 m. Se declarará así.

### 5.5 Supervisor

Máquina de estados: `ESCUCHA → SENSING → (TX objetivo con SIR bajo) → COMUNICACIÓN → ESCUCHA`. Dos disparadores: caída de J por debajo de un umbral o una detección de actividad. Con una cadena RF, la "simultaneidad" es por división de tiempo (p. ej. 70% sensing, 30% comunicación). Hay que medir la pérdida que esto causa en cada modo.

## 6. Montaje de demostración y experimentos

Mesa de 1.5 × 1 m: ESPAR sobre un mástil de 30 cm, router A (objetivo), router o hotspot B (interferente), rotor de banco (motor sin escobillas con hélice, controlador y fuente de laboratorio, con protector), una persona caminando. Portátil con el panel: modo actual, patrón polar en vivo, J y SIR, tasa de tramas, mapa angular de actividad y espectrograma con el peine marcado.

| ID | Experimento | Magnitud | Objetivo (a confirmar) |
|---|---|---|---|
| E1 | S11 de la antena en cada estado (NanoVNA) | |S11| en 2.4 a 2.5 GHz | RL > 6 dB en los estados del libro de códigos |
| E2 | Patrón en 6 haces y 1 nulo (giratoria y fuente de referencia) | Ganancia relativa, F/B, profundidad del nulo | haz hacia delante 4 a 6 dB sobre el monopolo, nulo ≥ 10 dB |
| E3 | Simulación frente a medición | Diferencia de ángulo de haz y de nulo | ≤ 15° |
| E4 | Comunicación con interferente | ΔSIR, tasa de tramas, 10 posiciones | ΔSIR mediana ≥ 10 dB |
| E5 | A/B del nulo sobre el iluminador | Profundidad de modulación de CSI | mejora ≥ 3 dB |
| E6 | Detección del rotor | ROC frente a persona y ventilador, a 1, 2, 3 m | Pd ≥ 0.9 con Pfa ≤ 0.1 a 1 a 2 m |
| E7 | Convergencia del lazo | Tiempo hasta J estable | < 5 s |
| E8 | Reproducibilidad | Un estudiante ajeno repite B1 con la guía | lo logra en una sesión |

La medición de patrón usa el NanoVNA como fuente en un laboratorio propio (potencia del orden de −10 dBm) y **no forma parte del equipo que viaja a Japón**.

## 7. Valor educativo

Tres experimentos de aula, cada uno con una página de teoría para no ingenieros:

- **B1 "Encuentra el router":** girar el haz y ver el RSSI subir y bajar.
- **B2 "Escóndete del router":** colocar un nulo y ver la señal caer.
- **B3 "Ve moverse a alguien":** mapa angular de actividad al caminar.

Se publican los archivos de la PCB, el firmware, el panel y un libro de códigos precalculado.

## 8. Riesgos

| Riesgo | Prob. | Efecto | Mitigación |
|---|---|---|---|
| El CSI del ESP32-S3 no alcanza la tasa para el rotor | media | P4 no se cumple | Puerta G0. Plan B: blanco ventilador y persona. Plan C: receptor SDR de solo recepción (ver software.md) |
| El nulo no mejora el sensing | media | P3 no se cumple | Se reporta el resultado negativo y se usa el nulo solo en C. El experimento sigue siendo válido para el criterio de calidad |
| La ESPAR fabricada no sigue al modelo | alta | Nulos poco profundos | Calibración por estado. El lazo cerrado corrige. Segunda PCB prevista |
| Conmutadores con demasiada pérdida a 2.4 GHz | media | Menos ganancia | Elegir con datasheet y probar en F2. Alternativa: 2 diodos PIN por elemento |
| Reglas de Japón sobre rotores y baterías en el recinto | media | Demo limitada | Banco con fuente de laboratorio, sin baterías. Consultar al comité |
| Un solo RF chain impide ver dos patrones a la vez | cierta | Simultaneidad limitada | División de tiempo y cuantificar la pérdida |
| Cronograma corto hasta el 31 de dic. | alta | Propuesta débil | Solo F0 y F1 antes de esa fecha. Resto depende de ser semifinalista |

## 9. Preguntas abiertas para el comité

- ¿El hardware que el equipo ya posee cuenta en el costo? Se propone declararlo con valor de mercado.
- ¿Se permite un rotor de banco alimentado desde red como blanco?
- ¿Se puede medir el patrón de la antena en un laboratorio propio antes del viaje y presentar solo los resultados?
