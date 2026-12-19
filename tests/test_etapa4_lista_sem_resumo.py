import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from etapa4_lista_sem_resumo import sem_resumo


class Lista(unittest.TestCase):
    def test_familia_inteira_sem_resumo_e_na_janela(self):
        def r(f, p, d, s):
            return {"familia": f, "pedido": p, "deposito": d, "resumo_pt": s}
        x = [r("1", "a", "20080101", "false"), r("1", "b", "20120101", "false"), r("2", "c", "20080101", "false"),
             r("2", "d", "20090101", "true"), r("3", "e", "20110101", "false"), r("4", "f", "20050101", "false")]
        self.assertEqual([y["pedido"] for y in sem_resumo(x)], ["a", "b"])


if __name__ == "__main__":
    unittest.main()
