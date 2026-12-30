# Simulaciones de la versión final (5.5 GHz)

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

- **Dirección, error mediano:** 2° a 2.5 m, 5° a 6 m constante y 30° a 6 m intermitente.
- **Comunicación, 300 salas (A/B):** mediana de 0 dB fija, 7 dB solo haz y 22 dB haz y nulo; peor décimo, 9 dB.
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
python figuras_propuesta.py
```
