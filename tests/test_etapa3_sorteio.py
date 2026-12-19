import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from etapa3_sorteio import sortear


def linha(i, ano="2008", resumo="", auth="BR"):
    return {"appln_id": str(i), "appln_auth": auth, "ipr_type": "PI", "appln_filing_date": f"{ano}-01-01",
            "resumo": resumo, "idioma_resumo": "pt", "appln_nr": f"PI{i}", "numero_publicacao": f"BRPI{i}A2",
            "titulo": "t"}


class TestSorteio(unittest.TestCase):
    def setUp(self):
        self.l = ([linha(i) for i in range(50)] + [linha(i, resumo="x") for i in range(50, 100)]
                  + [linha(200, ano="2011"), linha(201, auth="US")])

    def test_reprodutivel_e_independe_da_ordem(self):
        self.assertEqual(sortear(self.l, 5, 3, 7), sortear(self.l[::-1], 5, 3, 7))

    def test_grupos_e_filtros(self):
        s = sortear(self.l, 50, 50, 1)
        self.assertEqual([r["resumo_no_patstat"] for r in s], ["não"] * 50 + ["sim"] * 50)
        self.assertFalse({"200", "201"} & {r["appln_id"] for r in s})

    def test_excluir(self):
        s = sortear(self.l, 45, 0, 1, excluir=[str(i) for i in range(5)])
        self.assertFalse({str(i) for i in range(5)} & {r["appln_id"] for r in s})


if __name__ == "__main__":
    unittest.main()
