import os
import sys
import unittest

ROOT_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
SCRIPTS_DIR = os.path.join(ROOT_DIR, "scripts")
if SCRIPTS_DIR not in sys.path:
    sys.path.insert(0, SCRIPTS_DIR)

import verificar_referencias_doi as qa_bib


class TestReferenciasBib(unittest.TestCase):
    """Pruebas QA sobre integridad bibliográfica, DOIs y trazabilidad de citas en LaTeX."""

    @classmethod
    def setUpClass(cls):
        cls.bib_path = os.path.join(ROOT_DIR, "docs", "referencias.bib")
        cls.tex_path = os.path.join(ROOT_DIR, "docs", "main.tex")
        cls.entradas = qa_bib.parsear_bib(cls.bib_path)
        cls.citas_tex = qa_bib.extraer_citas_tex(cls.tex_path)

    def test_minimo_18_referencias_y_articulos_ieee(self):
        self.assertGreaterEqual(len(self.entradas), 18)
        articulos_con_doi = [
            e for e in self.entradas if e["tipo"] == "article" and e["campos"].get("doi")
        ]
        self.assertGreaterEqual(len(articulos_con_doi), 17)
        articulos_ieee = [
            e
            for e in articulos_con_doi
            if e["campos"]["doi"].lower().startswith("10.1109/")
        ]
        self.assertGreaterEqual(len(articulos_ieee), 8)

    def test_estructura_campos_rango_anios_y_citas_bidireccionales(self):
        errores = qa_bib.validar_estructura_local(
            self.entradas, self.citas_tex, min_referencias=18
        )
        self.assertEqual(errores, [], msg="\n".join(errores))

    @unittest.skipUnless(
        os.environ.get("VERIFY_CROSSREF_ONLINE") == "1",
        "Definir VERIFY_CROSSREF_ONLINE=1 para validar metadatos en vivo contra Crossref.",
    )
    def test_metadatos_exactos_en_crossref(self):
        verificados, errores = qa_bib.validar_contra_crossref(self.entradas)
        self.assertGreaterEqual(verificados, 17)
        self.assertEqual(errores, [], msg="\n".join(errores))


if __name__ == "__main__":
    unittest.main()
