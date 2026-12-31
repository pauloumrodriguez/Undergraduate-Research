import json
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
import etapa5_extracao as x
import etapa5_pacote as p


class TestCongela(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        raiz = Path(self.tmp.name)
        self.pasta, self.amostra, self.programa = raiz / "pasta", raiz / "amostra.csv", raiz / "programa.py"
        self.pasta.mkdir()
        self.amostra.write_text("id,grupo\nP1,avaliacao\n", encoding="utf-8")
        self.programa.write_text("print('extrai')\n", encoding="utf-8")
        (self.pasta / "prompt_memes_v4.txt").write_text("extraia", encoding="utf-8")
        self.s = p.pacote("v4", str(self.pasta), str(self.amostra), str(self.programa))

    def tearDown(self):
        self.tmp.cleanup()

    def congela(self, versao="v4"):
        return p.congela(versao, str(self.pasta), str(self.amostra), str(self.programa))

    def test_congela_libera_a_avaliacao(self):
        with self.assertRaises(SystemExit):
            x.verifica_pasta(str(self.pasta), "avaliacao")
        self.assertEqual(self.congela(), self.s)
        c = json.loads((self.pasta / "congelado.json").read_text(encoding="utf-8"))
        self.assertEqual((c["versao"], c["prompt"], c["sha256"]), ("v4", "prompt_memes_v4.txt", self.s))
        self.assertEqual(x.verifica_pasta(str(self.pasta), "avaliacao")["sha256"], self.s)

    def test_recusa_outra_versao(self):
        with self.assertRaises(SystemExit):
            self.congela("v3")
        self.assertFalse((self.pasta / "congelado.json").exists())

    def test_recusa_original_mudado_depois_do_pacote(self):
        for original in (self.programa, self.amostra):
            texto = original.read_text(encoding="utf-8")
            original.write_text(texto + "# mudou\n", encoding="utf-8")
            with self.assertRaises(SystemExit):
                self.congela()
            original.write_text(texto, encoding="utf-8")
        self.assertFalse((self.pasta / "congelado.json").exists())

    def test_recusa_pasta_diferente_do_manifesto(self):
        (self.pasta / "prompt_memes_v4.txt").write_text("outro", encoding="utf-8")
        with self.assertRaises(SystemExit):
            self.congela()
        self.assertFalse((self.pasta / "congelado.json").exists())

    def test_pacote_novo_invalida_o_congelado(self):
        self.congela()
        self.programa.write_text("print('extrai outro')\n", encoding="utf-8")
        p.pacote("v4", str(self.pasta), str(self.amostra), str(self.programa))
        with self.assertRaises(SystemExit):
            x.verifica_pasta(str(self.pasta), "avaliacao")

    def test_congela_uma_vez_so(self):
        self.congela()
        antes = (self.pasta / "congelado.json").read_bytes()
        with self.assertRaises(SystemExit):
            self.congela()
        self.assertEqual((self.pasta / "congelado.json").read_bytes(), antes)


if __name__ == "__main__":
    unittest.main()
