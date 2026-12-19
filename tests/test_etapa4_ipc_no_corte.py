import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from etapa4_ipc_no_corte import Corte, ler_concordancia, medir

PAI = {"A1/00": "A", "A1/02": "A1/00", "A1/04": "A1/02", "A1/06": "A1/02", "A1/10": "A1/00", "B1/00": "B"}
HOJE = {**PAI, "A1/03": "A1/02", "N1/00": "N", "A1/05": "A1/00", "S1/00": "S"}
CRIADO = {"A1/03": "20120101", "N1/00": "20180101", "A1/05": "20120101", "S1/00": "20200101", "V1/00": "19680901"}
CONC = {"20120101": {"M1/00": {"A1/04"}, "A1/03": {"B1/00"}},
        "20180101": {"N1/00": {"M1/00"}, "N1/02": {"A1/04", "A1/06"}, "N1/04": {"A1/04", "A1/10"},
                     "N1/06": {"A1/04", "B1/00"}}}


class TestNoCorte(unittest.TestCase):
    def setUp(self):
        self.k = Corte(PAI, HOJE, CRIADO, CONC, "20100101")

    def test_concordancia_so_pega_novos(self):
        xml = ('<concordance from-symbol="F24J0002000000" modification="d"><concordance-to to-symbol="F24S0010000000" '
               'modification="n"/><concordance-to to-symbol="F24D0003000000" modification="c"/></concordance>')
        self.assertEqual(ler_concordancia(xml), {"F24S10/00": {"F24J2/00"}})

    def test_traduzir(self):
        casos = {"A1/02": ("igual", "A1/02"), "V1/00": ("extinto_antes_do_corte", "V1/00"),
                 "A1/03": ("origem_unica", "B1/00"),
                 "N1/00": ("origem_unica", "A1/04"),
                 "N1/02": ("varias_nivel_comum_subgrupo", "A1/02"), "N1/04": ("varias_grupo_principal", "A1/00"),
                 "N1/06": ("varias_grupos_diferentes", None), "A1/05": ("nivel_acima", "A1/00"),
                 "S1/00": ("sem_origem", None)}
        for c, esperado in casos.items():
            self.assertEqual(self.k.traduzir(c, set()), esperado, c)
        self.assertEqual(self.k.traduzir("N1/06", {"B1/00"}), ("varias_uma_no_pedido", None))

    def test_medir(self):
        x = {"appln_auth": "BR", "ipr_type": "PI", "appln_filing_date": "2008-01-01",
             "ipc_class_symbol": "A1/03; A1/02; N1/06; B1/00"}
        t = medir([x], {"2010": self.k}, {"r": ("2006", "2010")})["r"]
        self.assertEqual((t["codigos"], t["posteriores"], t["origem_unica"], t["varias_uma_no_pedido"]), (4, 2, 1, 1))
        self.assertEqual((t["acima_existia"], t["acima_fora_das_origens"]), (1, 1))


if __name__ == "__main__":
    unittest.main()
