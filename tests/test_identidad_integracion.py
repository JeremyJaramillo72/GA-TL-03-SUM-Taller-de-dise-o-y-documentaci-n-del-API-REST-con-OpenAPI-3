"""Pruebas de servicio-identidad contra PostgreSQL real.

Se omiten si no se define IDENTIDAD_TEST_DATABASE_URL. La base se vacía en cada prueba,
por eso su nombre debe terminar en _test.
"""
import os
import sys
import tempfile
import unittest
from concurrent.futures import ThreadPoolExecutor

import psycopg
import yaml
from fastapi.testclient import TestClient
from openapi_schema_validator import OAS30Validator, oas30_format_checker
from psycopg.conninfo import conninfo_to_dict

ROOT_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
SRC_DIR = os.path.join(ROOT_DIR, "src")
if SRC_DIR not in sys.path:
    sys.path.insert(0, SRC_DIR)

from servicio_identidad import tokens
from servicio_identidad.app import crear_app
from servicio_identidad.claves import cargar_claves
from servicio_identidad.config import cargar_configuracion

URL = os.getenv("IDENTIDAD_TEST_DATABASE_URL")
CORREO = "graduado.demo@uteq.edu.ec"
CLAVE = "Clave-Ejemplo-2026"


@unittest.skipUnless(URL, "Definir IDENTIDAD_TEST_DATABASE_URL para probar con PostgreSQL")
class TestIdentidadPostgres(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        datos = conninfo_to_dict(URL)
        if not datos["dbname"].endswith("_test"):
            raise RuntimeError("El nombre de la base de pruebas debe terminar en _test")
        carpeta = tempfile.TemporaryDirectory()
        cls.addClassCleanup(carpeta.cleanup)
        cls.config = cargar_configuracion({
            "APP_ENV": "development",
            "IDENTIDAD_DB_HOST": datos["host"],
            "IDENTIDAD_DB_PORT": str(datos.get("port", 5432)),
            "IDENTIDAD_DB_NAME": datos["dbname"],
            "IDENTIDAD_DB_USER": datos["user"],
            "IDENTIDAD_DB_PASSWORD": datos["password"],
            "JWT_ISSUER": "https://identidad.prueba",
            "JWT_AUDIENCE": "bolsa-uteq-api",
            "JWT_KEY_ID": "kid-prueba",
            "JWT_PRIVATE_KEY_PATH": os.path.join(carpeta.name, "privada.pem"),
            "JWT_PUBLIC_KEY_PATH": os.path.join(carpeta.name, "publica.pem"),
            "DEMO_GRAD_EMAIL": CORREO,
            "DEMO_GRAD_INITIAL_SECRET": CLAVE,
        })
        with open(os.path.join(ROOT_DIR, "api", "openapi.yaml"), encoding="utf-8") as archivo:
            cls.esquemas = yaml.safe_load(archivo)["components"]["schemas"]

    def setUp(self):
        self.ejecutar("DROP TABLE IF EXISTS refresh_tokens, cuentas")
        contexto = TestClient(crear_app(self.config))
        self.cliente = contexto.__enter__()
        self.addCleanup(contexto.__exit__, None, None, None)

    def ejecutar(self, sql, parametros=None):
        with psycopg.connect(URL) as con:
            cursor = con.execute(sql, parametros)
            return cursor.fetchall() if cursor.description else None

    def login(self, correo=CORREO, contrasena=CLAVE):
        return self.cliente.post(
            "/api/v1/auth/login", json={"correo": correo, "contrasena": contrasena}
        )

    def refresh(self, token):
        return self.cliente.post("/api/v1/auth/refresh", json={"refreshToken": token})

    def cumple(self, respuesta, esquema):
        validador = OAS30Validator(self.esquemas[esquema], format_checker=oas30_format_checker)
        self.assertEqual([e.message for e in validador.iter_errors(respuesta.json())], [])
        self.assertIn("X-Correlation-ID", respuesta.headers)

    def test_health_y_jwks(self):
        self.assertEqual(self.cliente.get("/health").status_code, 200)
        self.cumple(self.cliente.get("/.well-known/jwks.json"), "Jwks")

    def test_login_correcto(self):
        respuesta = self.login(CORREO.upper())
        self.assertEqual(respuesta.status_code, 200)
        self.cumple(respuesta, "TokenResponse")
        self.assertEqual(respuesta.json()["expiresIn"], 900)
        self.assertEqual(respuesta.headers["Cache-Control"], "no-store")
        publica = cargar_claves(self.config).publica
        datos = tokens.verificar_access(self.config, publica, respuesta.json()["accessToken"])
        self.assertEqual(datos["role"], "GRADUADO")

    def test_nada_sensible_en_claro(self):
        refresh = self.login().json()["refreshToken"]
        (hash_clave,), = self.ejecutar("SELECT contrasena_hash FROM cuentas")
        (hash_token,), = self.ejecutar("SELECT token_hash FROM refresh_tokens")
        self.assertTrue(hash_clave.startswith("$argon2id$"))
        self.assertEqual(hash_token, tokens.hash_refresh(refresh))

    def test_login_401_identico_en_todos_los_casos(self):
        respuestas = [self.login(contrasena="mala"), self.login("nadie@uteq.edu.ec")]
        self.ejecutar("UPDATE cuentas SET activa = FALSE")
        respuestas.append(self.login())
        for respuesta in respuestas:
            self.assertEqual(respuesta.status_code, 401)
            self.cumple(respuesta, "ErrorResponse")
        self.assertEqual(len({r.json()["mensaje"] for r in respuestas}), 1)

    def test_refresh_rota_el_token(self):
        viejo = self.login().json()["refreshToken"]
        respuesta = self.refresh(viejo)
        self.assertEqual(respuesta.status_code, 200)
        self.cumple(respuesta, "TokenResponse")
        self.assertNotEqual(respuesta.json()["refreshToken"], viejo)

    def test_reutilizar_un_refresh_revoca_la_sesion_pero_no_otras(self):
        viejo = self.login().json()["refreshToken"]
        otra_sesion = self.login().json()["refreshToken"]
        nuevo = self.refresh(viejo).json()["refreshToken"]
        self.assertEqual(self.refresh(viejo).status_code, 401)
        self.assertEqual(self.refresh(nuevo).status_code, 401)
        self.assertEqual(self.refresh(otra_sesion).status_code, 200)

    def test_refresh_desconocido_vencido_o_cuenta_inactiva(self):
        self.assertEqual(self.refresh("desconocido").status_code, 401)
        vencido = self.login().json()["refreshToken"]
        self.ejecutar("UPDATE refresh_tokens SET expira_en = now() - interval '1 second'")
        self.assertEqual(self.refresh(vencido).status_code, 401)
        inactivo = self.login().json()["refreshToken"]
        self.ejecutar("UPDATE cuentas SET activa = FALSE")
        self.assertEqual(self.refresh(inactivo).status_code, 401)

    def test_renovaciones_simultaneas_solo_una_gana(self):
        token = self.login().json()["refreshToken"]
        with ThreadPoolExecutor(5) as hilos:
            codigos = list(hilos.map(lambda _: self.refresh(token).status_code, range(5)))
        self.assertEqual(sorted(codigos), [200, 401, 401, 401, 401])

    def test_reiniciar_conserva_cuentas_y_sesiones(self):
        token = self.login().json()["refreshToken"]
        with TestClient(crear_app(self.config)) as reiniciado:
            respuesta = reiniciado.post("/api/v1/auth/refresh", json={"refreshToken": token})
        self.assertEqual(respuesta.status_code, 200)
        self.assertEqual(self.ejecutar("SELECT count(*) FROM cuentas"), [(1,)])


if __name__ == "__main__":
    unittest.main()
