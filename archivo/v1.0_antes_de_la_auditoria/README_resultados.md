# Simulaciones de la versión final (5.5 GHz)

> **Reemplazado.** Cifras anteriores a la auditoría del 30 de diciembre de 2026, optimistas: no citarlas. Vigentes: `sim/final_5g5/README.md`.

**Simulado, no medido.** Cada escena tiene dos personas caminando y un ventilador. 50 escenas por caso (margen de hasta ±14 puntos), 9 s de observación para todas las antenas y umbral fijado en 5% de falsas alarmas.

## Detección

| Hélice de plástico | Fija | Dos estados | Barrido |
|---|---:|---:|---:|
| 5", 2.5 m, constante o variable | 100% | 100% | 100% |
| 5", 2.5 m, intermitente | 100% | 98% | 100% |
| 5", 6 m, constante | 72% | 90% | 88% |
| 5", 6 m, intermitente | 16% | **50%** | **52%** |
| 5", 10 m, constante | 22% | 38% | 48% |
| 5", 10 m, intermitente | 18% | 10% | 22% |
| 10", 10 m, intermitente | 100% | 100% | 100% |
| 5" lenta, 2.5 m | 12% | 20% | 18% |
| 10" lenta, 2.5 m | 32% | 40% | 38% |
| 5", router B en el mismo canal, 2.5 m | 2% | 12% | 10% |

**Mejora adoptada después de esa tabla (`deteccion_fina.py`, 100 escenas nuevas por caso; falsas alarmas en 200 escenas aparte):** elegir entre los 4096 estados con la búsqueda del nulo sobre el router, y escuchar 27 s.

| Hélice de plástico | Barrido anterior, 9 s | 4096 y nulo, 9 s | Barrido anterior, 27 s | **4096 y nulo, 27 s** |
|---|---:|---:|---:|---:|
| 5", 6 m, constante | 93% | 95% | 99% | **98%** |
| 5", 6 m, intermitente | 56% | 68% | 80% | **82%** |
| 5", 10 m, constante | 45% | 49% | 63% | **71%** |
| 5", 10 m, intermitente | 14% | 21% | 24% | **29%** |
| 5", 15 m, constante | 7% | 7% | 13% | **11%** |
| 10", 15 m, intermitente | 87% | 91% | 98% | **98%** |
| Falsas alarmas (6 / 10 / 15 m) | 5 / 5 / 6% | 3 / 6 / 4% | 8 / 6 / 8% | 4 / 6 / 4% |

  La mayor parte de la ganancia viene del tiempo; los 4096 ayudan sobre todo en 9 s. Margen: hasta ±10 puntos. La antena fija no se probó con 27 s: para compararla, usar la tabla de 9 s. Se probaron otras 19 formas de decidir con los mismos datos y ninguna ganó de forma consistente.
- **Techo de la dirección a 2.5 m:** con 0.5 dB de error en la tabla, 0.7–1.1° de mediana; con tabla perfecta, 0.6–1.1°. A 6 m, ni la tabla perfecta baja de 4–6°.
- **Dirección, solo barrido:** los 2° de `resultados_5ghz_antena.json` suponen una tabla de patrones **perfecta**. Con 1 dB de error son 5–6° a 2.5 m y 12–20° a 6 m.
- **Dirección fina (`rumbo_fino.py`, 60 escenas, dos enfoques, 1 dB de error):**

| Hélice de plástico | Solo barrido, mediana | Fina, mediana | Fina, 90% dentro de |
|---|---:|---:|---:|
| 5", 2.5 m, constante | 6.4° | **1.7°** | 4.5° |
| 5", 2.5 m, variable | 6.1° | **1.6°** | 3.6° |
| 5", 2.5 m, intermitente | 5.4° | **2.3°** | 11.4° |
| 5", 6 m, constante | 11.9° | 5.8° | 26° |
| 5", 6 m, intermitente | 20° | 10.8° | 61° |
| 5", 10 m, constante | 46° | 36° | 145° (**no sirve**) |
| 10", 10 m, intermitente | 7.2° | 2.6° | 10° |

  Con 2 dB de error en la tabla, a 2.5 m: 5–8° de mediana. Supone que el cambio entre estados es tan rápido que todos ven la misma actividad de la hélice. Las detecciones de este script no tienen falsas alarmas comprobadas aparte: no citarlas.
- **Comunicación (`comunicacion_fina.py`, 300 salas, A/B):** mediana de −1 dB fija, 6 dB solo haz, 20 dB con el método anterior (325 estados) y **33 dB** con la búsqueda del nulo en los 4096; peor décimo, 7 y **21 dB**. Con la tabla al 20% de error: 29 y 21 dB. Con una reflexión nueva de −25 dB después de elegir: 28 y 19 dB. A pierde 3.5 dB.
- **Los 4096 estados (`estudio_4096.py`):** se calcularon todos; la tabla está en `estados_4096.csv` (cargas, reflexión, haz, nulo y contraste de cada uno).

| Los 4096 estados, modelo openEMS escalado | Cantidad |
|---|---:|
| Formas distintas, sin contar giros ni espejos | 430 |
| Reflexión menor de −6 dB | 325 |
| Ganancia máxima de 4 dBi o más (con la reflexión incluida) | 466 |
| Contraste entre máximo y mínimo de 10 dB o más | 3384 |
| Contraste de 20 dB o más | 1079 |

| 1000 salas, A/B mediana / peor décimo | openEMS | NEC-2 directo |
|---|---:|---:|
| Mejor de los 4096, sin error | 32.9 / 22.5 dB | 32.4 / 22.9 dB |
| Método de 64 + 40 mediciones | 32.3 / 21.5 dB | 32.0 / 22.0 dB |
| El método elige exactamente el mejor | 81% | 83% |
| El método queda a menos de 1 dB del mejor | 88% | 90% |

  Ganaron 816 estados distintos y el más repetido ganó 6 veces: no hay lista corta. El 92% de los ganadores tiene reflexión mayor de −6 dB y antes se descartaba.
  **Comprobación:** `estados_4096_nec.py` hizo 4096 simulaciones directas en NEC-2. Coinciden con el álgebra de 7 puertos: 1 × 10⁻¹⁴ en reflexión y 4 × 10⁻⁸ en campo. Esto prueba el álgebra, no la antena real. Entre openEMS y NEC-2 la ganancia máxima difiere 1.0 dB de mediana y 2.3 dB en el 10% peor: por eso hay que medir los 4096 en la placa real.
- **Controles que no son Wi-Fi:** 100% con 150–500 paquetes/s y 70–95% con 50 (38% con señal débil). 0 falsas en 2000 pruebas.
- **Micrófono (niveles supuestos), sala de 45 dB:** la hélice lenta de 5" sale como «dron» o «posible» en 70%, contra 14% solo con radio. Sin dron: 2% «dron» y 10% «posible». A 65 dB no ayuda.

**Supuestos por medir primero:** fluctuación residual de la señal directa de −73 dB y eco de la hélice de 5" cerca de 4 × 10⁻⁶ m². El modelo es de dos dimensiones.

## Archivos

| Archivo | Qué hace |
|---|---|
| `antena_5ghz.py` | Ganancia, nulos, tolerancias y comunicación → `resultados_antena_5ghz.json` |
| `escenas_5ghz.py` | Genera las escenas (unos minutos por grupo; no se guardan en git) |
| `analisis_5ghz.py` | Tablas de detección y de tres respuestas → `resultados_5ghz_*.json` |
| `radio_control.py` | Etiqueta de radio en 2.4 GHz → `resultados_radio_control.json` |
| `comunicacion_fina.py` | Búsqueda del nulo con 7 señales → `resultados_comunicacion_fina.json` |
| `estados_4096_nec.py` | 4096 simulaciones directas en NEC-2 (unos 6 min con 8 procesos) → `estados_4096_nec.npz` |
| `estudio_4096.py` | Tabla de los 4096 y comparación en 1000 salas → `estados_4096.csv`, `resultados_estudio_4096.json` |
| `deteccion_fina.py` | Detección con los 4096 y 27 s → `resultados_deteccion_fina.json` reúne las tres distancias |
| `rumbo_fino.py` | Dirección fina (unos minutos por grupo) → `resultados_rumbo_fino.json` reúne las cuatro corridas |
| `figuras_propuesta.py` | Figura 2 de la propuesta |
| `version_unida.py`, `casos_dificiles.py`, `k_dron_mejorado.py` | Modelo de la escena, la hélice y el detector |

## Repetir (desde esta carpeta, con el `.venv` del proyecto)

```powershell
$env:GHZ='5.5'; $env:ECO_DB='11'; $env:PYTHONUTF8='1'
python antena_5ghz.py
python escenas_5ghz.py mesa 4 escenas        # y también: lejos6, lejos10, mismo_canal (crear antes la carpeta escenas)
python analisis_5ghz.py antena escenas
python analisis_5ghz.py respuestas escenas
python radio_control.py
python comunicacion_fina.py
python estados_4096_nec.py 8
python estudio_4096.py
python rumbo_fino.py mesa 5                   # y también: lejos6, lejos10; con $env:CAL='2' para otra tabla
python figuras_propuesta.py
```
