import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from etapa4_confere_patstat import comparar, do_google, do_patstat


def p(fam, data, ipc, auth="BR", tipo="PI"):
    return {"docdb_family_id": fam, "appln_filing_date": data, "ipc_class_symbol": ipc, "appln_auth": auth, "ipr_type": tipo}


class Confere(unittest.TestCase):
    def test_patstat_filtra_data_tipo_e_pais(self):
        x = [p("1", "2012-01-01", "E21B  43/01"), p("1", "2009-01-01", "A01B 1/00"), p("2", "2016-01-01", "E21B 43/01"),
             p("3", "2010-01-01", "E21B 43/01", "US"), p("4", "2010-01-01", "E21B 43/01", "BR", "UM"), p("5", "2010-01-01", "A01B 1/00")]
        self.assertEqual(do_patstat(x, {"E21B43/01"}), {"1": "2009"})

    def test_janelas_e_resumo(self):
        g, com = do_google([{"familia": "1", "deposito": "20100101", "resumo_pt": "true"},
                            {"familia": "2", "deposito": "20140101", "resumo_pt": "false"}])
        r = {x["rede"]: (x["google_familias"], x["google_com_resumo"], x["patstat_familias"]) for x in comparar(g, com, {"1": "2010"})}
        self.assertEqual(r, {"A treino 2006-10": (1, 1, 1), "A teste 2011-15": (1, 0, 0), "B treino 2010-14": (2, 1, 1)})

    def test_recusa_depois_de_2015(self):
        with self.assertRaises(ValueError):
            do_google([{"familia": "1", "deposito": "20160101", "resumo_pt": "true"}])


if __name__ == "__main__":
    unittest.main()
