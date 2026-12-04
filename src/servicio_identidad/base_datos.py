"""Acceso a bd_identidad (PostgreSQL). Todas las consultas usan parámetros."""
from pathlib import Path

from psycopg.rows import dict_row
from psycopg_pool import ConnectionPool

from .config import Configuracion
from .contrasenas import generar_hash

ESQUEMA = Path(__file__).with_name("esquema.sql")
# Identificador del candado que evita crear el esquema desde dos réplicas a la vez.
CANDADO_ESQUEMA = 320001


def crear_pool(config: Configuracion) -> ConnectionPool:
    """Crea el pool sin abrirlo; se abre al arrancar la aplicación."""
    return ConnectionPool(
        kwargs={
            "host": config.db_host,
            "port": config.db_port,
            "dbname": config.db_nombre,
            "user": config.db_usuario,
            "password": config.db_contrasena,
            "connect_timeout": 2,
            "options": "-c statement_timeout=2000",
            "row_factory": dict_row,
        },
        min_size=1,
        max_size=10,
        timeout=2,
        check=ConnectionPool.check_connection,
        open=False,
    )


def preparar(pool: ConnectionPool, config: Configuracion) -> None:
    """Crea las tablas y, solo en desarrollo, las cuentas de demostración."""
    with pool.connection() as con:
        con.execute("SELECT pg_advisory_xact_lock(%s)", (CANDADO_ESQUEMA,))
        con.execute(ESQUEMA.read_text(encoding="utf-8"))
        for cuenta in config.cuentas_demo:
            con.execute(
                "INSERT INTO cuentas (correo, contrasena_hash, rol) VALUES (%s, %s, %s) "
                "ON CONFLICT (correo) DO NOTHING",
                (cuenta.correo, generar_hash(cuenta.contrasena), cuenta.rol),
            )


def comprobar(pool: ConnectionPool) -> None:
    with pool.connection() as con:
        con.execute("SELECT 1")


def buscar_cuenta(con, correo: str):
    return con.execute(
        "SELECT id, contrasena_hash, rol, activa FROM cuentas WHERE correo = %s", (correo,)
    ).fetchone()


def actualizar_hash(con, cuenta_id, nuevo_hash: str) -> None:
    con.execute("UPDATE cuentas SET contrasena_hash = %s WHERE id = %s", (nuevo_hash, cuenta_id))


def guardar_refresh(con, cuenta_id, familia, token_hash: str, ttl_dias: int) -> None:
    con.execute(
        "INSERT INTO refresh_tokens (cuenta_id, familia, token_hash, expira_en) "
        "VALUES (%s, %s, %s, now() + make_interval(days => %s))",
        (cuenta_id, familia, token_hash, ttl_dias),
    )


def bloquear_refresh(con, token_hash: str):
    """Lee el token con FOR UPDATE: dos renovaciones simultáneas no pueden usarlo a la vez."""
    return con.execute(
        "SELECT r.id, r.cuenta_id, r.familia, r.revocado_en IS NOT NULL AS revocado, "
        "r.expira_en <= now() AS vencido, c.rol, c.activa "
        "FROM refresh_tokens r JOIN cuentas c ON c.id = r.cuenta_id "
        "WHERE r.token_hash = %s FOR UPDATE OF r",
        (token_hash,),
    ).fetchone()


def revocar_refresh(con, refresh_id) -> None:
    con.execute("UPDATE refresh_tokens SET revocado_en = now() WHERE id = %s", (refresh_id,))


def revocar_familia(con, familia) -> None:
    con.execute(
        "UPDATE refresh_tokens SET revocado_en = now() WHERE familia = %s AND revocado_en IS NULL",
        (familia,),
    )
