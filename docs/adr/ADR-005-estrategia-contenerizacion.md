# ADR-005: Estrategia de contenerización multi-stage, redes aisladas y orquestación Docker Compose

- **Estado:** Aceptado
- **Fecha:** 2026-12-02
- **Autor:** Luis Jeremy Jaramillo Acosta (Arquitecto)
- **Relacionado con:** Observación 3.4 de E1 (independencia del entorno local de Python) y `RNF-02`, `RNF-03`, `RNF-04`, `RNF-05`

## Contexto
En la evaluación de la Entrega 1 el docente señaló que el esqueleto funcional dependía de la instalación y versión local de Python descrita en el `README.md`. Para la Entrega 2 y la implementación de la Semana 7 (`PE-U2`), todo el ecosistema —API Gateway, siete microservicios, siete bases de datos PostgreSQL, Redis de pasarela y RabbitMQ— debe levantarse de forma determinista con un solo comando (`docker compose up`), impidiendo además a nivel de infraestructura que un microservicio pueda conectarse a la base de datos de otro y evitando publicar credenciales en el repositorio.

## Opciones consideradas
1. **Dockerfile de una sola etapa (`python:3.12`) y una red puente única (`default`) para todos los contenedores:** rápido de escribir, pero produce imágenes pesadas (> 1 GB por servicio con compiladores `gcc` y `grpcio-tools` en producción), ejecuta procesos como `root` y deja accesibles por red todas las bases PostgreSQL desde cualquier contenedor.
2. **Construcción *multi-stage* sobre `python:3.12-slim` con usuario sin privilegios (`appuser`) + segmentación de redes Docker por servicio, volúmenes nombrados, `.env.example` y *healthchecks* estrictos:** compila dependencias y *wheels* en una etapa `builder` descartable, copia solo el entorno virtual limpio a la etapa `runtime`, aísla cada PostgreSQL en su propia red privada y coordina el orden de arranque con `condition: service_healthy`.
3. **Orquestación directa en Kubernetes (Minikube/Kind) desde E2:** aporta autoescalado declarativo, pero introduce sobrecarga de manifiestos y memoria innecesaria para validar la arquitectura local en E2 cuando el requerimiento explícito es `docker compose up`.

## Decisión tomada
Adoptar la **opción 2** bajo cinco directrices obligatorias en todo el repositorio:

1. **`Dockerfile` *multi-stage* por cada servicio (`/src/<servicio>/Dockerfile`):**
   - **Etapa 1 (`builder` — `python:3.12-slim`):** instala herramientas de construcción necesarias, genera *stubs* Protobuf si aplica e instala dependencias en `/opt/venv` con `--no-cache-dir`.
   - **Etapa 2 (`runtime` — `python:3.12-slim`):** copia únicamente `/opt/venv` y el código fuente del servicio, crea el usuario de sistema `uid 10001` (`USER appuser`), define `PYTHONDONTWRITEBYTECODE=1` y `PYTHONUNBUFFERED=1` e incluye `HEALTHCHECK` nativo contra `/health`. Esto reduce el tamaño de imagen en más de un 60 % y disminuye la superficie de ataque al excluir compiladores y gestores innecesarios.
2. **Segmentación física de redes en `docker-compose.yml`:**
   - `net_edge`: conecta únicamente a `kong-gateway` y `redis-gateway`.
   - `net_servicios`: interconecta a `kong-gateway`, los microservicios que se comunican por HTTP/gRPC interno y `rabbitmq`.
   - Siete redes privadas de datos (`net_db_identidad`, `net_db_perfiles`, `net_db_ofertas`, `net_db_postulaciones`, `net_db_ingesta`, `net_db_notificaciones`, `net_db_reportes`, marcadas `internal: true`), donde solo participan cada microservicio y su respectivo contenedor `postgres:16-alpine`. De este modo, *database per service* queda garantizado también en la capa de red.
3. **Persistencia en volúmenes nombrados:** volúmenes dedicados (`vol_bd_identidad` … `vol_bd_reportes`, `vol_rabbitmq` y `vol_jwt_keys` de solo lectura para los verificadores) para conservar datos ante reinicios de contenedores (`RNF-05`, $\text{RTO} \le 5\text{ min}$).
4. **Gestión externa de variables y cero secretos versionados:** toda contraseña o parámetro sensible se inyecta mediante variables leídas desde `.env` (ignorado en `.gitignore`), distribuyendo en el repositorio únicamente `.env.example` con marcadores `CHANGE_ME_*`.
5. **Verificaciones de salud y orden determinista de arranque:** cada `postgres:16-alpine` usa `pg_isready`, `redis:7-alpine` usa `redis-cli ping`, `rabbitmq:3.13-management-alpine` usa `rabbitmq-diagnostics -q ping`, cada microservicio expone `/health` verificando conectividad real, y `kong-gateway` arranca con `kong health` tras `depends_on: condition: service_healthy`.

## Consecuencias
- **Positivas:** reproducibilidad exacta en cualquier máquina con Docker sin depender de la versión local de Python; cumplimiento verificable de usuario no privilegiado, imágenes livianas y aislamiento real de bases de datos; arranque ordenado sin errores de conexión en frío.
- **Negativas:** construir las imágenes por primera vez tarda algunos minutos adicionales mientras se descarga la capa base y se compila `/opt/venv` (mitigado por la caché de capas de Docker BuildKit); requiere al menos ~1,2 GB de RAM libre para mantener activos todos los contenedores con parámetros livianos (`postgres:16-alpine`).
