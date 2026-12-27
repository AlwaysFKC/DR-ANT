# Propuesta DR-ANT (preliminary design, 2027 IEEE AP-S SDC)

Entregable: **PDF de 4 páginas como máximo, Times New Roman 12 pt**, con (i) montaje de demostración y magnitudes medidas, (ii) descripción de la antena y (iii) lista de materiales de hasta US$1,500. Va acompañado de la carta del mentor.

**Plazo: 2026-12-31 23:59 GMT-10** (= 2027-01-01 04:59 en Colombia). Meta interna: 30 de diciembre.

## Estructura

| Archivo | Qué es | ¿Se edita? |
|---|---|---|
| `content.md` | Texto completo de la propuesta, en inglés | **sí** (aquí se cambia el texto) |
| `team.json` | Nombres, universidad, mentor y número AP-S que van en la portada | **sí** |
| `figs/fig1.png`, `figs/fig2.png` | Figuras generadas por `sim/proposal_figs.py` desde los modelos | no (se regeneran) |
| `build.py` | Construye DOCX y PDF y verifica las reglas | no |
| `out/DR-ANT_proposal.pdf` | **Archivo para subir** | no (se genera) |
| `out/DR-ANT_proposal.docx` | Versión Word, para revisar con control de cambios | no (se genera) |
| `out/preview/` | Vista previa de cada página en PNG (fuera de git) | no |

## Cómo editar y construir

1. Cambiar el texto en `content.md` y los datos en `team.json`.
2. Desde la raíz del proyecto:
   ```powershell
   .venv\Scripts\python.exe proposal\build.py           # borrador
   .venv\Scripts\python.exe proposal\build.py --final   # antes de subir
   ```
3. Leer el resumen que imprime. Con `--final`, solo debe decir `READY FOR SUBMISSION`.

Marcado de `content.md`:
- `**negrita**`, `*cursiva*`, `~subíndice~`, `^superíndice^`.
- `{clave}` toma el valor de `team.json`.
- `## Título` abre una sección.
- `![pie](figs/x.png)` inserta una figura.
- `Table: título | anchos` seguido de filas `| a | b |` forma una tabla.
- Los comentarios `<!-- -->` no se imprimen.

Si cambian las figuras (por ejemplo, tras ajustar un modelo): `.venv\Scripts\python.exe sim\proposal_figs.py` y luego `build.py` otra vez.

## Lo que verifica `build.py`

| Regla | Cómo |
|---|---|
| ≤ 4 páginas | número de páginas del PDF que exporta Word |
| Times New Roman 12 pt | revisa cada fragmento de texto del PDF. Se aceptan subíndices y superíndices de hasta 4 caracteres |
| Presupuesto < US$1,500 | la Tabla II debe cerrar con la fila `Total`, y la suma de las partidas debe coincidir con ese total |
| Portada completa | ningún campo de `team.json` entre corchetes (es error con `--final`) |

No verifica el contenido técnico ni la ortografía: eso se revisa a mano.

## Lista de verificación de envío

- [ ] `team.json` completo: compañero, universidad, país, mentor y número AP-S.
- [ ] Texto revisado por los dos y por el mentor (usar `out/DR-ANT_proposal.docx` con control de cambios y pasar los cambios a `content.md`).
- [ ] Los precios de la Tabla II coinciden con `docs/bom.md`.
- [ ] `build.py --final` dice `READY FOR SUBMISSION`.
- [ ] Carta del mentor firmada, en PDF, con todos los puntos de `docs/carta-mentor-plantilla.md`. El mentor debe ser miembro de **AP-S** y dar su número.
- [ ] La sube **un estudiante** del equipo en https://ieeeaps.wizehive.app/program/ieee-aps-sdc/info: propuesta y carta, ambas en PDF.
- [ ] Guardar el acuse de recibo en `docs/` y marcar T1.7 en `.kiro/specs/dr-ant/tasks.md`.
- [ ] Las preguntas al comité van por correo con el asunto `2027 IEEE AP-S Design Contest DR-ANT`.

## De dónde salen las cifras

| Cifra en el texto | Fuente |
|---|---|
| Geometría, 789 estados, 5.3–5.7 dBi, 85°, 14 dB, contrastes | `sim/out/espar_design.json` (`sim/espar_design.py`, NEC-2) |
| 13 dB con dos estados, 35° sin faldón | `sim/out/espar_nec_report.json` (`sim/espar_nec.py`) |
| SIR +17.2 / −0.9 dB, eco/directo +21.6 dB, peine 13→22 y 6→18 dB | `sim/out/isac_scene.json` (`sim/isac_scene.py`) |
| Datos publicados (19 dB, 8 dBi, 46–56°) | referencias [5], [7]; ver `docs/fundamentos.md` |

Todo número de simulación está marcado en el texto como modelo. Si cambia un modelo, hay que actualizar aquí la cifra y en `content.md`.
