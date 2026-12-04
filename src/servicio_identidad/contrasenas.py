"""Hash de contraseñas con Argon2id (RNF-04). La contraseña en claro nunca se guarda."""
from argon2 import PasswordHasher
from argon2.exceptions import InvalidHashError, VerificationError
from argon2.low_level import Type

# Parámetros mínimos recomendados por OWASP para Argon2id: 19 MiB, 2 iteraciones.
_hasher = PasswordHasher(time_cost=2, memory_cost=19456, parallelism=1, type=Type.ID)

# Se verifica cuando el correo no existe, para que la respuesta tarde lo mismo
# y no revele qué correos están registrados.
_HASH_SENUELO = _hasher.hash("cuenta-inexistente")


def generar_hash(contrasena: str) -> str:
    return _hasher.hash(contrasena)


def verificar(hash_guardado, contrasena: str) -> bool:
    try:
        coincide = _hasher.verify(hash_guardado or _HASH_SENUELO, contrasena)
    except (VerificationError, InvalidHashError):
        return False
    return coincide and hash_guardado is not None


def requiere_actualizar(hash_guardado: str) -> bool:
    return _hasher.check_needs_rehash(hash_guardado)
