"""Emisión de access tokens (JWT RS256) y refresh tokens opacos (ADR-006)."""
import hashlib
import secrets
import uuid
from datetime import datetime, timedelta, timezone

import jwt

from .claves import ParClaves
from .config import Configuracion

ALGORITMO = "RS256"


def emitir_access(config: Configuracion, claves: ParClaves, cuenta_id, rol: str) -> str:
    ahora = datetime.now(timezone.utc)
    datos = {
        "sub": str(cuenta_id),
        "iss": config.jwt_issuer,
        "aud": config.jwt_audience,
        "role": rol,
        "iat": ahora,
        "exp": ahora + timedelta(minutes=config.jwt_access_ttl_min),
        "jti": str(uuid.uuid4()),
    }
    return jwt.encode(datos, claves.privada, algorithm=ALGORITMO, headers={"kid": claves.kid})


def verificar_access(config: Configuracion, clave_publica, token: str) -> dict:
    """Valida firma, emisor, audiencia y vigencia. El algoritmo está fijado a RS256."""
    return jwt.decode(
        token,
        clave_publica,
        algorithms=[ALGORITMO],
        issuer=config.jwt_issuer,
        audience=config.jwt_audience,
        options={"require": ["sub", "iss", "aud", "role", "iat", "exp", "jti"]},
    )


def generar_refresh() -> str:
    return secrets.token_urlsafe(48)


def hash_refresh(token: str) -> str:
    # SHA-256 basta: el token es aleatorio de 384 bits, no una contraseña humana.
    return hashlib.sha256(token.encode("utf-8")).hexdigest()
