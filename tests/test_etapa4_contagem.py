import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from etapa4_contagem import PLANOS, TETO, avaliar, ler_familias, main, pares_novos
from etapa4_gerar_sql import FIM, gerar
from etapa4_ipc_no_corte import Corte

L = {"A01B1/00", "A01B1/02", "B01B1/00", "B01B1/02", "C01B1/00", "D01B1/00"}
PAI = {"A01B1/00": None, "A01B1/02": "A01B1/00", "B01B1/00": None, "B01B1/02": "B01B1/00", "C01B1/00": None, "D01B1/00": None}
CORTE = Corte(PAI, {**PAI, "A01B1/03": "A01B1/00"}, {"A01B1/03": "20130101"}, {"20130101": {"A01B1/03": {"A01B1/02"}}}, "20100101")


def r(familia, ano, ipc, resumo="true", pedido=None, br="false"):
    return {"familia": familia, "pedido": pedido or f"p{familia}", "deposito": f"{ano}0101", "resumo_pt": resumo,
            "depositante_br": br, "ipc": ipc}


def novos(linhas, ate=2015, **k):
    return pares_novos(ler_familias(linhas, 2015, L), CORTE, (2006, 2010), ate, **k)


class Contagem(unittest.TestCase):
    base = [r("1", 2006, "A01B1/02"), r("2", 2007, "B01B1/02")]

    def test_par_novo_e_horizonte(self):
        x = self.base + [r("3", 2013, "A01B1/02;B01B1/02")]
        self.assertEqual(novos(x), {("A01B1/02", "B01B1/02")})
        self.assertEqual(novos(x, 2012), set())
        self.assertEqual(novos(x, grupo=True), {("A01B1/00", "B01B1/00")})

    def test_codigo_que_so_surge_no_alvo_nao_conta(self):
        self.assertEqual(novos(self.base + [r("3", 2012, "A01B1/02;C01B1/00")]), set())

    def test_codigo_visto_so_em_2005_ou_sem_resumo_nao_esta_na_rede(self):
        alvo = [r("3", 2012, "A01B1/02;C01B1/00")]
        self.assertEqual(novos(self.base + [r("4", 2005, "C01B1/00")] + alvo), set())
        self.assertEqual(novos(self.base + [r("4", 2008, "C01B1/00", "false")] + alvo), set())

    def test_ligacao_antiga_sem_resumo_ou_de_2005_impede(self):
        alvo = [r("3", 2012, "A01B1/02;B01B1/02")]
        self.assertEqual(novos(self.base + [r("4", 2009, "A01B1/02;B01B1/02", "false")] + alvo), set())
        self.assertEqual(novos(self.base + [r("4", 2005, "A01B1/02;B01B1/02")] + alvo), set())

    def test_alvo_sem_resumo_nao_conta(self):
        self.assertEqual(novos(self.base + [r("3", 2012, "A01B1/02;B01B1/02", "false")]), set())

    def test_codigo_posterior_ao_corte_vira_a_origem(self):
        x = [r("1", 2006, "A01B1/03;A01B1/00"), r("2", 2007, "B01B1/02"), r("3", 2012, "A01B1/03;B01B1/02")]
        self.assertEqual(novos(x), {("A01B1/02", "B01B1/02")})

    def test_codigo_truncado_nao_conta(self):
        f = ler_familias([r("1", 2006, "A01B1/02;E21B/;E21B")], 2015, L)["1"]
        self.assertEqual(f["pedidos"], [(2006, {"A01B1/02"})])

    def test_familia_une_pedidos_e_usa_a_data_mais_antiga(self):
        f = ler_familias([r("1", 2012, "A01B1/02", "true", "x"), r("1", 2009, "B01B1/02", "false", "y", "true")], 2015, L)["1"]
        self.assertEqual((f["ano"], f["resumo"], f["br"], len(f["pedidos"])), (2009, True, True, 2))

    def test_extracao_errada_e_recusada(self):
        for ruim in ([r("1", 2016, "A01B1/02")], [r("1", 2006, "H01B9/00")], [r("1", 2006, "A01B1/02")] * 2):
            with self.assertRaises(ValueError):
                ler_familias(ruim, 2015, L)

    def test_formato_estranho_e_recusado(self):
        bom = r("1", 2006, "A01B1/02")
        for campo, valor in (("resumo_pt", "VERDADEIRO"), ("resumo_pt", " true"), ("depositante_br", "1"),
                             ("ipc", None), ("deposito", "2006-01-01")):
            with self.assertRaises(ValueError):
                ler_familias([{**bom, campo: valor}], 2015, L)

    def test_total_de_linhas_diferente_do_bigquery_e_recusado(self):
        with tempfile.TemporaryDirectory() as d:
            lista, dados = Path(d, "l.csv"), Path(d, "r.csv")
            lista.write_text("tema,versao,codigo\nt,principal,A01B1/02\n", encoding="utf-8")
            dados.write_text("familia,pedido,deposito,resumo_pt,depositante_br,ipc\n1,p,20060101,true,false,A01B1/02\n", encoding="utf-8")
            with self.assertRaisesRegex(ValueError, "BigQuery informou 2"):
                main("A", lista, "t", d, Path(d, "s.csv"), "2", dados)

    def test_pares_se_toda_a_rede_tivesse_resumo(self):
        x = [r("1", 2006, "A01B1/02"), r("2", 2007, "B01B1/02", "false"), r("3", 2012, "A01B1/02;B01B1/02")]
        fam = ler_familias(x, 2015, L)
        self.assertEqual(pares_novos(fam, CORTE, (2006, 2010), 2015), set())
        self.assertEqual(len(pares_novos(fam, CORTE, (2006, 2010), 2015, rede_toda=True)), 1)

    def test_criterios_no_limite(self):
        def tema(n_sem):
            x = [r(f"t{i}", 2008, "A01B1/02", "true" if i >= n_sem else "false") for i in range(1875)]
            return ler_familias(x + [r(f"u{i}", 2012, "B01B1/02") for i in range(1500)], 2015, L)
        m = avaliar(tema(375), "A", CORTE)
        self.assertEqual((m["treino_com_resumo"], m["treino_texto"], m["volume_ok"], m["texto_ok"]), (1500, 0.8, True, True))
        self.assertEqual((m["pares_ok"], m["passa"]), (False, False))
        m = avaliar(tema(376), "A", CORTE)
        self.assertEqual((m["volume_ok"], m["texto_ok"]), (False, False))

    def test_alvo_do_teste_nunca_e_lido(self):
        for p in "AB":
            self.assertEqual(FIM[p], max(PLANOS[p]["alvos"].values()))
            self.assertEqual(FIM[p], PLANOS[p]["teste"][1])
            self.assertIn(f"BETWEEN 20050101 AND {FIM[p]}1231", gerar(["A01B1/00"], "t", p, "10"))
        self.assertEqual(TETO, {"A": 13227, "B": 15971})


if __name__ == "__main__":
    unittest.main()
