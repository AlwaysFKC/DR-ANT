# Plan de trabajo: DR-ANT

Convenciones: `[ ]` pendiente, `[x]` hecho. **Dueño** se completa cuando se conozca el equipo. **Puerta** = decisión go/no-go con criterio escrito. Cada tarea cierra con su entregable en el repo. Fechas ancladas a los plazos del reto. La semana 0 es la del 7 de diciembre de 2026 (confirmar).

## Línea de tiempo

| Etapa | Ventana | Resultado | Puerta |
|---|---|---|---|
| F0 Viabilidad | 7 a 18 dic 2026 | Se sabe si el rotor es detectable con ESP32-S3 | G0 |
| F1 Propuesta | 7 a 29 dic 2026 | PDF de 4 páginas, BOM y carta del mentor enviados | G1 |
| F2 Diseño y simulación de la antena | 25 ene a 28 feb 2027 | PCB lista para fabricar | G2 |
| F3 Construcción | 1 a 31 mar 2027 | Antena y electrónica montadas | |
| F4 Caracterización | 1 a 25 abr 2027 | Mediciones E1 a E3 | G3 |
| F5 Firmware y algoritmos | 1 feb a 30 abr 2027 (en paralelo) | Supervisor, lazo cerrado, procesamiento | |
| F6 Panel y experimentos de sistema | 15 mar a 10 may 2027 | E4 a E8 | G4 |
| F7 Material educativo | 15 abr a 15 may 2027 | Guía, teoría, kit | |
| F8 Entrega final | 10 a 24 may 2027 | Video, instrucciones, reporte | G5 |
| F9 Viaje y demostración | 1 a 25 jun 2027 | Equipo en Kioto | |

Antes del 22 de enero solo se gasta lo necesario para F0 y F1. El presupuesto de US$1,500 llega con la selección.

## F0. Viabilidad (la más urgente)

Objetivo: decidir con datos si la detección del rotor es la aplicación central o un extra.

- [ ] **T0.1** Montar el banco mínimo: 1 ESP32-S3 con conector u.FL y antena externa, 1 router, 1 portátil que genera tráfico a otro cliente. Firmware basado en un proyecto de CSI pasivo existente. Entregable: `firmware/csi-probe/` y registro de datos.
- [ ] **T0.2** Medir la tasa real de CSI en modo promiscuo con tráfico alto: tramas por segundo, jitter, pérdidas. Entregable: `docs/medidas/f0-tasa-csi.md` con histograma.
- [ ] **T0.3** Medir CSI con una persona caminando y con un rotor de banco (motor sin escobillas con hélice) a 1 y 2 m, a 3000, 4500 y 6000 rpm. Calcular la STFT. Entregable: espectrogramas y notebook `analysis/f0_rotor.ipynb`.
- [ ] **T0.4** Medir el efecto de una configuración no omni (una varilla parásita pasiva a 90°, solo para ver si el RSSI cambia). Opcional, solo si hay tiempo.
- [ ] **T0.5** Confirmar BLE en escaneo pasivo con una baliza y que no se transmite nada (revisar con un analizador o un segundo receptor).

**Puerta G0.** Criterio: ¿aparece una línea espectral a la frecuencia de paso de pala esperada (± 5%) con relación a ruido ≥ 6 dB a 1 m, repetible en 3 de 3 tomas?

- Sí: la aplicación central es el rotor y el peine armónico (P4 completo).
- No, pero se ve a 0.5 m o con el ventilador: se declara alcance reducido y blanco ventilador.
- No: P4 pasa a persona y ventilador. La narrativa de dron queda como motivación y trabajo futuro. La propuesta sigue siendo válida (el reto pide "movimiento humano o posición de objetos").

## F1. Propuesta (plazo 31 dic, entregar antes del 29)

- [ ] **T1.1** Lectura completa de las referencias clave (`docs/referencias.md`, columna "leído"). Hoy solo se han leído resúmenes.
- [ ] **T1.2** Cerrar el equipo (2 a 5 estudiantes, ≥ 50% de pregrado a fin de mayo de 2027) y reparto de roles.
- [ ] **T1.3** Mentor: identificar un miembro IEEE AP-S, pedir carta (número de membresía, aval del equipo, compromiso de adelantar costos). Es la tarea con más riesgo de retraso. Empezar ya.
- [ ] **T1.4** Redactar la propuesta en inglés, Times New Roman 12 pt, 4 páginas: (i) montaje y magnitudes medidas, (ii) antena, (iii) BOM. Plantilla en `proposal/`. Revisión interna y de un lector no técnico.
- [ ] **T1.5** Finalizar BOM con precios verificados y enlaces (`docs/bom.md`). Declarar el equipo reutilizado.
- [ ] **T1.6** Figuras de la propuesta: diagrama de bloques, patrón simulado (modelo), espectrograma de F0. Entregable: `proposal/figs/`.
- [ ] **T1.7** Enviar el paquete (PDF y carta). Guardar el acuse.

**Puerta G1.** El PDF cumple el límite de páginas y de fuente, las cifras tienen fuente o dicen "objetivo", y la carta está firmada.

## F2. Diseño y simulación de la antena

- [ ] **T2.1** Modelo de onda completa de la ESPAR (openEMS o el simulador de la universidad): monopolos sobre PCB finita, terminaciones ideales. Comparar con `sim/espar_model.py`. Entregable: `sim/openems/` y comparación.
- [ ] **T2.2** Optimizar radio, altura, diámetro del plano de tierra y juego de 4 reactancias. Objetivo: RL > 6 dB en 2.4 a 2.5 GHz y haz con nulo.
- [ ] **T2.3** Elegir conmutadores y componentes reactivos con datasheet (pérdida de inserción, aislamiento, parásitos del encapsulado). Reemplazar las terminaciones ideales por el modelo S2P del fabricante.
- [ ] **T2.4** Generar el libro de códigos: mejor configuración para cada par (dirección de haz, dirección de nulo) en pasos de 15°.
- [ ] **T2.5** Esquemático y PCB (KiCad): plano de tierra, líneas de control con filtrado, expansor GPIO, conectores. Revisión de reglas y de acoplamiento.
- [ ] **T2.6** Análisis de sensibilidad: ±5% en componentes, ±0.5 mm en altura, para estimar cuánto cae el nulo.

**Puerta G2.** Simulación de onda completa con RL > 6 dB en al menos 20 estados y nulo ≥ 15 dB en simulación. Si no, se recurre a la reserva: reducir el alcance a 6 haces sin nulos y mantener el nulo solo como objetivo.

## F3. Construcción

- [ ] **T3.1** Pedir la PCB (2 unidades más repuestos), varillas de latón, conectores, conmutadores y componentes. Registrar proveedores y plazos.
- [ ] **T3.2** Soldar y montar. Mástil impreso en 3D. Registro fotográfico.
- [ ] **T3.3** Prueba eléctrica: continuidad, lógica de control, cada estado conmuta (medir con NanoVNA).
- [ ] **T3.4** Montar el banco del rotor con protector y fuente de laboratorio.

## F4. Caracterización

- [ ] **T4.1** E1: S11 por estado (NanoVNA). Tabla de los estados útiles.
- [ ] **T4.2** E2: patrón de 6 haces y de nulos en una configuración de giratoria motorizada y antena de referencia. Procedimiento escrito.
- [ ] **T4.3** E3: comparar con la simulación y corregir el libro de códigos con datos medidos.
- [ ] **T4.4** Documentar incertidumbre (posición, reflexiones del laboratorio, resolución del RSSI).

**Puerta G3.** Hay al menos 6 haces utilizables y 1 nulo ≥ 10 dB medido. Si no, segunda iteración de PCB (reservada en el BOM) con ajustes de F2.

## F5. Firmware y algoritmos

- [ ] **T5.1** Captura: promiscuo + CSI + RSSI por MAC, BLE pasivo, filtro por MAC objetivo e interferente. Prueba de que no se transmite (R1).
- [ ] **T5.2** Control de la antena: API por USB, cambio de estado atómico, tabla de estados.
- [ ] **T5.3** Lazo cerrado de comunicación (sección 5.2 del diseño) con simulador de tramas para pruebas sin hardware.
- [ ] **T5.4** Sensing: mapa angular, nulo sobre el iluminador, STFT y detector de peine armónico.
- [ ] **T5.5** Supervisor de modos y división de tiempo.
- [ ] **T5.6** Pruebas: unitarias del procesamiento (con señales sintéticas) y propiedades (p. ej. el detector no dispara con ruido blanco más allá de la Pfa fijada).

## F6. Panel y experimentos de sistema

- [ ] **T6.1** Panel en tiempo real (Python): modo, polar en vivo, J, tasa de tramas, mapa de actividad, espectrograma.
- [ ] **T6.2** E4: comunicación con interferente en 10 posiciones, con y sin adaptación. Intervalos de confianza.
- [ ] **T6.3** E5: A/B del nulo sobre el iluminador.
- [ ] **T6.4** E6: detección del rotor y ROC frente a persona y ventilador (según G0).
- [ ] **T6.5** E7: tiempo de convergencia en reubicaciones.
- [ ] **T6.6** Ensayo del montaje portátil: tiempo de instalación < 30 min, todo en dos maletas.

**Puerta G4.** E4 y E7 cumplen. E5 y E6 se reportan tal como salgan, positivas o negativas.

## F7. Material educativo

- [ ] **T7.1** Teoría para no ingenieros: qué es una antena, haz, nulo, eco, Doppler, con analogías y figuras (1 a 2 páginas).
- [ ] **T7.2** Guía paso a paso (≤ 5 páginas, ≤ 5 MB): lista de partes con enlaces, soldadura, firmware, calibración, experimentos B1 a B3.
- [ ] **T7.3** Prueba de usuario: un estudiante ajeno al equipo sigue la guía. Anotar fallos y corregir.

## F8. Entrega final (24 de mayo de 2027)

- [ ] **T8.1** Reporte de 5 páginas en formato IEEE TAP (dos columnas) con capacidades, teoría simple, partes y costos, fotos, simulación y medición, biografías (≤ 100 palabras).
- [ ] **T8.2** Video de ≤ 10 min: concepto, construcción, demostración en vivo de los dos modos y resultados.
- [ ] **T8.3** Guía en PDF y verificación de tamaño.
- [ ] **T8.4** Entrega según las instrucciones que publique el concurso.

**Puerta G5.** Revisión cruzada contra `requirements.md` (R1 a R14, P1 a P6).

## F9. Viaje y demostración

- [ ] **T9.1** Visa y cartas de confirmación (requisitos del estipendio). Una de las dos personas debe ser de pregrado.
- [ ] **T9.2** Envío del equipo y repuestos. Sin baterías de litio sueltas. Consultar aduana por la antena y el rotor.
- [ ] **T9.3** Fuentes de señal certificadas para Japón (routers adquiridos allá o celulares en hotspot).
- [ ] **T9.4** Plan B de la demostración: video de respaldo y datos grabados.

## Acciones humanas (no se pueden automatizar)

- Conseguir mentor IEEE AP-S y su carta.
- Completar la lista del equipo y verificar elegibilidad.
- Comprar piezas de F0 y de F3.
- Presentar la propuesta en el portal del concurso.
- Preguntas al comité (diseño, sección 9).
- Visa y logística del viaje.
