import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from etapa3_mesmo_texto import normalizar, passa, semelhanca


class MesmoTexto(unittest.TestCase):
    def test_ignora_acento_maiuscula_pontuacao(self):
        self.assertEqual(normalizar("PROTEÇÃO, de\n Calças."), "protecao de calcas")
        self.assertEqual(semelhanca("Órgão: A-1", "orgao a 1"), 1.0)

    def test_textos_diferentes_e_vazio(self):
        self.assertLess(semelhanca("moinho de esferas de agitador", "composto inibidor de protease"), 0.9)
        self.assertEqual(semelhanca("", ""), 0.0)

    def test_limite_18_de_20(self):
        self.assertTrue(passa([0.90] * 18 + [0.0] * 2))
        self.assertFalse(passa([1.0] * 17 + [0.8999] * 3))
        with self.assertRaises(ValueError):
            passa([1.0] * 19)


if __name__ == "__main__":
    unittest.main()
