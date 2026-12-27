# Contexto del proyecto DR-ANT (leer primero en cada sesión)

- Concurso: 2027 IEEE AP-S Student Design Contest, "Reconfigurable Receiving Antennas for ISAC". Proyecto independiente de SYNAPSE Studio.
- Usuario: Martin (habla español). Responder en español. Documentos internos en español, entregables al comité en inglés.
- Trabajo spec-first: `.kiro/specs/dr-ant/` (requirements, design, tasks). El plan vive en `tasks.md`.
- Fechas duras: propuesta 2026-12-31 (GMT-10), semifinalistas 2027-01-22, entrega final 2027-05-24, simposio 2027-06-20 a 25.
- Restricciones del reto: hardware propio solo receptor, COTS sin modificar como fuentes, costo total < US$1,500, equipo de 2 a 5 estudiantes (≥50% pregrado), mentor miembro IEEE AP-S.
- Idea base: ESPAR de 7 monopolos con terminaciones reactivas conmutables, ESP32-S3 (CSI/RSSI por MAC) y lazo cerrado. Aplicación: detección pasiva de drones sin enlace RF.
- Regla de honestidad: toda cifra de desempeño es objetivo hasta que haya medición. El modelo de `sim/` es de primer orden y optimista.
- Pendiente de datos del usuario: tamaño del equipo, mentor, licencias de simulación en su universidad.
- Repo remoto https://github.com/AlwaysFKC/DR-ANT (vacío). No subir sin confirmación del usuario.
