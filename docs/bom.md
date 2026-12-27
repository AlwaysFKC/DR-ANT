# Lista de materiales (borrador)

**Los precios son estimaciones sin verificar.** Se cotizan con enlaces en T1.5. Moneda: USD. El tope del reto es US$1,500 de costo total de producción. Cada fila indica la etapa donde se necesita.

| Ítem | Cant. | Unit. | Total | Etapa | Nota |
|---|---|---|---|---|---|
| ESP32-S3 con módulo con conector u.FL | 3 | 12 | 36 | F0 | Receptor, repuesto, pruebas |
| Pigtails u.FL a SMA, conectores SMA | 6 | 4 | 24 | F0, F3 | |
| Antena de referencia 2.4 GHz (monopolo o dipolo) | 2 | 8 | 16 | F0, F4 | Caso base y fuente de referencia |
| PCB de la antena (FR4, plano de tierra y control), pedido de 5 unidades con envío | 2 pedidos | 55 | 110 | F3 | Segunda iteración prevista |
| Varillas de latón para los 7 monopolos | 1 lote | 10 | 10 | F3 | |
| Conmutadores RF SP4T (familias a evaluar en T2.3) | 18 | 3 | 54 | F3 | 6 por antena, 3 antenas o repuestos |
| Componentes reactivos de alto Q 0402 y 0603 (lotes) | 1 | 25 | 25 | F3 | |
| Expansor GPIO, reguladores, conectores | 1 lote | 20 | 20 | F3 | |
| NanoVNA (versión comercial común) con cables y kit de calibración | 1 | 90 | 90 | F3 | Solo caracterización. No viaja |
| Atenuadores, adaptadores, cables coaxiales | 1 lote | 40 | 40 | F4 | |
| Giratoria motorizada (motor paso a paso, controlador, estructura impresa) | 1 | 60 | 60 | F4 | |
| Routers Wi-Fi comerciales | 3 | 30 | 90 | F0, F6 | En Japón se usan fuentes certificadas |
| Balizas BLE comerciales | 3 | 12 | 36 | F6 | |
| Motor sin escobillas, controlador, hélice, protector | 1 | 45 | 45 | F0, F6 | Blanco del rotor |
| Fuente de laboratorio ajustable | 1 | 60 | 60 | F6 | |
| Ventilador de escritorio como blanco secundario | 1 | 15 | 15 | F6 | |
| Mástil, soportes y cajas (impresión 3D, material) | 1 lote | 40 | 40 | F3 | |
| Maletas rígidas y protecciones para el envío | 2 | 40 | 80 | F9 | |
| Material del kit educativo y pruebas de usuario | 1 lote | 30 | 30 | F7 | |
| **Subtotal** | | | **881** | | |
| Contingencia 20% | | | 176 | | Reemplazos, envíos, tarifas |
| **Total estimado** | | | **~1,057** | | Margen de ~US$440 bajo el tope |

## Fuera del BOM, declarado como reutilizado

| Ítem | Valor de mercado declarado | Nota |
|---|---|---|
| Portátil de análisis | por declarar | Se pregunta al comité si cuenta |
| Placa u-blox C099-F9P | por declarar | No se usa: el ZED-F9P no recibe a 2.4 GHz y su módulo Wi-Fi trae firmware cerrado (comandos AT) |
| Impresora 3D | por declarar | |

## Qué no se compra todavía

- SDR, convertidores o analizadores de espectro: solo si G0 lo exige.
- Segunda PCB: se decide tras F4.
