# ADR-004: Arquitectura de comunicación síncrona (REST/gRPC) y asíncrona (RabbitMQ con Outbox)

- **Estado:** Aceptado
- **Fecha:** 2026-12-02
- **Autor:** Luis Jeremy Jaramillo Acosta (Arquitecto) y Kenny Isaías España Vera (Líder de Desarrollo)
- **Complementa y refina a:** ADR-002 (mecanismo de comunicación de E1) y el diseño preliminar de `FORM-TL-02`

## Contexto
En `ADR-002` se adoptó REST/JSON en el perímetro externo, gRPC para llamadas síncronas internas y AMQP para flujos asíncronos. Para la Entrega 2 es necesario precisar tres aspectos técnicos concretos:
1. **Frontera exacta entre Kong API Gateway y los microservicios:** en el bosquejo preliminar de `FORM-TL-02` se evaluó transcodificar REST a gRPC directamente en Kong mediante `grpc-gateway`. Sin embargo, la especificación OpenAPI 3 (`/api/openapi.yaml`) exige cabeceras HTTP específicas (`Location`, `X-Correlation-ID`), paginación estructurada y un formato único `ErrorResponse` con códigos semánticos (`400`, `401`, `403`, `404`, `409`, `429`, `503`). La transcodificación genérica de errores gRPC altera la estructura JSON de error y dificulta que las respuestas reales calcen de forma exacta con el contrato OpenAPI.
2. **Garantía de entrega de eventos sin transacciones distribuidas (2PC):** si `Postulaciones` u `Ofertas` confirman un `COMMIT` en PostgreSQL y el contenedor cae antes de publicar en el bróker, el evento se pierde; si publican antes del `COMMIT` y este falla, se emite un evento inválido.
3. **Selección justificada del bróker de mensajería y manejo de consumidores caídos.**

## Opciones consideradas
1. **Transcodificación REST→gRPC en Kong + publicación directa a Apache Kafka sin tabla *outbox*:** Kafka ofrece altísimo caudal y reprocesamiento histórico, pero operar un clúster KRaft/particiones resulta sobredimensionado para el volumen real del dominio (~1 000 vacantes externas/mes y 50 usuarios concurrentes en `RNF-01`), mientras que publicar sin *outbox* deja ventana de pérdida de eventos y `grpc-gateway` complica cumplir el esquema exacto de `openapi.yaml`.
2. **Kong enrutando HTTP/REST hacia controladores ligeros FastAPI en los servicios públicos + gRPC puro para comunicación síncrona servicio-a-servicio + RabbitMQ 3.13 con patrón *Outbox* transaccional y DLQ:** mantiene contratos `.proto` binarios en todas las llamadas internas entre microservicios, asegura correspondencia exacta con `openapi.yaml` en el borde y garantiza entrega *at-least-once* sobre colas durables.
3. **Comunicación puramente síncrona HTTP/REST en todo el sistema:** descarta el bróker pero acopla la disponibilidad de `Postulaciones` y `Ofertas` a la salud de SMTP, `Reportes` e `Ingesta`, incumpliendo `RNF-02` ($\ge 99{,}5\,\%$).

## Decisión tomada
Adoptar la **opción 2** con las siguientes reglas de ingeniería:

1. **Plano síncrono de borde (Kong → FastAPI):** Kong Gateway recibe HTTPS/REST externo, valida JWT/RBAC/*rate-limit* e inyecta `X-Correlation-ID`, reenviando la petición HTTP/JSON al controlador FastAPI del servicio propietario (`Identidad`, `Perfiles`, `Ofertas`, `Postulaciones`, `Reportes`). Esto garantiza validación estricta Pydantic y coincidencia total con `/api/openapi.yaml`.
2. **Plano síncrono interno servicio-a-servicio (gRPC sobre HTTP/2 + Protobuf):** toda consulta bloqueante entre microservicios internos (`Postulaciones -> Perfiles.VerificarElegibilidad` y `Postulaciones -> Ofertas.VerificarVacante`) se realiza exclusivamente por **gRPC** usando contratos en `/proto/bolsa_uteq.proto`, con *deadline* de `2,0 s`, hasta `2` reintentos con *backoff* exponencial solo ante `UNAVAILABLE` en lecturas idempotentes y disyuntor (*circuit breaker*) que abre tras `5` fallos consecutivos durante `30 s`.
3. **Plano asíncrono de eventos (RabbitMQ 3.13 + Outbox + DLQ):**
   - Se utiliza un *exchange* durable de tipo `topic` llamado `bolsa.eventos` con *publisher confirms*.
   - **Patrón Outbox transaccional:** el servicio emisor inserta el cambio de dominio y el registro en su tabla local `outbox_eventos` dentro de la misma transacción ACID de PostgreSQL; un publicador asíncrono despacha los pendientes hacia RabbitMQ y marca `enviado_en`.
   - **Consumidores caídos y Dead-Letter Queue (DLQ):** cada servicio consumidor posee su propia cola durable (`q.notificaciones`, `q.reportes`, `q.ofertas.ingesta`, `q.postulaciones.ofertas`, `q.perfiles.eventos`) con `auto_ack=False`. Si un consumidor está caído, RabbitMQ persiste los mensajes en disco hasta que el contenedor se recupere; si el procesamiento falla `5` veces seguidas con *backoff* exponencial, el mensaje se desvía al *exchange* `bolsa.eventos.dlx` (`q.<servicio>.dlq`) para inspección sin bloquear la cola principal.
   - **Idempotencia y saga coreografiada:** todo consumidor registra `event_id` (`UUID` con restricción `UNIQUE`) antes de aplicar efectos; el cierre de una vacante (`oferta.cerrada`) dispara una saga coreografiada donde `Postulaciones` actualiza las solicitudes pendientes y emite `postulacion.estado_cambiado` hacia `Notificaciones` y `Reportes`.

## Consecuencias
- **Positivas:** respuestas HTTP 100 % fieles a `openapi.yaml`, latencia submilisegundo en llamadas internas gRPC, tolerancia real a caídas de consumidores o de RabbitMQ sin perder eventos y ausencia de bloqueo en el flujo del graduado (`RNF-01`, `RNF-02`, `RNF-05`).
- **Negativas:** los servicios `Perfiles` y `Ofertas` exponen dos puertos internos en su contenedor (HTTP para el Gateway y `50051`/`50052` para gRPC interno), y la entrega *at-least-once* obliga a mantener tablas de deduplicación `eventos_procesados` en cada consumidor.
