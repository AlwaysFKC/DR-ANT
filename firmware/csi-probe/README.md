# csi-probe: captura pasiva de CSI para DR-ANT

> **Aviso (30 dic 2026):** este documento describe la versión anterior a 2.4 GHz con ESP32-S3 como receptor. Lo vigente es `spec/design.md` v1.0 (5.5 GHz, SDR y tarjeta Wi-Fi); si algo no coincide, manda ese archivo.

Firmware ESP-IDF para el **ESP32-S3** que escucha Wi-Fi y envía por el puerto serie las tramas con CSI, y que (opcionalmente) maneja la antena. **Solo recibe**: no se conecta, no escanea, no envía pings ni ESP-NOW.

Protocolo: `../PROTOCOL.md`. Herramientas del PC: `tools/capture.py` y `tools/traffic_gen.py`. Plan: tareas T0.2 y T0.2b de `continuidad/plan-de-trabajo.md`.

## Estado

| Parte | Estado |
|---|---|
| Protocolo (`protocol.c`) | **Verificado en el PC**: reproduce byte a byte las tramas del decodificador Python |
| Control de antena y comandos (`ant_ctrl.c`, `cmd.c`) | **Verificados en el PC** con cabeceras simuladas: palabras de control, índices de estado, recorrido programado y cada comando |
| Captura Wi-Fi/CSI (`capture.c`) y salida serie (`serial_out.c`) | **Compilan** con ESP-IDF 5.5.7; sin ejecutar: hace falta un ESP32-S3 |

Las pruebas del PC se ejecutan con `pytest tests/test_firmware_host.py` (necesita `pip install ziglang`, que trae un compilador de C), o a mano con `gcc` o `cl` como indica `host_test/test_protocol.c`.

## Qué hay que verificar con hardware (en F0)

1. **Que llega CSI con `WIFI_MODE_NULL`.** Si no llega, `idf.py menuconfig` → *DR-ANT passive CSI probe* → modo `WIFI_MODE_STA` (sigue sin conectarse ni escanear). Registrar cuál funcionó.
2. **Que `info->hdr` trae el encabezado 802.11** (en `capture.c` se leen el número de secuencia en `hdr[22..23]` y el bit *retry* en `hdr[1]`). Comprobación: el número de secuencia de un router con tráfico debe crecer de uno en uno por MAC. Si no, usar `info->rx_seq` (el código ya lo usa como respaldo si `hdr` es nulo).
3. **Tasa real de CSI** con tráfico alto y si hay pérdidas en la cola (`drop_queue`) o en el puerto serie (`drop_serial`), que salen en la trama de estadísticas de cada segundo.
4. **Estabilidad de la ganancia fija** (`gain force`) frente a `gain auto`.
5. **Que no se transmite**: un segundo ESP32 en modo sniffer no debe ver nunca la MAC de este (T0.5).

Avisos conocidos de la comunidad: en modo promiscuo y con tasas muy altas, algunos usuarios reportan caídas del controlador Wi-Fi del S3 (RuView issue 396). Si pasa, bajar la tasa de tráfico y registrarlo.

## Compilar y grabar

Requisitos: VS Code con la extensión **ESP-IDF** de Espressif, versión 5.5.x (`docs/software.md`).

```text
cd firmware/csi-probe
idf.py set-target esp32s3
idf.py menuconfig        # opcional: DR-ANT passive CSI probe (baudios, canal, modo, antena)
idf.py build
idf.py -p COMx flash
```

El gestor de componentes descarga solo `espressif/esp_csi_gain_ctrl` la primera vez (hace falta internet).

Notas:
- La salida va por **UART0** (el conector del puente USB-serie de la placa DevKitC, normalmente `UART`, no el `USB` nativo). El valor por defecto es 2 000 000 baudios. Si el puente no lo soporta, bajarlo en `menuconfig` y usar `mode amp`.
- Con el UART abierto por `tools/capture.py` no se puede usar `idf.py monitor` a la vez.
- Los mensajes de arranque del ROM salen a 115200 baudios y se ven como basura al principio; el decodificador del PC los descarta.

## Primera sesión de medida (T0.3)

```powershell
# 1. portátil por Ethernet al router; celular conectado por Wi-Fi al mismo router
.venv\Scripts\python.exe tools\traffic_gen.py --target <IP del celular> --pps 500 --seconds 120
# 2. en otra terminal, la captura (MAC del router: la del BSSID)
.venv\Scripts\python.exe tools\capture.py --port COMx --seconds 120 --channel <canal del router> ^
    --mac <MAC del router> --mode amp --out data\f0\base-auto.npz
# 3. repetir con --gain force
```

El resumen que imprime `capture.py` da la tasa por el reloj del dispositivo, el jitter, la pérdida por número de secuencia y los contadores del firmware.

## Antena (cuando exista la PCB)

`CONFIG_DRANT_ANT_ENABLE=y` en `menuconfig` y los GPIO de SPI y latch. Comandos: `state 0 1 2 3 0 1`, y para intercalar dos estados `sched clear`, `sched add … N`, `sched run`. Cableado de los 74HC595 y códigos del conmutador en `../PROTOCOL.md`.
