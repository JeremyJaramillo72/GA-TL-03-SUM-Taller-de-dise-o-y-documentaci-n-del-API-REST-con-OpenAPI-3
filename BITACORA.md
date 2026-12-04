# Bitácora del equipo

Proyecto: **Bolsa de Empleos para Graduados UTEQ — Sistema Distribuido (PFC)**
Asignatura: Aplicaciones Distribuidas (ISR-701) — SPA 2026-2027

| Integrante | Rol |
| :--- | :--- |
| Luis Jeremy Jaramillo Acosta | Arquitecto |
| Kenny Isaías España Vera | Líder de Desarrollo |
| Heiner Ariel Zambrano Ronquillo | Responsable de Calidad |
| Luis Alberto Paca Pilataza | Responsable de Documentación |

---

## Sesión 1 — 17/11/2026

- **Hora:** 22:15 – 00:05 (aprox.)
- **Modalidad:** Virtual — Discord / WhatsApp
- **Presentes:** Luis Jeremy Jaramillo Acosta, Kenny Isaías España Vera, Heiner Ariel Zambrano Ronquillo, Luis Paca

### Temas tratados
1. Creación del repositorio público en GitHub y de la estructura base de carpetas (`src/`, `docs/`, `docs/adr/`, `docs/diagramas/`, `evidencias/`, `proto/`).
2. Búsqueda de referencias para trabajos relacionados (sistemas de recomendación de empleo), microservicios/comunicación y decisiones de arquitectura.
3. Elección del estilo de arquitectura del sistema.
4. Elección del mecanismo de comunicación entre servicios.
5. Primer contrato gRPC y primer servicio del esqueleto.
6. Creación del tablero en GitHub Projects y de los primeros issues (#1 a #4).

### Decisiones tomadas
| # | Decisión | Responsable | Evidencia |
| :--- | :--- | :--- | :--- |
| D1 | Usar **microservicios orientados a dominio** (Perfiles, Ofertas y Validación, Postulaciones, Ingesta Externa, Notificaciones) detrás de un API Gateway, en lugar de un monolito o SOA con ESB. | Jeremy (Arquitecto) | `docs/adr/ADR-001-estilo-arquitectura.md` — issue #1 |
| D2 | Usar **gRPC (HTTP/2 + Protocol Buffers)** para la comunicación síncrona interna, **REST/JSON** solo hacia el cliente web y **mensajería AMQP** para notificaciones e ingesta de ofertas externas. | Kenny (Líder de Desarrollo) | `docs/adr/ADR-002-mecanismo-comunicacion.md` — issue #4 |
| D3 | Primer contrato: `PerfilService.VerificarElegibilidad`, que el servicio de postulaciones consultará antes de registrar una postulación. | Luis Paca | `proto/bolsa_uteq.proto` — issue #2 |
| D4 | El esqueleto se implementa en **Python** con `grpcio`; los datos del padrón van en memoria (solo para la demo de E1). | Heiner | `src/servicio_perfiles/servidor_perfiles.py`, `requirements.txt` — issue #3 |
| D5 | Las referencias se guardan en `docs/referencias.bib` (formato biblatex), según la estructura mínima exigida. | Kenny | issue #5 |

### Problemas resueltos
- `referencias.bib` se había creado en la raíz del repositorio; se movió a `docs/` para cumplir la estructura pedida (commit `6bb3142`).
- Los primeros commits se subieron antes de abrir los issues en GitHub; se vincularon manualmente los hashes en cada issue para conservar la trazabilidad.
  
### Pendientes para la próxima sesión
- [ ] Implementar `servicio_postulaciones` como cliente gRPC del servicio de perfiles.
- [ ] Coordinar la entrevista con un responsable real del dominio (UTEQ) y preparar el acta.
- [ ] Elaborar los diagramas C4 (nivel 1 y 2) en draw.io.
- [ ] Completar el README con las instrucciones de ejecución y de compilación.
- [ ] Crear los issues restantes de E1 y E2 en el tablero.

---

## Sesión 2 — 18/11/2026

- **Hora:** 19:15 – 22:30 (aprox.)
- **Modalidad:** Virtual — Discord (sala de estudio 3) / WhatsApp y Excalidraw
- **Presentes:** Luis Jeremy Jaramillo Acosta, Kenny Isaías España Vera, Heiner Ariel Zambrano Ronquillo, Luis Alberto Paca Pilataza

### Temas tratados
1. Sesión colaborativa de bosquejo arquitectónico inicial en Excalidraw (captura a las `19:20` en `evidencias/sesion_diseno_01.jpeg`), debatiendo base de datos única vs. base de datos por servicio, uso de `gRPC` y cifrado `TLS`.
2. Configuración de permisos de escritura en el tablero público de GitHub Projects para todos los colaboradores.
3. Planificación de tareas restantes de E1 y creación de los primeros issues de E2 con etiquetas y responsables (#6, #7, #8 y #10).
4. Inicio del diagrama de contexto C4 Nivel 1 en `draw.io` (issue #8).
5. Creación de la plantilla base compilable del informe técnico en `docs/main.tex` vinculada a `docs/referencias.bib` (issue #10).
6. Revisión del avance del cliente gRPC (`servicio_postulaciones`) y coordinación del levantamiento real de información.

### Decisiones tomadas
| # | Decisión | Responsable | Evidencia |
| :--- | :--- | :--- | :--- |
| D6 | Habilitar permisos de escritura (*Write*) en el tablero público de GitHub Projects para todo el equipo y clasificar los issues con etiquetas (`E1`, `[E2]`). | Jeremy (Arquitecto) | Tablero `TA-PFC-E1 - Bolsa de Empleos UTEQ` — issues #6, #7, #8, #10 |
| D7 | Estandarizar el flujo de trabajo creando siempre el issue antes del `commit` para incluir `(Refs #N)` o `(Closes #N)` en el mensaje y automatizar la trazabilidad. | Todo el equipo | Issue #10 |
| D8 | Estructurar el informe técnico principal en `docs/main.tex` con `biblatex` (estilo IEEE) enlazado a `docs/referencias.bib`, incluyendo portada oficial, roles y cronograma E1–E4. | Luis Paca | `docs/main.tex` — issue #10 |
| D9 | Planificar en el tablero las tareas base de Docker y pruebas de integración para la Entrega 2 (E2) en estado `Todo`. | Jeremy y Heiner | Issues #6 y #7 |

### Problemas resueltos
- Los colaboradores no visualizaban el tablero `TA-PFC-E1 - Bolsa de Empleos UTEQ` en el selector *Projects* al abrir un issue; se habilitaron los permisos en el tablero y se enlazó el proyecto al repositorio, logrando vincular correctamente el issue #10.
- Se verificó el remoto configurado en Git (`git remote -v`) para evitar confusión entre el repositorio de `PE-U1` (`Heiner-ZZZ`) y el repositorio del proyecto `TA-PFC-E1` (`JeremyJaramillo72`).

### Pendientes para la próxima sesión
- [ ] Completar y exportar el diagrama C4 Nivel 1 (issue #8) y elaborar el diagrama C4 Nivel 2 (Contenedores).
- [ ] Implementar `servicio_postulaciones` (cliente gRPC) y obtener las 3 capturas de ejecución con usuario, equipo y fecha/hora visibles.
- [ ] Recolectar y subir la evidencia de levantamiento real (acta firmada de entrevista o resultados de encuesta a >= 15 personas) en `evidencias/`.
- [ ] Realizar la sesión de bosquejo arquitectónico en equipo y subir las 2 fotografías en `evidencias/`.
- [ ] Crear los issues pendientes de E2 en el tablero para Kenny y Luis Paca.

---

## Sesión 3 — 19/11/2026

- **Hora:** 09:30 – 11:30 (aprox.)
- **Modalidad:** Virtual — Discord / WhatsApp
- **Presentes:** Luis Jeremy Jaramillo Acosta, Kenny Isaías España Vera, Heiner Ariel Zambrano Ronquillo, Luis Alberto Paca Pilataza

### Temas tratados
1. Integración en `docs/main.tex` de la vista de contexto C4 Nivel 1 (`docs/figuras/c4-nivel1-contexto.png`), el modelo híbrido de comunicación (ADR-002) y el análisis CAP/PACELC.
2. Síntesis formal de `ADR-001` y `ADR-002` y documentación del contrato `proto/bolsa_uteq.proto` junto con las 3 capturas reales del esqueleto gRPC.
3. Compilación verificada de `docs/main.pdf` con `pdflatex` + `biber` (estilo IEEE).
4. Coordinación de entregables del Día 3 (C4 Nivel 2, manejo de fallos/duplicados gRPC y pruebas automatizadas con medición de latencia).

### Decisiones tomadas
| # | Decisión | Responsable | Evidencia |
| :--- | :--- | :--- | :--- |
| D10 | Consolidar las secciones de arquitectura (C4-N1, comunicación, CAP/PACELC, ADR) y el esqueleto funcional con sus evidencias dentro de `docs/main.tex`, compilando `docs/main.pdf` para validación continua. | Luis Paca | `docs/main.tex`, `docs/main.pdf` — issue #16 |
| D11 | Mantener consistencia fuerte (`CP / PC-EC`) para Perfiles y Postulaciones y consistencia eventual (`AP / PA-EL`) para Catálogo de Ofertas/Scraping y Notificaciones. | Todo el equipo | `docs/main.tex` (Tabla 3) — issue #16 |
| D12 | Avanzar en paralelo el Día 3 con C4 Nivel 2 (Jeremy), manejo de fallos gRPC y control de duplicados (Kenny) y suite de pruebas automatizadas con medición de latencia (Heiner). | Todo el equipo | Tablero `TA-PFC-E1 - Bolsa de Empleos UTEQ` |

### Problemas resueltos
- Al compilar `docs/main.tex` con `pdflatex` + `babel-spanish`, `\,\%` dentro del modo matemático en `RNF-02` generaba errores `Incompatible glue units` y la columna `ISO/IEC 25010` provocaba un desbordamiento en la Tabla 1; se movió `\,\%` fuera del modo matemático y se fijó ancho explícito (`p{3.6cm}`), logrando 0 errores y 9/9 citas IEEE resueltas.

### Pendientes para la próxima sesión
- [ ] Integrar el diagrama C4 Nivel 2 (Contenedores) y los resultados de pruebas unitarias y de latencia en `docs/main.tex`.
- [ ] Completar el levantamiento real de información (encuesta o entrevista UTEQ) y subir la evidencia correspondiente en `evidencias/`.
- [ ] Realizar la sesión de bosquejo colaborativo y cargar las 2 fotografías del bosquejo en `evidencias/`.

---

## Sesión 4 — 19/11/2026

- **Hora:** 19:45 – 20:35
- **Modalidad:** Trabajo técnico en repositorio local y seguimiento en GitHub Projects
- **Presentes:** Heiner Ariel Zambrano Ronquillo

### Temas tratados
1. Auditoría de avance del repositorio `origin/main` frente a los requisitos de `TA-PFC-E1` tras el cierre de los issues `#14`, `#15` (capturas gRPC subidas a las `00:41`, commit `e7b9a68`) y `#16`.
2. Apertura del Issue `#17` en estado `In Progress` para ampliar la validación de resiliencia/carga gRPC e integrar las secciones arquitectónicas pendientes de E1.
3. Implementación de pruebas de carga concurrente (`50` clientes simultáneos frente a `RNF-01`), tolerancia a fallos (`UNAVAILABLE` y `DEADLINE_EXCEEDED`) y entradas borde en `tests/test_integracion_perfiles_grpc.py`.
4. Ejecución y captura verificada de la suite completa (`14/14` pruebas `OK`) en `evidencias/captura_pruebas_unitarias.png`.

### Decisiones tomadas
| # | Decisión | Responsable | Evidencia |
| :--- | :--- | :--- | :--- |
| D13 | Ampliar el módulo existente `tests/test_integracion_perfiles_grpc.py` (sin duplicar archivos de prueba) para validar `RNF-01` bajo 50 clientes concurrentes (`p95 = 227.031 ms <= 300 ms`), tolerancia a fallos (`UNAVAILABLE` en servidor y cliente, `DEADLINE_EXCEEDED` a `100 ms`) y entradas vacías. | Heiner | `tests/test_integracion_perfiles_grpc.py`, `evidencias/captura_pruebas_unitarias.png` — commit `c47aae1`, issue #17 |
| D14 | Unificar por completo los identificadores sintéticos (`0000000001`–`0000000003`) en `src/servicio_perfiles/servidor_perfiles.py` para garantizar consistencia con `cliente_postulaciones.py` y las pruebas automatizadas sin usar numeración similar a cédulas reales. | Heiner | `src/servicio_perfiles/servidor_perfiles.py` — commit `c47aae1`, issue #17 |

### Problemas resueltos
- Al ejecutar `unittest` sobre `origin/main`, `test_consulta_graduado_habilitado` fallaba con `KeyError: '0000000001'` debido a que en `src/servicio_perfiles/servidor_perfiles.py` aún quedaba `"1207458912"`; se corrigió a `"0000000001"` y pasaron los `14/14` casos (`OK` en `2.890 s`).
- Se ajustó el servidor local de pruebas con `max_workers=50` y una llamada previa de calentamiento (*warm-up*) para medir de forma estable la latencia concurrente sin sesgo de inicialización en frío del *thread pool*.

### Pendientes para la próxima sesión
- [ ] Completar la segunda parte del issue `#17`: integrar C4 Nivel 2, *Justificación de la arquitectura distribuida*, *Trabajos relacionados* y métricas reales de pruebas en `docs/main.tex`, además de corregir el formato y añadir la guía de compilación LaTeX en `README.md`.
- [ ] Coordinar con el equipo las evidencias y secciones restantes de E1 (levantamiento real, 2 fotografías con bosquejo de arquitectura, análisis de riesgos con `FORM-AC-01`, declaración de uso de IA, tabla de aportes, compilación final de `docs/main.pdf` y video).

---

## Sesión 5 — 19/11/2026

- **Hora:** 22:20 – 23:45 (captura de evidencia a las `23:38`, 1 h 14 min de sesión activa)
- **Modalidad:** Virtual — Discord (videollamada en sala de estudio 3) y pizarra compartida Excalidraw
- **Presentes:** Luis Jeremy Jaramillo Acosta, Kenny Isaías España Vera, Heiner Ariel Zambrano Ronquillo, Luis Alberto Paca Pilataza

### Temas tratados
1. Sesión colaborativa de refinamiento del bosquejo arquitectónico hacia el Diagrama C4 Nivel 2 (Contenedores) en Excalidraw (`evidencias/sesion_diseno_02.jpeg`, `19/11/2026 23:38`).
2. Delimitación del límite del sistema distribuido (`Bolsa de Empleo UTEQ`), definiendo `App Web (SPA)` → `HTTPS/TLS` → `API Gateway (REST/Enrutamiento/RBAC)`.
3. Definición de los contenedores de microservicios (`Servicio Perfiles`, `Servicios Postulaciones` en `Python/gRPC` y `Servicios Ofertas Scraping`), cada uno con su almacén `PostgreSQL` aislado (`DB Perfiles`, `DB Postulación`, `DB Ofertas`).
4. Integración del `Broker AMQP (RabbitMQ)` conectado hacia `Servicios Notificaciones (Consumidor Asíncrono)` y enlaces con los tres sistemas externos (`Padrón / Identidad UTEQ`, `Servicio de Correo SMTP` y `Portales Externos`).

### Decisiones tomadas
| # | Decisión | Responsable | Evidencia |
| :--- | :--- | :--- | :--- |
| D14b | Aprobar en equipo el bosquejo refinado de contenedores C4 Nivel 2 con bases `PostgreSQL` por dominio, `gRPC/TLS` interno y mensajería asíncrona `RabbitMQ/AMQP`, consolidando las dos fotografías de diseño colaborativo para el repositorio. | Todo el equipo | `evidencias/sesion_diseno_01.jpeg` (`18/11 19:20`), `evidencias/sesion_diseno_02.jpeg` (`19/11 23:38`) — issue #19, commit `0948b75` |

### Problemas resueltos
- Se resolvieron en vivo las dudas planteadas en el bosquejo del `18/11` (base de datos aislada por microservicio en lugar de BD única, separación del `API Gateway`, uso de `gRPC` interno y cifrado `TLS`), alineando el diseño antes de su exportación definitiva en `draw.io`.

### Pendientes para la próxima sesión
- [ ] Subir ambas fotografías de sesiones de diseño a `evidencias/` (issue #19) e integrar el Diagrama C4 Nivel 2 en `docs/main.tex`.

---

## Sesión 6 — 20/11/2026

- **Hora:** 16:00 – 16:20
- **Modalidad:** Trabajo técnico en repositorio local y verificación QA sobre `origin/main`
- **Presentes:** Heiner Ariel Zambrano Ronquillo

### Temas tratados
1. Revisión de los últimos avances del equipo en `origin/main`: robustecimiento gRPC con `INVALID_ARGUMENT`, formato `GRAD-TEST-NNN` e idempotencia `RNF-05` (commit `fcd9b07`, issue `#18`) y carga de fotografías de sesiones de diseño con bosquejo C4 (commit `0948b75`, issue `#19`).
2. Redacción en `docs/main.tex` de *Trabajos relacionados* (4 estudios del `.bib`), *Justificación de la arquitectura distribuida* (monolito vs. microservicios frente a `RNF-01`–`RNF-06`), integración del *Diagrama de Contenedores C4 Nivel 2* (`docs/figuras/c4-nivel2-contenedores.png`) y subsección de resultados medidos de la suite `unittest` (`evidencias/captura_pruebas_unitarias.png`).
3. Auditoría de los 11 DOIs de `docs/referencias.bib` contra Crossref y prueba de compilación limpia de `docs/main.tex` (`pdflatex -> biber -> pdflatex -> pdflatex`) sin generar aún el `docs/main.pdf` definitivo.
4. Corrección del formato en `README.md` e incorporación de la guía de compilación LaTeX para cierre del issue `#17`.

### Decisiones tomadas
| # | Decisión | Responsable | Evidencia |
| :--- | :--- | :--- | :--- |
| D15 | Integrar en `docs/main.tex` la vista de contenedores C4 Nivel 2, la justificación distribuida, los cuatro trabajos relacionados y los resultados reales de `unittest`, manteniendo coherencia directa con `ADR-001/002`, la Tabla de comunicación y `CAP/PACELC`. | Heiner | `docs/main.tex` — issue #17 |
| D16 | Corregir el bloque de código sin cerrar en `README.md` y documentar la secuencia exacta `pdflatex -> biber -> pdflatex -> pdflatex` con dependencias, dejando la generación y subida final de `docs/main.pdf` para cuando el equipo cierre todas las secciones pendientes. | Heiner | `README.md` — issue #17 |

### Problemas resueltos
- En `README.md`, el bloque ` ```text ` de la estructura de carpetas no tenía cierre y rompía la visualización de toda la guía de ejecución del esqueleto; se corrigió el cierre y se añadió la sección de compilación LaTeX.
- Durante la compilación de prueba en carpeta temporal se detectaron desbordamientos horizontales (`Overfull \hbox`) en expresiones `\texttt{...}` largas de C4-N2 y justificación; se ajustó el formato y separación silábica logrando `0` errores y `11/11` citas IEEE verificadas por Crossref.

### Pendientes para la próxima sesión
- [ ] Completar las secciones restantes de `docs/main.tex`: *Resumen ejecutivo*, *Objetivos*, *Análisis de riesgos técnicos* (con `FORM-AC-01`), *Tabla de aportes individuales* y *Declaración de uso de IA*.
- [ ] Incorporar la evidencia de levantamiento real de información (entrevista o encuesta UTEQ) en `evidencias/` y vincularla con los requisitos del informe.
- [ ] Grabar y enlazar en `README.md` el video de presentación (5–7 min), compilar el `docs/main.pdf` definitivo y preparar el PDF de una sola página para el SGA.

---

## Sesión 7 — 20/11/2026

- **Hora:** 20:45 – 23:45 (aprox., ~3 horas de trabajo técnico y documentación)
- **Modalidad:** Trabajo técnico en repositorio local y seguimiento en GitHub Projects
- **Presentes:** Luis Alberto Paca Pilataza

### Temas tratados
1. Sincronización del repositorio local con `origin/main` (commit `fb5933f`), apertura y vinculación del **Issue `#23`** en el tablero público `TA-PFC-E1 - Bolsa de Empleos UTEQ`.
2. Corrección de la portada oficial de `docs/main.tex`: actualización del nombre oficial de la facultad (`Facultad de Ciencias de la Computación`), verificación del código unificado de la asignatura (`ISR-701` coincidente con `README.md` y `BITACORA.md`) y establecimiento de la fecha exacta de entrega (`29 de noviembre de 2026`).
3. Elaboración completa de la **Sección 3 (`Objetivos`)** en `docs/main.tex`: redacción del objetivo general del sistema distribuido y estructuración de cuatro objetivos específicos medibles (`OE-01` a `OE-04`) con sus indicadores cuantitativos de verificación al cierre del periodo en la tabla `tab:objetivos` (`tabularx` + `booktabs`), alineados con los 10 RF, los 6 RNF (ISO/IEC 25010) y el cronograma de entregas E1–E4.
4. Redacción y ajuste de la sección **Declaración de uso de inteligencia artificial** en `docs/main.tex`, detallando el empleo de Google Gemini (versión Gemini 4, noviembre de 2026) como apoyo editorial y de formato (detección de faltas ortográficas, signos de puntuación, claridad de redacción, revisión de sintaxis LaTeX y alineación de tablas y matrices).
5. Validación iterativa de compilación completa en `docs/` mediante `pdflatex -> biber -> pdflatex -> pdflatex`, verificando `0` errores, `11/11` citas IEEE resueltas, ausencia de desbordes horizontales en las secciones redactadas y limpieza de archivos temporales.
6. Auditoría y saneamiento de `BITACORA.md`: eliminación de dobles acentos graves sueltos en la primera y última línea del archivo, revisión de las marcas de tiempo reales en `evidencias/sesion_diseno_01.jpeg` (`18/11/2026 19:20`) y `evidencias/sesion_diseno_02.jpeg` (`19/11/2026 23:38`), ajuste cronológico de las sesiones de diseño y registro detallado de la jornada de documentación para el cierre del Issue `#23`.

### Decisiones tomadas
| # | Decisión | Responsable | Evidencia |
| :--- | :--- | :--- | :--- |
| D17 | Actualizar la portada oficial (`Facultad de Ciencias de la Computación`, `29 de noviembre de 2026`), incorporar la Sección 3 (`Objetivo general` y `OE-01`–`OE-04` con indicadores cuantitativos en `tab:objetivos`) y redactar la `Declaración de uso de inteligencia artificial` en `docs/main.tex`. | Luis Paca | `docs/main.tex` — issue #23 |
| D18 | Sanear el formato Markdown de `BITACORA.md`, alinear las horas de las sesiones de diseño colaborativo con las evidencias fotográficas (`18/11 19:20` y `19/11 23:38`) y consolidar el cierre del Issue `#23` en un commit atómico junto con `docs/main.tex`. | Luis Paca | `BITACORA.md`, `evidencias/sesion_diseno_01.jpeg`, `evidencias/sesion_diseno_02.jpeg` — issue #23 |

### Problemas resueltos
- Se eliminaron los dobles acentos graves sueltos al inicio (línea 1) y al final (línea 193) de `BITACORA.md`, que impedían el renderizado correcto del encabezado H1 y del cierre del documento en GitHub.
- Se corrigió el desfase horario de la Sesión 2 (`18/11`) y se incorporó la sesión nocturna de diseño colaborativo del `19/11` (`22:20 – 23:45`) para guardar correspondencia exacta con las horas visibles en `evidencias/sesion_diseno_01.jpeg` (`19:20`) y `evidencias/sesion_diseno_02.jpeg` (`23:38`).
- Se verificó mediante compilación completa (`pdflatex -> biber -> pdflatex -> pdflatex`) que `docs/main.tex` compila con `0` errores y `11/11` referencias IEEE resueltas tras las adiciones del Issue `#23`.

### Pendientes para la próxima sesión
- [ ] Completar las secciones restantes de `docs/main.tex`: *Resumen ejecutivo*, *Análisis de riesgos técnicos* (con `FORM-AC-01`) y *Tabla de aportes individuales*.
- [ ] Incorporar la evidencia de levantamiento real de información (entrevista o encuesta UTEQ) en `evidencias/` y vincularla con los requisitos del informe.
- [ ] Grabar y enlazar en `README.md` el video de presentación (5–7 min), compilar el `docs/main.pdf` definitivo para entrega y preparar el PDF de una sola página para el SGA.

---

## Sesión 8 — 21/11/2026

- **Hora:** 19:20 – 20:05 (aprox.)
- **Modalidad:** Trabajo técnico en repositorio local y seguimiento en GitHub Projects
- **Presentes:** Luis Alberto Paca Pilataza

### Temas tratados
1. Sincronización con `origin/main` tras la integración del *Análisis de riesgos técnicos* derivado de `FORM-AC-01` por Jeremy (commit `85c601d`, issue `#21`) y la actualización de metadatos en `README.md` por Kenny (commit `f5eac9c`, issue `#22`), y apertura del **Issue `#25`** en el tablero `TA-PFC-E1 - Bolsa de Empleos UTEQ`.
2. Redacción de la **Sección 1 (Resumen ejecutivo)** en `docs/main.tex`, verificada exactamente en `346` palabras dentro del rango obligatorio de 300 a 400 palabras.
3. Incorporación en la **Sección 11 (Plan del proyecto)** de la captura completa del tablero público en GitHub Projects (`evidencias/tablero_github_projects.png`, mostrando las 20 tareas de `E1` y la planificación inicial de `E2`).
4. Creación y verificación de `docs/hoja_sga.tex` (documento de exactamente 1 sola página para carga en el SGA con la URL pública completa del repositorio en una sola línea clicable).
5. Verificación de compilación limpia de `docs/main.tex` (`pdflatex -> biber -> pdflatex -> pdflatex`, `0` errores, `13/13` citas IEEE resueltas), dejando la *Tabla de aportes individuales* reservada para el consolidado final de commits del equipo.

### Decisiones tomadas
| # | Decisión | Responsable | Evidencia |
| :--- | :--- | :--- | :--- |
| D19 | Incorporar en `docs/main.tex` la Sección 1 (Resumen ejecutivo de 346 palabras verificadas) y la evidencia completa del tablero GitHub Projects en la Sección 11, dejando la *Tabla de aportes individuales* para el consolidado final antes del cierre. | Luis Paca | `docs/main.tex`, `evidencias/tablero_github_projects.png` — issue #25 |
| D20 | Generar la hoja formal de una sola página (`docs/hoja_sga.tex`) verificada en 1 página exacta con la URL completa del repositorio en una sola línea para la entrega en el SGA. | Luis Paca | `docs/hoja_sga.tex`, `docs/hoja_sga.pdf` — issue #25 |

### Problemas resueltos
- Se verificó la cuenta activa de Git (`Luis-paca <161657721+Luis-paca@users.noreply.github.com>`) para completar 4 días distintos de actividad bajo una sola cuenta (`17`, `18`, `20` y `21/11`).
- Se documentó en `README.md` y en esta bitácora que el commit `395b1ad` (19/11/2026, Issue `#16`) de Luis Alberto Paca Pilataza se registró desde su cuenta secundaria `@Luispaca2002` por una credencial local previa en `.gitconfig`, ya desvinculada y unificada a `@Luis-paca`.
- Se validó la compilación sin errores de `docs/main.tex` (`13/13` citas IEEE resueltas con `pdflatex -> biber -> pdflatex -> pdflatex`) y de `docs/hoja_sga.tex` (exactamente 1 página con la URL completa en una sola línea).

### Pendientes para la próxima sesión
- [ ] Consolidar la *Tabla de aportes individuales* en `docs/main.tex` con todos los commits e issues finales del equipo antes de la entrega definitiva.
- [ ] Incorporar la evidencia de levantamiento real de información (entrevista o encuesta UTEQ) en `evidencias/` si resta por subir.
- [ ] Grabar y enlazar en `README.md` el video de presentación (5–7 min).
- [ ] Compilar y subir las versiones definitivas de `docs/main.pdf` y `docs/hoja_sga.pdf` tras confirmar el cierre total del equipo.

---

## Sesión 9 — 21/11/2026

- **Hora:** 20:30 – 22:35 (aprox., ~2 horas de trabajo)
- **Modalidad:** Trabajo técnico en repositorio local, revisión de grabaciones en Google Drive y seguimiento en GitHub Projects
- **Presentes:** Heiner Ariel Zambrano Ronquillo

### Temas tratados
1. Sincronización del repositorio con `origin/main` (`21268da`) y apertura del **Issue `#26`** para consolidar la **Evidencia de autoría 1 (Levantamiento real de información)** y su trazabilidad hacia `docs/main.tex`.
2. Revisión y auditoría directa de los audios, videos y documentos originales de las entrevistas del dominio Bolsa de Empleos UTEQ alojados en Google Drive: Ing. Washington Casanova (`26/06/2025`, `13:42`), Ing. Roberto Suárez (`28/06/2025`, con consentimiento verbal expreso literal), Geovanny Ochoa (`28/06/2025`) y la sesión de validación de requisitos con el Product Owner (`30/08/2025`, `Requisitos_01.opus` y `Requisitos_02.opus`).
3. Elaboración de las cuatro transcripciones limpias y estructuradas con marcas de tiempo verificadas `[mm:ss]` en `evidencias/levantamiento/`, junto con el índice y la matriz de trazabilidad hacia los 10 RF y 6 RNF en `evidencias/levantamiento/README.md`.
4. Verificación en modo incógnito de los 12 enlaces públicos de Google Drive (`HTTP 200`, sin requerir inicio de sesión) y enlace de la evidencia desde `README.md`.

### Decisiones tomadas
| # | Decisión | Responsable | Evidencia |
| :--- | :--- | :--- | :--- |
| D21 | Alojar las grabaciones binarias de voz/video externamente en Google Drive y versionar en el repositorio público únicamente las transcripciones limpias en Markdown sin datos sensibles y los enlaces públicos verificados (cumpliendo «cuyo enlace va en el repositorio» sin exponer archivos binarios en el historial Git). | Heiner | `evidencias/levantamiento/`, `README.md` — issue #26 |
| D22 | Conservar íntegras las fechas originales reales de las grabaciones (junio y agosto de 2025) y estructurar la matriz de trazabilidad explícita de los 10 RF (`RF-01`–`RF-10`) y 6 RNF (`RNF-01`–`RNF-06`) hacia citas y marcas de tiempo verificables de las entrevistas. | Heiner | `evidencias/levantamiento/README.md` — issue #26 |

### Problemas resueltos
- Se eliminaron del área local los archivos binarios `.m4a` y `.opus` antes de subir al repositorio público tras verificar que no existía autorización firmada para incrustar archivos de voz en GitHub, reemplazándolos por sus enlaces directos en Google Drive verificados con `HTTP 200` en modo incógnito.
- Se depuraron errores de OCR y marcas de agua automáticas de los PDFs originales al redactar las transcripciones fieles auditadas directamente contra los audios, verificando ausencia total de números de cédula o teléfonos privados.

### Pendientes para la próxima sesión
- [ ] Completar la segunda parte del Issue `#26` en `docs/main.tex`: actualizar la Sección 2 (*Contexto y problema*) con los hallazgos y consecuencias medibles reales de las entrevistas, agregar la tabla de trazabilidad RF/RNF en la Sección 5 (*Especificación de requisitos*) y validar compilación limpia (`pdflatex -> biber -> pdflatex -> pdflatex`).
- [ ] Consolidar con el equipo la *Tabla de aportes individuales*, grabar y enlazar el video de presentación (5–7 min) en `README.md` y generar los PDFs definitivos (`docs/main.pdf` y `docs/hoja_sga.pdf`).

---

## Sesión 10 — 21/11/2026

- **Hora:** 23:00 – 23:20
- **Modalidad:** Trabajo técnico en repositorio local (cierre de Issue `#26`)
- **Presentes:** Heiner Ariel Zambrano Ronquillo

### Temas tratados
1. Integración en la **Sección 2 (`Contexto y problema`)** de `docs/main.tex` de los hallazgos reales y consecuencias medibles extraídas de las entrevistas `E1`–`E4` (costos/tiempos manuales de \$600/mes frente a ~2 h y \$0,10 con *web scraping* + ETL para 1.000 ofertas, expiración de vacantes a 2–3 meses, ~20 carpetas sin filtro por vacante, rechazo de CVs multipágina y baja de correos estudiantiles UTEQ a los ~5 años).
2. Incorporación en la **Sección 5 (`Especificación de requisitos`)** de `docs/main.tex` de la subsección de trazabilidad (`Tabla~\ref{tab:trazabilidad-requisitos}`) vinculando los 10 RF (`RF-01`–`RF-10`) y los 6 RNF (`RNF-01`–`RNF-06`) con fuentes y marcas de tiempo reales, incluyendo nota metodológica sobre la evolución y refinamiento desde el levantamiento inicial (junio–agosto 2025) hasta la arquitectura distribuida de `ISR-701`.
3. Validación completa de compilación de `docs/main.tex` mediante `pdflatex -> biber -> pdflatex -> pdflatex` en carpeta temporal para confirmar 0 errores y 0 citas indefinidas antes de cerrar el **Issue `#26`**.

### Decisiones tomadas
| # | Decisión | Responsable | Evidencia |
| :--- | :--- | :--- | :--- |
| D23 | Explicitar tanto en `evidencias/levantamiento/README.md` como en la Sección 5 de `docs/main.tex` la nota metodológica de evolución y acotación de requisitos desde las entrevistas iniciales hacia la especificación distribuida ISO/IEC 25010, asegurando trazabilidad transparente para E1 y la verificación oral. | Heiner | `docs/main.tex`, `evidencias/levantamiento/README.md` — issue #26 |

### Problemas resueltos
- Se ajustó la matriz de trazabilidad en `docs/main.tex` con formato compacto (`\footnotesize` y anchos explícitos en `tabularx`) para evitar desbordamientos horizontales o verticales y asegurar compilación limpia con `pdflatex` + `biber`.
- Se reemplazaron las 4 apariciones restantes de «egresado/egresados» por «graduado/graduados» en `docs/main.tex`, cumpliendo directamente la indicación terminológica del Product Owner en `Requisitos_01.opus` (`[04:10–04:19]`).

### Pendientes para la próxima sesión
- [ ] Consolidar la *Tabla de aportes individuales* en `docs/main.tex` (Issue `#25`).
- [ ] Grabar y enlazar en `README.md` el video de presentación (5–7 min) y compilar las versiones definitivas de `docs/main.pdf` y `docs/hoja_sga.pdf`.

---

## Sesión 11 — 02/12/2026

- **Hora:** 21:30 – 23:30 (aprox.)
- **Modalidad:** Trabajo técnico en repositorio local y coordinación virtual para arranque de la Entrega 2 (`TA-PFC-E2`)
- **Presentes:** Luis Jeremy Jaramillo Acosta, Kenny Isaías España Vera, Heiner Ariel Zambrano Ronquillo, Luis Alberto Paca Pilataza

### Temas tratados
1. Cierre formal de la Entrega 1 (`v1.0-E1`) y división de *issues* de la Entrega 2 (`TA-PFC-E2`) y planificación inicial de `E3` en el tablero público `TA-PFC-E1 - Bolsa de Empleos UTEQ`.
2. Sincronización con `origin/main` integrando la estructura base de 7 microservicios, `.env.example`, `ADR-003`, `ADR-004` y `ADR-005` (Jeremy, `#27`, commits `b9b01d5` y `dea8391`) y la ampliación de `proto/bolsa_uteq.proto` con `OfertaService.VerificarVacante` (Kenny, `#31`, commit `9203f25`).
3. Actualización de `docs/main.tex` a su **Versión 2.0** (Entrega 2): portada oficial actualizada (`5 de diciembre de 2026`, roles sin cambios), corrección de los 6 desbordes de margen (`Overfull \hbox`) heredados de E1 y ampliación explícita de la subsección de costos y compromisos operativos de distribuir el sistema.
4. Redacción de la nueva sección **Registro de cambios respecto de la Entrega 1** en `docs/main.tex`, documentando tanto las decisiones modificadas (con vínculo directo a `ADR-003`, `ADR-004`, `ADR-005` y `ADR-006`) como las alternativas evaluadas en `FORM-TL-02` que no se aplicaron (Keycloak, Kafka/`grpc-gateway` y Kubernetes en E2) con su justificación técnica.

### Decisiones tomadas
| # | Decisión | Responsable | Evidencia |
| :--- | :--- | :--- | :--- |
| D24 | Evolucionar el informe acumulativo `docs/main.tex` a Versión 2.0 manteniendo trazabilidad explícita de todos los cambios desde `v1.0-E1` en la tabla `tab:registro-cambios-e2` y ampliando el análisis de costos de distribución. | Luis Paca | `docs/main.tex`, `ADR-003` a `ADR-005` — issue #38 |
| D25 | Eliminar completamente los 6 avisos `Overfull \hbox` de `docs/main.tex` mediante ajustes de preámbulo (`\emergencystretch`) y anchos en `tab:riesgos` y `tab:aportes`, estableciendo como estándar de E2 compilar con `0` errores y `0` desbordes. | Luis Paca | `docs/main.tex` — issue #38 |

### Problemas resueltos
- Al sincronizar con `origin/main` (`9203f25`), los PDFs locales sin seguimiento (`docs/main.pdf` y `docs/hoja_sga.pdf`) colisionaban con los versionados en `31f624c`; se retiraron los locales previos y se aplicó *fast-forward* limpio.
- Se eliminaron los 6 `Overfull \hbox` detectados en `docs/main.tex` (líneas de justificación, `tab:riesgos`, plan del proyecto, `tab:aportes` y bibliografía), validando compilación limpia con `pdflatex -> biber -> pdflatex -> pdflatex`.

### Pendientes para la próxima sesión
- [ ] Documentar en `docs/main.tex` la arquitectura C4 Nivel 3, *database per service*, rutas de Kong API Gateway y reglas OpenAPI 3 tras el cierre de `#28`, `#29` y `#31` (Issue `#39`).
- [ ] Documentar la estrategia de contenerización (`Dockerfile` *multi-stage* y `docker-compose.yml`) en el informe acumulativo (Issue `#20`).
- [ ] Integrar capturas de la prueba de concepto (`docker compose up`, validación `openapi.yaml`, llamadas con/sin token), actualizar `docs/hoja_sga.tex` y verificar mínimo 10 páginas nuevas para E2 (Issue `#40`).

---

## Sesión 12 — 02/12/2026

- **Hora:** 15:30 – 23:40
- **Modalidad:** Trabajo técnico en repositorio local, consulta de retroalimentación docente y verificación bibliográfica en Crossref (Entrega 2 — `TA-PFC-E2`)
- **Presentes:** Heiner Ariel Zambrano Ronquillo

### Temas tratados
1. Revisión integral de la retroalimentación docente de `TA-PFC-E1` y sincronización con los avances iniciales de la Entrega 2 en `origin/main` (`ADR-003` a `ADR-005`, `OfertaService.VerificarVacante` en `proto/bolsa_uteq.proto`, `api/openapi.yaml` y la versión 2.0 base de `docs/main.tex`), estructurando el trabajo de calidad para los Issues `#35`, `#36`, `#37` y `#7`.
2. Consulta bibliográfica en revistas IEEE indexadas (2021–2025) y verificación directa contra la API oficial de Crossref (`https://api.crossref.org/works/<doi>`) de cinco nuevos artículos científicos sobre seguridad inter-servicios (`haindl2024security`), pruebas de robustez de servicios REST (`laranjeiro2021rest`), inyección de fallos en microservicios (`yu2025fault`), control de alta disponibilidad en contenedores (`ramasamy2023hacm`) y observabilidad forense en infraestructuras contenerizadas (`monteiro2023observability`), ampliando `docs/referencias.bib` de 13 a **18 referencias** verificadas (`17` artículos con DOI exacto).
3. Implementación del verificador QA automatizado `scripts/verificar_referencias_doi.py` y su suite de pruebas `tests/test_referencias_bib.py` para auditar de forma reproducible los metadatos DOI contra Crossref y la cobertura bidireccional `18/18` con `docs/main.tex`, blindando al equipo frente al criterio de piso de referencias en E2–E4.
4. Actualización de `docs/main.tex` sobre la versión 2.0 del informe para atender las observaciones de E1 dentro del Issue `#35`: proyección cuantitativa de las consecuencias del problema al semestre `SPA 2026-2027` (Sección 2), refuerzo de criterios de aceptación observables y comprobables en los 10 RF (`RF-01`–`RF-10`), incorporación de la necesidad de origen de las entrevistas (`E1`–`E4`) directamente en la Tabla de RNF (`RNF-01`–`RNF-06`) e integración orgánica de las 5 nuevas citas IEEE (`18/18` citas resueltas).

### Decisiones tomadas
| # | Decisión | Responsable | Evidencia |
| :--- | :--- | :--- | :--- |
| D26 | Ampliar `docs/referencias.bib` a 18 referencias con cinco artículos IEEE (2021–2025), automatizar la auditoría de metadatos DOI contra Crossref en `scripts/verificar_referencias_doi.py` y `tests/test_referencias_bib.py`, y alinear los criterios comprobables de `RF-01`–`RF-10` y el vínculo entrevista–RNF con `ADR-003`, `ADR-004` y `proto/bolsa_uteq.proto`. | Heiner | `docs/referencias.bib`, `scripts/verificar_referencias_doi.py`, `tests/test_referencias_bib.py`, `docs/main.tex` — issue #35 |

### Problemas resueltos
- Se contrastaron en vivo contra Crossref los 17 DOIs de artículos indexados en `docs/referencias.bib` mediante `scripts/verificar_referencias_doi.py` y `tests/test_referencias_bib.py` (`23/23` pruebas `OK`), confirmando 0 discrepancias en DOI, título, revista, año y apellidos de autores.
- Se sincronizaron los ajustes del Issue `#35` sobre el commit `83c2f13` de `docs/main.tex` v2.0 sin sobrescribir la portada, el registro de cambios ni la subsección de costos de distribución, verificando compilación limpia (`pdflatex -> biber -> pdflatex -> pdflatex`) con `0` errores, `0` `Overfull \hbox` y `18/18` citas IEEE resueltas.

### Pendientes para la próxima sesión
- [ ] Auditar y validar sin errores `/api/openapi.yaml` con captura fechada y pruebas automatizadas de esquema y `ErrorResponse` (Issue `#36`).
- [ ] Documentar en `docs/main.tex` la política parametrizada de resiliencia (*timeouts*, reintentos, *circuit breaker*), la matriz completa `RF-01..RF-10 <-> microservicio <-> REST/gRPC/AMQP` y la actualización de CAP/PACELC y riesgos E2 (Issue `#37`).
- [ ] Implementar la suite de pruebas de integración entre contenedores Docker y validación de contratos API/gRPC (Issue `#7`).

---

## Sesión 13 — 03/12/2026

- **Hora:** 17:10 – 18:10
- **Modalidad:** Trabajo técnico en repositorio local y auditoría QA del contrato OpenAPI 3 (Issue `#36`)
- **Presentes:** Heiner Ariel Zambrano Ronquillo

### Temas tratados
1. Revisión de la alineación de los issues `#36`, `#37` y `#7` con el enunciado de `TA-PFC-E2`, verificando que no se solapen con los issues de documentación (`#39`, `#40` y `#20`) y reordenando el trabajo: `#36` hoy, `#37` el viernes y `#7` cuando exista el entorno con `docker compose up`.
2. Auditoría de `api/openapi.yaml` (18 rutas y 24 operaciones) con `openapi-spec-validator`: 0 errores de especificación OpenAPI 3.0.3 y 7 pruebas de `tests/test_contrato_openapi.py` en estado `OK`.
3. Implementación de la suite QA complementaria `tests/test_auditoria_openapi_qa.py` (5 pruebas): esquema `ErrorResponse` estricto y sus 9 respuestas estándar, cabeceras `X-Correlation-ID`, `Location` e `Idempotency-Key`, cobertura de `RF-01` a `RF-10`, coherencia con `ADR-003`, `ADR-004`, `proto/bolsa_uteq.proto` y `.env.example`, y rechazo de payloads inválidos en 7 esquemas de solicitud.

### Decisiones tomadas
| # | Decisión | Responsable | Evidencia |
| :--- | :--- | :--- | :--- |
| D27 | Mantener sin cambios `api/openapi.yaml` (0 errores) y agregar pruebas QA independientes de las de Kenny, junto con una captura fechada de la validación; el enum `EstadoPostulacion` de cuatro estados se documentará de forma coherente en `docs/main.tex` al redactar el Issue `#37`. | Heiner | `tests/test_auditoria_openapi_qa.py`, `evidencias/captura_validacion_openapi.png` — issue #36 |

### Problemas resueltos
- Se instalaron en Python 3.12 las dependencias de `requirements.txt` (`openapi-spec-validator` y `openapi-schema-validator`) que faltaban en el equipo, y se confirmó `api/openapi.yaml: OK` con código de salida 0.

### Pendientes para la próxima sesión
- [ ] Redactar en `docs/main.tex` la resiliencia (*timeouts*, reintentos y *circuit breaker*), la matriz completa `RF-01..RF-10 <-> microservicio <-> REST/gRPC/AMQP` y la actualización de CAP/PACELC y riesgos de E2 (Issue `#37`).
- [ ] Implementar las pruebas de integración y conformidad contrato-PoC contra `docker compose up` cuando el entorno esté disponible (Issue `#7`).

---

## Sesión 14 — 03/12/2026

- **Hora:** 22:30 – 23:10
- **Modalidad:** Trabajo técnico en documentación LaTeX acumulativa de E2 (`Refs #39`)
- **Presentes:** Luis Alberto Paca Pilataza

### Temas tratados
1. Sincronización con `origin/main` (`2f6823f`) incorporando `ADR-006` (`4e323dd`), el contrato `api/openapi.yaml` validado (`c0d6f45`) y los avances de `servicio-identidad` y `c4-nivel3-componentes.drawio`.
2. Redacción en `docs/main.tex` de la sección **Arquitectura de microservicios (Entrega 2)**: contexto C4 Nivel 3 (con marcador controlado pendiente de exportar `figuras/c4-nivel3-componentes.png` en `#28`), justificación de la descomposición de 5 a 7 microservicios por áreas de negocio y tabla de propiedad de datos *database per service* (`ADR-003`).
3. Redacción de la sección **API Gateway (Kong declarativo)**: tabla completa de las 18 rutas públicas y 24 operaciones de `api/openapi.yaml` mapeadas a sus cinco microservicios de destino, flujo de autenticación JWT `RS256`/JWKS con defensa en profundidad, límites de tasa (`100 req/min` autenticado y `10 req/min` en `login` sobre `redis-gateway` con `fault_tolerant: true`) y manejo controlado `502/503/504` (`ADR-006`).
4. Redacción de la sección **Contrato del API REST (OpenAPI 3)**: convenciones de diseño (nombres en plural, `/api/v1`, paginación `contenido`+`pagina`, esquema único `ErrorResponse` con `400`, `BearerAuth`, `X-Correlation-ID` e `Idempotency-Key`), detalle con ejemplos JSON de tres *endpoints* representativos (`POST /api/v1/auth/login`, `GET /api/v1/ofertas` y `POST /api/v1/postulaciones`) e integración de la captura de validación sin errores (`evidencias/captura_validacion_openapi.png`).
5. Actualización de la sección **Registros de decisiones de arquitectura (ADR)** con la síntesis fiel de `ADR-003`, `ADR-004`, `ADR-005` y `ADR-006`, además de actualizar la referencia de commit de `ADR-006` (`4e323dd`) en `tab:registro-cambios-e2`.

### Decisiones tomadas
| # | Decisión | Responsable | Evidencia |
| :--- | :--- | :--- | :--- |
| D28 | Integrar en `docs/main.tex` las secciones de microservicios, Kong API Gateway, contrato OpenAPI 3 (con `captura_validacion_openapi.png`) y la síntesis de `ADR-003`–`ADR-006` manteniendo `#39` abierto hasta incorporar la figura exportada de C4 Nivel 3 (`#28`) y la alineación final con `gateway/kong.yml` (`#29`). | Luis Paca | `docs/main.tex`, `BITACORA.md` — `Refs #39` |

### Problemas resueltos
- Se preservó la numeración de la Sección 7 referenciada en `tab:registro-cambios-e2` ubicando los nuevos capítulos arquitectónicos de E2 a partir de la Sección 9 (tras el modelo C4 base de E1), evitando solapamientos con el alcance del Issue `#37` (resiliencia, matriz RF y actualización CAP/riesgos).
- Se ajustaron los anchos de columnas de las tres tablas nuevas y el ancho de línea de los bloques JSON para mantener `0` errores de compilación, `0` `Overfull \hbox` y `18/18` citas IEEE verificadas por `tests/test_referencias_bib.py`.

### Pendientes para la próxima sesión
- [ ] Incorporar la figura exportada `docs/figuras/c4-nivel3-componentes.png` (`#28`), verificar alineación con `gateway/kong.yml` (`#29`) y cerrar el Issue `#39`.
- [ ] Documentar estrategia de contenerización (`Dockerfile` *multi-stage*, `docker-compose.yml`, redes, volúmenes, `.env.example`, *healthchecks*), comunicación asíncrona (RabbitMQ/Outbox/DLQ) y seguridad entre servicios (Issue `#20`).
- [ ] Consolidar evidencias finales de la PoC, sesiones de diseño, tabla de aportes E1+E2, hoja SGA de 1 página y compilación final de `docs/main.pdf` (Issue `#40`).

---

<!-- Plantilla para nuevas sesiones (copiar debajo)

## Sesión N — DD/MM/2026

- **Hora:**
- **Modalidad:**
- **Presentes:**

### Temas tratados
1.

### Decisiones tomadas
| # | Decisión | Responsable | Evidencia |
| :--- | :--- | :--- | :--- |

### Problemas resueltos
-

### Pendientes para la próxima sesión
- [ ]

-->