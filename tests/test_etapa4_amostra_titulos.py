import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from etapa4_amostra_titulos import codigos, na_lista, sortear


def linha(i, ipc="E21B  43/01", ano="2008", auth="BR", tipo="PI"):
    return {"appln_id": str(i), "appln_auth": auth, "ipr_type": tipo, "appln_filing_date": f"{ano}-01-01",
            "ipc_class_symbol": ipc, "titulo": "t"}


class TestAmostra(unittest.TestCase):
    def test_codigos(self):
        self.assertEqual(codigos("B01D  17/02; C10G  32/02"), {"B01D17/02", "C10G32/02"})

    def test_na_lista(self):
        self.assertEqual(na_lista({"E21B43/01", "A01B1/00"}, set(), {"E21B"}), {"E21B43/01"})
        self.assertEqual(na_lista({"E21B43/013"}, {"E21B43/01"}, set()), set())

    def test_sorteio_filtra_e_nao_depende_da_ordem(self):
        L = {("t", "p"): ({"E21B43/01"}, set())}
        ruins = [linha(900, ano="2011"), linha(901, auth="US"), linha(902, tipo="UM"), linha(903, ipc="A01B   1/00")]
        boas = [linha(i) for i in range(800)]
        a = [r["appln_id"] for r, _ in sortear(boas + ruins, L)[("t", "p")]]
        b = [r["appln_id"] for r, _ in sortear(ruins + boas[::-1], L)[("t", "p")]]
        self.assertEqual(a, b)
        self.assertEqual(len(a), 30)
        self.assertTrue(all(int(x) < 800 for x in a))


if __name__ == "__main__":
    unittest.main()
