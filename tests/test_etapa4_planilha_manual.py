import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from etapa4_planilha_manual import numero_inpi, ordenar


class Planilha(unittest.TestCase):
    def test_numero(self):
        self.assertEqual(numero_inpi("BR-PI0610152-A"), "PI0610152")
        self.assertEqual(numero_inpi("BR-112012004971-A"), "112012004971")
        with self.assertRaises(ValueError):
            numero_inpi("BR-PI06101-A")

    def test_uma_linha_por_familia_e_ordem_repetivel(self):
        x = [{"familia": str(i), "pedido": f"p{i}", "deposito": "20080101"} for i in range(30)]
        x.append({"familia": "3", "pedido": "antigo", "deposito": "20070101"})
        a, b = ordenar(x)
        self.assertEqual((len(a), len(b)), (30, 1))
        self.assertIn("antigo", [r["pedido"] for r in a])
        self.assertEqual(b[0][1]["pedido"], "p3")
        self.assertEqual(a, ordenar(list(reversed(x)))[0])
        self.assertNotEqual([r["familia"] for r in a], sorted(str(i) for i in range(30)))


if __name__ == "__main__":
    unittest.main()
