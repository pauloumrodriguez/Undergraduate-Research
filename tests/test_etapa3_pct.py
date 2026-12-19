import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from etapa3_pct import cruzar, intervalos, validar


def linha(i, nr, resumo="", ano="2008", tipo="PI"):
    return {"appln_id": i, "appln_nr": nr, "appln_auth": "BR", "ipr_type": tipo, "resumo": resumo,
            "idioma_resumo": "pt", "appln_filing_date": f"{ano}-01-01"}


class TestPct(unittest.TestCase):
    def test_intervalos(self):
        L = [["PI1 ", "2008", "2008-01-31 10:00:00.000", "2008-01-01 00:00:00.000", "t"], ["PI2", "2008", "", "", "t"]]
        self.assertEqual(intervalos(L), {"PI1": 30})

    def test_validar(self):
        v = validar({"112012000001": 500, "102012000002": 0, "122012000003": 900, "PI1": 900}, {"112012000001"})
        self.assertEqual(dict(v), {(True, True): 1, (False, False): 1})

    def test_cruzar(self):
        L = [linha("1", "PI1"), linha("1", "PI1"), linha("2", "PI2", "texto"), linha("3", "PI3"),
             linha("4", "PI9"), linha("5", "PI1", ano="2011"), linha("6", "PI1", tipo="UM")]
        t = cruzar(L, {"PI1": 500, "PI2": 600, "PI3": 0})
        self.assertEqual(dict(t["2008", "sem"]), {"total": 3, "com_datas": 2, "tardio": 1})
        self.assertEqual(t["2008", "com"]["tardio"], 1)


if __name__ == "__main__":
    unittest.main()
