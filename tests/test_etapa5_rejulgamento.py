import csv
import datetime
import json
import os
import random
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
import etapa5_medidas as md
import etapa5_planilha_cega as pc
import etapa5_rejulgamento as rj

CAB = pc.CABECALHO


def em_branco():
    linhas = [CAB]
    n = 0
    for pid, k in (("P1", 4), ("P2", 3), ("P3", 5)):
        for j in range(k):
            n += 1
            texto = (f"T{pid}", f"R{pid}", f"1. m{pid}") if j == 0 else ("", "", "")
            linhas.append([str(n), pid, f"termo{n}", "", "", "", *texto])
    return linhas


def escreve(caminho, linhas):
    with open(caminho, "w", encoding="utf-8-sig", newline="") as f:
        csv.writer(f).writerows(linhas)


class TestRejulgamento(unittest.TestCase):
    def test_numero_de_linhas_decidido(self):
        self.assertEqual((rj.N_LINHAS, rj.SEMENTE), (53, 20261234))

    def test_sorteia_repetivel_em_ordem(self):
        s = rj.sorteia(em_branco(), 4, semente=9)
        self.assertEqual(s, sorted(random.Random(9).sample([str(i) for i in range(1, 13)], 4), key=int))
        self.assertEqual(len(set(s)), 4)
        self.assertEqual(rj.sorteia(em_branco(), 4, semente=9), s)

    def test_monta_sem_julgamento_e_com_texto_na_primeira_de_cada_patente(self):
        b = em_branco()
        b[2][3:6] = ["1", "sim", "01/01/2027"]
        p = rj.monta(b, ["2", "3", "6", "12"])
        self.assertEqual(p[0], CAB)
        self.assertEqual([r[0] for r in p[1:]], ["2", "3", "6", "12"])
        self.assertTrue(all(r[3:6] == ["", "", ""] for r in p[1:]))
        self.assertEqual(p[1][6:], ["TP1", "RP1", "1. mP1"])
        self.assertEqual(p[2][6:], ["", "", ""])
        self.assertEqual(p[3][6:], ["TP2", "RP2", "1. mP2"])
        self.assertEqual(p[4][6:], ["TP3", "RP3", "1. mP3"])
        self.assertEqual([r[:3] for r in p[1:]], [b[i][:3] for i in (2, 3, 6, 12)])

    def ambiente(self, d):
        pasta = Path(d, "planilha")
        pasta.mkdir()
        escreve(pasta / "planilha_cega.csv", em_branco())
        (pasta / "hashes.json").write_text(json.dumps({"sha256": {"planilha_cega.csv": md.sha(pasta / "planilha_cega.csv")}}),
                                           encoding="utf-8")
        (pasta / "congelada.json").write_text(json.dumps({"rejulgamento_a_partir_de": "04/01/2027"}), encoding="utf-8")
        return str(pasta), os.path.join(d, "rejulgamento")

    def test_gera_so_na_data_uma_vez(self):
        with tempfile.TemporaryDirectory() as d:
            pasta, saida = self.ambiente(d)
            with self.assertRaises(SystemExit):
                rj.gera(3, pasta, saida, hoje=datetime.date(2027, 1, 3))
            original, rj.N_LINHAS = rj.N_LINHAS, None
            try:
                with self.assertRaises(SystemExit):
                    rj.gera(None, pasta, saida, hoje=datetime.date(2027, 1, 4))
            finally:
                rj.N_LINHAS = original
            self.assertFalse(os.path.exists(saida))
            info = rj.gera(3, pasta, saida, hoje=datetime.date(2027, 1, 4))
            self.assertEqual(info["sorteadas"], rj.sorteia(em_branco(), 3))
            planilha = md.le_linhas(os.path.join(saida, "planilha_rejulgamento.csv"))
            self.assertEqual([r[0] for r in planilha[1:]], info["sorteadas"])
            self.assertEqual(info["sha256"]["planilha_rejulgamento.csv"], md.sha(os.path.join(saida, "planilha_rejulgamento.csv")))
            self.assertEqual(pc.le_json(saida, "sorteio.json"), info)
            with self.assertRaises(SystemExit):
                rj.gera(3, pasta, saida, hoje=datetime.date(2027, 1, 5))

    def test_para_se_a_planilha_em_branco_mudou(self):
        with tempfile.TemporaryDirectory() as d:
            pasta, saida = self.ambiente(d)
            with open(os.path.join(pasta, "planilha_cega.csv"), "a", encoding="utf-8") as f:
                f.write("x\n")
            with self.assertRaises(SystemExit):
                rj.gera(3, pasta, saida, hoje=datetime.date(2027, 1, 4))
            self.assertFalse(os.path.exists(saida))


if __name__ == "__main__":
    unittest.main()
