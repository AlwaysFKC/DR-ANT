# Lista de materiales

Coincide con la Tabla II de la propuesta. Tope del reto: US$1,500 de costo total de producción, incluido el software comercial (usamos solo software gratuito). Columna "fuente": de dónde sale el precio el 2026-12-27; "estimado" = sin cotización todavía.

| Ítem | Cant. | Total USD | Fuente del precio | Etapa |
|---|---|---|---|---|
| ESP32-S3-DevKitC-1U (u.FL) | 3 | 51 | US$15 a 16.74 por unidad (trustedparts, xonelec). Mouser la marca "fin de vida programado": comprar pronto o usar otra placa S3 con u.FL | F0, F3 |
| SP4T BGSA143GL10, L y C 0402 (Murata LQW/GJM o similar), 2 expansores de E/S | 24 conm. | 60 | estimado | F3 |
| PCB de la antena con ensamblaje (servicio PCBA), 2 iteraciones, envío | 2 | 300 | estimado. JLCPCB publica unos US$140 por placa en prototipos de 2 unidades de un diseño más complejo | F3 |
| Varillas de latón Ø2 mm, tira para el faldón, SMA, pigtails u.FL | lote | 50 | estimado | F3 |
| VNA hasta 6.3 GHz (clase LiteVNA-64), kit de calibración, cables, atenuadores | 1 | 280 | LiteVNA-64 entre US$150 (Alibaba) y 360 (Amazon). **El NanoVNA-H4 no sirve: llega a 1.5 GHz** | F4 |
| Giratoria: motor paso a paso, controlador, piezas impresas | 1 | 40 | estimado | F4 |
| Fuentes COTS: 2 routers aquí, 2 comprados en Japón, 3 balizas BLE | | 165 | estimado | F0, F6, F9 |
| Banco del rotor: motor sin escobillas, ESC, probador de servo, hélices de carbono y de plástico de 10", protector, fuente de 12 V | 1 | 110 | estimado | F0, F6 |
| Mástil, trípodes, ventilador; maletas | | 120 | estimado | F6, F9 |
| Repuestos del kit educativo y guías impresas | | 40 | estimado | F7 |
| Contingencia (~12%) | | 150 | | |
| **Total** | | **1,366** | | |

## Qué ahorra o encarece

- Si la universidad presta un VNA que cubra 2.4 GHz, se ahorran unos US$230. El VNA solo se usa para verificar: la medición de patrón se hace con RSSI y una baliza como fuente.
- El hardware ya poseído (portátil, impresora 3D) se declara aparte con su valor de mercado y se pregunta al comité si cuenta.
- La placa u-blox C099-F9P no se usa: el ZED-F9P no recibe 2.4 GHz y su módulo Wi-Fi viene con firmware AT.

## Compras de F0 (antes del 22 de enero, con dinero propio, ~US$70)

1 ESP32-S3-DevKitC-1U, 1 motor sin escobillas con ESC y probador de servo, 1 juego de hélices de carbono de 10" y 1 de plástico. El router y el portátil ya los tienen.
