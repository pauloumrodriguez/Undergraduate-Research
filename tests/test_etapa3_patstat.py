import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from etapa3_patstat import contar, grupo_depositante, janela


def linha(i, ano="2008", auth="BR", tipo="PI", resumo="x", idioma="pt", pais="US"):
    return {"appln_id": i, "appln_auth": auth, "ipr_type": tipo, "appln_filing_date": f"{ano}-01-01",
            "resumo": resumo, "idioma_resumo": idioma, "pais_depositante": pais}


class TestPatstat(unittest.TestCase):
    def test_grupo(self):
        self.assertEqual(grupo_depositante("US; BR"), "algum BR")
        self.assertEqual(grupo_depositante("US"), "só estrangeiro")
        self.assertEqual(grupo_depositante(" "), "sem país")

    def test_filtros_e_repetidos(self):
        c = contar([linha("1"), linha("1"), linha("2", auth="US"), linha("3", tipo="UM"),
                    linha("4", ano="1990"), linha("5", resumo=" "), linha("6", idioma="en")])
        self.assertEqual(c[(2008, "todos")], [3, 1])

    def test_janela(self):
        c = contar([linha("1"), linha("2", ano="2010", resumo=""), linha("3", ano="2011")])
        self.assertEqual(janela(c, 2006, 2010), (2, 1, 50.0))
        self.assertEqual(janela(c, 2015, 2016)[2], None)


if __name__ == "__main__":
    unittest.main()
