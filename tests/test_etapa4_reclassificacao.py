import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from etapa4_reclassificacao import datas_de_criacao, medir


class TestReclassificacao(unittest.TestCase):
    def test_datas(self):
        xml = '<ipcEntry kind="m" symbol="E21B0047000000" edition="19680901,20060101" entryType="K">' \
              '<ipcEntry kind="1" symbol="E21B0047001000" edition="20120101" entryType="K">'
        self.assertEqual(datas_de_criacao(xml), {"E21B47/00": "19680901", "E21B47/001": "20120101"})

    def test_medir(self):
        criado = {"E21B47/00": "19680901", "E21B47/001": "20120101", "G06V10/00": "20220101"}
        base = {"appln_auth": "BR", "ipr_type": "PI", "appln_filing_date": "2008-01-01"}
        linhas = [{**base, "ipc_class_symbol": "E21B  47/001; G06V  10/00; E21B  47/00"},
                  {**base, "ipc_class_symbol": "E21B  47/00; F24J   2/00"},
                  {**base, "ipr_type": "UM", "ipc_class_symbol": "G06V  10/00"},
                  {**base, "appln_filing_date": "2011-01-01", "ipc_class_symbol": "G06V  10/00"}]
        t = medir(linhas, criado, {"r": ("2006", "2010")})["r"]
        self.assertEqual(list(t.values()), [2, 1, 5, 2, 1, 1])


if __name__ == "__main__":
    unittest.main()
