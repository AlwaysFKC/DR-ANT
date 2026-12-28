# competicion-antena (DR-ANT)

Propuesta para el **2027 IEEE AP-S Student Design Contest**: *Reconfigurable Receiving Antennas for ISAC*. Repo: https://github.com/AlwaysFKC/DR-ANT

## Idea en una frase

DR-ANT (Dual-Role ANTenna) es una ESPAR de 7 monopolos y un solo puerto, con conmutadores SP4T en los parásitos y faldón de tierra, conectada a un ESP32-S3 que solo escucha tráfico Wi-Fi y BLE comercial:
- En **comunicación** apunta al router deseado y pone un nulo al interferente.
- En **sensing** pone el nulo al router (el iluminador) y apunta al sector vigilado, para detectar personas y la firma armónica de un rotor. La aplicación son los drones sin enlace de radio.
- Un supervisor recorre el **compromiso** entre los dos modos en vivo.

## Estado (2026-12-28)

Hecho sin hardware: modelos NEC-2 y openEMS, escena ISAC, firmware `csi-probe` (**compila** con ESP-IDF 5.5.7, sin probar en placa), paquete `dr_ant`, panel de simulación y 68 pruebas en verde. Estudios aparte, fuera de la propuesta por ahora: DoA de un dron con Remote ID y diagrama 3D de steering (`continuidad/contexto.md`, sección 5.6).

| Hito | Fecha | Estado |
|---|---|---|
| Propuesta de 4 págs y carta del mentor | **2026-12-31, 23:59 GMT-10** (2027-01-01, 04:59 en Colombia) | borrador en `proposal/out/DR-ANT_proposal.pdf` (4 págs, TNR 12, verificado por `build.py`). Falta: portada en `team.json`, revisión, carta firmada |
| Semifinalistas | 2027-01-22 | |
| Entrega final | 2027-05-24 | |
| Simposio, Kioto | 2027-06-20 a 25 | |

## Mapa

| Ruta | Contenido |
|---|---|
| `continuidad/` | **Para retomar el trabajo (empezar aquí).** `guia-rapida.md` (reglas y datos clave), `contexto.md` (contexto completo y estado), `plan-de-trabajo.md` (plan detallado por tarea), `prompts.md` (prompts para un asistente de IA; P00 siempre primero) |
| `proposal/` | **Propuesta**: texto en `content.md`, portada en `team.json`, PDF en `out/`. Guía y lista de envío en `proposal/README.md` |
| `docs/fundamentos.md` | Lo que hay que saber: ESPAR, tierra finita, conmutadores, CSI, micro-Doppler, ESP32 |
| `docs/evaluacion.md` | Evaluación de la idea original contra los criterios |
| `docs/carta-mentor-plantilla.md` | Plantilla de la carta del mentor |
| `docs/bom.md`, `docs/software.md`, `docs/referencias.md` | Materiales, software, fuentes con estado de lectura |
| `docs/revision-criterios.md` | Revisión de la propuesta frente a los criterios y reglas del concurso, con puntos débiles |
| `docs/software-firmware.md` | Software para compilar el firmware (ESP-IDF), cómo compilar y problemas ya resueltos |
| `firmware/csi-probe/` | Firmware ESP32-S3 de captura pasiva (compila; `tools/idf_build.ps1`) |
| `spec/` | Especificación: requisitos, diseño v0.2 y lista de control de tareas (`tasks.md`) |
| `sim/` | Modelos: analítico, NEC-2, openEMS (`sim/ems/`), escena ISAC, figuras, `rid_doa.py` (DoA con Remote ID) y `beam_steering_3d.py` (diagrama 3D de haces) |
| `refs/tools/` | Descarga y extracción de las referencias (`refs/raw/` queda fuera de git) |

## Reproducir

```powershell
uv venv .venv
uv pip install --python .venv\Scripts\python.exe numpy scipy matplotlib PyNEC python-docx pypdf beautifulsoup4 pymupdf
.venv\Scripts\python.exe sim\espar_design.py     # NEC-2: diseño y libro de códigos (~2 min)
.venv\Scripts\python.exe sim\isac_scene.py       # escena: Pareto y rotor
.venv\Scripts\python.exe sim\proposal_figs.py    # figuras
.venv\Scripts\python.exe proposal\build.py       # DOCX + PDF + verificación de reglas (requiere MS Word)
```

Para openEMS (onda completa) hay un segundo entorno con Python 3.13, `.venv-ems`. KiCad 10 está en `D:\KiCad\10.0`. Instrucciones en `docs/software.md`.

## Convenciones

- Internos en español. Lo que se entrega al comité va en inglés.
- Ninguna cifra se presenta como medida sin medición. Las de `sim/` están marcadas como modelo.
