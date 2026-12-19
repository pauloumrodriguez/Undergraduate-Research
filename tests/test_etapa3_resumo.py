"""Testes de src/etapa3_resumo.py com dados pequenos feitos à mão.

Uso: py -m unittest discover -s tests -v
"""
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
import etapa3_resumo as m  # noqa: E402


def linha(ano, pubs, fam, pt, en=0):
    return {"ano_deposito": ano, "n_publicacoes": pubs, "n_familias": fam, "n_com_resumo": pt,
            "n_resumo_pt": pt, "n_resumo_en": en, "n_com_ipc": pubs, "n_com_cpc": 0,
            "n_algum_depositante_br": 1, "n_com_data_concessao": 0, "n_sem_familia": 0}


L02 = [linha(2014, 10, 8, 5), linha(2015, 20, 10, 20, 2), linha(2016, 30, 20, 15),
       linha(2017, 40, 30, 40), linha(2020, 4, 4, 4)]


class Testes(unittest.TestCase):
    def test_pct(self):
        self.assertEqual(m.pct(1, 4), 25.0)
        self.assertIsNone(m.pct(1, 0))

    def test_por_janela_soma_so_os_anos_da_janela(self):
        j = m.por_janela(L02, [(2015, 2019), (2020, 2024)])
        self.assertEqual(j[0]["publicacoes"], 90)
        self.assertEqual(j[0]["familias_soma_anual"], 60)
        self.assertEqual(j[0]["anos_presentes"], 3)
        self.assertEqual(j[0]["pct_resumo_pt"], round(100 * 75 / 90, 1))
        self.assertEqual(j[1]["publicacoes"], 4)

    def test_queda_vs_referencia(self):
        med, rel = m.queda_vs_referencia(L02, (2015, 2019))
        self.assertEqual(med, 20)
        self.assertEqual(rel[2020], 20.0)
        self.assertEqual(rel[2017], 150.0)

    def test_totais_batem(self):
        a = [{"n_publicacoes": 3}, {"n_publicacoes": 2}]
        b = [{"n_publicacoes": 5}]
        self.assertTrue(m.totais_batem(a, b, b)[1])
        self.assertFalse(m.totais_batem(a, b, [{"n_publicacoes": 4}])[1])

    def test_por_tipo_agrega_application_kind(self):
        l03 = [{"application_kind": "A", "n_publicacoes": 10, "n_com_resumo": 9},
               {"application_kind": "A", "n_publicacoes": 5, "n_com_resumo": 5},
               {"application_kind": "F", "n_publicacoes": 2, "n_com_resumo": 0}]
        t = m.por_tipo(l03)
        self.assertEqual(t["A"], {"publicacoes": 15, "com_resumo": 14})
        self.assertEqual(t["F"]["com_resumo"], 0)

    def test_meses_anomalos_conta_mes_ausente_como_zero(self):
        l06 = [{"ano_mes_publicacao": m, "n_publicacoes": v} for m, v in
               [(202211, 100), (202212, 100), (202301, 100), (202303, 10), (202304, 60)]]
        med, baixos, ult = m.meses_anomalos(l06, ref=(202211, 202212))
        self.assertEqual(med, 100)
        self.assertEqual(baixos, [(202302, 0), (202303, 10)])
        self.assertEqual(ult, 202304)

    def test_meses_anomalos_vira_o_ano(self):
        l06 = [{"ano_mes_publicacao": 202212, "n_publicacoes": 10},
               {"ano_mes_publicacao": 202302, "n_publicacoes": 10}]
        _, baixos, _ = m.meses_anomalos(l06, ref=(202212, 202302))
        self.assertEqual(baixos, [(202301, 0)])

    def test_resumo_amostra(self):
        l05 = [{"titulo_pt": "a", "resumo_pt": "abcd", "ipcs": "A01", "depositantes": "X (BR)"},
               {"titulo_pt": "", "resumo_pt": "", "ipcs": "", "depositantes": ""},
               {"titulo_pt": "b", "resumo_pt": "ab", "ipcs": "", "depositantes": "Y (US)"}]
        r = m.resumo_amostra(l05)
        self.assertEqual(r["sem_titulo_nem_resumo"], 1)
        self.assertEqual(r["sem_ipc"], 2)
        self.assertEqual(r["com_depositante_br"], 1)
        self.assertEqual(r["resumo_pt_caracteres_min_mediana_max"], (2, 3.0, 4))

    def test_cobertura_por_janela_separa_tipo_e_anos(self):
        def r(ano, tipo, fam, pt, br=0):
            return {"ano_deposito": ano, "application_kind": tipo, "n_familias": fam,
                    "n_familias_com_resumo_pt": pt, "n_familias_algum_depositante_br": br}
        l07 = [r(2009, "A", 100, 50), r(2010, "A", 100, 100, 10), r(2010, "U", 50, 50),
               r(2011, "A", 200, 200)]
        c = m.cobertura_por_janela(l07, "A", {"x": (2010, 2011)})
        self.assertEqual(c[0]["familias"], 300)
        self.assertEqual(c[0]["familias_com_resumo_pt"], 300)
        self.assertEqual(c[0]["pct_depositante_br"], round(100 * 10 / 300, 1))
        c = m.cobertura_por_janela(l07, "A", {"y": (2009, 2010)})
        self.assertEqual(c[0]["pct_resumo_pt"], 75.0)


if __name__ == "__main__":
    unittest.main()
