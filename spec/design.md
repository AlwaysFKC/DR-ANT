# Diseño: DR-ANT (Dual-Role ANTenna)

Estado: **v1.0 (30 de diciembre de 2026), versión final de la propuesta.** Une la antena de DR-ANT con el propósito y la detección de HUSH. Reemplaza la v0.2 a 2.4 GHz, guardada en `archivo/`. **Todo es simulado; nada está medido.** Resultados: `sim/final_5g5/README.md`. El 30 de diciembre se auditó todo y se corrigieron el modelo de la antena y las simulaciones: las cifras anteriores eran optimistas.

## 1. Qué es

Una antena que solo recibe, a 5.5 GHz, con dos modos:

- **Detección:** anula el router y busca el eco de las aspas de un dron, use radio o no. Responde *dron*, *posible dron* o *nada*, con dirección y con la etiqueta *radio oída* o *sin radio*.
- **Comunicación:** apunta al router A, anula el router B y recupera el video de la hélice para que una persona confirme.

«Sin radio» no confirma que haya fibra óptica: solo dice que no se oyó un control en 2.4 GHz.

## 2. Antena

| Parámetro | Valor |
|---|---|
| Elementos | 1 varilla conectada y 6 parásitas, cada 60° |
| Alto de varilla | 12.8 mm (Ø 0.9 mm) |
| Radio del anillo | 13.6 mm |
| Disco de tierra | Ø 54.5 mm |
| Faldón | 13.6 mm, medidos desde la cara de abajo de la placa |
| Placa | 0.8 mm (el modelo escalado usa 0.71 mm) |
| Interruptores | **6** SP4T BGSA143GL10, uno por varilla parásita |
| Cargas | corto, 2.2 nH, 1.0 pF o todo apagado: 4⁶ = 4096 estados |

Modelo 3D: `hardware/antenna_3d/`. Placa: `hardware/pcb/`. Montaje completo: `hardware/montaje_3d/`. **Regla de la placa:** el pin común de cada interruptor va pegado a la base de su varilla. Con 3 mm de pista la ganancia cae varios dB (cálculo con el modelo anterior: 1.3–4.1 dBi).

**Bobinas y condensadores:** los valores son los efectivos a 5.5 GHz. La bobina necesita resonancia propia de 14 GHz o más (por ejemplo, Murata LQW15AN).

**Origen de las cifras:** simulación de onda completa a 2.442 GHz (`sim/ems/`), con toda la geometría reducida 2.25 veces y las cargas recalculadas a 5.5 GHz. La hoja de datos del interruptor da 2.05 dB de inserción típica a 5–6 GHz, con la desadaptación incluida. El modelo carga la parte disipada, cerca del 19%, al chip (13 Ω), que es el caso prudente. Código: `sim/final_5g5/modelo_antena.py`.

| Resultado simulado | Valor |
|---|---|
| Estados con reflexión menor de −6 dB | 296 |
| Ganancia de los 12 haces | 2.5 a 3.9 dBi (4.3 a 5.3 si solo contara la resistencia en continua) |
| Contraste de los estados a menos de 1.5 dB de esos haces, mediana | 6 dB a 60°, 12 dB a 120°, 19 dB a 180° |
| Con 10% de error independiente en cada pieza | más de 2 dBi y 11.7 dB a 120° |

## 3. Receptor

| Pieza | Función |
|---|---|
| Divisor 1:2 | Reparte la salida de la antena |
| SDR AD9361, dos canales, USB 3.0 | Canal 1: antena. Canal 2: antena de referencia de doble banda. Detecta las aspas |
| Tarjeta Wi-Fi en modo monitor | Recibe el video, cuenta tramas perdidas y mide A y B. Su segundo puerto va terminado |
| ESP32-S3 | Mueve los 6 interruptores, con tres registros a 2.5 V (el interruptor admite 2.85 V como máximo en control), y escucha controles Wi-Fi en 2.4 GHz |
| Micrófono | Ayuda con hélices lentas en salas silenciosas. No guarda audio |

El SDR tiene un solo sintonizador: dedica 1 de cada 10 segundos a escuchar 2.4 GHz por la antena de referencia y en ese momento no detecta: 27 s de detección toman 30 s. Sus puertos de transmisión van desactivados y terminados.

## 4. Procesamiento

1. Correlacionar la antena con la referencia, **rellenar las pausas entre tramas Wi-Fi** con las muestras vecinas (interpolador óptimo; con uno lineal la detección cae a 8–21%) y quitar los ecos quietos y lentos.
2. Buscar energía en **cinco bandas de velocidad**, en ventanas de 0.1 s. No se supone una frecuencia de giro, para cubrir hélices constantes, variables e intermitentes.
3. **Barrido:** seis sectores, cada uno con el estado, entre los 4096, de mayor ganancia hacia él por unidad de potencia del router; el router se anula con la búsqueda del nulo del punto 4. Se decide con una ventana de 27 s: 9 vueltas a los seis sectores y 18 a los dos mejores. Script: `sim/final_5g5/sensado_final.py`.
4. **Comunicación, búsqueda del nulo:** la salida es siempre una suma de las mismas 7 señales, con pesos conocidos por estado. Con el otro router en pausa, el SDR mide A y B en 64 estados, en amplitud y fase contra la referencia, se despejan sus 7 señales, se predicen los 4096 estados y se comprueban en el aire los 40 mejores. Se aceptan estados mal adaptados si A pierde 5 dB como mucho. Script: `sim/final_5g5/comunicacion_fina.py`. Su mediana queda 0.6 dB por debajo de la de probar los 4096. En un canal de 20 MHz con ecos de 20 ns: 17.5 dB de mediana.
   **Dirección fina:** después de la alarma se recorren 12 estados cuyo **borde** de haz mira al blanco y se comparan con la tabla de patrones; se repite una vez (unos 20 s). Script: `enfoque()` en `sensado_final.py`. La tabla de patrones se mide en amplitud **y fase**.
5. **Supervisor:** en canal libre puede intercalar los modos. Con B en el mismo canal se queda en Comunicación, porque B tapa las hélices pequeñas.

## 5. Demostración (mesa de 3 m)

Nada vuela: una hélice con protector y cable. (1) La hélice arranca y se detecta sin radio. (2) Se enciende una radio comercial. (3) Personas y un ventilador intentan engañar al sistema. (4) Se congela la antena y se pierde la dirección. (5) Se cambia a Comunicación y el video se limpia.

A y B comparten el canal 100 (5.5 GHz), a baja potencia solo en Comunicación. Cada uno lleva una pantalla metálica en U abierta hacia la antena, y desde ella se ven separados al menos 40°: las simulaciones no cubren menos.

- **Interferencia real:** si los routers se oyen, se turnan y no hay nada que limpiar. Harían falta unos 40 dB de aislamiento entre ellos. El SDR comprueba que las tramas se encimen y solo esas cuentan. **Se comprueba antes del 11 de abril;** si no se logra, los routers se alternan y no se presenta la mejora del video.
- **Video:** un segundo portátil, conectado por cable a A, graba la hélice; A lo difunde en una red propia y abierta. Un celular queda conectado a esa red: sin ningún equipo asociado, muchos routers no transmiten multidifusión. El celular debe quedar despierto y otro equipo asociado a B. El video va a 6 Mb/s en 20 MHz, con la conversión de multidifusión a tráfico individual desactivada.
- **Mando de los routers:** el segundo portátil alimenta A y B por dos puertos Ethernet y los pausa por cable.
- **Saturación:** un atenuador de 20–25 dB solo en la rama de la tarjeta Wi-Fi.
- **Señal directa:** se cancela con un filtro de 128 coeficientes o más, o por subportadora, antes de correlacionar. Se prueba antes del 7 de febrero.
- **Detección:** se pausa el tráfico de B, y A rellena sus silencios con tramas extra. Con pausas largas la detección cae mucho.
- **Canal en Japón:** cerca de 5.5 GHz el router debe escuchar 60 s si hay radares antes de usar un canal. Por eso B se pausa y no cambia de canal.

| Magnitud | Meta |
|---|---|
| Haces y contraste | ≥ 2 dBi y −10 dB a 120° |
| Detección, 100 arranques a 2–3 m | ≥ 85% |
| Respuestas «dron» falsas, 100 pruebas | ≤ 5% («posible dron» se cuenta aparte) |
| Error de dirección, mediana | ≤ 7.5° |
| Etiqueta de radio, 50 con radio y 50 sin ella | ≥ 90% |
| Ganancia mediana de la relación A/B | ≥ 12 dB |
| Cuadros de video correctos con B activo (sin simular) | ≥ 95% |
| Compromiso entre modos, estado por estado | curva en vivo |
| Cambio de la antena entre modos, con los estados ya encontrados | ≤ 0.1 s |

Cada prueba se repite con la antena congelada con las seis varillas en 2.2 nH, el estado casi uniforme con mejor nivel. «Todo apagado» era una referencia injusta: recibe 3 dB menos.

## 6. Límites conocidos

- A 2.5 m, una antena fija también detecta: ahí la nuestra aporta la dirección.
- A 10 m, una hélice pequeña e intermitente no se detecta bien con ninguna antena.
- La dirección fina exige una tabla de patrones con error cercano a 1 dB. Aun así, a 2.5 m solo del 77 al 90% de los errores quedan dentro de 15°.
- La búsqueda del nulo necesita recibir tramas de A y de B por separado y una fase estable frente a la antena de referencia.
- Un enlace de video de banda ancha que no sea Wi-Fi todavía no se reconoce como radio.
- Las hélices lentas se confunden con un ventilador rápido.
- Un router fuerte en el mismo canal impide detectar hélices pequeñas.
- No da distancia, altura, modelo ni carga. Necesita un router transmitiendo.

## 7. Qué falta

1. Simulación de onda completa propia a 5.5 GHz con placa de 0.8 mm, **antes de fabricar**, y medir un interruptor suelto: es la mayor duda de la antena.
2. Medir la hélice real (los drones que ya tienen sirven) y la fluctuación del receptor: los supuestos más importantes.
3. Revisar la placa de `hardware/pcb/` (rev. A, trazada y sin avisos de ERC ni DRC) con la simulación del punto 1, antes de pedirla.
4. Adaptar el código: `firmware/`, `dr_ant/` y `dashboard/` son de la v0.2 (ESP32-S3 a 2.4 GHz) y **todavía no manejan el SDR ni la tarjeta Wi-Fi**.
5. Simular o medir el video de drones cerca de 5.8 GHz.

## 8. Preguntas al comité

- ¿Hay que declarar el valor del VNA y los portátiles?
- ¿Reemplazar una pieza dañada cuenta en el costo total?
- ¿Se permite una hélice con protector y fuente de red en el recinto?
