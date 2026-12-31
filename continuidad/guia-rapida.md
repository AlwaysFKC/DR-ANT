# Guía rápida de DR-ANT (leer primero en cada sesión)

Documentos de continuidad: `continuidad/contexto.md` (contexto completo y estado), `continuidad/plan-de-trabajo.md` (cómo se hace cada tarea) y `continuidad/prompts.md` (prompts para retomar; P00 primero).

- Concurso: 2027 IEEE AP-S Student Design Contest, "Reconfigurable Receiving Antennas for ISAC". Independiente de SYNAPSE Studio.
- Usuario: Martin Acevedo. Responder en español. Documentos internos en español; entregables al comité en inglés.
- Equipo: 2 estudiantes de pregrado (Martín Acevedo Merchán y Helmut Chaparro Sandoval) y un docente mentor asignado. Hay que confirmar que el mentor es miembro de AP-S y tiene número. No hay licencias de CST ni HFSS.
- Herramientas instaladas:
  - NEC-2 (PyNEC) en `.venv` (Python 3.12).
  - **openEMS v0.37.0** en `C:\openEMS`, usado desde `.venv-ems` (Python 3.13: las ruedas no existen para 3.12). Cada script fija `CSXCAD_INSTALL_PATH=C:\openEMS` antes de importar.
  - **KiCad 10.0.9** en `D:\KiCad\10.0` (`bin\kicad-cli.exe`).
  - Detalles en `docs/software.md`.
- Fechas: propuesta 2026-12-31 23:59 GMT-10 (hora supuesta: las bases solo dan el día; = 01-01 04:59 en Colombia), semifinalistas 2027-01-22, entrega final 2027-05-24, simposio 2027-06-20 a 25.
- **Diseño vigente: `spec/design.md` v1.0 (30 dic 2026), a 5.5 GHz.** ESPAR de 7 varillas, 6 SP4T BGSA143GL10, SDR AD9361 de dos canales, tarjeta Wi-Fi para video, ESP32-S3 para oír controles en 2.4 GHz y micrófono. Detecta drones con o sin radio. La v0.2 a 2.4 GHz está en `archivo/` y no se usa.
- Propuesta: `proposal/DR-ANT_proposal.tex`. Simulaciones vigentes: `sim/final_5g5/`.
- Plan: `spec/tasks.md`. Fundamentos: `docs/fundamentos.md`.
- Regla de honestidad: las cifras de `sim/` son modelos con supuestos (AGC, RCS). Nada está medido hasta F0.
- Reglas técnicas: el ESP32 nunca transmite (nada de ping, ESP-NOW ni sondas). En la demo, A y B comparten canal con una pantalla metálica entre ellos; para detectar, se pausa el tráfico de B. Solo transmisores certificados en Japón en el simposio.
- Terminal: la carpeta está en OneDrive (archivos con *reparse point*). A veces la herramienta de edición falla al guardar: reintentar o reescribir el archivo completo. Las rutas con `\n` en reemplazos de PowerShell fallan si el archivo tiene CRLF.
- Repo remoto: https://github.com/AlwaysFKC/DR-ANT (rama `main`).
