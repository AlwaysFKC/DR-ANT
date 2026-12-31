# Placa de la antena, rev. A (KiCad 10)

**Reemplazada por la rev. B1 (`../pcb_revB1`).**

**Diseño preliminar: trazado completo, no fabricado y sin validar a 5.5 GHz.** ERC: 0 avisos. DRC con comparación contra el esquema: 0 avisos y 0 conexiones pendientes (30 dic 2026). Eso revisa conexiones y distancias, no el comportamiento a 5.5 GHz.

| Archivo | Contenido |
|---|---|
| `DR-ANT_antenna.kicad_pro`, `.kicad_sch`, `.kicad_pcb` | Proyecto de KiCad. Se abre el `.kicad_pro` |
| `DR-ANT_antenna_esquema.pdf` | Esquema en PDF |
| `vista_arriba.png`, `vista_abajo.png` | Vistas |
| `netlist.py` | Componentes y conexiones: única fuente del esquema y de la placa |
| `genera_esquema.py`, `genera_placa.py`, `trazador.c` | Generan todo |

## Diseño

- Disco de 53.9 mm, dos capas, 0.8 mm. Arriba, tierra casi continua (con tramos cortos de pista) y holgura de 1.5 mm de radio en cada varilla. Abajo, componentes. Borde sin máscara para soldar el faldón.
- Seis BGSA143GL10, cada uno con su pin común a 1 mm de la varilla. RF1 = corto, RF2 = 2.2 nH, RF3 = 1.0 pF, RF4 sin uso; con control 100 quedan los cuatro apagados.
- **Tensiones.** El interruptor admite como máximo 2.85 V en sus pines de control y siempre menos que su alimentación. Por eso va a 3.3 V y los registros a 2.5 V (AP2127K-2.5).
- Tres registros 74LVC595A en cadena: tres señales del ESP32-S3 (`SCK`, `DAT`, `LAT`) mueven los seis interruptores.

**Orden de los bits.** El registro *r* (0, 1, 2) mueve las varillas 2*r*+1 y 2*r*+2. Salidas B, C y D: CTL0, CTL1 y CTL2 de la primera; F, G y H: las de la segunda; A y E, libres. Se envían 24 bits y el primero termina en la salida H del tercer registro. El firmware actual usa otro orden (v0.2) y hay que cambiarlo en `ant_ctrl.c` y `dr_ant/antenna.py`.

## Antes de pedirla

1. Incluir en la simulación de onda completa a 5.5 GHz las pistas entre interruptor y cargas (cerca de 1 mm cada una) y las vías a tierra. El modelo actual no las tiene. Estimación preliminar, sin onda completa: cerca de 1.2 nH por carga, con lo que el condensador de 1.0 pF deja de ser capacitivo (de −29 a unos +12 Ω). **Las cargas de la rev. A no son definitivas:** hay que acortar esos caminos, poner más vías y recalcular L y C.
2. Medir un interruptor suelto.
3. Confirmar en las hojas de datos del registro y del regulador la tolerancia a 3.3 V en las entradas y el orden de pines: esas dos no se revisaron en esta auditoría. La del interruptor sí (rev. 2.2).
4. Comparar la huella del SMA con el conector que se compre.
5. Pedir precio: pista y separación mínimas de 0.15 y 0.127 mm, vía de 0.5/0.25 mm.

## Pendiente para la rev. B

Resultado de una revisión con cinco lectores (30 dic 2026). No fijar L y C hasta la onda completa: el resultado depende mucho de inductancias y capacitancias que nadie ha medido.

**Comprobado en el archivo**

- C20 y C21 están intercambiados: C20 (entrada del regulador) quedó junto a la salida y C21 (salida), junto a la entrada.
- Base de cada varilla: la tierra empieza a 1.50 mm del eje arriba y a 0.90 mm abajo. En openEMS la tierra es continua: hay que igualar el modelo y la placa.
- Borde: el cobre termina a 0.5 mm del filo; falta cobre para soldar bien el faldón.
- Agujero de 1.0 mm para varilla de 0.9 mm: puede inclinarse unos 7°. Hace falta una guía o un agujero más justo.
- La tierra de abajo queda en 26 trozos, unidos solo por vías.

**Sugerido, sin comprobar**

- J2 horizontal apunta al faldón: usar la versión vertical y rotularla en su cara.
- Definir cómo se une la varilla central al pin del SMA.
- Confirmar la referencia de la bobina: `LQW15AN2N2` no apareció en la lista de Murata consultada.
- Resistencias de 1 kΩ en las líneas de control y 100 Ω en cada alimentación de interruptor; filtro en J2; agujeros de fijación, puntos de prueba y cupón de calibración.
- Alejar las vías de las patas U10.2 y C21.2.

## Repetir

```powershell
$k='C:\Program Files\KiCad\10.0\bin'
zig cc -O2 -shared -o trazador.dll trazador.c      # zig viene en el paquete ziglang
& "$k\python.exe" genera_placa.py                  # cerca de 40 s
& "$k\python.exe" genera_esquema.py
& "$k\kicad-cli.exe" sch erc --severity-all DR-ANT_antenna.kicad_sch
& "$k\kicad-cli.exe" pcb drc --schematic-parity --severity-all DR-ANT_antenna.kicad_pcb
& "$k\kicad-cli.exe" pcb export gerbers -o gerbers\ DR-ANT_antenna.kicad_pcb
```
