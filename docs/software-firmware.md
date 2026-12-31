# Software necesario para compilar el firmware (csi-probe)

> **Aviso (30 dic 2026):** este documento describe la versión anterior a 2.4 GHz con ESP32-S3 como receptor. Lo vigente es `spec/design.md` v1.0 (5.5 GHz, SDR y tarjeta Wi-Fi); si algo no coincide, manda ese archivo.

Este documento cubre lo trabajado el 2026-12-27/28: primera compilación de `firmware/csi-probe` con ESP-IDF. La lista general de herramientas del proyecto sigue en `docs/software.md`.

## Qué se logró

- `firmware/csi-probe` compila para ESP32-S3 con ESP-IDF 5.5.7, sin errores ni avisos.
- Es la primera vez que compilan `capture.c` y `serial_out.c`.
- No se ha probado en una placa. Falta flashear y capturar (prompts P11b y P12b en `continuidad/prompts.md`).

## Qué instalar

| Software | Versión usada | Para qué |
|---|---|---|
| ESP-IDF (instalador offline o extensión de VS Code) | 5.5.7 | compilador Xtensa, Wi-Fi/CSI, `idf.py`, esptool |
| Git | cualquiera reciente | ESP-IDF lo usa para los componentes |
| Python del entorno de ESP-IDF | 3.11 (lo crea el instalador) | no hace falta instalarlo aparte |
| Python 3.12 + `pip install -r requirements.txt` | 3.12 | tests y herramientas del PC, no el firmware |
| Driver USB-serie de la placa (CP210x, CH343 o el USB nativo del S3) | el que pida la placa | flashear y leer el puerto COM |

No hace falta VS Code para compilar, solo para quien prefiera la interfaz. Se necesita internet en el primer build: baja el componente `espressif/esp_csi_gain_ctrl` y sus dependencias (queda en caché).

Ocupa unos 2 a 3 GB. En esta máquina quedó en `D:\Espressif`.

## Cómo compilar

```powershell
powershell -NoProfile -ExecutionPolicy Bypass -File tools\idf_build.ps1 -Action build
```

- El script carga el entorno de ESP-IDF y deja el build en `C:\esp-build\csi-probe`.
- Para flashear: `-Action flash -Port COM5`. Para ver el puerto serie: `-Action monitor -Port COM5`.
- El primer build en frío tarda unos 12 minutos. Los siguientes son mucho mas rapidos (no medido).
- Resultado: `C:\esp-build\csi-probe\drant_csi_probe.bin`.

### Si ESP-IDF está en otra ruta

Edita estas dos líneas de `tools/idf_build.ps1` y la línea de `PATH` que apunta a `python_env`:

```powershell
$env:IDF_TOOLS_PATH = "D:\Espressif"
$env:IDF_PATH = "D:\Espressif\frameworks\esp-idf-v5.5.7"
```

## Problemas encontrados

| Síntoma | Causa | Solución |
|---|---|---|
| `export.ps1` falla con "La expresión después de '.' ... no válida" | `python` del PATH no es el del entorno de ESP-IDF | anteponer `...\python_env\idf5.5_py3.11_env\Scripts` al PATH (ya lo hace el script) |
| CMake se queda colgado en "esp_blockdev does not contain a CMakeLists.txt" | build dentro de una carpeta de OneDrive, o dos builds a la vez sobre la misma carpeta | build fuera de OneDrive (`C:\esp-build`) y un solo build a la vez |
| `FileExistsError ... espressif__cmake_utilities_0.5.3 ... test_apps` | caché de componentes a medio extraer tras cortar un build | borrar `%LOCALAPPDATA%\Espressif\ComponentManager\Cache\service_*\espressif__cmake_utilities_*` y repetir |

## Qué entra al repo y qué no

- Se versiona: `firmware/csi-probe/dependencies.lock`, `sdkconfig.defaults`, `tools/idf_build.ps1`.
- Se ignora (`.gitignore`): `build/`, `managed_components/`, `sdkconfig`, `sdkconfig.old`.

## Para el compañero

1. `git pull` en `main`.
2. Instalar ESP-IDF 5.5.x (tabla de arriba) y ajustar las rutas del script si difieren.
3. Ejecutar el comando de compilación. Si termina con `IDF END exit=0`, el entorno está bien.
4. Sin placa no hay más que hacer en firmware. Los tests del protocolo corren en el PC: `python -m pytest tests\test_firmware_host.py` (necesita `ziglang`, que está en `requirements.txt`).
