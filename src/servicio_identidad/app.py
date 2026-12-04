"""API REST de servicio-identidad.

Ejecución desde la raíz, con las variables de .env.example definidas en el entorno:
    python -m uvicorn servicio_identidad.app:crear_app --factory --app-dir src --port 8080
"""
import logging
import uuid
from contextlib import asynccontextmanager

from fastapi import FastAPI, Request, Response

from . import base_datos
from .claves import cargar_claves
from .config import Configuracion, cargar_configuracion
from .errores import registrar_manejadores, respuesta_error
from .esquemas import LoginRequest, RefreshRequest, TokenResponse
from .servicio import ServicioIdentidad

logger = logging.getLogger("servicio_identidad")
CABECERA_CORRELACION = "X-Correlation-ID"


def _correlation_id(valor) -> str:
    try:
        return str(uuid.UUID(valor))
    except (ValueError, TypeError):
        return str(uuid.uuid4())


def crear_app(config: Configuracion | None = None) -> FastAPI:
    config = config or cargar_configuracion()
    claves = cargar_claves(config)
    pool = base_datos.crear_pool(config)
    servicio = ServicioIdentidad(config, pool, claves)

    @asynccontextmanager
    async def ciclo_de_vida(_app):
        pool.open(wait=True, timeout=15)
        try:
            base_datos.preparar(pool, config)
            yield
        finally:
            pool.close()

    # El contrato oficial es api/openapi.yaml; no se publica uno generado.
    app = FastAPI(title="servicio-identidad", lifespan=ciclo_de_vida, openapi_url=None)
    registrar_manejadores(app)

    @app.middleware("http")
    async def correlacion(request: Request, call_next):
        request.state.correlation_id = _correlation_id(request.headers.get(CABECERA_CORRELACION))
        try:
            respuesta = await call_next(request)
        except Exception:
            logger.exception("Error no controlado correlation_id=%s", request.state.correlation_id)
            respuesta = respuesta_error(request, 500)
        respuesta.headers[CABECERA_CORRELACION] = request.state.correlation_id
        return respuesta

    # Los endpoints son síncronos: FastAPI los ejecuta en hilos y Argon2 no bloquea el servidor.
    @app.post("/api/v1/auth/login")
    def iniciar_sesion(datos: LoginRequest, response: Response) -> TokenResponse:
        response.headers["Cache-Control"] = "no-store"
        return servicio.iniciar_sesion(datos.correo, datos.contrasena)

    @app.post("/api/v1/auth/refresh")
    def renovar_token(datos: RefreshRequest, response: Response) -> TokenResponse:
        response.headers["Cache-Control"] = "no-store"
        return servicio.renovar(datos.refreshToken)

    @app.get("/.well-known/jwks.json")
    def obtener_jwks() -> dict:
        return claves.jwks()

    @app.get("/health")
    def health() -> dict:
        base_datos.comprobar(pool)
        return {"status": "UP", "servicio": "servicio-identidad", "baseDatos": "UP"}

    return app
