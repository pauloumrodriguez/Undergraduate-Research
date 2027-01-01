import csv
import json
import os
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
import etapa5_medidas as md
import etapa5_planilha_cega as pc

CAB = pc.CABECALHO
N_HUMANOS = {"P1": 2, "P2": 0}


def em_branco():
    return [CAB,
            ["1", "P1", "bomba", "", "", "", "Título", "Resumo\ncom linha", "1. bomba\n2. poço"],
            ["2", "P1", "poco", "", "", "", "", "", ""],
            ["3", "P2", "valvula", "", "", "", "T2", "R2", "(nenhum)"],
            ["4", "P2", "sistema", "", "", "", "", "", ""]]


def julgada(**mudancas):
    """Planilha julgada coerente; mudancas: linha -> (corresponde, é meme?, data)."""
    j = [list(r) for r in em_branco()]
    valores = {1: ("1", "", "30/12/2026"), 2: ("2", "sim", ""), 3: ("", "sim", "01/01/2027"), 4: ("", "não", "")}
    valores.update({int(k[1:]): v for k, v in mudancas.items()})
    for n, (c, m, d) in valores.items():
        j[n][3:6] = [c, m, d]
    return j


def escreve(caminho, linhas):
    with open(caminho, "w", encoding="utf-8-sig", newline="") as f:
        csv.writer(f).writerows(linhas)


class TestProblemas(unittest.TestCase):
    def test_coerente_nao_tem_problema(self):
        self.assertEqual(md.problemas(em_branco(), julgada(), N_HUMANOS), [])

    def test_aceita_variacoes_que_nao_mudam_o_julgamento(self):
        j = julgada(l2=(" 2 ", "Sim", ""), l4=("", "NAO", ""))
        j[1][7] = "Resumo\r\ncom linha"
        self.assertEqual(md.problemas(em_branco(), j, N_HUMANOS), [])

    def test_cada_inconsistencia(self):
        casos = {
            "l1": (("3", "", "30/12/2026"), "meme nº 3 não existe nesta patente (1 a 2)"),
            "l2": (("0", "sim", ""), "meme nº 0 não existe nesta patente (1 a 2)"),
            "l3": (("1", "sim", "01/01/2027"), "meme nº 1 não existe nesta patente (a lista humana é \"nenhum\")"),
            "l4": (("", "", ""), "\"é meme?\" vazio sem correspondência"),
        }
        for linha, (valor, esperado) in casos.items():
            with self.subTest(linha):
                self.assertEqual(md.problemas(em_branco(), julgada(**{linha: valor}), N_HUMANOS),
                                 [(linha[1:], esperado)])
        self.assertEqual(md.problemas(em_branco(), julgada(l2=("1;2", "sim", "")), N_HUMANOS),
                         [("2", "correspondência não é um número só")])
        self.assertEqual(md.problemas(em_branco(), julgada(l2=("1", "não", "")), N_HUMANOS),
                         [("2", "correspondência com \"não\"")])
        self.assertEqual(md.problemas(em_branco(), julgada(l4=("", "talvez", "")), N_HUMANOS),
                         [("4", "\"é meme?\" com valor diferente de sim ou não")])
        self.assertEqual(md.problemas(em_branco(), julgada(l3=("", "sim", "")), N_HUMANOS),
                         [("3", "falta a data na primeira linha da patente")])

    def test_mudanca_fora_do_julgamento(self):
        for c in (0, 1, 2, 6, 7, 8):
            with self.subTest(coluna=CAB[c]):
                j = julgada()
                j[2][c] = j[2][c] + "x"
                self.assertEqual(md.problemas(em_branco(), j, N_HUMANOS), [("2", "coluna fora do julgamento foi mudada")])
        j = julgada()
        j[2] = j[2][:5]
        self.assertEqual(md.problemas(em_branco(), j, N_HUMANOS), [("2", "número de colunas diferente")])

    def test_linhas_e_cabecalho(self):
        j = julgada()
        self.assertEqual(md.problemas(em_branco(), j[:-1], N_HUMANOS)[0][0], "arquivo")
        j[0] = j[0][:-1] + ["outra"]
        self.assertEqual(md.problemas(em_branco(), j, N_HUMANOS)[0][0], "cabeçalho")

    def test_datas(self):
        ultima, avisos = md.datas(julgada())
        self.assertEqual(ultima.isoformat(), "2027-01-01")
        self.assertEqual(avisos, [])
        ultima, avisos = md.datas(julgada(l1=("1", "", "2026-12-30")))
        self.assertEqual(ultima.isoformat(), "2027-01-01")
        self.assertEqual(avisos, [("1", "data fora do formato dd/mm/aaaa")])


class TestConfere(unittest.TestCase):
    def ambiente(self, d, linhas_julgadas):
        pasta = Path(d, "planilha")
        pasta.mkdir()
        escreve(pasta / "planilha_cega.csv", em_branco())
        escreve(pasta / "planilha_julgada.csv", linhas_julgadas)
        humanos = Path(d, "humanos.csv")
        escreve(humanos, [["id", "pedido", pc.COLUNA_HUMANOS], ["P1", "x", "bomba; poço"], ["P2", "y", "nenhum"]])
        (pasta / "hashes.json").write_text(json.dumps({
            "sha256": {"planilha_cega.csv": md.sha(pasta / "planilha_cega.csv")},
            "entradas": {str(humanos): md.sha(humanos)}}), encoding="utf-8")
        return str(pasta), str(humanos)

    def registros(self, pasta):
        return [json.loads(t) for t in Path(pasta, "conferencias.jsonl").read_text(encoding="utf-8").splitlines()]

    def test_com_problema_registra_e_nao_congela(self):
        with tempfile.TemporaryDirectory() as d:
            pasta, humanos = self.ambiente(d, julgada(l4=("", "", "")))
            achados, _, cong = md.confere(pasta, humanos, agora="t1")
            self.assertEqual(achados, [("4", "\"é meme?\" vazio sem correspondência")])
            self.assertIsNone(cong)
            self.assertFalse(os.path.exists(os.path.join(pasta, "congelada.json")))
            self.assertEqual(self.registros(pasta)[0]["problemas"], [["4", "\"é meme?\" vazio sem correspondência"]])

    def test_sem_problema_congela_uma_vez(self):
        with tempfile.TemporaryDirectory() as d:
            pasta, humanos = self.ambiente(d, julgada(l4=("", "", "")))
            md.confere(pasta, humanos, agora="t1")
            escreve(os.path.join(pasta, "planilha_julgada.csv"), julgada())
            achados, _, cong = md.confere(pasta, humanos, agora="t2")
            self.assertEqual(achados, [])
            self.assertEqual(cong["sha256_julgada"], md.sha(os.path.join(pasta, "planilha_julgada.csv")))
            self.assertEqual(cong["ultima_data_de_julgamento"], "01/01/2027")
            self.assertEqual(cong["rejulgamento_a_partir_de"], "04/01/2027")
            self.assertEqual(cong["congelada_em"], "t2")
            self.assertEqual(pc.le_json(pasta, "congelada.json"), cong)
            self.assertEqual([r["quando"] for r in self.registros(pasta)], ["t1", "t2"])
            self.assertEqual(md.confere(pasta, humanos, agora="t3")[2], cong)
            escreve(os.path.join(pasta, "planilha_julgada.csv"), julgada(l2=("", "sim", "")))
            with self.assertRaises(SystemExit):
                md.confere(pasta, humanos, agora="t4")

    def test_para_se_a_planilha_em_branco_ou_a_lista_humana_mudou(self):
        for arquivo in ("planilha_cega.csv", "humanos"):
            with self.subTest(arquivo), tempfile.TemporaryDirectory() as d:
                pasta, humanos = self.ambiente(d, julgada())
                alvo = humanos if arquivo == "humanos" else os.path.join(pasta, arquivo)
                with open(alvo, "a", encoding="utf-8") as f:
                    f.write("x\n")
                with self.assertRaises(SystemExit):
                    md.confere(pasta, humanos, agora="t1")


if __name__ == "__main__":
    unittest.main()
