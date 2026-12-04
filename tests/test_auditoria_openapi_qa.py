import os
import sys
import unittest

import yaml
from openapi_schema_validator import OAS30Validator, oas30_format_checker
from openapi_spec_validator import validate

ROOT_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
GENERATED_DIR = os.path.join(ROOT_DIR, "src", "generated")
if GENERATED_DIR not in sys.path:
    sys.path.insert(0, GENERATED_DIR)

import bolsa_uteq_pb2

METODOS = {"get", "post", "put", "patch", "delete"}
RESPUESTAS_ESTANDAR = {
    "SolicitudInvalida",
    "NoAutenticado",
    "Prohibido",
    "NoEncontrado",
    "Conflicto",
    "ArchivoDemasiadoGrande",
    "LimiteExcedido",
    "ServicioNoDisponible",
    "ErrorInesperado",
}
CORRELATION_ID_EJEMPLO = "1d2c3b4a-5f6e-4d7c-8b9a-0f1e2d3c4b11"


class TestAuditoriaOpenApiQA(unittest.TestCase):
    """Auditoría QA de api/openapi.yaml (Issue #36). Complementa a test_contrato_openapi.py."""

    @classmethod
    def setUpClass(cls):
        with open(os.path.join(ROOT_DIR, "api", "openapi.yaml"), encoding="utf-8") as archivo:
            cls.spec = yaml.safe_load(archivo)
        cls.env = cls._leer_env_example()
        cls.operaciones = {}
        for ruta, item in cls.spec["paths"].items():
            for metodo, operacion in item.items():
                if metodo in METODOS:
                    cls.operaciones[operacion["operationId"]] = (ruta, metodo, item, operacion)

    @staticmethod
    def _leer_env_example():
        valores = {}
        with open(os.path.join(ROOT_DIR, ".env.example"), encoding="utf-8") as archivo:
            for linea in archivo:
                linea = linea.strip()
                if linea and not linea.startswith("#") and "=" in linea:
                    clave, valor = linea.split("=", 1)
                    valores[clave.strip()] = valor.strip()
        return valores

    def _resolver(self, nodo):
        while isinstance(nodo, dict) and "$ref" in nodo:
            destino = self.spec
            for parte in nodo["$ref"].removeprefix("#/").split("/"):
                destino = destino[parte]
            nodo = destino
        return nodo

    def _expandir(self, nodo):
        nodo = self._resolver(nodo)
        if isinstance(nodo, dict):
            return {clave: self._expandir(valor) for clave, valor in nodo.items()}
        if isinstance(nodo, list):
            return [self._expandir(valor) for valor in nodo]
        return nodo

    def _validador(self, nombre_esquema):
        esquema = self._expandir(self.spec["components"]["schemas"][nombre_esquema])
        return OAS30Validator(esquema, format_checker=oas30_format_checker)

    def _parametros(self, item, operacion):
        crudos = list(item.get("parameters", [])) + list(operacion.get("parameters", []))
        return [self._resolver(p) for p in crudos]

    def _oferta_valida(self):
        return {
            "titulo": "Desarrollador Backend Junior",
            "descripcion": "Desarrollo de APIs REST en Python.",
            "carrera": "Ingeniería en Software",
            "requisitos": ["Python", "SQL"],
            "ubicacion": "Quevedo",
            "modalidad": "HIBRIDO",
            "fechaCierre": "2027-01-15",
        }

    def test_validacion_openapi_spec_validator_cero_errores(self):
        validate(self.spec)
        self.assertEqual(self.spec["openapi"], "3.0.3")
        self.assertEqual(len(self.spec["paths"]), 18)
        self.assertEqual(len(self.operaciones), 24)
        for ruta, metodo, _, operacion in self.operaciones.values():
            with self.subTest(operacion=operacion["operationId"]):
                self.assertNotIn("422", operacion["responses"], f"{metodo.upper()} {ruta}")

    def test_esquema_error_response_estricto_y_respuestas_estandar(self):
        esquema = self.spec["components"]["schemas"]["ErrorResponse"]
        self.assertIs(esquema["additionalProperties"], False)
        self.assertEqual(
            set(esquema["required"]),
            {"timestamp", "status", "codigo", "mensaje", "path", "correlationId", "detalles"},
        )
        propiedades = esquema["properties"]
        self.assertEqual((propiedades["status"]["minimum"], propiedades["status"]["maximum"]), (400, 599))
        self.assertEqual(propiedades["codigo"]["pattern"], "^[A-Z_]+$")
        self.assertEqual(propiedades["correlationId"]["format"], "uuid")
        self.assertEqual(propiedades["timestamp"]["format"], "date-time")
        detalle = propiedades["detalles"]["items"]
        self.assertIs(detalle["additionalProperties"], False)
        self.assertEqual(detalle["required"], ["campo", "mensaje"])

        respuestas = self.spec["components"]["responses"]
        self.assertEqual(set(respuestas), RESPUESTAS_ESTANDAR)
        for nombre, respuesta in respuestas.items():
            with self.subTest(respuesta=nombre):
                referencia = respuesta["content"]["application/json"]["schema"]["$ref"]
                self.assertEqual(referencia, "#/components/schemas/ErrorResponse")
                self.assertIn("X-Correlation-ID", respuesta["headers"])
        for nombre in ("LimiteExcedido", "ServicioNoDisponible"):
            self.assertIn("Retry-After", respuestas[nombre]["headers"])

        validador = self._validador("ErrorResponse")
        valido = {
            "timestamp": "2026-12-02T16:30:00Z",
            "status": 409,
            "codigo": "CONFLICTO",
            "mensaje": "La operación no es posible en el estado actual del recurso.",
            "path": "/api/v1/postulaciones",
            "correlationId": CORRELATION_ID_EJEMPLO,
            "detalles": [],
        }
        self.assertTrue(validador.is_valid(valido))
        sin_correlacion = {k: v for k, v in valido.items() if k != "correlationId"}
        invalidos = {
            "sin correlationId": sin_correlacion,
            "status de éxito": {**valido, "status": 200},
            "codigo en minúsculas": {**valido, "codigo": "error_malo"},
            "campo no declarado": {**valido, "extra": True},
            "detalle incompleto": {**valido, "detalles": [{"campo": "titulo"}]},
        }
        for caso, payload in invalidos.items():
            with self.subTest(caso=caso):
                self.assertFalse(validador.is_valid(payload))

    def test_cabeceras_trazabilidad_location_e_idempotencia(self):
        for ruta, item in self.spec["paths"].items():
            if not ruta.startswith("/api/v1/"):
                continue
            for metodo, operacion in item.items():
                if metodo not in METODOS:
                    continue
                with self.subTest(operacion=operacion["operationId"]):
                    parametros = self._parametros(item, operacion)
                    correlacion = [p for p in parametros if p["name"] == "X-Correlation-ID"]
                    self.assertEqual(len(correlacion), 1)
                    self.assertEqual(correlacion[0]["in"], "header")
                    self.assertEqual(correlacion[0]["schema"]["format"], "uuid")
                    for codigo, respuesta in operacion["responses"].items():
                        cabeceras = self._resolver(respuesta).get("headers", {})
                        self.assertIn("X-Correlation-ID", cabeceras, f"{operacion['operationId']} {codigo}")

        for identificador in ("registrarCuenta", "crearOferta", "crearPostulacion"):
            with self.subTest(creacion=identificador):
                respuesta = self.operaciones[identificador][3]["responses"]["201"]
                self.assertIn("Location", respuesta["headers"])

        _, _, item, crear = self.operaciones["crearPostulacion"]
        clave = [p for p in self._parametros(item, crear) if p["name"] == "Idempotency-Key"]
        self.assertEqual(len(clave), 1)
        self.assertEqual(clave[0]["in"], "header")
        self.assertIs(clave[0]["required"], True)
        self.assertEqual(clave[0]["schema"]["format"], "uuid")
        self.assertTrue({"200", "201", "409"} <= set(crear["responses"]))

    def test_cobertura_rf01_a_rf10_y_coherencia_adr_proto(self):
        ops = self.operaciones
        esquemas = self.spec["components"]["schemas"]

        def roles(identificador):
            return ops[identificador][3]["x-roles"]

        # RF-01 registro, perfil y hoja de vida PDF
        for identificador in ("registrarCuenta", "obtenerMiPerfil", "guardarMiPerfil", "subirMiCv", "descargarCv"):
            self.assertIn(identificador, ops)
        self.assertIn("application/pdf", ops["subirMiCv"][3]["requestBody"]["content"])
        self.assertIn("413", ops["subirMiCv"][3]["responses"])
        self.assertIn("application/pdf", self._resolver(ops["descargarCv"][3]["responses"]["200"])["content"])

        # RF-02 y RF-05 verificación por gRPC antes de postular
        descripcion = ops["crearPostulacion"][3]["description"]
        self.assertIn("PerfilService", descripcion)
        self.assertIn("OfertaService", descripcion)

        # RF-03 búsqueda y filtros
        _, _, item_ofertas, listar = ops["listarOfertas"]
        nombres = {p["name"] for p in self._parametros(item_ofertas, listar)}
        self.assertTrue(
            {"page", "size", "texto", "carrera", "ubicacion", "modalidad", "origen", "estado"} <= nombres
        )
        self.assertIn("obtenerOferta", ops)

        # RF-04 favoritos
        for identificador in ("listarFavoritos", "agregarFavorito", "quitarFavorito"):
            self.assertIn(identificador, ops)

        # RF-06 seguimiento de postulaciones
        for identificador in ("listarPostulaciones", "obtenerPostulacion"):
            self.assertIn(identificador, ops)
        self.assertTrue({"estado", "historial"} <= set(esquemas["Postulacion"]["required"]))
        self.assertEqual(
            set(esquemas["EstadoPostulacion"]["enum"]),
            {"ENVIADA", "EN_REVISION", "SELECCIONADA", "CERRADA"},
        )

        # RF-07 publicación, actualización y cierre por la empresa
        for identificador in ("crearOferta", "actualizarOferta", "cerrarOferta"):
            self.assertIn("EMPRESA", roles(identificador))

        # RF-08 revisión de postulantes por la empresa
        for identificador in ("obtenerPerfil", "descargarCv", "cambiarEstadoPostulacion"):
            self.assertIn("EMPRESA", roles(identificador))

        # RF-09 validación administrativa, reportes y auditoría solo para ADMIN
        for identificador in ("revisarOferta", "reporteEmpleabilidad", "listarAuditoria"):
            self.assertEqual(roles(identificador), ["ADMIN"])

        # RF-10 oferta externa con fuente y enlace original
        propiedades = esquemas["Oferta"]["properties"]
        self.assertEqual(set(esquemas["OrigenOferta"]["enum"]), {"INTERNA", "EXTERNA"})
        self.assertIs(propiedades["fuente"]["nullable"], True)
        self.assertIs(propiedades["enlaceOriginal"]["nullable"], True)
        self.assertEqual(propiedades["enlaceOriginal"]["format"], "uri")

        # ADR-003: un tag por cada servicio expuesto por el Gateway
        etiquetas = {t["name"] for t in self.spec["tags"]}
        self.assertEqual(etiquetas, {"Identidad", "Perfiles", "Ofertas", "Postulaciones", "Reportes"})

        # ADR-004 y .env.example: parámetros de JWT coherentes con el contrato
        ejemplo_jwks = ops["obtenerJwks"][3]["responses"]["200"]["content"]["application/json"]["example"]
        self.assertEqual(ejemplo_jwks["keys"][0]["kid"], self.env["JWT_KEY_ID"])
        self.assertEqual(esquemas["Jwks"]["properties"]["keys"]["items"]["properties"]["alg"]["enum"], [self.env["JWT_ALGORITHM"]])
        self.assertEqual(esquemas["TokenResponse"]["properties"]["expiresIn"]["example"], int(self.env["JWT_ACCESS_TTL_MIN"]) * 60)

        # proto: mismos estados de oferta
        en_proto = set(bolsa_uteq_pb2.EstadoOferta.keys()) - {"ESTADO_OFERTA_NO_ESPECIFICADO"}
        self.assertEqual(set(esquemas["EstadoOferta"]["enum"]), en_proto)

    def test_rechazo_payloads_invalidos_en_esquemas_criticos(self):
        registro = {"correo": "graduado.demo@uteq.edu.ec", "contrasena": "Clave-Ejemplo-2026", "rol": "GRADUADO"}
        login = {"correo": "graduado.demo@uteq.edu.ec", "contrasena": "Clave-Ejemplo-2026"}
        oferta = self._oferta_valida()
        postulacion = {"ofertaId": "3f2a9c10-1b7e-4c55-8f0d-6a1e2b3c4d05"}
        perfil = {"habilidades": ["Python", "PostgreSQL"], "disponible": True}

        casos = {
            "RegistroRequest": (
                [registro],
                [
                    {**registro, "contrasena": "corta123"},
                    {**registro, "rol": "ADMIN"},
                    {k: v for k, v in registro.items() if k != "correo"},
                    {**registro, "extra": "no declarado"},
                ],
            ),
            "LoginRequest": (
                [login, {**login, "codigoTotp": "123456"}],
                [{**login, "codigoTotp": "12345"}, {**login, "codigoTotp": "abcdef"}],
            ),
            "OfertaRequest": (
                [oferta],
                [
                    {**oferta, "titulo": "Dev"},
                    {**oferta, "requisitos": []},
                    {**oferta, "modalidad": "OTRA"},
                    {**oferta, "extra": "no declarado"},
                ],
            ),
            "RevisionRequest": (
                [
                    {"decision": "APROBADA"},
                    {"decision": "RECHAZADA", "motivo": "La empresa no adjuntó su RUC vigente."},
                ],
                [
                    {"decision": "RECHAZADA"},
                    {"decision": "RECHAZADA", "motivo": "no"},
                    {"decision": "INVALIDA"},
                ],
            ),
            "PostulacionRequest": (
                [postulacion],
                [{}, {**postulacion, "extra": "no declarado"}],
            ),
            "CambioEstadoRequest": (
                [{"estado": "EN_REVISION"}, {"estado": "SELECCIONADA"}],
                [{"estado": "ENVIADA"}, {"estado": "OTRO"}],
            ),
            "PerfilRequest": (
                [perfil],
                [
                    {**perfil, "disponible": "true"},
                    {**perfil, "habilidades": ["Python"] * 51},
                    {**perfil, "carrera": "Ingeniería en Software"},
                ],
            ),
        }
        for esquema, (validos, invalidos) in casos.items():
            validador = self._validador(esquema)
            for indice, payload in enumerate(validos):
                with self.subTest(esquema=esquema, valido=indice):
                    self.assertEqual([e.message for e in validador.iter_errors(payload)], [])
            for indice, payload in enumerate(invalidos):
                with self.subTest(esquema=esquema, invalido=indice):
                    self.assertFalse(validador.is_valid(payload), f"{esquema} aceptó {payload}")


if __name__ == "__main__":
    unittest.main()
