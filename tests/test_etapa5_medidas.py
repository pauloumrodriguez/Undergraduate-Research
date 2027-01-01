import csv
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



A, B, C = pc.MODELOS
ORIGEM = [["linha", "id", "termo", A, B, C],
          ["1", "P1", "bomba", "1", "1", "0"],
          ["2", "P1", "poco", "1", "0", "1"],
          ["3", "P2", "valvula", "0", "1", "1"],
          ["4", "P2", "sistema", "1", "0", "1"]]


class Esperados:
    def __init__(self, n):
        self.n = n

    def __enter__(self):
        self.original, pc.HUMANOS_ESPERADOS = pc.HUMANOS_ESPERADOS, self.n

    def __exit__(self, *_):
        pc.HUMANOS_ESPERADOS = self.original


class TestMedidas(unittest.TestCase):
    def test_contagens_e_medidas(self):
        por = md.contagens(julgada(), ORIGEM, N_HUMANOS)
        t = {m: md.totais(por[m], ["P1", "P2"], N_HUMANOS) for m in pc.MODELOS}
        self.assertEqual(t[A], {"termos": 3, "sim": 2, "corresponde": 2, "nao": 1, "achados": 2, "humanos": 2})
        self.assertEqual(t[B], {"termos": 2, "sim": 2, "corresponde": 1, "nao": 0, "achados": 1, "humanos": 2})
        self.assertEqual(t[C], {"termos": 3, "sim": 2, "corresponde": 1, "nao": 1, "achados": 1, "humanos": 2})
        esperado = {A: (2 / 3, 1, 0.8, 2 / 3, 0.8), B: (1, 0.5, 2 / 3, 0.5, 0.5), C: (2 / 3, 0.5, 4 / 7, 1 / 3, 0.4)}
        for m, valores in esperado.items():
            v = md.medidas(t[m])
            for k, e in zip(md.METRICAS, valores):
                self.assertAlmostEqual(v[k], e, msg=f"{m} {k}")

    def test_varios_termos_no_mesmo_meme_contam_uma_vez_na_revocacao(self):
        por = md.contagens(julgada(l2=("1", "", "")), ORIGEM, N_HUMANOS)
        t = md.totais(por[A], ["P1", "P2"], N_HUMANOS)
        self.assertEqual((t["corresponde"], t["achados"]), (2, 1))
        self.assertAlmostEqual(md.medidas(t)["R"], 0.5)

    def test_sem_termos_precisao_zero(self):
        v = md.medidas({"termos": 0, "sim": 0, "corresponde": 0, "nao": 0, "achados": 0, "humanos": 3})
        self.assertEqual((v["P"], v["R"], v["F1"], v["P_estrita"], v["F1_estrito"]), (0.0, 0.0, 0.0, 0.0, 0.0))

    def test_origem_que_nao_bate_para(self):
        for muda in (lambda o: o[1].__setitem__(2, "outro"), lambda o: o[2].__setitem__(3, "2"),
                     lambda o: o[3].__setitem__(slice(3, 6), ["0", "0", "0"]), lambda o: o.pop()):
            o = [list(r) for r in ORIGEM]
            muda(o)
            with self.assertRaises(SystemExit):
                md.contagens(julgada(), o, N_HUMANOS)

    def test_percentil_como_o_numpy(self):
        self.assertAlmostEqual(md.percentil([1, 2, 3, 4], 0.25), 1.75)
        self.assertAlmostEqual(md.percentil([1, 2, 3, 4], 0.5), 2.5)
        self.assertEqual(md.percentil([1, 2, 3, 4], 1), 4)
        self.assertEqual(md.percentil([1, 2, 3, 4], 0), 1)
        dez = list(range(10))
        self.assertAlmostEqual(md.percentil(dez, 0.975), 8.775)
        self.assertAlmostEqual(md.percentil(dez, 0.025), 0.225)
        self.assertEqual(md.intervalo([3, 1, 2]), [md.percentil([1, 2, 3], 0.025), md.percentil([1, 2, 3], 0.975)])

    def test_bootstrap_pareado_repetivel_e_descarta_sem_humanos(self):
        por = md.contagens(julgada(), ORIGEM, N_HUMANOS)
        series, descartadas = md.bootstrap(por, N_HUMANOS, semente=5, reamostras=200)
        self.assertEqual(md.bootstrap(por, N_HUMANOS, semente=5, reamostras=200), (series, descartadas))
        rnd, esperadas, manual = random.Random(5), 0, {m: [] for m in pc.MODELOS}
        for _ in range(200):
            s = rnd.choices(["P1", "P2"], k=2)
            if s == ["P2", "P2"]:
                esperadas += 1
                continue
            for m in pc.MODELOS:
                manual[m].append(md.medidas(md.totais(por[m], s, N_HUMANOS))["F1"])
        self.assertGreater(esperadas, 0)
        self.assertEqual(descartadas, esperadas)
        for m in pc.MODELOS:
            self.assertEqual(series[m]["F1"], manual[m])
            self.assertEqual(len(series[m]["P"]), 200 - esperadas)

    def test_regra1(self):
        def rel(json_valido, horas):
            return {"json_valido": json_valido, "patentes": 50, "horas_para_20_mil": horas}
        self.assertEqual(md.regra1({A: rel(50, 10.02), B: rel(50, 8.82), C: rel(50, 42.58)}), [A, B])
        self.assertEqual(md.regra1({A: rel(50, 35.0), B: rel(50, 22.9), C: rel(50, 47.7)}), [A, B, C])
        self.assertEqual(md.regra1({A: rel(47, 5.0), B: rel(48, 20.0), C: rel(50, 20.01)}), [B])
        self.assertEqual(md.regra1({A: rel(47, 5.0), B: rel(48, 21.0), C: rel(50, 30.0)}), [B, C])

    def test_regras_2_e_4(self):
        def pontos(f1a, f1b, pa=0.8, pb=0.8, ea=0.5, eb=0.5):
            return {A: {"F1": f1a, "P": pa, "F1_estrito": ea}, B: {"F1": f1b, "P": pb, "F1_estrito": eb}}
        horas = {A: 10.0, B: 8.0}
        longe = {A: {"F1": [0.9] * 10}, B: {"F1": [0.5] * 10}}
        perto = {A: {"F1": [0.6 + 0.02 * i for i in range(10)]}, B: {"F1": [0.7] * 10}}
        r = md.regras_2_e_4(pontos(0.5, 0.6), [A, B], horas, longe)
        self.assertEqual((r["mais_rapido"], r["vencedor_f1"], r["diferenca_f1"], r["escolhido"]), (B, B, None, B))
        r = md.regras_2_e_4(pontos(0.9, 0.5), [A, B], horas, longe)
        self.assertEqual((r["vencedor_f1"], r["diferenca_f1"]["inclui_zero"], r["escolhido"]), (A, False, A))
        self.assertAlmostEqual(r["diferenca_f1"]["ponto"], 0.4)
        r = md.regras_2_e_4(pontos(0.75, 0.7), [A, B], horas, perto)
        self.assertEqual((r["vencedor_f1"], r["diferenca_f1"]["inclui_zero"], r["escolhido"]), (A, True, B))
        r = md.regras_2_e_4(pontos(0.6, 0.6), [A, B], horas, longe)
        self.assertEqual((r["vencedor_f1"], r["escolhido"]), (B, B))
        r = md.regras_2_e_4(pontos(0.9, 0.5, pa=0.69), [A, B], horas, longe)
        self.assertEqual((r["escolhido_regra_2"], r["precisao_do_escolhido"], r["escolhido"]), (A, 0.69, None))
        r = md.regras_2_e_4(pontos(0.9, 0.5, ea=0.1, eb=0.3), [A, B], horas, longe)
        self.assertEqual((r["vencedor_f1"], r["vencedor_f1_estrito"]), (A, B))
        self.assertIsNone(md.regras_2_e_4(pontos(0.9, 0.5), [], horas, longe)["escolhido"])

    def ambiente(self, d):
        d = Path(d)
        pasta, origem, pacote = d / "planilha", d / "origem", d / "pacote"
        for p in (pasta, origem, pacote):
            p.mkdir()
        escreve(pasta / "planilha_cega.csv", em_branco())
        escreve(pasta / "planilha_julgada.csv", julgada())
        escreve(origem / "origem.csv", ORIGEM)
        humanos = d / "humanos.csv"
        escreve(humanos, [["id", "pedido", pc.COLUNA_HUMANOS], ["P1", "x", "bomba; poço"], ["P2", "y", "nenhum"]])
        (pasta / "hashes.json").write_text(json.dumps({
            "sha256": {"planilha_cega.csv": md.sha(pasta / "planilha_cega.csv"), "origem.csv": md.sha(origem / "origem.csv")},
            "entradas": {str(humanos): md.sha(humanos)},
            "contagens": {"chaves_vazias_descartadas": {A: 0, B: 1, C: 0}}}), encoding="utf-8")
        (pasta / "congelada.json").write_text(json.dumps({"sha256_julgada": md.sha(pasta / "planilha_julgada.csv")}),
                                              encoding="utf-8")
        (pacote / "manifesto.json").write_text(json.dumps({"versao": "v9"}), encoding="utf-8")
        for m, horas in ((A, 10.0), (B, 8.0), (C, 40.0)):
            p = d / "rodada" / "v9" / m
            p.mkdir(parents=True)
            (p / "relatorio.json").write_text(json.dumps({"fase": "avaliacao", "versao_prompt": "v9", "json_valido": 50,
                                                          "patentes": 50, "horas_para_20_mil": horas}), encoding="utf-8")
        return {"pasta": str(pasta), "origem": str(origem / "origem.csv"), "humanos": str(humanos),
                "rodada": str(d / "rodada"), "pacote": str(pacote), "saida": str(d / "medidas.json")}

    def test_mede_ponta_a_ponta(self):
        with tempfile.TemporaryDirectory() as d, Esperados(2):
            ent = self.ambiente(d)
            r = md.mede(**ent)
            self.assertEqual(pc.le_json(ent["saida"]), json.loads(json.dumps(r)))
            self.assertAlmostEqual(r["modelos"][A]["pontos"]["F1"], 0.8)
            self.assertEqual(r["modelos"][B]["contagens"]["chaves_vazias_descartadas"], 1)
            self.assertEqual(r["modelos"][C]["contagens"]["humanos_nao_achados"], 1)
            self.assertEqual(r["regra_1_passam"], [A, B])
            self.assertEqual((r["mais_rapido"], r["vencedor_f1"], r["escolhido_regra_2"]), (B, A, A))
            self.assertFalse(r["diferenca_f1"]["inclui_zero"])
            self.assertIsNone(r["escolhido"])
            self.assertGreater(r["reamostras_descartadas"], 0)
            self.assertEqual(len(r["modelos"][A]["intervalos"]["F1"]), 2)
            with self.assertRaises(SystemExit):
                md.mede(**ent)

    def test_mede_para_se_algo_nao_e_o_congelado(self):
        def julgada_mudada(ent):
            escreve(os.path.join(ent["pasta"], "planilha_julgada.csv"), julgada(l2=("", "sim", "")))

        def origem_mudada(ent):
            o = [list(r) for r in ORIGEM]
            o[1][3] = "0"
            escreve(ent["origem"], o)

        def relatorio_de_ajuste(ent):
            p = os.path.join(ent["rodada"], "v9", A, "relatorio.json")
            Path(p).write_text(json.dumps({"fase": "ajuste", "versao_prompt": "v9"}), encoding="utf-8")

        for muda in (julgada_mudada, origem_mudada, relatorio_de_ajuste):
            with self.subTest(muda.__name__), tempfile.TemporaryDirectory() as d, Esperados(2):
                ent = self.ambiente(d)
                muda(ent)
                with self.assertRaises(SystemExit):
                    md.mede(**ent)
                self.assertFalse(os.path.exists(ent["saida"]))
        with tempfile.TemporaryDirectory() as d:
            ent = self.ambiente(d)
            with self.assertRaises(SystemExit):
                md.mede(**ent)


if __name__ == "__main__":
    unittest.main()
