# Requisitos: DR-ANT

Fuente: texto del reto 2027 IEEE AP-S Student Design Contest. Cada requisito tiene un criterio de aceptación comprobable.

## Reglas duras del reto

| ID | Requisito | Aceptación |
|---|---|---|
| R1 | El hardware construido por el equipo solo recibe | Los puertos de transmisión del SDR van desactivados y terminados. La tarjeta Wi-Fi y el ESP32-S3 solo escuchan. Se documenta y se muestra en el video |
| R2 | Fuentes ambientales COTS sin modificar (dos routers Wi-Fi en 5.5 GHz y una radio de 2.4 GHz) | Lista de modelos usados. En el simposio, solo fuentes certificadas para Japón |
| R3 | Dos modos, con cambio dinámico: sensing y comunicación | El cambio entre estados ya encontrados tarda ≤ 0.1 s y se ve en pantalla |
| R4 | Modo comunicación: haz principal al TX deseado y nulo (o desadaptación de polarización) sobre el interferente | Relación A/B: mejora mediana ≥ 12 dB frente a la antena congelada. Cuadros de video correctos con B activo ≥ 95% |
| R5 | Modo sensing: optimizar la antena para detectar o seguir cambios del entorno (una hélice, con personas y ventilador) | Metas de `spec/design.md`, sección 5: detección, falsas alarmas y dirección |
| R6 | Métricas en tiempo real con visualización sencilla | Panel con modo, patrón polar, SIR, tasa de paquetes y espectrograma |
| R7 | Montaje fácil de entender y de reproducir en un aula | Un estudiante ajeno al equipo reproduce el experimento B1 con la guía (prueba de usuario, tarea T7.3) |
| R8 | Teoría explicada para no ingenieros | Texto de 1 a 2 páginas, probado con lectores no técnicos |
| R9 | Instrucciones paso a paso (≤ 5 págs, PDF ≤ 5 MB) | Entregable final |
| R10 | Costo total de producción < US$1,500, software comercial incluido | BOM con precios y fuentes. Se declara el valor del equipo reutilizado |
| R11 | Propuesta de 4 páginas, Times New Roman 12 pt, con montaje y magnitudes medidas, descripción de la antena y BOM | PDF verificado contra el límite de páginas |
| R12 | Carta del mentor miembro IEEE AP-S, con número de membresía | Carta firmada |
| R13 | Entrega final: video ≤ 10 min, instrucciones ≤ 5 págs, reporte ≤ 5 págs (formato IEEE TAP, dos columnas) con simulación y medición | Entregables revisados |
| R14 | Equipo de 2 a 5 estudiantes, ≥ 50% de pregrado a fin de mayo de 2027. Ningún miembro en dos equipos | Lista del equipo verificada |

## Requisitos propios (para ganar en los cuatro criterios)

| ID | Requisito | Criterio que sirve | Aceptación |
|---|---|---|---|
| P1 | Una sola antena de un puerto hace los dos modos con reconfiguración eléctrica, sin partes móviles | Reconfigurabilidad | Medición de S11 y patrón en ≥ 6 estados de haz y ≥ 1 estado con nulo |
| P2 | Lazo cerrado que elige la configuración (búsqueda del nulo: 64 estados medidos, 4096 predichos, 40 comprobados), sin conocer la geometría | Creatividad, reconfigurabilidad | Encuentra el nulo en 10 de 10 reubicaciones; se informa el tiempo |
| P3 | El nulo sobre el iluminador mejora la sensibilidad del sensing frente a antena omni | Creatividad, calidad experimental | Experimento A/B con intervalo de confianza |
| P4 | Detección de la firma de un rotor con un banco controlado, con tasa de detección y falsas alarmas medidas | Creatividad, aplicación | Curva ROC frente a movimiento humano y ventilador. Si la prueba del 7 de febrero falla: hélice de carbono o de 10", y menos distancia |
| P5 | Modelo de simulación y medición comparados en el reporte | Calidad experimental | Figura de patrón simulado y medido por estado |
| P6 | Kit reproducible con piezas comerciales y una PCB publicada | Valor educativo | Archivos de fabricación en el repo, BOM con enlaces |
