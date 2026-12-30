# competicion-antena (DR-ANT)

Propuesta para el **2027 IEEE AP-S Student Design Contest**: *Reconfigurable Receiving Antennas for ISAC*. Repo: https://github.com/AlwaysFKC/DR-ANT

## Idea en una frase

DR-ANT es una antena que **solo recibe** a 5.5 GHz: usa el Wi-Fi del ambiente para detectar drones por sus hélices, **tengan o no enlace de radio**, y también para proteger una comunicación frente a otro router que interfiere.

- **Detección:** anula el router y busca el eco de las aspas. Indica la dirección y si oyó una radio de control.
- **Comunicación:** apunta al router deseado, anula al que interfiere y recupera el video para que una persona confirme.
- **Antena:** 7 varillas (1 conectada y 6 parásitas) con 6 interruptores SP4T: 4096 estados.

## Estado (2026-12-30): versión final v1.0

Une la antena de DR-ANT con el propósito y la detección de HUSH. Propuesta, diseño, modelo 3D y simulaciones a 5.5 GHz listos. Costo estimado: **US$1,491**. **Nada está medido todavía.**

El firmware, `dr_ant/` y `dashboard/` son de la versión anterior (ESP32-S3 a 2.4 GHz) y falta adaptarlos al SDR y a la tarjeta Wi-Fi.

| Hito | Fecha | Estado |
|---|---|---|
| Propuesta de 4 páginas y carta del mentor | **2026-12-31 (GMT-10)** | Propuesta final en `proposal/out/DR-ANT_proposal.pdf`. Falta el número IEEE del mentor y enviarla |
| Semifinalistas | 2027-01-22 | |
| Primera prueba con una hélice real | 2027-02-07 | |
| Entrega final | 2027-05-24 | |
| Simposio, Kioto | 2027-06-20 a 25 | |

## Mapa

| Ruta | Contenido |
|---|---|
| `continuidad/` | **Para retomar el trabajo (empezar aquí).** `guia-rapida.md` (reglas y datos clave), `contexto.md` (contexto completo y estado), `plan-de-trabajo.md` (plan detallado por tarea), `prompts.md` (prompts para un asistente de IA; P00 siempre primero) |
| `proposal/` | **Propuesta final**: LaTeX, PDF en `out/`, comprobador `check.py` y lista de envío en `README.md` |
| `spec/design.md` | **Diseño vigente, v1.0** |
| `sim/final_5g5/` | **Simulaciones de la versión final** y sus resultados |
| `hardware/antenna_3d/` | Modelo 3D de la antena (STEP, STL) |
| `archivo/` | Propuesta y diseño anteriores a 2.4 GHz. No vigentes |
| `docs/fundamentos.md` | Lo que hay que saber: ESPAR, tierra finita, conmutadores, CSI, micro-Doppler, ESP32 |
| `docs/evaluacion.md` | Evaluación de la idea original contra los criterios |
| `docs/carta-mentor-plantilla.md` | Plantilla de la carta del mentor |
| `docs/bom.md`, `docs/software.md`, `docs/referencias.md` | Materiales, software, fuentes con estado de lectura |
| `docs/revision-criterios.md` | Revisión de la propuesta frente a los criterios y reglas del concurso, con puntos débiles |
| `docs/software-firmware.md` | Software para compilar el firmware (ESP-IDF), cómo compilar y problemas ya resueltos |
| `firmware/csi-probe/` | Firmware ESP32-S3 de captura pasiva (compila; `tools/idf_build.ps1`) |
| `spec/` | Requisitos, diseño y lista de tareas (`tasks.md`) |
| `sim/` (resto) | Base a 2.4 GHz de la que parte la v1.0. Modelos: analítico, NEC-2, openEMS (`sim/ems/`), escena ISAC, figuras, `rid_doa.py` (DoA con Remote ID) y `beam_steering_3d.py` (diagrama 3D de haces) |
| `refs/tools/` | Descarga y extracción de las referencias (`refs/raw/` queda fuera de git) |

## Reproducir

```powershell
uv venv .venv
uv pip install --python .venv\Scripts\python.exe numpy scipy matplotlib PyNEC python-docx pypdf beautifulsoup4 pymupdf
.venv\Scripts\python.exe sim\espar_design.py     # NEC-2: diseño y libro de códigos (~2 min)
.venv\Scripts\python.exe sim\isac_scene.py       # escena: Pareto y rotor
```

La versión final se repite siguiendo `sim/final_5g5/README.md`, y la propuesta con `proposal/README.md`.

Para openEMS (onda completa) hay un segundo entorno con Python 3.13, `.venv-ems`. KiCad 10 está en `D:\KiCad\10.0`. Instrucciones en `docs/software.md`.

## Convenciones

- Internos en español. Lo que se entrega al comité va en inglés.
- Ninguna cifra se presenta como medida sin medición. Las de `sim/` están marcadas como modelo.
