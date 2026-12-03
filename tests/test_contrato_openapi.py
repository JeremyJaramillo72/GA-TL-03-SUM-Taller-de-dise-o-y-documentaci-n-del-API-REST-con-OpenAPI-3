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
PUBLICAS = {"registrarCuenta", "iniciarSesion", "renovarToken", "obtenerJwks"}


class TestContratoOpenApi(unittest.TestCase):
    """Valida api/openapi.yaml: especificación, seguridad, paginación, errores y ejemplos."""

    @classmethod
    def setUpClass(cls):
        with open(os.path.join(ROOT_DIR, "api", "openapi.yaml"), encoding="utf-8") as archivo:
            cls.spec = yaml.safe_load(archivo)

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

    def _operaciones(self):
        for ruta, item in self.spec["paths"].items():
            for metodo, operacion in item.items():
                if metodo in METODOS:
                    yield ruta, item, operacion

    def _validar_ejemplos(self, contenido):
        for tipo, medio in contenido.items():
            ejemplos = [e["value"] for e in medio.get("examples", {}).values()]
            if "example" in medio:
                ejemplos.append(medio["example"])
            self.assertTrue(ejemplos, f"{tipo} no tiene ejemplo")
            if tipo == "application/json":
                validador = OAS30Validator(
                    self._expandir(medio["schema"]), format_checker=oas30_format_checker
                )
                for ejemplo in ejemplos:
                    self.assertEqual([e.message for e in validador.iter_errors(ejemplo)], [])

    def test_especificacion_openapi_303_valida(self):
        self.assertEqual(self.spec["openapi"], "3.0.3")
        validate(self.spec)

    def test_rutas_versionadas_y_operation_id_unico(self):
        for ruta in self.spec["paths"]:
            self.assertTrue(ruta.startswith("/api/v1/") or ruta == "/.well-known/jwks.json", ruta)
        ids = [op["operationId"] for _, _, op in self._operaciones()]
        self.assertEqual(len(ids), len(set(ids)))

    def test_seguridad_bearer_y_roles(self):
        esquema = self.spec["components"]["securitySchemes"]["BearerAuth"]
        self.assertEqual((esquema["scheme"], esquema["bearerFormat"]), ("bearer", "JWT"))
        self.assertEqual(self.spec["security"], [{"BearerAuth": []}])
        for ruta, _, op in self._operaciones():
            with self.subTest(operacion=op["operationId"]):
                if op["operationId"] in PUBLICAS:
                    self.assertEqual(op.get("security"), [])
                else:
                    self.assertNotIn("security", op)
                    self.assertTrue(op["x-roles"])
                    self.assertTrue({"401", "403"} <= set(op["responses"]))

    def test_colecciones_paginadas(self):
        for ruta, _, op in self._operaciones():
            ok = op["responses"].get("200", {})
            esquema = ok.get("content", {}).get("application/json", {}).get("schema", {})
            if esquema.get("$ref", "").split("/")[-1].startswith("Pagina"):
                with self.subTest(ruta=ruta):
                    nombres = {self._resolver(p)["name"] for p in op["parameters"]}
                    self.assertTrue({"page", "size"} <= nombres)

    def test_exitos_errores_y_ejemplos(self):
        for _, _, op in self._operaciones():
            with self.subTest(operacion=op["operationId"]):
                codigos = set(op["responses"])
                self.assertTrue(any(c.startswith("2") for c in codigos))
                self.assertIn("503", codigos)
                if "requestBody" in op:
                    self._validar_ejemplos(op["requestBody"]["content"])
                for codigo, respuesta in op["responses"].items():
                    respuesta = self._resolver(respuesta)
                    self._validar_ejemplos(respuesta.get("content", {}))
                    if not codigo.startswith("2"):
                        ref = respuesta["content"]["application/json"]["schema"]["$ref"]
                        self.assertEqual(ref, "#/components/schemas/ErrorResponse")
                        if codigo != "default":
                            ejemplo = respuesta["content"]["application/json"]["example"]
                            self.assertEqual(ejemplo["status"], int(codigo))

    def test_rechazo_exige_motivo(self):
        validador = OAS30Validator(self._expandir(self.spec["components"]["schemas"]["RevisionRequest"]))
        self.assertTrue(validador.is_valid({"decision": "APROBADA"}))
        self.assertFalse(validador.is_valid({"decision": "RECHAZADA"}))

    def test_estados_de_oferta_coinciden_con_proto(self):
        en_proto = set(bolsa_uteq_pb2.EstadoOferta.keys()) - {"ESTADO_OFERTA_NO_ESPECIFICADO"}
        self.assertEqual(set(self.spec["components"]["schemas"]["EstadoOferta"]["enum"]), en_proto)


if __name__ == "__main__":
    unittest.main()
