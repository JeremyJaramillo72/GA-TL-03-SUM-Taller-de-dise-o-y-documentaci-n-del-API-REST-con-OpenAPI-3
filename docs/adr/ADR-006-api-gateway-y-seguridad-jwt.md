# ADR-006: Pasarela API Gateway con Kong declarativo, seguridad JWT RS256 y control de tráfico

- **Estado:** Aceptado
- **Fecha:** 2026-12-02
- **Autor:** Luis Jeremy Jaramillo Acosta (Arquitecto)
- **Relacionado con:** `RNF-01`, `RNF-02`, `RNF-04`, `RNF-06` y diseño de `/gateway/`

## Contexto
La plataforma requiere un punto único de entrada (`/gateway/`) para los clientes externos (SPA web y aplicación móvil) que centralice el enrutamiento `/api/v1/*`, la verificación de tokens JWT, la limitación de tasa (*rate limiting*), la propagación de `X-Correlation-ID` y la respuesta uniforme cuando un microservicio aguas abajo no responde. Al mismo tiempo, la seguridad entre servicios exige definir con precisión quién emite, verifica y renueva los tokens y cómo evitar que la caída del servicio de identidad desconecte a los usuarios con sesión activa.

## Opciones consideradas
1. **Pasarela artesanal escrita desde cero en Python/FastAPI:** sencilla de depurar, pero obliga a reimplementar manualmente proxying HTTP, algoritmos de *token bucket* sobre Redis, manejo de *timeouts* de *upstream* y políticas CORS/ACL con mayor riesgo de defectos de seguridad.
2. **Kong Gateway OSS 3.x en modo *DB-less* (configuración declarativa versionada en `/gateway/kong.yml`) con firma asimétrica JWT `RS256` y Redis dedicado:** utiliza componentes probados en producción sin requerir una base de datos adicional para el gateway y mantiene toda su tabla de rutas y límites auditable en Git.
3. **Validación de tokens opacos consultando a `servicio-identidad` en cada petición:** simplifica la revocación instantánea, pero introduce un salto síncrono adicional en el 100 % de las solicitudes y convierte a `servicio-identidad` en un punto único de fallo para todo el sistema.

## Decisión tomada
Adoptar **Kong Gateway OSS 3.x en modo declarativo (`kong.yml`)** combinado con **JWT asimétrico `RS256`**:

1. **Emisión, verificación desacoplada y renovación de tokens:**
   - `servicio-identidad` es el único poseedor de la clave privada RSA (`2048 bits`, montada fuera de la imagen) y firma *access tokens* de vida corta (`15 min`) con los *claims* `sub`, `iss`, `aud`, `role` (`GRADUADO`, `EMPRESA`, `ADMIN`), `exp` y `jti`, junto con *refresh tokens* rotativos (`7 días`) almacenados como *hash* en `bd_identidad`.
   - Tanto Kong como los microservicios verifican la firma localmente usando únicamente la **clave pública RSA** (`JWT_PUBLIC_KEY_PATH` / endpoint `/.well-known/jwks.json`), de modo que si `servicio-identidad` cae temporalmente, las sesiones activas continúan operando sin interrupción.
   - Los microservicios aplican defensa en profundidad validando el rol y la propiedad del recurso (por ejemplo, que una empresa solo modifique o consulte postulantes de sus propias ofertas en `RF-07` y `RF-08`).
2. **Límites de solicitudes (*Rate Limiting*) con degradación tolerante:**
   - Se aplica `100 solicitudes/min` por consumidor autenticado en rutas de negocio y `10 solicitudes/min` por IP en `/api/v1/auth/login` para mitigar fuerza bruta, almacenando contadores en `redis-gateway` (instancia exclusiva que ningún microservicio comparte) y devolviendo `HTTP 429 Too Many Requests` con cabecera `Retry-After`.
   - El *plugin* opera con `fault_tolerant: true`: si `redis-gateway` falla, Kong registra la alerta y permite el paso del tráfico en lugar de provocar una caída global (`RNF-02`).
3. **Tiempos límite y manejo de servicios caídos en el Gateway:**
   - Cada *service* en `kong.yml` define `connect_timeout: 2000 ms`, `read_timeout: 3000 ms`, `write_timeout: 3000 ms` y `retries: 0` en operaciones `POST/PUT/DELETE` para evitar efectos duplicados. Si un microservicio está caído o vence su tiempo de espera, el cliente recibe una respuesta controlada `502 Bad Gateway` / `503 Service Unavailable` / `504 Gateway Timeout` con `X-Correlation-ID` sin exponer trazas internas ni direcciones IP de la red privada.

## Consecuencias
- **Positivas:** autenticación *stateless* rápida (~1–2 ms de sobrecarga en pasarela, compatible con $p95 \le 300\text{ ms}$ de `RNF-01`), protección anti-abuso declarativa y cero claves privadas expuestas en otros contenedores o en Git.
- **Negativas:** un *access token* emitido permanece válido hasta expirar sus `15 min` salvo lista de bloqueo explícita; requiere sincronizar la clave pública del consumidor JWT de Kong durante el arranque mediante variable de entorno o volumen compartido de solo lectura.
