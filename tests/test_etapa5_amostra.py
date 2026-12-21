import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
import etapa5_amostra as a


def r(fam, num, dep, pt="false"):
    return {"familia": fam, "pedido": f"BR-{num}-A", "deposito": dep, "resumo_pt": pt}


class TestAmostra(unittest.TestCase):
    def test_populacao_usa_o_primeiro_deposito_da_familia(self):
        pop = a.populacao([r("1", "PI1", "20051231"), r("1", "PI2", "20060101", "true"),
                           r("2", "PI3", "20060101", "true"), r("3", "PI4", "20101231"),
                           r("4", "PI5", "20110101", "true"), r("5", "PI6", "20080101")], {"PI4"})
        assert pop == {"2": ("20060101", "PI3", "PATSTAT"), "3": ("20101231", "PI4", "INPI")}

    def test_populacao_escolhe_pedido_mais_antigo_com_resumo(self):
        pop = a.populacao([r("1", "PI9", "20070101"), r("1", "PI8", "20080101", "true"),
                           r("1", "PI7", "20080101", "true")], set())
        assert pop["1"][1] == "PI7"

    def test_cotas_somam_n(self):
        assert a.cotas(10, {"INPI": 1095, "PATSTAT": 2003}) == {"INPI": 4, "PATSTAT": 6}
        assert sum(a.cotas(50, {"x": 1, "y": 1, "z": 1}).values()) == 50

    def test_sorteio_tamanhos_sem_repeticao_e_repetivel(self):
        pop = {str(i): ("20070101", f"PI{i}", "INPI" if i % 3 == 0 else "PATSTAT") for i in range(300)}
        s = a.sorteia(pop)
        assert s == a.sorteia(dict(reversed(pop.items())))
        assert len({f for f, _, _ in s}) == 60
        assert [g for _, g, _ in s].count("ajuste") == 10
        assert sum(h for _, _, h in s) == 20
        assert all(g == "avaliacao" for _, g, h in s if h)

    def test_monta_para_se_faltar_texto(self):
        with self.assertRaises(ValueError):
            a.monta([("1", "ajuste", False)], {"1": ("20070101", "PI1", "INPI")}, {"PI1": "texto"}, {}, {})


if __name__ == "__main__":
    unittest.main()
