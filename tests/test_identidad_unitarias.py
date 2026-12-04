import os
import sys
import tempfile
import unittest
from datetime import datetime, timedelta, timezone

import jwt
from cryptography.hazmat.primitives import serialization
from cryptography.hazmat.primitives.asymmetric import rsa
from fastapi.testclient import TestClient

ROOT_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
SRC_DIR = os.path.join(ROOT_DIR, "src")
if SRC_DIR not in sys.path:
    sys.path.insert(0, SRC_DIR)

from servicio_identidad import contrasenas, tokens
from servicio_identidad.app import crear_app
from servicio_identidad.claves import cargar_claves
from servicio_identidad.config import ConfiguracionInvalida, cargar_configuracion


def entorno(carpeta, **cambios):
    base = {
        "APP_ENV": "development",
        "IDENTIDAD_DB_HOST": "localhost",
        "IDENTIDAD_DB_NAME": "bd_identidad_test",
        "IDENTIDAD_DB_USER": "usr_test",
        "IDENTIDAD_DB_PASSWORD": "clave-ficticia",
        "JWT_ISSUER": "https://identidad.prueba",
        "JWT_AUDIENCE": "bolsa-uteq-api",
        "JWT_KEY_ID": "kid-prueba",
        "JWT_PRIVATE_KEY_PATH": os.path.join(carpeta, "privada.pem"),
        "JWT_PUBLIC_KEY_PATH": os.path.join(carpeta, "publica.pem"),
    }
    base.update(cambios)
    return base


class CasoConCarpeta(unittest.TestCase):
    def setUp(self):
        temporal = tempfile.TemporaryDirectory()
        self.addCleanup(temporal.cleanup)
        self.carpeta = temporal.name

    def config(self, **cambios):
        return cargar_configuracion(entorno(self.carpeta, **cambios))


class TestConfiguracion(CasoConCarpeta):
    def test_variable_obligatoria_ausente(self):
        for nombre in ("IDENTIDAD_DB_PASSWORD", "JWT_PRIVATE_KEY_PATH", "JWT_ISSUER"):
            with self.subTest(nombre=nombre), self.assertRaises(ConfiguracionInvalida):
                self.config(**{nombre: ""})

    def test_produccion_rechaza_marcadores_y_no_crea_cuentas_demo(self):
        with self.assertRaises(ConfiguracionInvalida):
            self.config(APP_ENV="production", IDENTIDAD_DB_PASSWORD="CHANGE_ME_X")
        demo = {"DEMO_ADMIN_EMAIL": "a@uteq.edu.ec", "DEMO_ADMIN_INITIAL_SECRET": "x"}
        self.assertEqual(self.config(APP_ENV="production", **demo).cuentas_demo, ())
        self.assertEqual(self.config(**demo).cuentas_demo[0].rol, "ADMIN")

    def test_sin_app_env_se_asume_produccion(self):
        self.assertFalse(self.config(APP_ENV="").es_desarrollo)

    def test_solo_rs256(self):
        with self.assertRaises(ConfiguracionInvalida):
            self.config(JWT_ALGORITHM="HS256")

    def test_repr_no_expone_la_contrasena(self):
        self.assertNotIn("clave-ficticia", repr(self.config()))


class TestContrasenas(unittest.TestCase):
    def test_hash_argon2id_con_sal_aleatoria(self):
        uno, dos = contrasenas.generar_hash("Clave-1"), contrasenas.generar_hash("Clave-1")
        self.assertTrue(uno.startswith("$argon2id$"))
        self.assertNotEqual(uno, dos)
        self.assertTrue(contrasenas.verificar(uno, "Clave-1"))
        self.assertFalse(contrasenas.verificar(uno, "clave-1"))

    def test_cuenta_inexistente_o_hash_corrupto(self):
        self.assertFalse(contrasenas.verificar(None, "cuenta-inexistente"))
        self.assertFalse(contrasenas.verificar("no-es-un-hash", "x"))


class TestClavesYTokens(CasoConCarpeta):
    def test_desarrollo_genera_y_reutiliza_el_par(self):
        config = self.config()
        primera, segunda = cargar_claves(config), cargar_claves(config)
        self.assertEqual(primera.jwks(), segunda.jwks())
        self.assertEqual(primera.privada.key_size, 2048)
        with open(config.ruta_clave_publica, "rb") as archivo:
            publica = serialization.load_pem_public_key(archivo.read())
        self.assertEqual(publica.public_numbers(), primera.publica.public_numbers())

    def test_produccion_exige_la_clave_montada(self):
        with self.assertRaises(ConfiguracionInvalida):
            cargar_claves(self.config(APP_ENV="production"))
        self.assertEqual(os.listdir(self.carpeta), [])

    def test_pem_invalido(self):
        config = self.config()
        with open(config.ruta_clave_privada, "w") as archivo:
            archivo.write("no es un PEM")
        with self.assertRaises(ConfiguracionInvalida):
            cargar_claves(config)

    def test_access_token_verificable_con_jwks(self):
        config = self.config()
        claves = cargar_claves(config)
        token = tokens.emitir_access(config, claves, "cuenta-1", "GRADUADO")
        self.assertEqual(jwt.get_unverified_header(token)["kid"], "kid-prueba")
        jwk = jwt.PyJWKSet.from_dict(claves.jwks()).keys[0]
        datos = tokens.verificar_access(config, jwk.key, token)
        self.assertEqual((datos["sub"], datos["role"]), ("cuenta-1", "GRADUADO"))
        self.assertEqual(datos["exp"] - datos["iat"], 15 * 60)

    def test_rechaza_tokens_manipulados(self):
        config = self.config()
        claves = cargar_claves(config)
        ajena = rsa.generate_private_key(public_exponent=65537, key_size=2048)
        ahora = datetime.now(timezone.utc)
        base = {
            "sub": "1", "iss": config.jwt_issuer, "aud": config.jwt_audience, "role": "ADMIN",
            "iat": ahora, "exp": ahora + timedelta(minutes=5), "jti": "1",
        }
        casos = {
            "otra clave": jwt.encode(base, ajena, algorithm="RS256"),
            "sin firma": jwt.encode(base, None, algorithm="none"),
            "vencido": jwt.encode({**base, "exp": ahora - timedelta(1)}, claves.privada, "RS256"),
            "audiencia": jwt.encode({**base, "aud": "otra"}, claves.privada, "RS256"),
            "emisor": jwt.encode({**base, "iss": "otro"}, claves.privada, "RS256"),
        }
        self.assertTrue(
            tokens.verificar_access(config, claves.publica, jwt.encode(base, claves.privada, "RS256"))
        )
        for nombre, token in casos.items():
            with self.subTest(nombre), self.assertRaises(jwt.PyJWTError):
                tokens.verificar_access(config, claves.publica, token)

    def test_refresh_aleatorio_y_guardado_como_hash(self):
        self.assertNotEqual(tokens.generar_refresh(), tokens.generar_refresh())
        self.assertEqual(len(tokens.hash_refresh("abc")), 64)


class TestApiSinBaseDeDatos(CasoConCarpeta):
    """Sin `with` no se ejecuta el arranque, así que el pool está cerrado como si cayera la BD."""

    def setUp(self):
        super().setUp()
        self.cliente = TestClient(crear_app(self.config()))

    def test_jwks_no_depende_de_la_base_ni_expone_la_clave_privada(self):
        respuesta = self.cliente.get("/.well-known/jwks.json")
        self.assertEqual(respuesta.status_code, 200)
        self.assertEqual(set(respuesta.json()["keys"][0]), {"kty", "use", "alg", "kid", "n", "e"})

    def test_503_controlado(self):
        credenciales = {"correo": "a@uteq.edu.ec", "contrasena": "x"}
        for respuesta in (
            self.cliente.get("/health"),
            self.cliente.post("/api/v1/auth/login", json=credenciales),
            self.cliente.post("/api/v1/auth/refresh", json={"refreshToken": "x"}),
        ):
            self.assertEqual(respuesta.status_code, 503)
            self.assertEqual(respuesta.json()["codigo"], "SERVICIO_NO_DISPONIBLE")
            self.assertEqual(respuesta.headers["Retry-After"], "30")

    def test_validacion_400_sin_devolver_la_contrasena(self):
        casos = [
            {"contrasena": "Secreta-123"},
            {"correo": "sin-arroba", "contrasena": "Secreta-123"},
            {"correo": "a\x00@uteq.edu.ec", "contrasena": "Secreta-123"},
            {"correo": "a@uteq.edu.ec", "contrasena": ["Secreta-123"]},
            {"correo": "a@uteq.edu.ec", "contrasena": "Secreta-123", "rol": "ADMIN"},
            {"correo": "a@uteq.edu.ec", "contrasena": "Secreta-123", "codigoTotp": "12"},
        ]
        for cuerpo in casos:
            with self.subTest(cuerpo=cuerpo):
                respuesta = self.cliente.post("/api/v1/auth/login", json=cuerpo)
                self.assertEqual(respuesta.status_code, 400)
                self.assertTrue(respuesta.json()["detalles"])
                self.assertNotIn("Secreta-123", respuesta.text)
        roto = self.cliente.post(
            "/api/v1/auth/login", content="{", headers={"Content-Type": "application/json"}
        )
        self.assertEqual(roto.status_code, 400)

    def test_errores_http_con_formato_unico(self):
        self.assertEqual(self.cliente.get("/no-existe").json()["codigo"], "RECURSO_NO_ENCONTRADO")
        self.assertEqual(self.cliente.get("/api/v1/auth/login").json()["status"], 405)

    def test_correlation_id(self):
        propio = "1d2c3b4a-5f6e-4d7c-8b9a-0f1e2d3c4b11"
        for enviado in (propio, "no-es-uuid"):
            respuesta = self.cliente.get("/health", headers={"X-Correlation-ID": enviado})
            recibido = respuesta.headers["X-Correlation-ID"]
            self.assertEqual(recibido == propio, enviado == propio)
            self.assertEqual(respuesta.json()["correlationId"], recibido)


if __name__ == "__main__":
    unittest.main()
