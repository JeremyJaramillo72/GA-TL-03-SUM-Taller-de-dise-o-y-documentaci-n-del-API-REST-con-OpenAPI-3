"""Formato único ErrorResponse de api/openapi.yaml."""
import logging
from datetime import datetime, timezone

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from psycopg import OperationalError
from starlette.exceptions import HTTPException

logger = logging.getLogger("servicio_identidad")

ERRORES = {
    400: ("SOLICITUD_INVALIDA", "La solicitud contiene campos inválidos."),
    401: ("NO_AUTENTICADO", "Credenciales o token no válidos."),
    404: ("RECURSO_NO_ENCONTRADO", "El recurso solicitado no existe."),
    405: ("METODO_NO_PERMITIDO", "El método HTTP no está permitido para este recurso."),
    500: ("ERROR_INTERNO", "Ocurrió un error inesperado."),
    503: ("SERVICIO_NO_DISPONIBLE", "El servicio no está disponible temporalmente."),
}


class NoAutenticado(Exception):
    pass


def respuesta_error(request: Request, status: int, detalles=None, cabeceras=None) -> JSONResponse:
    codigo, mensaje = ERRORES.get(status, ("ERROR_HTTP", "No se pudo procesar la solicitud."))
    return JSONResponse(
        status_code=status,
        headers=cabeceras,
        content={
            "timestamp": datetime.now(timezone.utc).isoformat().replace("+00:00", "Z"),
            "status": status,
            "codigo": codigo,
            "mensaje": mensaje,
            "path": request.url.path,
            "correlationId": request.state.correlation_id,
            "detalles": detalles or [],
        },
    )


def registrar_manejadores(app: FastAPI) -> None:
    @app.exception_handler(RequestValidationError)
    async def solicitud_invalida(request, error):
        # Solo se informa el campo: nunca se devuelve el valor (puede ser una contraseña).
        detalles = [
            {
                "campo": ".".join(str(p) for p in e["loc"] if p != "body") or "cuerpo",
                "mensaje": "El campo es obligatorio."
                if e["type"] == "missing"
                else "El valor no es válido.",
            }
            for e in error.errors()
        ]
        return respuesta_error(request, 400, detalles)

    @app.exception_handler(NoAutenticado)
    async def no_autenticado(request, error):
        return respuesta_error(request, 401)

    @app.exception_handler(HTTPException)
    async def error_http(request, error):
        return respuesta_error(request, error.status_code, cabeceras=error.headers)

    @app.exception_handler(OperationalError)
    async def base_no_disponible(request, error):
        logger.error(
            "bd_identidad no disponible (%s) correlation_id=%s",
            type(error).__name__,
            request.state.correlation_id,
        )
        return respuesta_error(request, 503, cabeceras={"Retry-After": "30"})
