# Revisión de la propuesta frente a los criterios del concurso

> **Aviso (30 dic 2026):** este documento describe la versión anterior a 2.4 GHz. Lo vigente es `spec/design.md` v1.0 (5.5 GHz); si algo no coincide, manda ese archivo. Revisa la propuesta archivada, no la final.

Fecha: 2026-12-28. Compara `proposal/content.md` con las reglas y los criterios del concurso guardados en `continuidad/contexto.md` (sección 1) y `docs/evaluacion.md`. Es una revisión de lectura, no cambia el texto de la propuesta.

**Conclusión:** la propuesta responde a cada requisito duro y a cada criterio, con tres puntos débiles que conviene tener presentes (al final).

## Criterios de evaluación (mismo peso)

| Criterio | Dónde lo cubre la propuesta | Cobertura |
|---|---|---|
| 1. Creatividad y justificación del diseño y su aplicación | Sec. 1: aplicación a drones sin enlace de radio, y el mismo nulo usado en los dos modos. Sec. 2: diseño justificado con referencias | Buena |
| 2. Mostrar la reconfigurabilidad y los dos modos | Sec. 2: 4096 estados con conmutadores SP4T. Sec. 3: modo comunicación, modo sensado, supervisor e intercalado paquete a paquete | Buena |
| 3. Calidad del montaje experimental y de los resultados | Sec. 4: montaje y Tabla I con los experimentos E1 a E9 y sus metas | **Parcial**: todos los resultados son de modelo |
| 4. Valor educativo y claridad de las instrucciones | Sec. 5: tres experimentos de 15 minutos, archivos y firmware abiertos | **Parcial**: hay borradores en `docs/edu/`, sin pruebas con lectores |

## Requisitos duros

| Requisito | Estado |
|---|---|
| El hardware solo recibe | Cumple. El texto explica cómo se garantiza (modo sin transmisión, sin pings ni sondas) y cómo se verifica (segundo sniffer que busca la MAC del receptor) |
| Transmisores comerciales sin modificar | Cumple: routers, hotspot de celular y balizas BLE |
| Transmisores certificados en Japón | Cumple en el texto (sec. 6) |
| Métricas en tiempo real con visualización fácil | Cumple en diseño. El panel (`dashboard/`) hoy funciona solo con la escena simulada |
| Costo total < US$1.500 | Cumple: US$1.366. Hay que confirmar con el comité si el equipo propio cuenta en el costo |
| Software no comercial | Cumple: NEC-2, openEMS, KiCad, ESP-IDF y Python son gratuitos |
| Montaje reproducible en un aula | Cumple en el texto: el VNA se usa solo para verificar, no para construir |
| Carta del mentor (miembro AP-S) | **Falta** |
| Datos de portada (`proposal/team.json`) | **Faltan**: segundo estudiante, universidad, país, mentor y número AP-S |

## Puntos débiles

1. **Falta de medidas (criterio 3).** Todas las cifras de la propuesta son de modelo. El texto lo dice y presenta como primera tarea medir la tasa de CSI pasivo, el comportamiento del AGC y la visibilidad del rotor. Es lo que menos respaldo tiene, y depende del hardware de enero.
2. **La aplicación a drones es más ambiciosa que el reto.** El reto habla de detectar movimiento humano o la posición de objetos. Detectar el rotor de un dron es una apuesta más difícil, y su visibilidad no está medida. Si falla, quedan la persona y el ventilador como blancos, y la propuesta ya los incluye como plan B. El título y la apertura se centran en el dron. Eso puede sumar en creatividad o restar si el evaluador lo considera fuera de alcance.
3. **No se sabe cómo se puntúa la propuesta.** Solo se conocen los cuatro criterios, que parecen pensados para la entrega final. No se sabe si en la selección de semifinalistas pesan igual. Por eso la propuesta incluye tanto el diseño como el plan de medida.

## Lo que no está en la propuesta a propósito

El estudio del dron con Remote ID (`sim/rid_doa.py`) y el diagrama 3D de steering (`sim/beam_steering_3d.py`) se dejaron fuera por decisión del equipo. Están descritos en `continuidad/contexto.md`, sección 5.6.

## Siguiente paso posible

Una revisión línea por línea del texto contra estos criterios, con cambios concretos propuestos. No se aplica ninguno sin aprobación del equipo.
