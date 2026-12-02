# ADR-003: Descomposición en siete microservicios y base de datos por servicio

- **Estado:** Aceptado
- **Fecha:** 2026-12-02
- **Autor:** Luis Jeremy Jaramillo Acosta (Arquitecto)
- **Actualiza a:** ADR-001 (refina la lista inicial de cinco a siete microservicios tras el diseño C4 Nivel 3 de `FORM-TL-02`)

## Contexto
En la Entrega 1 (`ADR-001`) el sistema se dividió en cinco servicios: `Perfiles`, `Ofertas y Validación`, `Postulaciones`, `Ingesta Externa` y `Notificaciones`. Al modelar los componentes internos en el diagrama C4 de Nivel 3 (`FORM-TL-02`) y contrastarlos con las áreas funcionales del negocio universitario y el principio de responsabilidad única (*un servicio, un solo motivo de negocio para cambiar*), se identificaron tres acoplamientos que debían resolverse antes de contenerizar en la Entrega 2:

1. **Mezcla de gestión académica y seguridad criptográfica en `Perfiles`:** en E1, `Perfiles` concentraba tanto el expediente del graduado, hojas de vida y elegibilidad (`RF-01`, `RF-02`, `RF-04`) como la autenticación de credenciales, el *hash* de contraseñas y el segundo factor (`RNF-04`). Además, las empresas colaboradoras (`RF-07`) y los administradores (`RF-09`) también necesitan autenticarse aunque no sean graduados. Cualquier ajuste en rotación de claves JWT o reglas 2FA obligaría a redesplegar el servicio crítico que valida la elegibilidad en cada postulación.
2. **Ausencia de propietario exclusivo para auditoría y reportes institucionales:** en el C4 Nivel 2 de E1, `BD Ofertas` almacenaba vacantes y registros de auditoría. Sin embargo, `RF-09` y `RNF-06` exigen auditar acciones originadas en múltiples dominios (aprobación o rechazo de ofertas, cambios de estado en postulaciones y bajas administrativas de cuentas) y consolidar indicadores de empleabilidad por carrera. Guardar esa información dentro de `BD Ofertas` obligaría a otros microservicios a escribir en su base de datos, rompiendo el principio *database per service*.
3. **Persistencia faltante en servicios asíncronos y canal móvil:** `Ingesta Externa` requiere almacenar *hashes* de URLs para evitar reimportar vacantes duplicadas y `Notificaciones` necesita persistir preferencias replicadas y el registro de `id_evento` procesados para operar de forma idempotente; asimismo, se incorpora la `Aplicación Móvil` consumiendo la misma pasarela API que la SPA web.

## Opciones consideradas
1. **Conservar los cinco servicios de E1 añadiendo módulos internos en `Perfiles` y `Ofertas`:** reduce en dos la cantidad de contenedores, pero mantiene dos motivos de cambio distintos dentro de `Perfiles` y acopla la auditoría transversal a `BD Ofertas`.
2. **Descomponer en siete microservicios alineados a subdominios del negocio, cada uno con su propia base PostgreSQL aislada:** extraer `Identidad y Acceso` (seguridad transversal) y `Reportes y Auditoría` (proyección de lectura CQRS alimentada por eventos), asignando también almacenamiento propio a `Ingesta Externa` y `Notificaciones`.
3. **Delegar autenticación a un servidor externo pesado (Keycloak) y centralizar reportes mediante vistas sobre una base compartida:** Keycloak eleva considerablemente el consumo de memoria en el entorno Docker del equipo y compartir tablas entre servicios penaliza la independencia de despliegue y evolución de esquemas.

## Decisión tomada
Adoptar la **opción 2**, estableciendo **siete microservicios de negocio** con el principio estricto de **una base de datos PostgreSQL exclusiva por servicio** (*database per service*):

| Microservicio | Área de negocio que gobierna | Base de datos exclusiva y datos propios | Consulta de datos ajenos sin cruzar BD |
| :--- | :--- | :--- | :--- |
| `servicio-identidad` | Autenticación, emisión/renovación de JWT `RS256`, 2FA y roles RBAC (`RF-01`, `RF-07`, `RF-09`, `RNF-04`). | `bd_identidad`: cuentas, hashes Argon2/bcrypt, roles, *refresh tokens* revocables y secretos TOTP. | Publica su clave pública en `/.well-known/jwks.json` y emite eventos `usuario.registrado` / `usuario.desactivado`. |
| `servicio-perfiles` | Expediente del graduado, CV PDF, favoritos y elegibilidad (`RF-01`, `RF-02`, `RF-04`, `RF-08`). | `bd_perfiles`: datos académicos, caché del padrón SGA, favoritos y relación autorizada empresa-postulante. | Expone `VerificarElegibilidad` por gRPC y consume `postulacion.registrada` para autorizar lectura de CV a la empresa. |
| `servicio-ofertas` | Ciclo de vida de vacantes de empresas, validación UTEQ y catálogo (`RF-03`, `RF-07`, `RF-09`, `RF-10`). | `bd_ofertas`: empresas, ofertas internas/externas, estados (`PENDIENTE_VALIDACION`, `APROBADA`, `RECHAZADA`, `CERRADA`) y dictámenes. | Expone `VerificarVacante` por gRPC, consume `oferta.externa.*` y publica `oferta.aprobada` / `oferta.cerrada`. |
| `servicio-postulaciones` | Registro único de postulaciones y seguimiento del proceso de selección (`RF-05`, `RF-06`, `RF-08`, `RNF-05`). | `bd_postulaciones`: postulaciones con `UNIQUE(graduado_id, oferta_id)`, claves de idempotencia e historial UTC de estados. | Consulta síncronamente por gRPC a `Perfiles` y `Ofertas` al postular, y consume `oferta.cerrada` (saga coreografiada). |
| `servicio-ingesta` | Extracción periódica (*scraping*) y control de vigencia en portales externos (`RF-10`, `RNF-03`). | `bd_ingesta`: portales configurados, corridas programadas y *hashes* SHA-256 de URLs originales. | No consulta bases internas; publica `oferta.externa.importada` y `oferta.externa.vencida` en RabbitMQ. |
| `servicio-notificaciones` | Despacho asíncrono de alertas laborales, avisos de estado y correos de verificación (`RF-06`, `RF-10`, `RNF-02`). | `bd_notificaciones`: réplica local de correo/carrera del graduado, bitácora de envíos SMTP e `id_evento` procesados. | Mantiene su proyección local consumiendo `usuario.registrado` y `perfil.actualizado` desde RabbitMQ. |
| `servicio-reportes` | Auditoría inmutable de acciones críticas y métricas de empleabilidad por carrera (`RF-09`, `RNF-06`). | `bd_reportes`: bitácora *append-only* (UTC, actor, `correlation_id`) y agregados por carrera/periodo. | Construye vistas de lectura (CQRS) consumiendo eventos `auditoria.*`, `oferta.*` y `postulacion.*`. |

## Consecuencias
- **Positivas:** ningún microservicio comparte tablas ni credenciales de base de datos; cada servicio evoluciona y escala según su carga real; un fallo en `Reportes`, `Notificaciones` o `Ingesta` no interrumpe `Postulaciones` ni `Ofertas`.
- **Negativas (costos asumidos):** aumenta de cinco a siete el número de servicios y bases de datos que deben orquestarse en `docker-compose.yml`; los reportes de empleabilidad y las preferencias de alerta operan con consistencia eventual de pocos segundos; requiere plantillas homogéneas de proyecto y *healthchecks* automatizados para mantener manejable la operación por un equipo de cuatro integrantes.
