# Fundamentos: lo que hay que saber para DR-ANT

> **Aviso (30 dic 2026):** este documento describe la versión anterior a 2.4 GHz con ESP32-S3 como receptor. Lo vigente es `spec/design.md` v1.0 (5.5 GHz, SDR y tarjeta Wi-Fi); si algo no coincide, manda ese archivo.

Este documento resume la lectura **completa** de las fuentes de `docs/referencias.md` (columna "leído" = C). Cada sección termina con la consecuencia para el diseño. Las cifras propias salen de `sim/` y se marcan como "modelo NEC" o "modelo de escena". Son simulaciones, no mediciones.

---

## 1. Qué premia el concurso (y qué ya vieron los jueces)

Lista de ganadores de la página oficial de AP-S:

| Año | Puesto | Proyecto | Lectura |
|---|---|---|---|
| 2026 | 1.º | BabyCare: niños olvidados en autos calientes (Francia) | Aplicación social clara |
| 2025 | 1.º | UC3M Beam Tracking System (España) | Seguimiento de haz |
| 2025 | 2.º | ECHO, Universidad Nacional de Colombia: seguimiento de haz con ADALM-PLUTO y un arreglo | Seguimiento de haz, equipo colombiano |
| 2023 | 2.º | Superficie reflectora inteligente para agricultura (Beirut) | Reconfigurabilidad con aplicación |
| 2020 | 2.º | Michigan State: detección y localización de drones | **Ya hubo un proyecto de drones** |
| 2019 | 1.º a 3.º | Sistemas DIY de medición de antenas | El valor educativo pesa |

Consecuencias:
- Dirigir un haz hacia un transmisor ya ganó dos veces en 2025. Por sí solo no es novedoso. La diferencia tiene que estar en la parte ISAC: la misma antena optimizada para dos objetivos opuestos y el compromiso entre ellos.
- La detección de drones ya apareció en 2020 (radar activo). La nuestra es pasiva, solo receptora, con Wi-Fi ambiental y para drones sin enlace de radio. Hay que decirlo explícitamente.
- La revisión de la propuesta evalúa "probabilidad de lograr el objetivo", creatividad y calidad del texto. Un diseño simulado con números concretos y un plan de riesgos con salidas creíbles puntúa mejor que una promesa ambiciosa.
- En 2026 el estipendio era de hasta US$6,000. En 2027 es de hasta US$10,000 para dos representantes. Con dos integrantes, viajan los dos.

## 2. La antena ESPAR

### 2.1 Principio

Fuentes: Harrington (1978), citado por todas; Sun, Hirata, Ohira y Karmakar, IEEE TAP 2004; Taromaru y Ohira, URSI 2005.

Una ESPAR tiene **un solo elemento alimentado** (monopolo central conectado al receptor) y N elementos **parásitos** alrededor, cada uno terminado en una reactancia jx_k a tierra. El parásito no está conectado al receptor. Recibe corriente por **acoplamiento mutuo** y la reirradia. Cambiar x_k cambia la amplitud y la fase de esa corriente, y con ellas el patrón.

Ecuación de red (forma de Taromaru y Ohira): con Y la matriz de admitancias de los 7 puertos y X = diag(z_s, jx_1, ..., jx_6),

    w = 2 z_s (Y⁻¹ + X)⁻¹ u₀,      D(φ) = wᵀ a(φ)

- w es el **vector de pesos equivalente**. Cumple el mismo papel que los pesos de un formador de haz digital, pero no se ajusta directamente: depende de las reactancias de forma **no lineal**.
- a(φ) es el vector de direccionamiento del arreglo circular (fases geométricas de cada elemento).
- Propiedades demostradas: la relación entre x y w es biunívoca. Si se varía una sola x_k, w_k recorre un **círculo** en el plano complejo que pasa por el origen (transformación bilineal). Por eso una reactancia muy grande (abierto) "apaga" ese parásito.

Intuición de Yagi (Sun 2004, sección VI): el algoritmo convierte el parásito del lado deseado en **director** y los del lado del interferente en **reflectores**. Un monopolo parásito λ/4 en corto actúa como reflector. Uno abierto en la base apenas se acopla: con separación λ/4 su efecto es casi nulo (Sun, Ning y Jiang, URSI 2014).

Elección del radio del anillo (Harrington, citado por Sun 2004): con radio > λ/4 aparecen lóbulos traseros y baja la ganancia. Con radio < λ/4 el arreglo se vuelve superdirectivo: alto Q, banda angosta y pérdidas. **λ/4 es el compromiso estándar.**

### 2.2 Cómo se controla

- Sun 2004 usa SPSA (aproximación estocástica por perturbación simultánea). Perturba las 6 reactancias a la vez con signos aleatorios y estima el gradiente con dos mediciones. Su costo es la correlación cruzada con una **señal de referencia conocida**, así que exige conocer los datos. Nosotros no los conocemos.
- Taromaru y Ohira describen alternativas que sirven sin referencia:
  - **Maximización de potencia (PM):** elegir, entre patrones predefinidos, el de mayor RSSI.
  - **PPCC (correlación cruzada de patrones de potencia):** estima la dirección de llegada (DoA) correlacionando el vector de RSSI medido en varios patrones con los patrones calibrados.
  - Procesamiento en el dominio de las reactancias (MUSIC/ESPRIT con varios patrones en el tiempo), que exige un preámbulo repetido.
- Rzymowski, Nyka y Kulas (Sensors 2022) confirman PPCC **solo con RSSI** con 12 patrones y un microcontrolador simple.

### 2.3 Qué rinde una ESPAR real (mediciones publicadas)

| Fuente | Construcción | Resultado medido |
|---|---|---|
| Sun 2004 (ATR, Kioto) | 7 monopolos λ/4, radio λ/4, 2.484 GHz, 2 varactores 1SV287 por parásito | Nulo de ~19 dB. SINR de salida 13 a 15 dB con SIR de entrada 0 dB. Desviación de 5.4 dB entre pruebas. RL de −10 dB en 30 MHz con las reactancias restringidas |
| Rzymowski 2022 (Gdańsk) | 1 activo y 12 parásitos en dos filas, conmutadores SPDT (corto/abierto), FR4 de 1.55 mm, 2.44 GHz | Ganancia de ~8 dBi. Haz inclinado **46° a 56° desde el cenit**. HPBW en acimut de 88° a 100°. \|S11\| entre −8.8 y −20.9 dB según el estado |
| Taromaru 2005 | ESPAR plana para TV | Especificación típica: RL > 6 dB y relación frente/espalda > 10 dB |

Consecuencia: los objetivos realistas son 5 a 8 dBi de ganancia, nulos de 10 a 20 dB tras la fabricación, ancho de haz de unos 90° y RL > 6 dB. Lo que prometa más que eso hay que justificarlo con medición.

### 2.4 El plano de tierra finito inclina el haz hacia arriba

Un monopolo sobre tierra **infinita** irradia al máximo en el horizonte. Sobre un disco finito, la difracción en el borde lleva el máximo hacia arriba. Gdańsk mide la inclinación (46° a 56° desde el cenit, es decir 34° a 44° sobre el horizonte). Nuestro modelo NEC lo reproduce: disco de 0.75 λ sin faldón, pico a 35° desde el cenit y −1.1 dBi en el horizonte.

La solución clásica es el **faldón de tierra** (*ground skirt*): un cilindro metálico que cuelga del borde del disco. Schlub, Lu y Ohira (IEEE TAP 2003) llegan a 7.3 dBi simulados en el horizonte. En nuestro modelo NEC, un disco de 0.5 λ con faldón de 0.25 λ lleva el pico a 85° desde el cenit, prácticamente al horizonte.

Consecuencia: **la antena lleva faldón.** Sin él, los routers puestos sobre la mesa caerían en la zona de baja ganancia.

### 2.5 Terminaciones: varactor, PIN, SPDT o SP4T

| Opción | Ventaja | Problema |
|---|---|---|
| Varactores (ATR) | Reactancia continua, nulos profundos | Tensiones de polarización de hasta 20 V con DAC de 12 bits. Hay que calibrar la curva C(V) |
| PIN corto/abierto | Barato, se suelda a mano | Corriente de polarización y choques de RF. Solo 2 estados |
| SPDT corto/abierto (Gdańsk) | GPIO directo, bajo consumo | Solo 2 estados |
| **SP4T de sintonía de apertura** (p. ej. Infineon BGSA143GL10) | 4 estados por GPIO, R_ON 1.15 Ω, C_OFF 140 fF, hecho para conmutar L y C | Encapsulado TSLP-10 de 1.1 × 1.5 mm: requiere ensamblaje profesional o aire caliente |

Datos del SP4T (hoja de datos, tabla lógica). Los puertos apagados quedan en derivación a tierra, así que desde el común cada rama apagada es una C_OFF a tierra. A 2.44 GHz, 140 fF son −j465 Ω. Con las 4 ramas apagadas suman 560 fF, es decir −j116 Ω. **El estado "abierto" no es abierto: es un capacitor de unos −j105 Ω** contando la inductancia de la vía. Hay que modelarlo así, y nuestro modelo lo hace.

Comparación en el modelo NEC (disco de 0.5 λ con faldón, contraste G_haz − G_nulo mediano con separación de 120°):

| Terminación | Estados por parásito | Configs con RL > 6 dB | Contraste |
|---|---|---|---|
| SPDT (corto/C_OFF) | 2 | 28 de 64 | 12.7 dB |
| Ideal corto/abierto | 2 | 16 de 64 | 9.7 dB |
| **SP4T real (corto, 4.7 nH, 1.0 pF, todo apagado)** | 4 | 975 de 4096 | **22.3 dB** |
| Ideal 4 estados | 4 | 1925 de 4096 | 18.9 dB |

Con 4 estados se ganan unos 10 dB de nulo frente a 2 estados. **Por eso el diseño usa SP4T.**

## 3. Sensing con CSI: el modelo que hay que dominar

### 3.1 Vector estático y vector dinámico

Fuente: Niu, Zhang, Xiong et al., CoNEXT 2018, leído completo.

El canal en una subportadora es la suma de todos los trayectos. Se agrupan en **estáticos** H_s (directo y paredes) y **dinámico** H_d (el reflejo del blanco que se mueve):

    |H_t|² = |H_s|² + |H_d|² + 2|H_s||H_d| cos(θ_s − θ_d)

Cuando la longitud del trayecto dinámico cambia en λ (12.3 cm a 2.44 GHz), H_d da una vuelta completa alrededor de H_s.

La **capacidad de sensing** que derivan es

    η = |H_d| · |sin Δθ_sd| · |sin(Δθ_d12 / 2)|

- |H_d|: fuerza del eco. Cae con la distancia.
- Δθ_sd: ángulo entre el vector estático y el dinámico. Si los dos están alineados (0° o 180°), un movimiento pequeño casi no cambia la amplitud. Esos son los **puntos ciegos**.
- Δθ_d12: cuánto gira el vector dinámico durante el movimiento.

Niu propone sumar en software un "multitrayecto virtual" para girar H_s y salir del punto ciego. **Su propia limitación (sección 6):** en tarjetas Wi-Fi comerciales con una antena no funciona, porque la fase de cada paquete es aleatoria por el desfase de portadora (CFO). Usaron un SDR (WARP).

**Consecuencia clave para DR-ANT.** La ESPAR cambia H_s **físicamente**, antes de que el receptor aplique la fase aleatoria. Cada estado pondera de forma distinta el trayecto directo, las paredes y el blanco. Es el "multitrayecto virtual" de Niu realizado en hardware, y funciona con un receptor de una antena y solo amplitud. Es el argumento físico más fuerte para decir que la antena "optimiza sus características para detectar", como pide el reto.

### 3.2 Rango dinámico: el problema del radar pasivo

Fuente: artículo de antenas para radar pasivo de DLR (Int. J. Antennas Propag.) y trabajos de radar pasivo con Wi-Fi (Colone, Falcone, Lombardo).

En radar pasivo la señal directa del transmisor es la perturbación más fuerte. La práctica estándar es atenuarla **primero con la antena**: lóbulo trasero o nulo espacial hacia el iluminador, y después cancelar el residuo en el procesado temporal. Sin ese paso, la señal directa ocupa el rango dinámico del receptor.

En el ESP32 eso se concreta así:
- El CSI llega cuantizado a **8 bits con signo** por componente (guía de ESP-IDF, sección CSI). El AGC escala la señal total, dominada por el trayecto directo.
- El ruido de ganancia por paquete del AGC es multiplicativo: proporcional a |H_s|. La señal útil es proporcional a |H_d|. La razón que importa es **|H_d| / |H_s|**, y no depende de la potencia absoluta.
- Nuestro presupuesto de enlace: router de 20 dBm EIRP a 3 m, blanco a 2.5 m del router y 1 m del receptor. Directo ≈ −30 dBm. Eco de 0.01 m² ≈ −59 dBm. Piso de ruido ≈ −95 dBm. **El ruido térmico no es el límite. El límite es el rango dinámico.**

**Consecuencia.** En modo sensing la ESPAR pone el nulo en el iluminador y el haz en el sector vigilado. El modelo de escena da una mejora de **21.6 dB** en eco/directo frente al monopolo (de −13.5 a +8.1 dB re 1 m²). La mejora real quedará acotada por los reflejos de las paredes, que el nulo no elimina. Se espera una mejora de 5 a 10 dB en una sala.

Un repositorio experimental con ESP32 (14sea/esp32-wifi-sensing) observa lo mismo en la práctica: un trayecto directo fuerte tapa el detalle del multitrayecto, y poner un armario entre TX y RX mejoró la selectividad en frecuencia un 21%. La ESPAR hace eso eléctricamente.

### 3.3 El conflicto ISAC

- Comunicación quiere |H_s| grande desde el TX deseado (haz hacia él) y pequeño desde el interferente.
- Sensing quiere |H_s| pequeño desde el iluminador.

Si el TX deseado es también el iluminador, **los dos óptimos se oponen**. En el modelo de escena, el mejor estado de comunicación da SIR = +17.2 dB y eco/directo = −12.5 dB. El mejor estado de sensing da SIR = −18.3 dB y eco/directo = +8.1 dB. Entre ambos hay un **frente de Pareto** de 16 estados.

Consecuencia: es el núcleo didáctico y creativo. Un control "más comunicación ↔ más sensing" recorre el frente en vivo, y la división de tiempo entre estados es la otra forma de operar los dos modos a la vez.

## 4. Micro-Doppler de hélices

Fuentes: Costa, Myint, Andrich et al. (TU Ilmenau, arXiv 2401.14287), leído completo; Yan et al. (Drones 2023).

- Modelo: cada pala es una línea de dispersores. Su eco es L·sinc(k·A_B·L·cos(ωt + φ_i)/2π) multiplicado por un factor de fase, con A_B un factor geométrico biestático.
- Medición con una hélice de **fibra de carbono** de 16.55 cm de radio a 1500 rpm: el espectro tiene un pico central (partes fijas) y **líneas separadas por N·f_rot** (2 palas × 25 Hz = 50 Hz). Llegan hasta ±f_D,max = 2v·cos(β/2)/λ, con v la velocidad de la punta y β el ángulo biestático.
- La extensión de las líneas **disminuye con el ángulo biestático**. En dispersión frontal (β → 180°) casi no hay micro-Doppler. La separación entre líneas no cambia con la geometría. **Consecuencia:** el banco del rotor no se pone en la línea entre el router y el receptor, sino a un lado.
- Las palas de sustentación (multirrotor) dan micro-Doppler más fuerte que las de tracción (Yan 2023).
- En radar, el eco de las palas está 20 a 40 dB por debajo del cuerpo (fuente de divulgación DroSonic). Las palas de plástico dispersan mucho menos que las de carbono.

Para el banco de DR-ANT: hélice de carbono de 10" (L = 12.7 cm ≈ λ) a 2400 rpm. Eso da 40 rps, líneas cada **80 Hz** y velocidad de punta de 32 m/s.

Muestreo:
- Solo se usa la amplitud del CSI, porque la fase por paquete es aleatoria. Con amplitud real, el espectro es simétrico.
- Para ver la línea de 80 Hz sin ambigüedad hacen falta más de 160 muestras por segundo. Para ver dos armónicos, más de 320.
- Los paquetes llegan en instantes aleatorios. El **periodograma de Lomb-Scargle** trata muestreo no uniforme, y el muestreo aleatorio reduce el aliasing.
- El detector suma la potencia en f₀, 2f₀, 3f₀ y 4f₀ (peine armónico) y elige el f₀ de mayor suma.

## 5. ESP32-S3: lo que dice la documentación y lo que enseña la práctica

### 5.1 Documentación de Espressif (ESP-IDF 5.5, guía Wi-Fi y PHY)

- **Sniffer:** `esp_wifi_set_promiscuous()` entrega tramas de gestión, de datos (MPDU, AMPDU, AMSDU), de control y también tramas con error de CRC. Funciona en `WIFI_MODE_NULL`, que es el modo que usaremos: no hay estación ni AP, así que no se transmite nada.
- **CSI:** por subportadora, 2 bytes con signo (imaginario y real). LLTF tiene 64 subportadoras, HT-LTF 64 en HT20. Hay un campo `first_word_invalid` (en el S3 los 4 primeros bytes pueden ser inválidos). RSSI, piso de ruido, marca de tiempo y antena vienen en `rx_ctrl`. La función de retorno del CSI corre en la tarea Wi-Fi y no debe hacer trabajo pesado: se usa una cola.
- **Antenas múltiples (PHY):** el chip puede manejar un conmutador externo de hasta 16 antenas con 4 GPIO, pero **solo 2 antenas habilitadas a la vez**. Además el modo AUTO "no se recomienda". **Consecuencia:** el estado de la ESPAR se controla desde la aplicación, con GPIO y un expansor, y se etiqueta cada paquete con el estado vigente.
- **Ganancia:** el componente `esp_csi_gain_ctrl` extrae `agc_gain` y `fft_gain` de cada paquete, compensa la variación y permite **fijar la ganancia** (advierte que puede afectar la recepción). Fijarla por estado de antena evita los saltos del AGC.

### 5.2 Regla del reto y ejemplos oficiales

Los métodos de obtención de CSI de `esp-csi` hacen que el ESP32 **transmita**: ping al router o ESP-NOW entre placas. **Están prohibidos para nosotros.** El tráfico lo generan dispositivos comerciales (un portátil o celular que hace streaming a través del router) y el ESP32 solo escucha.

### 5.3 Lecciones prácticas (14sea/esp32-wifi-sensing, "Gotchas")

1. La compensación de ganancia de los ejemplos trunca a entero y destruye resolución con señal débil. Hay que operar en coma flotante.
2. La tasa de muestreo se calcula con el reloj del dispositivo, no con el del PC.
3. Se excluyen las subportadoras cercanas a DC y las de los bordes.
4. Que una métrica suba no es una detección. Debe subir **solo en la banda esperada** frente a una banda de control.
5. Normalizar cada paquete borra la información de bloqueo del trayecto directo.
6. Un puerto USB 3.0 cercano sube el piso de ruido unos 4 dB. El receptor va lejos del portátil.
7. Hay que leer cada puerto serie en un proceso separado. Con hilos de Python la tasa cae de ~91 a ~34 Hz.
8. La marca de tiempo es un uint32 en µs y da la vuelta a los 71.6 min.
9. Las comparaciones exigen ventanas de la misma duración.

Tasas observadas: ~98 a 100 Hz cuando el transmisor emite a 100 Hz. Otro proyecto reporta caídas del controlador Wi-Fi del S3 en modo promiscuo a tasas altas. **La tasa máxima en modo pasivo con tráfico real no está documentada.** La primera medición del proyecto (T0.2) la determina.

## 6. "Enlace de datos" sin transmitir

El reto pide un enlace robusto con un TX comercial, pero nuestro hardware no puede transmitir: no hay asociación ni confirmaciones. El enlace es **de un solo sentido**:
- **Wi-Fi:** el número de secuencia de cada trama va en la cabecera MAC **sin cifrar**, incluso con WPA2 (CCMP cifra solo el cuerpo). Los huecos en la secuencia por MAC dan la **tasa de pérdida de tramas** del enlace deseado sin descifrar nada. Las retransmisiones repiten el número con el bit Retry.
- **BLE:** los anuncios de una baliza comercial llevan carga útil legible, por ejemplo un contador o un mensaje. La tasa de recepción y la carga decodificada son la métrica de enlace.

Hay una trampa con la interferencia. Si el interferente Wi-Fi está **en el mismo canal** y oye al TX deseado, CSMA hace que se turnen. Entonces la pérdida la decide el acceso al medio y no la SINR, y un nulo no la mejora. Para una interferencia limitada por SINR, que es lo que un nulo sí corrige:
- interferente en canal parcialmente solapado (deseado en el canal 6, interferente en el 8 o el 9), cerca del receptor;
- o enlace BLE en un canal de anuncio solapado por un canal Wi-Fi con tráfico alto (el canal BLE 37 a 2402 MHz cae dentro del canal Wi-Fi 1).

## 7. Resumen de consecuencias para el diseño

| # | Decisión | Fundamento |
|---|---|---|
| 1 | ESPAR de 7 monopolos, anillo λ/4, h ≈ 0.235 λ | Harrington y ATR. Compromiso entre ganancia y superdirectividad |
| 2 | Disco de 0.5 λ con faldón de 0.25 λ | Haz al horizonte (Schlub 2003, modelo NEC) |
| 3 | SP4T de sintonía de apertura, 4 estados (corto, L, C, todo apagado) | +10 dB de contraste frente a 2 estados (modelo NEC). El "abierto" real es capacitivo |
| 4 | Control con RSSI por MAC: barrido, PPCC y ascenso por coordenadas | Sin señal de referencia (ATR y Gdańsk) |
| 5 | Modo sensing: nulo en el iluminador y haz al sector | Rango dinámico de 8 bits y AGC. Práctica del radar pasivo. Multitrayecto físico (Niu) |
| 6 | Supervisor ISAC sobre el frente de Pareto | Los óptimos de comunicación y sensing se oponen |
| 7 | Detector de peine con Lomb-Scargle sobre amplitud | Muestreo no uniforme. Líneas a N·f_rot (Costa) |
| 8 | Hélice de carbono, banco fuera de la línea router-receptor | Eco de pala y dependencia biestática |
| 9 | Métrica de enlace por números de secuencia y carga BLE | Receptor puro |
| 10 | Interferencia en canal solapado | Evita que CSMA oculte el efecto del nulo |
