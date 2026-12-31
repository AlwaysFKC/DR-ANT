# Diseño: DR-ANT (Dual-Role ANTenna)

Estado: **v1.0 (30 de diciembre de 2026), versión final de la propuesta.** Une la antena de DR-ANT con el propósito y la detección de HUSH. Reemplaza la v0.2 a 2.4 GHz, guardada en `archivo/`. **Todo es simulado; nada está medido.** Resultados: `sim/final_5g5/README.md`.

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
| Faldón | 13.6 mm |
| Placa | 0.8 mm (el modelo escalado usa 0.71 mm) |
| Interruptores | **6** SP4T BGSA143GL10, uno por varilla parásita |
| Cargas | corto, 2.2 nH, 1.0 pF o todo apagado: 4⁶ = 4096 estados |

Modelo 3D: `hardware/antenna_3d/`. La posición de interruptores y conector es orientativa.

**Origen de las cifras:** simulación de onda completa a 2.442 GHz (`sim/ems/`), con toda la geometría reducida 2.25 veces y las cargas recalculadas a 5.5 GHz.

| Resultado simulado | Valor |
|---|---|
| Estados con reflexión menor de −6 dB | 325 |
| Ganancia de los 12 haces | 4.3 a 5.1 dBi |
| Contraste haz–nulo, mediana | 16 dB a 60°, 23 dB a 120° |
| Con tolerancias, recalibrando | más de 4 dBi y más de 17 dB a 120° |

## 3. Receptor

| Pieza | Función |
|---|---|
| Divisor 1:2 | Reparte la salida de la antena |
| SDR AD9361, dos canales | Canal 1: antena. Canal 2: antena de referencia. Detecta las aspas |
| Tarjeta Wi-Fi en modo monitor | Recibe el video, cuenta tramas perdidas y mide A y B. Su segundo puerto va terminado |
| ESP32-S3 | Escucha controles Wi-Fi en 2.4 GHz |
| Micrófono | Ayuda con hélices lentas en salas silenciosas. No guarda audio |

El SDR tiene un solo sintonizador: dedica 1 de cada 10 segundos a escuchar 2.4 GHz y en ese momento no detecta. Sus puertos de transmisión van desactivados y terminados.

## 4. Procesamiento

1. Correlacionar la antena con la referencia y quitar los ecos quietos y lentos.
2. Buscar energía en **cinco bandas de velocidad**, en ventanas de 0.1 s. No se supone una frecuencia de giro, para cubrir hélices constantes, variables e intermitentes.
3. **Barrido:** seis sectores, cada uno con el estado, entre los 4096, de mayor ganancia hacia él por unidad de potencia del router; el router se anula con la búsqueda del nulo del punto 4. Se decide con una ventana de 27 s: 9 vueltas a los seis sectores y 18 a los dos mejores. Script: `sim/final_5g5/deteccion_fina.py`. **Vigilancia:** dos estados anchos que anulan el router.
4. **Comunicación, búsqueda del nulo:** la salida es siempre una suma de las mismas 7 señales, con pesos conocidos por estado. Se miden A y B en 64 estados, se despejan sus 7 señales, se predicen los 4096 estados y se comprueban en el aire los 40 mejores. Se aceptan estados mal adaptados si A pierde 5 dB como mucho. Script: `sim/final_5g5/comunicacion_fina.py`. En 1000 salas su mediana es 0.6 dB menor que la de probar los 4096 (`estudio_4096.py`).
   **Dirección fina:** después de la alarma se alternan rápido 12 estados cuyo **borde** de haz mira al blanco y se comparan con la tabla de patrones; se repite una vez (unos 20 s). Script: `sim/final_5g5/rumbo_fino.py`.
5. **Supervisor:** en canal libre puede intercalar los modos. Con B en el mismo canal se queda en Comunicación, porque B tapa las hélices pequeñas.

## 5. Demostración (mesa de 2–3 m)

Nada vuela: una hélice con protector y cable. (1) La hélice arranca y se detecta sin radio. (2) Se enciende una radio comercial. (3) Personas y un ventilador intentan engañar al sistema. (4) Se congela la antena y se pierde la dirección. (5) Se cambia a Comunicación y el video se limpia.

A y B comparten canal, a baja potencia y con una pantalla metálica entre ellos. Para detectar, B pasa a otro canal. Un segundo portátil graba la hélice y el router A difunde el video en una red propia y abierta.

| Magnitud | Meta |
|---|---|
| Ganancia y nulos | ≥ 4 dBi y ≥ 10 dB |
| Detección, 100 arranques a 2–3 m | ≥ 85% |
| Falsas alarmas, 100 pruebas | ≤ 5% |
| Error de dirección, mediana | ≤ 7.5° |
| Etiqueta de radio, 50 con radio y 50 sin ella | ≥ 90% |
| Ganancia de la relación A/B | ≥ 15 dB |
| Cuadros de video correctos con B activo (sin simular) | ≥ 95% |
| Compromiso entre modos, estado por estado | curva en vivo |
| Cambio de modo | ≤ 0.1 s |

Cada prueba se repite con la antena congelada en «todo apagado».

## 6. Límites conocidos

- A 2.5 m, una antena fija también detecta: ahí la nuestra aporta la dirección.
- A 10 m, una hélice pequeña e intermitente no se detecta bien con ninguna antena.
- La dirección fina exige una tabla de patrones con error cercano a 1 dB. Con 2 dB, el error típico sube a 5–8°.
- La búsqueda del nulo necesita recibir tramas de A y de B por separado y una fase estable frente a la antena de referencia.
- Las hélices lentas se confunden con un ventilador rápido.
- Un router fuerte en el mismo canal impide detectar hélices pequeñas.
- No da distancia, altura, modelo ni carga. Necesita un router transmitiendo.

## 7. Qué falta

1. Simulación de onda completa propia a 5.5 GHz con placa de 0.8 mm, **antes de fabricar**.
2. Medir la hélice real y la fluctuación del receptor: los supuestos más importantes.
3. Plano de la placa en KiCad.
4. Adaptar el código: `firmware/`, `dr_ant/` y `dashboard/` son de la v0.2 (ESP32-S3 a 2.4 GHz) y **todavía no manejan el SDR ni la tarjeta Wi-Fi**.
5. Simular o medir el video de drones cerca de 5.8 GHz.

## 8. Preguntas al comité

- ¿Hay que declarar el valor del VNA y los portátiles?
- ¿Reemplazar una pieza dañada cuenta en el costo total?
- ¿Se permite una hélice con protector y fuente de red en el recinto?
