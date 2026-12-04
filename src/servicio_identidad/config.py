"""Configuración leída solo desde variables de entorno (ver .env.example).

No existen valores por defecto para credenciales: si falta una, el servicio no arranca.
"""
import os
from dataclasses import dataclass, field

MARCADOR = "CHANGE_ME"
ROLES = ("GRADUADO", "EMPRESA", "ADMIN")


class ConfiguracionInvalida(RuntimeError):
    pass


@dataclass(frozen=True)
class CuentaDemo:
    correo: str
    contrasena: str = field(repr=False)
    rol: str


@dataclass(frozen=True)
class Configuracion:
    entorno: str
    db_host: str
    db_port: int
    db_nombre: str
    db_usuario: str
    db_contrasena: str = field(repr=False)
    jwt_issuer: str
    jwt_audience: str
    jwt_key_id: str
    jwt_access_ttl_min: int
    jwt_refresh_ttl_dias: int
    ruta_clave_privada: str
    ruta_clave_publica: str
    cuentas_demo: tuple = ()

    @property
    def es_desarrollo(self) -> bool:
        return self.entorno == "development"


def cargar_configuracion(env=None) -> Configuracion:
    env = os.environ if env is None else env
    # Sin APP_ENV se asume producción: es la opción más restrictiva.
    entorno = env.get("APP_ENV") or "production"

    def requerida(nombre):
        valor = env.get(nombre, "").strip()
        if not valor:
            raise ConfiguracionInvalida(f"Falta la variable de entorno {nombre}")
        if entorno != "development" and MARCADOR in valor:
            raise ConfiguracionInvalida(f"{nombre} conserva el valor de ejemplo")
        return valor

    def entero(nombre, defecto):
        try:
            valor = int(env.get(nombre) or defecto)
        except ValueError:
            raise ConfiguracionInvalida(f"{nombre} debe ser un número entero") from None
        if valor <= 0:
            raise ConfiguracionInvalida(f"{nombre} debe ser mayor que cero")
        return valor

    if env.get("JWT_ALGORITHM", "RS256") != "RS256":
        raise ConfiguracionInvalida("JWT_ALGORITHM solo admite RS256 (ADR-006)")

    return Configuracion(
        entorno=entorno,
        db_host=requerida("IDENTIDAD_DB_HOST"),
        db_port=entero("IDENTIDAD_DB_PORT", 5432),
        db_nombre=requerida("IDENTIDAD_DB_NAME"),
        db_usuario=requerida("IDENTIDAD_DB_USER"),
        db_contrasena=requerida("IDENTIDAD_DB_PASSWORD"),
        jwt_issuer=requerida("JWT_ISSUER"),
        jwt_audience=requerida("JWT_AUDIENCE"),
        jwt_key_id=requerida("JWT_KEY_ID"),
        jwt_access_ttl_min=entero("JWT_ACCESS_TTL_MIN", 15),
        jwt_refresh_ttl_dias=entero("JWT_REFRESH_TTL_DAYS", 7),
        ruta_clave_privada=requerida("JWT_PRIVATE_KEY_PATH"),
        ruta_clave_publica=requerida("JWT_PUBLIC_KEY_PATH"),
        cuentas_demo=_cuentas_demo(env) if entorno == "development" else (),
    )


def _cuentas_demo(env) -> tuple:
    """Cuentas ficticias para probar en local; nunca se crean fuera de desarrollo."""
    cuentas = []
    for prefijo, rol in (("GRAD", "GRADUADO"), ("EMP", "EMPRESA"), ("ADMIN", "ADMIN")):
        correo = env.get(f"DEMO_{prefijo}_EMAIL", "").strip()
        contrasena = env.get(f"DEMO_{prefijo}_INITIAL_SECRET", "")
        if correo and contrasena:
            cuentas.append(CuentaDemo(correo.lower(), contrasena, rol))
    return tuple(cuentas)
