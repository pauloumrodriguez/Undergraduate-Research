import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from etapa4_listas_ipc import abrir, formatar, ler_esquema, montar  # noqa: E402


def entrada(tipo, simbolo, titulo, dentro=""):
    return (f'<ipcEntry kind="{tipo}" symbol="{simbolo}"><textBody><title><titlePart><text>{titulo}</text>'
            f'</titlePart></title></textBody>{dentro}</ipcEntry>')


def esquema(tmp_path, nome="a.xml", extra=""):
    neto = entrada("2", "C12P0007080000", "residuo")
    xml = "<IPCScheme>" + entrada("u", "C12P", "FERMENTACAO", entrada(
        "m", "C12P0007000000", "oxigenio", entrada("1", "C12P0007060000", "Etanol", neto)
        + entrada("1", "C12P0007160000", "Butanol") + extra)) + "</IPCScheme>"
    (tmp_path / nome).write_text(xml, encoding="utf-8")
    return ler_esquema(tmp_path / nome)


class TestListas(unittest.TestCase):
    def test_formatar(self):
        self.assertEqual(formatar("E21B0043010000"), "E21B 43/01")
        self.assertEqual(formatar("E21B0033035000"), "E21B 33/035")
        self.assertEqual(formatar("E21B0010000000"), "E21B 10/00")
        self.assertEqual(formatar("E21B"), "E21B")

    def test_abrir_pega_filho_sem_prefixo_comum(self):
        tmp_path = Path(tempfile.mkdtemp())
        e = esquema(tmp_path)
        self.assertEqual(abrir("C12P 7/06", e), {"C12P 7/06", "C12P 7/08"})
        self.assertIn("C12P 7/16", abrir("C12P", e))
        self.assertEqual(abrir("C12P 9/00", e), set())

    def test_montar_une_edicoes_e_acusa_ausente(self):
        tmp_path = Path(tempfile.mkdtemp())
        a = esquema(tmp_path)
        b = esquema(tmp_path, "b.xml", entrada("1", "C12P0007200000", "novo"))
        linhas, aus = montar({("t", "principal"): ["C12P 7/20"]}, {"velha": a, "nova": b})
        self.assertEqual([x["codigo"] for x in linhas], ["C12P7/20"])
        self.assertEqual(aus, [("t", "principal", "C12P 7/20", "velha")])


if __name__ == "__main__":
    unittest.main()
