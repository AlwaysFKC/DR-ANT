# Software

Regla del reto: software con licencia de la universidad o gratuito. Todo lo de esta lista es gratuito, así que no entra al presupuesto.

## ¿Basta con Visual Studio Code para ESP-IDF?

Casi. VS Code es solo el editor. ESP-IDF es el kit de desarrollo de Espressif: compilador, bibliotecas Wi-Fi y CSI, y herramientas de grabación. La forma cómoda de tenerlo es:

1. Instalar **VS Code** (no está instalado en este PC; Visual Studio "a secas" no sirve).
2. Instalar la extensión **"ESP-IDF" de Espressif** desde el marketplace de extensiones.
3. Ejecutar el asistente de la extensión (*Configure ESP-IDF Extension*), opción *Express*, versión **5.5.x**. Descarga ESP-IDF, el compilador y Python por su cuenta (unos 2 a 3 GB).
4. Probar con el ejemplo `wifi/getting_started` o con `esp-csi/examples/get-started/csi_recv` adaptado a modo pasivo.

Así que con VS Code y esa extensión basta. No hay que instalar ESP-IDF a mano.

El IDE de Arduino también trae el núcleo de ESP32, pero ahí no se controla la configuración de CSI ni de la ganancia. Para F0 conviene ESP-IDF.

## Ya instalado y usado en esta carpeta (`.venv`)

| Herramienta | Uso |
|---|---|
| Python 3.12, uv, NumPy, SciPy, Matplotlib | modelos, escena, figuras |
| **PyNEC 2.4 (NEC-2, método de momentos)** | `sim/espar_nec.py`, `sim/espar_design.py`: antena completa con tierra en malla de hilos y faldón |
| pypdf, BeautifulSoup, PyMuPDF | extracción de texto de las referencias y revisión del PDF |
| Tectonic o XeLaTeX | Compila `proposal/DR-ANT_proposal.tex`; `proposal/check.py` verifica páginas, fuente y presupuesto |

## Instalado por Martin (verificado el 2026-12-27)

| Herramienta | Dónde | Estado |
|---|---|---|
| **openEMS v0.37.0** (CSXCAD v0.7.0), paquete `openEMS_x64_v0.37.0_msvc` | `C:\openEMS` | `openEMS.exe` arranca. Python en un entorno aparte (abajo) |
| **KiCad 10.0.9** | `D:\KiCad\10.0` (`bin\kicad.exe`, `bin\kicad-cli.exe`) | `kicad-cli version` responde. Sirve para T2.4 (se pedía 8 o superior) |

### openEMS desde Python: entorno `.venv-ems`

Las ruedas de openEMS 0.37 existen solo para Python 3.13 y 3.14. El `.venv` del proyecto es 3.12, así que openEMS vive en otro entorno:

```powershell
uv venv --python 3.13 .venv-ems
uv pip install --python .venv-ems\Scripts\python.exe numpy h5py matplotlib scipy
uv pip install --python .venv-ems\Scripts\python.exe --no-index --find-links C:\openEMS\python openEMS
```

openEMS necesita saber dónde están sus DLL (`CSXCAD_INSTALL_PATH = C:\openEMS`). No se configuró como variable global de Windows. Cada script de `sim/ems/` la fija al inicio, antes de importar openEMS:

```python
import os
os.environ.setdefault('CSXCAD_INSTALL_PATH', r'C:\openEMS')
```

Si prefieres dejarla fija para todo el sistema, ejecútalo tú: `setx CSXCAD_INSTALL_PATH C:\openEMS` (solo afecta a terminales nuevas).

Reparto de entornos: `.venv` (3.12) para NEC, escena, figuras y propuesta; `.venv-ems` (3.13) para openEMS. Los resultados se pasan entre los dos con archivos (`.npz`, `.json`, `.s1p`).

### Prueba de extremo a extremo (2026-12-27)

Se corrió el tutorial `C:\openEMS\python\Tutorials\Simple_Patch_Antenna.py` en una copia temporal sin ventanas: simulación FDTD, puerto y campo lejano (NF2FF), todo correcto.

| Dato | Valor |
|---|---|
| Malla | 103,635 celdas |
| Pasos hasta −40 dB de energía | 10,906 |
| Tiempo | 136 s |
| Velocidad media | 8.3 MCeldas/s (picos de 14; baja cuando el PC está ocupado) |
| Equipo | i5-10300H, 4 núcleos, 11.8 GB RAM. openEMS eligió 3 hilos |

Estimación para la ESPAR (T2.1), a confirmar:
- **Tamaño de malla:** unos 1 a 2 millones de celdas. El dominio es de ~260 × 260 × 200 mm. Hace falta malla de ~0.5 mm en las varillas y 4 celdas en el espesor del FR4.
- **Tiempo:** una a dos horas por corrida en este portátil.
- **Número de corridas:** con la geometría ideal (simetría de 60°) bastan **2**, una con el puerto central excitado y otra con un parásito. Las demás columnas de la matriz S y los patrones salen por rotación. Si las pistas de control rompen la simetría, se necesitan las 7.
- Correr de noche y sin otras aplicaciones pesadas abiertas.

### Agregado el 2026-12-28 en `.venv` (Python 3.12)

| Paquete | Uso |
|---|---|
| pytest, hypothesis | pruebas (`python -m pytest`, 68 pruebas del código v0.2 a 2.4 GHz) |
| pyserial | `dr_ant/serialrx.py`, `tools/capture.py` |
| PySide6, pyqtgraph | `dashboard/` |
| **ziglang** | trae `zig cc`, un compilador de C que se usa para compilar y ejecutar en el PC las pruebas del firmware (`tests/test_firmware_host.py`). No hay otro compilador de C instalado en este equipo |

## Lo que falta instalar, y cuándo

| Software | Para qué | Cuándo |
|---|---|---|
| ESP-IDF 5.5.x (VS Code opcional) | firmware de F0 | **instalado** (5.5.7). Pasos, rutas y problemas en `docs/software-firmware.md` |
| NanoVNA-Saver (sirve también con LiteVNA) | S11 por estado | F3 y F4 |
| Overleaf con plantilla IEEE TAP | reporte final | mayo |

CST o HFSS no hacen falta. NEC-2 y openEMS cubren el diseño y la verificación.
