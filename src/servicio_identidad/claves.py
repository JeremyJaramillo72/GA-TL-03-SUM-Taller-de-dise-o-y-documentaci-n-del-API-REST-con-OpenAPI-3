"""Par de claves RSA para firmar JWT. Las claves viven fuera del código y de la imagen."""
import base64
import os
import tempfile
from dataclasses import dataclass, field

from cryptography.hazmat.primitives import serialization
from cryptography.hazmat.primitives.asymmetric import rsa

from .config import Configuracion, ConfiguracionInvalida

BITS_RSA = 2048


@dataclass(frozen=True)
class ParClaves:
    privada: rsa.RSAPrivateKey = field(repr=False)
    kid: str

    @property
    def publica(self) -> rsa.RSAPublicKey:
        return self.privada.public_key()

    def jwks(self) -> dict:
        numeros = self.publica.public_numbers()
        return {
            "keys": [
                {
                    "kty": "RSA",
                    "use": "sig",
                    "alg": "RS256",
                    "kid": self.kid,
                    "n": _base64url(numeros.n),
                    "e": _base64url(numeros.e),
                }
            ]
        }


def _base64url(numero: int) -> str:
    datos = numero.to_bytes((numero.bit_length() + 7) // 8, "big")
    return base64.urlsafe_b64encode(datos).rstrip(b"=").decode("ascii")


def cargar_claves(config: Configuracion) -> ParClaves:
    """Lee la clave privada; en desarrollo la genera en el volumen si todavía no existe."""
    if not os.path.isfile(config.ruta_clave_privada):
        if not config.es_desarrollo:
            raise ConfiguracionInvalida("No existe el archivo indicado en JWT_PRIVATE_KEY_PATH")
        _generar_privada(config.ruta_clave_privada)

    with open(config.ruta_clave_privada, "rb") as archivo:
        try:
            privada = serialization.load_pem_private_key(archivo.read(), password=None)
        except (ValueError, TypeError):
            raise ConfiguracionInvalida("La clave privada JWT no es un PEM válido") from None
    if not isinstance(privada, rsa.RSAPrivateKey) or privada.key_size < BITS_RSA:
        raise ConfiguracionInvalida(f"La clave JWT debe ser RSA de al menos {BITS_RSA} bits")

    if config.es_desarrollo:
        # Kong y los demás servicios solo leen este archivo público.
        publica = privada.public_key().public_bytes(
            serialization.Encoding.PEM, serialization.PublicFormat.SubjectPublicKeyInfo
        )
        _escribir(config.ruta_clave_publica, publica, 0o644)
    return ParClaves(privada, config.jwt_key_id)


def _generar_privada(ruta: str) -> None:
    clave = rsa.generate_private_key(public_exponent=65537, key_size=BITS_RSA)
    pem = clave.private_bytes(
        serialization.Encoding.PEM,
        serialization.PrivateFormat.PKCS8,
        serialization.NoEncryption(),
    )
    _escribir(ruta, pem, 0o600)


def _escribir(ruta: str, contenido: bytes, permisos: int) -> None:
    """Escritura atómica: nadie llega a leer un archivo a medio escribir."""
    carpeta = os.path.dirname(os.path.abspath(ruta))
    os.makedirs(carpeta, exist_ok=True)
    descriptor, temporal = tempfile.mkstemp(dir=carpeta)
    try:
        with os.fdopen(descriptor, "wb") as archivo:
            archivo.write(contenido)
        os.chmod(temporal, permisos)
        os.replace(temporal, ruta)
    except BaseException:
        if os.path.exists(temporal):
            os.remove(temporal)
        raise
