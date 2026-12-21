import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from etapa4_recontagem import aplica, novo_teto, numero


def linha(familia, pedido, deposito="20080101", resumo="false"):
    return {"familia": familia, "pedido": pedido, "deposito": deposito, "resumo_pt": resumo}


LINHAS = [linha("1", "BR-PI0800001-A"), linha("1", "BR-PI0800002-A2"), linha("2", "BR-PI0800003-A"),
          linha("3", "BR-PI0800004-A", resumo="true"), linha("4", "BR-112013000001-A2", "20130101")]


class Recontagem(unittest.TestCase):
    def test_numero(self):
        self.assertEqual(numero("BR-112013000001-A2"), "112013000001")

    def test_marca_so_o_pedido_recuperado(self):
        novas, n = aplica(LINHAS, ["PI0800002"])
        self.assertEqual([r["resumo_pt"] for r in novas], ["false", "true", "false", "true", "false"])
        self.assertEqual(n, 1)
        self.assertEqual(LINHAS[1]["resumo_pt"], "false")

    def test_recusa_quem_ja_tinha_resumo_ou_esta_fora_da_janela(self):
        for p in ("PI0800004", "112013000001", "PI9999999"):
            with self.assertRaises(ValueError):
                aplica(LINHAS, [p])

    def test_teto(self):
        base = [{"ano_deposito": a, "application_kind": k, "n_familias_com_resumo_pt": n}
                for a, k, n in (("2010", "A", "100"), ("2018", "A", "50"), ("2010", "U", "999"), ("2021", "A", "999"))]
        self.assertEqual(novo_teto(base, 0), (1.5, 13333))
        self.assertEqual(novo_teto(base, 100), (1.25, 16000))


if __name__ == "__main__":
    unittest.main()
