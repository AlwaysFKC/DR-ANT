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
| python-docx y MS Word (por COM) | `proposal/build.py` genera el DOCX y el PDF y verifica páginas, fuente, tamaño y presupuesto |

## Lo que necesitas instalar tú, y cuándo

| Software | Para qué | Cuándo |
|---|---|---|
| VS Code + extensión ESP-IDF | firmware de F0 | **ahora**, para F0 (enero) |
| openEMS (con Python o Octave) | onda completa con FR4, conector y faldón (T2.1). NEC no modela el dieléctrico | F2, después del 22 de enero |
| KiCad 8 o superior | PCB (T2.4) | F2 |
| NanoVNA-Saver (sirve también con LiteVNA) | S11 por estado | F3 y F4 |
| Overleaf con plantilla IEEE TAP | reporte final | mayo |

CST o HFSS no hacen falta. NEC-2 y openEMS cubren el diseño y la verificación.
