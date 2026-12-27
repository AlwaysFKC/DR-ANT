# competicion-antena (DR-ANT)

Propuesta para el **2027 IEEE AP-S Student Design Contest**: *Reconfigurable Receiving Antennas for ISAC*.

Nombre de trabajo: **DR-ANT**. Repo remoto: https://github.com/AlwaysFKC/DR-ANT (vacío al 2026-12; aún no se ha subido nada).

## Idea en una frase

Una antena receptora de un solo puerto (7 monopolos, 1 activo y 6 parásitos con terminaciones reactivas conmutables, tipo ESPAR) que, sobre señales Wi-Fi/BLE comerciales sin modificar:

- en **modo comunicación** apunta el haz al transmisor deseado y pone un nulo sobre el interferente;
- en **modo sensing** pone el nulo sobre el iluminador (el router) para realzar los ecos y detecta movimiento humano y la firma micro-Doppler de un rotor;
- elige sola el modo y la configuración con un lazo cerrado que usa el RSSI por MAC como función de costo.

Aplicación: detección pasiva de drones sin enlace de radio (p. ej. los guiados por fibra óptica), que los detectores RF no ven.

## Estado

| Hito | Fecha límite | Estado |
|---|---|---|
| Propuesta (4 págs, PDF) + carta del mentor | 2026-12-31 (GMT-10) | no iniciado |
| Semifinalistas anunciados (reciben US$1,500) | 2027-01-22 | |
| Entrega final (video, instrucciones, reporte) | 2027-05-24 | |
| Simposio, Kioto | 2027-06-20 a 25 | |

## Mapa de la carpeta

| Ruta | Contenido |
|---|---|
| `.kiro/steering/context.md` | contexto del proyecto para cada sesión nueva |
| `.kiro/specs/dr-ant/requirements.md` | requisitos del reto y criterios de aceptación |
| `.kiro/specs/dr-ant/design.md` | diseño técnico: antena, modos, algoritmos, montaje, experimentos |
| `.kiro/specs/dr-ant/tasks.md` | **plan de trabajo** por etapas, con puertas de decisión |
| `docs/evaluacion.md` | evaluación de la propuesta original contra los 4 criterios |
| `docs/software.md` | software necesario y quién lo ejecuta |
| `docs/bom.md` | lista de materiales y presupuesto |
| `docs/referencias.md` | bibliografía y qué respalda cada fuente |
| `sim/` | modelo ESPAR de primer orden (Python) y sus resultados |

## Convenciones

- Documentos internos en español. Todo lo que se entrega al comité (propuesta, reporte, instrucciones, video) en inglés.
- Spec primero: se actualiza `.kiro/specs/dr-ant/` antes de construir.
- Ninguna cifra de desempeño se declara sin una medición o una simulación que la respalde. Las de `design.md` son objetivos.

## Reproducir el modelo

```powershell
uv venv .venv
uv pip install --python .venv\Scripts\python.exe numpy scipy matplotlib
.venv\Scripts\python.exe sim\espar_model.py
```
