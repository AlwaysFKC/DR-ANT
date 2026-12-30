# Propuesta DR-ANT (versión final, v1.0)

| Archivo | Qué es |
|---|---|
| `out/DR-ANT_proposal.pdf` | Propuesta: 4 páginas, Times New Roman 12 |
| `DR-ANT_proposal.tex` | Texto. Aquí se edita |
| `figs/fig2.pdf` | Figura 2, generada por `sim/final_5g5/figuras_propuesta.py` |
| `check.py` | Comprueba páginas, fuente, presupuesto y campos sin llenar |

**Plazo:** 31 de diciembre de 2026 (GMT-10). Las bases no dan hora; conviene enviarla antes del mediodía de Bogotá.

## Construir

Desde `proposal/`, con [Tectonic](https://tectonic-typesetting.github.io/) o XeLaTeX (en Overleaf, elegir XeLaTeX):

```powershell
tectonic --outdir out DR-ANT_proposal.tex
python check.py
```

## Antes de enviar

- [ ] Número IEEE del mentor, en amarillo en la portada. **No subirlo a este repo, que es público:** llenarlo solo en la copia que se envía.
- [ ] El mentor es miembro de **AP-S**, no solo de IEEE.
- [ ] Carta del mentor firmada, en PDF, con el mismo número. Tampoco se sube aquí.
- [ ] Los dos leyeron la versión final.
- [ ] `check.py` dice `LISTA PARA ENVIAR`.
- [ ] La sube un estudiante: https://ieeeaps.wizehive.app/program/ieee-aps-sdc/info
