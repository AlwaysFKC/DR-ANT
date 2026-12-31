# Simulaciones de la versión final (5.5 GHz)

**Simulado, no medido.** Cifras corregidas el 30 de diciembre de 2026 tras auditar todo el proyecto. Las anteriores eran optimistas y están en [`archivo/v1.0_antes_de_la_auditoria`](../../archivo/v1.0_antes_de_la_auditoria/README_resultados.md): **no citarlas**.

## Qué se corrigió

| Error | Corrección |
|---|---|
| El interruptor perdía 2% de la potencia: se usaba su resistencia en continua (1.15 Ω) | Su hoja de datos da 2.05 dB de pérdida típica a 5–6 GHz. El modelo la carga toda al chip: 13 Ω, el caso prudente |
| La matriz de la antena no cumplía del todo reciprocidad y simetría | Se corrige antes de calcular (`modelo_antena.py`) |
| La antena fija de comparación era mala («todo apagado») y escuchaba menos tiempo | Las seis varillas en 2.2 nH y el mismo tiempo que DR-ANT |
| La limpieza se calculaba en una sola frecuencia | Canal de 20 MHz completo, con ecos de 20 ns |
| La dirección suponía que todos los estados veían el mismo instante y sin ecos de pared del propio eco | Cada estado tiene su instante, su ruido y su multitrayecto |
| El router transmitía sin pausas | Pausas aleatorias entre tramas, rellenadas con un interpolador óptimo |

## Antena (`antena_5ghz.py`)

| Dato | 13 Ω (se usa) | 1.15 Ω (optimista) |
|---|---:|---:|
| Estados con reflexión menor de −6 dB | 296 | 488 |
| Ganancia de los 12 haces | 2.5–3.9 dBi | 4.3–5.3 dBi |
| Contraste mediano a 60 / 90 / 120 / 180° | 6 / 10 / 12 / 19 dB | 8 / 13 / 18 / 27 dB |

El contraste se mide en estados a menos de 1.5 dB de la mejor ganancia. Con 10% de error independiente en cada pieza, el peor de 20 casos da 2.0 dBi y 11.7 dB a 120°.

## Detección (`sensado_final.py`, `resumen_sensado.py`)

Dos personas caminando, un ventilador y ecos de pared. Umbral de 5% de falsas alarmas, calibrado siempre en escenas que no juzga. 200 escenas vacías y 60 por caso a 2.5 m; 300 y 100 a 6 y 10 m. Entre corchetes, intervalo del 95%.

| Hélice de plástico | Fija, 9 s | DR-ANT, 9 s | Fija, 27 s | **DR-ANT, 27 s** |
|---|---:|---:|---:|---:|
| 5", 2.5 m, constante, variable o intermitente | 100% | 100% | 100% | **100%** |
| 5", 6 m, constante | 72% | 90% | 92% [87–98] | **98%** [95–100] |
| 5", 6 m, intermitente | 24% | 56% | 60% [49–70] | **78%** [70–85] |
| 5", 10 m, constante | 26% | 38% | 44% [34–55] | **63%** [55–74] |
| 5", 10 m, intermitente | 12% | 2% | 16% [11–26] | 13% [7–24] |
| 10", 10 m, intermitente | 99% | 100% | 100% | 100% |
| 5" lenta, 2.5 m | 13% | 22% | 17% [6–26] | 26% [17–38] |
| 10" lenta, 2.5 m | 48% | 59% | 50% [37–62] | 62% [51–74] |
| 5" constante, router B en el mismo canal, 2.5 m | 6% | 5% | 8% [2–18] | 10% [3–18] |

La ventaja a 27 s es clara en dos casos: +18 puntos [6–30] a 6 m intermitente y +20 [8–32] a 10 m constante. **A 2.5 m la antena fija detecta igual:** ahí DR-ANT aporta la dirección. El interpolador es necesario: con uno lineal, la detección a 2.5 m caía a 8–21%.

## Dirección

Mediana / 90% dentro de, solo en escenas detectadas y con 1 dB de error en la tabla de patrones.

| Hélice de plástico | Solo barrido | Con el método de los bordes |
|---|---:|---:|
| 5", 2.5 m, constante | 8.4° / 28° | **4.4° / 14°** |
| 5", 2.5 m, variable | 11.2° / 42° | **5.4° / 19°** |
| 5", 2.5 m, intermitente | 9.4° / 48° | **5.7° / 34°** |
| 5", 6 m, constante | 11.8° / 48° | 5.8° / 40° |
| 5", 6 m, intermitente | 25° / 119° | 10.9° / 102° |
| 5", 10 m, constante | 23° / 126° | 12.3° / 160° (**no confiable**) |
| 10", 10 m, intermitente | 13° / 58° | 5.7° / 27° |

## Comunicación (`comunicacion_fina.py`)

300 salas con routers iguales, canal de 20 MHz, ecos de 20 ns y 10% de error en la tabla.

| Relación A/B | Mediana | Peor décimo |
|---|---:|---:|
| Antena fija | 0 dB | −4.5 dB |
| Solo haz | 6.3 dB | 1.6 dB |
| **Búsqueda del nulo, 64 + 40 mediciones** | **17.5 dB** | **10.3 dB** |
| Mejor de los 4096, sin error | 18.1 dB | 11.6 dB |

A pierde 3.5 dB. Los ecos ponen el techo: 20.4 dB con 10 ns y 14.6 dB con 40 ns o con 40 MHz. Con 20% de error en la tabla: 17.0 dB. En una sola frecuencia salen 31.5 dB, pero un canal real no se comporta así.

## Los 4096 estados (`estudio_4096.py`, tabla completa en `estados_4096.csv`)

| Los 4096 estados, modelo openEMS escalado | Cantidad |
|---|---:|
| Formas distintas, sin contar giros ni espejos | 430 |
| Reflexión menor de −6 dB | 296 |
| Contraste entre máximo y mínimo de 10 dB o más | 3070 |
| Contraste de 20 dB o más | 774 |

En 1000 salas, **en una sola frecuencia** (sirve para comparar métodos, no para citar), el método de 64 + 40 mediciones queda 2.2 dB por debajo del mejor posible en la mediana (29.6 contra 31.8 dB). Ganaron 828 estados distintos y el más repetido ganó 6 veces: no hay lista corta.

**Comprobación:** 4096 simulaciones directas en NEC-2 coinciden con el álgebra de 7 señales (8 × 10⁻¹⁵ en reflexión, 4 × 10⁻⁸ en campo). Eso prueba el álgebra, no la antena real. Entre openEMS y NEC-2 la ganancia máxima difiere 0.8 dB de mediana y 1.6 dB en el 10% peor, y solo 123 estados bajan de −6 dB en NEC-2: por eso hay que medir los 4096 en la placa real.

## Radio y micrófono

- **Controles que no son Wi-Fi (`radio_control.py`):** 100% con 150–500 paquetes/s y 70–95% con 50 (38% con señal débil). 0 falsas en 2000 pruebas.
- **Micrófono (`respuestas_final.py`, niveles supuestos, 9 s), sala de 45 dB:** la hélice lenta de 5" sale como «dron» o «posible» en 73%, contra 23% solo con radio. Sin dron: 2% «dron» y 9% «posible». A 65 dB no ayuda.

**Por medir primero:** fluctuación residual de la señal directa (−73 dB en 10 kHz), eco de la hélice de 5" (cerca de 4 × 10⁻⁶ m²) y pérdida real del interruptor. El modelo es de dos dimensiones.

## Archivos

| Archivo | Qué hace |
|---|---|
| `modelo_antena.py` | Modelo corregido que usan todos los demás |
| `antena_5ghz.py` | Ganancia, contraste y tolerancias → `resultados_antena_5ghz.json` |
| `sensado_final.py` | Detección y dirección, un grupo de escenas por corrida |
| `resumen_sensado.py` | Une los cuatro grupos, cruza umbrales y calcula intervalos → `resultados_sensado.json` |
| `respuestas_final.py` | Radio más micrófono → `resultados_respuestas.json` |
| `comunicacion_fina.py` | Búsqueda del nulo → `resultados_comunicacion_fina.json` |
| `estados_4096_nec.py` | 4096 simulaciones directas en NEC-2 → `estados_4096_nec.npz` |
| `estudio_4096.py` | Tabla de los 4096 y 1000 salas → `estados_4096.csv`, `resultados_estudio_4096.json` |
| `radio_control.py` | Etiqueta de radio en 2.4 GHz → `resultados_radio_control.json` |
| `figuras_propuesta.py` | Figura 2 de la propuesta |
| `version_unida.py`, `casos_dificiles.py`, `k_dron_mejorado.py` | Escena, hélice y detector |

## Repetir (desde esta carpeta)

```powershell
$env:GHZ='5.5'; $env:ECO_DB='11'; $env:PYTHONUTF8='1'; $env:OMP_NUM_THREADS='1'; $env:OPENBLAS_NUM_THREADS='1'
$py='..\..\.venv\Scripts\python.exe'; mkdir escenas -Force
& $py antena_5ghz.py
# escenas vacias (NZ) y con helice (ND) usadas en los resultados publicados; unos 5 min cada grupo
$env:NZ='200'; $env:ND='60';  foreach ($g in 'mesa','mismo_canal') { & $py sensado_final.py $g 8 escenas }
$env:NZ='300'; $env:ND='100'; foreach ($g in 'lejos6','lejos10') { & $py sensado_final.py $g 8 escenas }
& $py resumen_sensado.py escenas
& $py respuestas_final.py escenas
& $py comunicacion_fina.py
& $py radio_control.py
& $py estados_4096_nec.py 8
& $py estudio_4096.py
& $py figuras_propuesta.py
& $py figura_montaje.py
```
