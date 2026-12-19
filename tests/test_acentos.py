import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from acentos import corrige


def estraga(s):
    return "".join(bytes([b]).decode("cp1252", errors="ignore") or chr(b) for b in s.encode("utf-8"))


class Acentos(unittest.TestCase):
    def test_recupera(self):
        s = "MÉTODO À BASE DE ÓLEO. Fluido à base de água, formação até “L”"
        self.assertEqual(corrige(estraga(s)), s)

    def test_a_craseado_copiado_com_espaco_comum(self):
        self.assertEqual(corrige("fluido Ã  base de Ã³leo"), "fluido à base de óleo")
        self.assertEqual(corrige("prÃ³xima Ã base"), "próxima à base")

    def test_texto_correto_nao_muda(self):
        for s in ("FORMAÇÃO SUBTERRÂNEA", "SUBTERRÂNEA, É À BASE", "sem acento"):
            self.assertEqual(corrige(s), s)


if __name__ == "__main__":
    unittest.main()
