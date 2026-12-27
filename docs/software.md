# Software necesario

Regla del reto: se permite software con licencia de la universidad o gratuito. Cualquier otro software comercial entra al presupuesto. Todo lo de esta lista es gratuito.

## Ya instalado y en uso

| Herramienta | Uso | Estado |
|---|---|---|
| Python 3.12, uv, NumPy, SciPy, Matplotlib | Modelo ESPAR, procesamiento, panel | Instalado en `.venv` de esta carpeta |

## Lo que necesito que instales y uses tú

| Software | Para qué | Cuándo | Qué me devuelves |
|---|---|---|---|
| **openEMS** (con Octave o su interfaz Python) | Simulación de onda completa de la ESPAR sobre PCB finita (T2.1, T2.2) | F2 (ene 2027). Para la propuesta basta el modelo actual | Archivos de resultados (S11 por estado y patrones 3D) |
| **KiCad 8 o superior** | Esquemático y PCB del plano de tierra y control (T2.5) | F2 | Proyecto en `hardware/` |
| **ESP-IDF 5.x** (o PlatformIO con ESP-IDF) | Firmware de captura de CSI y control (T0.1, T5.1) | **Ahora**, para F0 | Registros de datos y el proyecto compilable |
| **NanoVNA-Saver** o la aplicación del NanoVNA | Medir S11 por estado (F4) | F3 y F4 | Archivos `.s1p` |
| **Overleaf o LaTeX** con la plantilla IEEE TAP | Reporte final de 2 columnas (T8.1) | Mayo 2027 | PDF |

## Opcionales

| Software | Para qué |
|---|---|
| CST, HFSS o FEKO (licencia de la universidad) | Contrastar openEMS, si ya existe acceso |
| 4nec2 o PyNEC | Verificación rápida de monopolos, sin necesidad de onda completa |
| Qucs-S o ngspice | Circuito de terminaciones y modelo S2P de conmutadores |
| Jupyter | Análisis de las mediciones de F0 |

## Si falla el ESP32 (plan C)

Un receptor SDR de solo recepción con convertidor a 2.4 GHz daría muestreo continuo y fase coherente. Cuesta más y es más complejo; se evalúa solo si G0 lo exige. No se compra sin decidirlo antes.

## Lo que puedo hacer yo sin que instales nada

- Mejorar el modelo ESPAR y generar los libros de códigos preliminares.
- Escribir el análisis de señal (STFT, detector de peine) y probarlo con datos sintéticos.
- Escribir el simulador de tramas para probar el lazo cerrado.
- Redactar la propuesta, la teoría para no ingenieros y la guía.

Lo que no puedo: simular con openEMS ni medir (no tengo acceso a tu hardware), ni comprar piezas, ni contactar al mentor o al comité.
