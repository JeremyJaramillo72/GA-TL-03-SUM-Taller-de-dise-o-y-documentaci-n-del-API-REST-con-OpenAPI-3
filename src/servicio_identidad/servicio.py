"""Casos de uso: iniciar sesión y renovar tokens."""
import uuid

from psycopg_pool import ConnectionPool

from . import base_datos, contrasenas, tokens
from .claves import ParClaves
from .config import Configuracion
from .errores import NoAutenticado
from .esquemas import TokenResponse


class ServicioIdentidad:
    def __init__(self, config: Configuracion, pool: ConnectionPool, claves: ParClaves):
        self.config = config
        self.pool = pool
        self.claves = claves

    def iniciar_sesion(self, correo: str, contrasena: str) -> TokenResponse:
        # El hash se verifica fuera de la conexión para no ocupar el pool mientras calcula.
        with self.pool.connection() as con:
            cuenta = base_datos.buscar_cuenta(con, correo.lower())
        valida = contrasenas.verificar(cuenta and cuenta["contrasena_hash"], contrasena)
        # Mismo error para correo inexistente, clave errada o cuenta inactiva.
        if not valida or not cuenta["activa"]:
            raise NoAutenticado()

        nuevo_hash = None
        if contrasenas.requiere_actualizar(cuenta["contrasena_hash"]):
            nuevo_hash = contrasenas.generar_hash(contrasena)
        with self.pool.connection() as con:
            if nuevo_hash:
                base_datos.actualizar_hash(con, cuenta["id"], nuevo_hash)
            return self._emitir(con, cuenta["id"], cuenta["rol"], uuid.uuid4())

    def renovar(self, refresh_token: str) -> TokenResponse:
        with self.pool.connection() as con:
            actual = base_datos.bloquear_refresh(con, tokens.hash_refresh(refresh_token))
            respuesta = None
            if actual is None:
                pass
            elif actual["revocado"]:
                # Un token ya rotado volvió a usarse: posible robo, se cierra toda la sesión.
                base_datos.revocar_familia(con, actual["familia"])
            elif not actual["vencido"] and actual["activa"]:
                base_datos.revocar_refresh(con, actual["id"])
                respuesta = self._emitir(con, actual["cuenta_id"], actual["rol"], actual["familia"])
        # Se lanza fuera del bloque: una excepción adentro desharía la revocación.
        if respuesta is None:
            raise NoAutenticado()
        return respuesta

    def _emitir(self, con, cuenta_id, rol: str, familia) -> TokenResponse:
        refresh = tokens.generar_refresh()
        base_datos.guardar_refresh(
            con, cuenta_id, familia, tokens.hash_refresh(refresh), self.config.jwt_refresh_ttl_dias
        )
        return TokenResponse(
            accessToken=tokens.emitir_access(self.config, self.claves, cuenta_id, rol),
            refreshToken=refresh,
            expiresIn=self.config.jwt_access_ttl_min * 60,
        )
