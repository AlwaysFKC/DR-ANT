# Protocolo serie DR-ANT (versión 1)

> **Aviso (30 dic 2026):** este documento describe la versión anterior a 2.4 GHz con ESP32-S3 como receptor. Lo vigente es `spec/design.md` v1.0 (5.5 GHz, SDR y tarjeta Wi-Fi); si algo no coincide, manda ese archivo.

El ESP32-S3 envía al PC una secuencia de **tramas binarias**. Todo es *little-endian*. Cada trama se arma así:

1. Se construye el cuerpo `raw` (cabecera y datos).
2. Se calcula el CRC-16 sobre `raw` y se agrega al final (2 bytes).
3. Se codifica todo con **COBS** (sin ceros internos).
4. Se agrega un byte `0x00` como delimitador.

El PC acumula bytes hasta un `0x00`, decodifica COBS, comprueba el CRC y descarta lo que falle (contando los errores). Así una trama cortada o corrupta (gotcha 10 de `docs/fundamentos.md`) nunca se confunde con una buena.

**CRC-16:** CCITT-FALSE (polinomio `0x1021`, valor inicial `0xFFFF`, sin reflejo, sin XOR final). Vector de prueba: `crc16("123456789") = 0x29B1`.

## Cabecera común (6 bytes)

| Offset | Tipo | Campo |
|---|---|---|
| 0 | u8 | `version` (= 1) |
| 1 | u8 | `type`: 1 = CSI, 2 = estadísticas, 3 = texto |
| 2 | u32 | `t_us`: reloj del dispositivo en µs. **Da la vuelta cada 71.6 min**; el PC la desenrolla |

## Tipo 1: CSI (23 bytes de cabecera + datos)

| Offset | Tipo | Campo |
|---|---|---|
| 0 a 5 | | cabecera común |
| 6 | u8[6] | `mac`: dirección origen |
| 12 | u16 | `seqctl`: campo *Sequence Control* de 802.11 (el número de secuencia es `seqctl >> 4`, 12 bits) |
| 14 | u8 | `flags`: bit 0 *retry*, bit 1 *first_word_invalid*, bit 2 *amp* (datos solo de amplitud), bit 3 *guard* (primera trama tras cambiar el estado de antena) |
| 15 | i8 | `rssi` (dBm) |
| 16 | i8 | `noise_floor` (dBm) |
| 17 | u8 | `channel` |
| 18 | u8 | `agc_gain` |
| 19 | i8 | `fft_gain` |
| 20 | u16 | `ant`: índice del estado de antena, 0 a 4095 = `c0·4⁵ + c1·4⁴ + … + c5` |
| 22 | u8 | `nsc`: número de subportadoras que siguen |
| 23 | | datos |

**Datos:**
- Con `amp = 0`: `nsc × 2` bytes `i8`, en el orden del chip: **imaginario y luego real** de cada subportadora. El PC forma `z = real + j·imag`.
- Con `amp = 1`: `nsc` bytes `u8` con `min(255, round(|z|))`.

Con LLTF a 20 MHz, `nsc = 64`. El orden de las subportadoras es `0…31, −32…−1`. En la práctica se usan `|k| = 2…26` (`dr_ant.frames.LLTF_USABLE`).

Después de los datos va el CRC-16 (u16).

## Tipo 2: estadísticas (una por segundo)

| Offset | Tipo | Campo |
|---|---|---|
| 0 a 5 | | cabecera común |
| 6 | u32 | `n_csi`: tramas CSI enviadas a la cola |
| 10 | u32 | `n_filtered`: tramas descartadas por el filtro de MAC |
| 14 | u32 | `drop_queue`: tramas perdidas porque la cola estaba llena |
| 18 | u32 | `drop_serial`: tramas perdidas porque el puerto serie estaba saturado |

Más CRC-16.

## Tipo 3: texto

Cabecera común y bytes ASCII (respuesta a un comando). Más CRC-16.

## Comandos (PC → ESP32)

Texto ASCII, una línea por comando terminada en `\n`. La respuesta llega como trama de tipo 3.

| Comando | Efecto |
|---|---|
| `ping` | responde `pong` |
| `ch <1-13>` | canal Wi-Fi (HT20) |
| `mac add AA:BB:CC:DD:EE:FF` | agrega una MAC al filtro (hasta 8). Con la lista vacía se aceptan todas |
| `mac clear` | vacía el filtro |
| `mode amp` / `mode iq` | datos de amplitud o I/Q |
| `gain auto` / `gain force` | ganancia automática, o fijada con la referencia de las primeras 100 tramas |
| `state c0 c1 c2 c3 c4 c5` | estado de antena, cada `ck` de 0 a 3 |
| `sched clear` | borra el programa de estados |
| `sched add c0 c1 c2 c3 c4 c5 N` | agrega un estado que dura `N` tramas filtradas |
| `sched run` / `sched stop` | activa o detiene el recorrido cíclico |
| `stats` | envía ya una trama de estadísticas |

## Códigos de estado de antena

Cada parásito usa un conmutador BGSA143GL10 con tres líneas de control `CTL2 CTL1 CTL0`:

| Estado `ck` | Carga | `CTL2 CTL1 CTL0` |
|---|---|---|
| 0 | vía a tierra (corto), puerto RF1 | `000` |
| 1 | 4.7 nH, puerto RF2 | `001` |
| 2 | 1.0 pF, puerto RF3 | `010` |
| 3 | todo apagado (puertos aislados), estado 5 de la hoja de datos | `100` |

El parásito `k` ocupa los bits `3k` a `3k+2` de una palabra de 24 bits, con `CTL0` en el bit `3k`. Esa palabra se envía a tres registros 74HC595 en cadena, el byte más significativo primero. **La PCB debe cablearse así**; si el cableado final cambia, se cambia `ctl_bits[]` en `main/ant_ctrl.c` y `CTL_BITS` en `dr_ant/antenna.py`.
