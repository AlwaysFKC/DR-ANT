# Contexto del proyecto DR-ANT (leer primero en cada sesión)

Documentos de continuidad: `docs/contexto.md` (contexto completo y estado), `docs/plan-de-trabajo.md` (cómo se hace cada tarea) y `docs/prompts.md` (prompts para retomar; P00 primero).

- Concurso: 2027 IEEE AP-S Student Design Contest, "Reconfigurable Receiving Antennas for ISAC". Independiente de SYNAPSE Studio.
- Usuario: Martin Acevedo (git: martinacevedo0811@outlook.es). Responder en español. Documentos internos en español; entregables al comité en inglés.
- Equipo: 2 estudiantes de pregrado (Martin y su compañero) y un docente mentor asignado. Hay que confirmar que el mentor es miembro de AP-S y tiene número. No hay licencias de CST ni HFSS.
- Herramientas instaladas:
  - NEC-2 (PyNEC) en `.venv` (Python 3.12).
  - **openEMS v0.37.0** en `C:\openEMS`, usado desde `.venv-ems` (Python 3.13: las ruedas no existen para 3.12). Cada script fija `CSXCAD_INSTALL_PATH=C:\openEMS` antes de importar.
  - **KiCad 10.0.9** en `D:\KiCad\10.0` (`bin\kicad-cli.exe`).
  - Detalles en `docs/software.md`.
- Fechas: propuesta 2026-12-31 23:59 GMT-10 (= 01-01 04:59 en Colombia), semifinalistas 2027-01-22, entrega final 2027-05-24, simposio 2027-06-20 a 25.
- Diseño vigente: `.kiro/specs/dr-ant/design.md` v0.2. ESPAR de 7 monopolos, disco de 0.5 λ con faldón de 0.25 λ, SP4T BGSA143GL10 por parásito, ESP32-S3 pasivo. Supervisor ISAC sobre el frente de Pareto. Rotor como blanco (drones de fibra óptica).
- Plan: `.kiro/specs/dr-ant/tasks.md`. Fundamentos: `docs/fundamentos.md`.
- Regla de honestidad: las cifras de `sim/` son modelos con supuestos (AGC, RCS). Nada está medido hasta F0.
- Reglas técnicas: el ESP32 nunca transmite (nada de ping, ESP-NOW ni sondas). La interferencia de la demo va en canal solapado. Solo transmisores certificados en Japón en el simposio.
- Terminal: la carpeta está en OneDrive (archivos con *reparse point*). A veces la herramienta de edición falla al guardar: reintentar o reescribir el archivo completo. Las rutas con `\n` en reemplazos de PowerShell fallan si el archivo tiene CRLF.
- Repo remoto: https://github.com/AlwaysFKC/DR-ANT (rama `main`).
