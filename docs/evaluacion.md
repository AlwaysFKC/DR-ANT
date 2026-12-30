# Evaluación de la propuesta original

> **Aviso (30 dic 2026):** este documento describe la versión anterior a 2.4 GHz. Lo vigente es `spec/design.md` v1.0 (5.5 GHz); si algo no coincide, manda ese archivo. 

Criterios del reto, con el mismo peso cada uno: (1) creatividad y justificación del diseño y su aplicación, (2) capacidad de mostrar la reconfigurabilidad y los dos modos, (3) calidad del montaje experimental y de los resultados, (4) valor educativo y claridad de las instrucciones.

## Propuesta original frente a los criterios

| Criterio | Fortalezas | Debilidades | Valoración |
|---|---|---|---|
| 1 Creatividad y aplicación | Aplicación real y actual: los drones guiados por fibra no emiten radio y los detectores RF no los ven. Historia fuerte | Se mezcla con una parte que no puntúa (el dron cebo). La física estaba mal descrita ("aire", "peine") | Alta, con corrección |
| 2 Reconfigurabilidad y dos modos | Ninguna | No había antena definida. Los dos modos no estaban separados. "Autoadaptable" sin definir | **Débil** |
| 3 Experimento y resultados | Idea de usar ESP32 con CSI | Sin métricas, sin comparación, sin plan de medición de la antena. Alcance de detección sin validar | **Débil** |
| 4 Educación | Ninguna definida | Sin guía ni teoría para no ingenieros | **Débil** |

Conclusión: la historia es buena y la ingeniería faltaba. Dos de los cuatro criterios exigen una antena reconfigurable medida, y eso no existía.

## Problemas concretos y su corrección

| # | Problema | Corrección en el diseño |
|---|---|---|
| 1 | El dron con fibra óptica fuera del alcance del reto, con riesgo de vuelo y de logística de baterías en Japón | Se usa como blanco de banco, sin vuelo. Ver `design.md` §2 |
| 2 | Explicación física inexacta | El mecanismo es micro-Doppler de las palas: armónicos separados por la frecuencia de paso de pala |
| 3 | Un ESP32 muestrea CSI a una tasa que podría no alcanzar para rotores rápidos | Presupuesto de muestreo y puerta G0 antes de comprometerse |
| 4 | Un router en reposo emite muy pocas tramas | Tráfico generado por otros dispositivos de la red. El receptor solo escucha |
| 5 | "Receptor solo" puede violarse sin querer (escaneo BLE activo, sondas Wi-Fi) | Requisito R1 con comprobación explícita (T0.5, T5.1) |
| 6 | El plan de medición de la antena no existía | Experimentos E1 a E3 con NanoVNA y giratoria |
| 7 | Sin comparación contra un caso base | Antena de referencia (monopolo) en cada experimento |
| 8 | El estudio previo (Wi-Fi sensing con antenas de patrón reconfigurable) ya existe | Se cita y se diferencia: ESPAR digital, nulo sobre el iluminador, lazo cerrado por MAC, rotor |
| 9 | Presupuesto sin detalle | `bom.md` con contingencia y segunda PCB |
| 10 | Costo del hardware ya poseído | Declarar su valor y preguntar al comité |

## Qué diferencia a este diseño de lo ya publicado

Lo que sé que existe (ver `referencias.md`): antenas de patrón reconfigurable para detectar movimiento con Wi-Fi sin modificar; ESPAR con conmutadores RF y con algoritmos adaptativos que usan solo la potencia recibida; micro-Doppler de hélices de dron en ISAC distribuido; radares pasivos de Wi-Fi contra drones.

La contribución propuesta es la combinación y el montaje didáctico:

1. Una sola antena de un puerto con terminación discreta de 4 estados, preoptimizada y ajustada en línea.
2. El mismo nulo como herramienta de ambos modos: sobre el interferente en comunicación, sobre el iluminador en sensing.
3. Costo de lazo cerrado basado en el RSSI por MAC, que no requiere conocer la geometría.
4. Detección de la firma armónica del rotor con una cadena RF de bajo costo, con las limitaciones medidas y declaradas.

No se afirma novedad absoluta: la búsqueda de literatura (T1.1) puede mostrar trabajo previo más cercano. Hay que revisar antes de escribir la propuesta.

## Riesgo principal

Que P3 (nulo sobre el iluminador) y P4 (rotor) no den resultado. El diseño lo prevé: un resultado negativo bien medido sigue puntuando en "calidad experimental", y los criterios 2 y 4 no dependen de él.
