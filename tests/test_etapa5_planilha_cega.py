import csv
import json
import os
import random
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
import etapa5_extracao as x
import etapa5_planilha_cega as s

A, B, C = s.MODELOS
CAMPOS = ["id", "grupo", "pedido", "titulo", "resumo"]
AMOSTRA = [["P01", "ajuste", "BRP01", "x", "y"],
           ["P02", "avaliacao", "BRP02", "VIBRAçãO DE POÇO", "Uma bomba."],
           ["P03", "avaliacao", "BRP03", "Válvula", "Uma válvula de esfera."],
           ["P04", "avaliacao", "BRP04", "Fora", "Fora da conferência."]]
HUMANOS = [["P02", "BRP02", "bomba; Bomba ; poço"], ["P03", "BRP03", "nenhum"]]


def extracao(termos):
    return {"memes": [{"termo": t, "tipo": "material", "evidencias": ["T1"]} for t in termos],
            "relacoes": [], "funcoes": [], "efeitos": []}


def registro(pid, termos, valido=True):
    """Registro mínimo, só para termos_do_modelo."""
    return {"id": pid, "medidas": {"json_valido": valido}, "extracao": extracao(termos) if valido else None}


def registro_completo(pid, termos, valido=True):
    """Registro como o programa grava: trechos do texto consertado, resposta bruta, medidas e extração."""
    linha = dict(zip(CAMPOS, next(r for r in AMOSTRA if r[0] == pid)))
    trechos = x.trechos_da(linha)
    resposta = json.dumps(extracao(termos), ensure_ascii=False) if valido else "{"
    medidas, dados = x.confere(resposta, "stop", trechos)
    return {"id": pid, "pedido": linha["pedido"], "trechos": trechos, "resposta": resposta, "fim": "stop",
            "medidas": medidas, "extracao": dados}


def escreve_csv(caminho, cabecalho, linhas):
    with open(caminho, "w", encoding="utf-8-sig", newline="") as f:
        w = csv.writer(f)
        w.writerow(cabecalho)
        w.writerows(linhas)


def escreve_jsonl(caminho, registros):
    Path(caminho).write_text("".join(json.dumps(r, ensure_ascii=False) + "\n" for r in registros), encoding="utf-8")


def respostas_padrao():
    return {A: [("P02", ["Bomba", "bomba", "poço_de_petróleo"]), ("P03", ["Válvula de esfera"]), ("P04", ["outra"])],
            B: [("P02", ["Bomba", "-"]), ("P03", ["esfera"])],
            C: [("P02", ["Poço de Petróleo", "VIBRAÇÃO"]), ("P03", ["qualquer"], False)]}


def ambiente(d, respostas):
    """Pacote, rodada e listas falsas numa pasta temporária. respostas: modelo -> [(id, termos[, válida])]."""
    d = Path(d)
    pacote, rodada = d / "pacote", d / "rodada"
    pacote.mkdir()
    escreve_csv(pacote / "amostra.csv", CAMPOS, AMOSTRA)
    programa = d / "programa.py"
    programa.write_text("print(1)\n", encoding="utf-8")
    sha256 = {"amostra.csv": s.sha(pacote / "amostra.csv"), "etapa5_extracao.py": s.sha(programa), "prompt_v9.txt": "abc"}
    (pacote / "manifesto.json").write_text(json.dumps({"versao": "v9", "prompt": "prompt_v9.txt", "sha256": sha256}),
                                           encoding="utf-8")
    for m in s.MODELOS:
        p = rodada / "v9" / m
        p.mkdir(parents=True)
        versao = x.sha(json.dumps([sha256, x.MODELOS[m], x.MOTOR, x.JSON_FORCADO, x.MAX_SAIDA], sort_keys=True))
        rel = {"fase": "avaliacao", "versao_prompt": "v9", "sha256": sha256, "motor": x.MOTOR, "versao": versao}
        (p / "relatorio.json").write_text(json.dumps(rel), encoding="utf-8")
        escreve_jsonl(p / "respostas.jsonl", [registro_completo(*r) for r in respostas[m]])
    escreve_csv(d / "vinte.csv", ["id", "pedido", "fonte"], [["P02", "BRP02", "PATSTAT"], ["P03", "BRP03", "INPI"]])
    escreve_csv(d / "humanos.csv", ["id", "pedido", s.COLUNA_HUMANOS], HUMANOS)
    return {"pacote": str(pacote), "programa": str(programa), "rodada": str(rodada),
            "vinte": str(d / "vinte.csv"), "humanos": str(d / "humanos.csv")}


def le(caminho):
    with open(caminho, encoding="utf-8-sig", newline="") as f:
        return list(csv.reader(f))


class EsperadosDois:
    def __enter__(self):
        self.original, s.HUMANOS_ESPERADOS = s.HUMANOS_ESPERADOS, 2

    def __exit__(self, *_):
        s.HUMANOS_ESPERADOS = self.original


class TestPlanilhaCega(unittest.TestCase):
    def test_chave(self):
        self.assertEqual(s.chave("Válvula_de_ESFERA"), "valvula de esfera")
        self.assertEqual(s.chave("poço  de petróleo"), "poco de petroleo")
        self.assertEqual(s.chave("-"), "")

    def test_lista_humana(self):
        self.assertEqual(s.lista_humana("Válvula; bomba ;; valvula ; "), ["Válvula", "bomba"])
        self.assertEqual(s.lista_humana(" Nenhum "), [])
        for ruim in ("", " ; ", "bomba; -"):
            with self.assertRaises(SystemExit, msg=repr(ruim)):
                s.lista_humana(ruim)

    def test_termos_do_modelo(self):
        self.assertEqual(s.termos_do_modelo(registro("P1", ["Bomba", "bomba", "-", "Bomba_X"])), ({"bomba", "bomba x"}, 1))
        self.assertEqual(s.termos_do_modelo(registro("P1", ["x"], valido=False)), (set(), 0))
        r = registro("P1", ["x"])
        r["medidas"]["json_valido"] = False
        self.assertEqual(s.termos_do_modelo(r), (set(), 0))

    def test_monta_uniao_ordem_e_origem(self):
        termos = {A: {"P2": {"b", "a"}, "P1": {"x"}}, B: {"P2": {"a", "c"}}, C: {"P2": {"d"}, "P1": {"x", "y"}}}
        textos = {"P2": ("t2", "r2"), "P1": ("t1", "r1")}
        humanos = {"P1": ["m1", "m2"], "P2": []}
        planilha, origem = s.monta(textos, humanos, termos, semente=7)
        self.assertEqual([r[0] for r in planilha], list(range(1, 7)))
        self.assertEqual([r[1] for r in planilha], ["P1", "P1", "P2", "P2", "P2", "P2"])
        rnd, esperado = random.Random(7), []
        for u in (["x", "y"], ["a", "b", "c", "d"]):
            rnd.shuffle(u)
            esperado += u
        self.assertEqual([r[2] for r in planilha], esperado)
        primeiras = [r for r in planilha if r[6]]
        self.assertEqual([r[0] for r in primeiras], [1, 3])
        self.assertEqual(primeiras[0][6:], ["t1", "r1", "1. m1\n2. m2"])
        self.assertEqual(primeiras[1][6:], ["t2", "r2", "(nenhum)"])
        self.assertTrue(all(r[3:6] == ["", "", ""] for r in planilha))
        flags = {(r[1], r[2]): r[3:] for r in origem}
        self.assertEqual(flags[("P2", "a")], [1, 1, 0])
        self.assertEqual(flags[("P2", "d")], [0, 0, 1])
        self.assertEqual(flags[("P1", "x")], [1, 0, 1])
        self.assertEqual([r[:3] for r in origem], [r[:3] for r in planilha])

    def test_arriscada(self):
        for v in ("=SOMA(1)", "-abc", "+1", "@x", "012", "1e5"):
            self.assertTrue(s.arriscada(v), v)
        for v in ("abc", "12", "co2", "", 3):
            self.assertFalse(s.arriscada(v), v)

    def test_gera_cega_e_nao_repete(self):
        with tempfile.TemporaryDirectory() as d:
            ent = ambiente(d, respostas_padrao())
            saida, origem = os.path.join(d, "saida"), os.path.join(d, "origem")
            with EsperadosDois():
                r = s.gera(saida=saida, origem=origem, **ent)
                with self.assertRaises(SystemExit):
                    s.gera(saida=saida, origem=os.path.join(d, "outra"), **ent)
                with self.assertRaises(SystemExit):
                    s.gera(saida=os.path.join(d, "outra"), origem=origem, **ent)
            self.assertEqual(sorted(os.listdir(saida)), ["hashes.json", "planilha_cega.csv", "textos_das_20.txt"])
            self.assertEqual(os.listdir(origem), ["origem.csv"])
            planilha = le(os.path.join(saida, "planilha_cega.csv"))
            self.assertEqual(planilha[0], s.CABECALHO)
            termos = {(t[1], t[2]) for t in planilha[1:]}
            self.assertEqual(termos, {("P02", "bomba"), ("P02", "poco de petroleo"), ("P02", "vibracao"),
                                      ("P03", "valvula de esfera"), ("P03", "esfera")})
            texto = "".join("".join(t) for t in planilha)
            self.assertNotIn("qwen", texto)
            self.assertNotIn("_", texto)
            self.assertIn("VIBRAÇÃO DE POÇO", texto)
            self.assertIn("1. bomba\n2. poço", texto)
            apoio = Path(saida, "textos_das_20.txt").read_text(encoding="utf-8")
            self.assertIn("===== P02 =====\nTÍTULO: VIBRAÇÃO DE POÇO\n\nRESUMO: Uma bomba.", apoio)
            self.assertIn("===== P03 =====", apoio)
            self.assertIn("(nenhum)", apoio)
            self.assertNotIn("P04", apoio)
            self.assertNotIn("qwen", apoio)
            o = le(os.path.join(origem, "origem.csv"))
            flags = {(t[1], t[2]): t[3:] for t in o[1:]}
            self.assertEqual(flags[("P02", "bomba")], ["1", "1", "0"])
            self.assertEqual(flags[("P02", "poco de petroleo")], ["1", "0", "1"])
            self.assertEqual(r["contagens"]["chaves_vazias_descartadas"], {A: 0, B: 1, C: 0})
            self.assertEqual(r["contagens"]["chaves_por_modelo"], {A: 3, B: 2, C: 2})
            self.assertEqual(r["sha256"], {"planilha_cega.csv": s.sha(os.path.join(saida, "planilha_cega.csv")),
                                           "textos_das_20.txt": s.sha(os.path.join(saida, "textos_das_20.txt")),
                                           "origem.csv": s.sha(os.path.join(origem, "origem.csv"))})
            self.assertEqual(r["entradas"]["src/etapa5_planilha_cega.py"], s.sha(s.__file__))
            with open(os.path.join(saida, "hashes.json"), encoding="utf-8") as f:
                self.assertEqual(json.load(f), r)

    def test_para_se_algo_nao_bate(self):
        def tenta(muda):
            with tempfile.TemporaryDirectory() as d:
                ent = ambiente(d, respostas_padrao())
                muda(Path(d), ent)
                saida, origem = os.path.join(d, "saida"), os.path.join(d, "origem")
                with EsperadosDois(), self.assertRaises(SystemExit):
                    s.gera(saida=saida, origem=origem, **ent)
                self.assertFalse(os.path.exists(saida) or os.path.exists(origem))

        def rel(d, m, **mudancas):
            p = d / "rodada" / "v9" / m / "relatorio.json"
            p.write_text(json.dumps({**json.loads(p.read_text(encoding="utf-8")), **mudancas}), encoding="utf-8")

        def regs(d, m, muda_registro):
            p = d / "rodada" / "v9" / m / "respostas.jsonl"
            rs = [json.loads(t) for t in p.read_text(encoding="utf-8").splitlines()]
            muda_registro(rs[0])
            escreve_jsonl(p, rs)

        def programa(d, ent):
            Path(ent["programa"]).write_text("print(2)\n", encoding="utf-8")

        def fase(d, ent):
            rel(d, B, fase="ajuste")

        def motor(d, ent):
            rel(d, C, motor={**x.MOTOR, "max_num_seqs": 16})

        def versao(d, ent):
            rel(d, A, versao="0")

        def falta(d, ent):
            escreve_jsonl(d / "rodada" / "v9" / C / "respostas.jsonl", [registro_completo("P02", ["x"])])

        def repetida(d, ent):
            p = d / "rodada" / "v9" / A / "respostas.jsonl"
            p.write_text(p.read_text(encoding="utf-8") * 2, encoding="utf-8")

        def trechos(d, ent):
            regs(d, A, lambda g: g["trechos"].update(T1="outro texto"))

        def extracao_alterada(d, ent):
            regs(d, B, lambda g: g["extracao"]["memes"].append({"termo": "inventado", "tipo": "material", "evidencias": ["T1"]}))

        def poucos_humanos(d, ent):
            escreve_csv(ent["humanos"], ["id", "pedido", s.COLUNA_HUMANOS], [["P02", "BRP02", "bomba"], ["P03", "BRP03", "nenhum"]])

        def humano_vazio(d, ent):
            escreve_csv(ent["humanos"], ["id", "pedido", s.COLUNA_HUMANOS], [["P02", "BRP02", "bomba; poço"], ["P03", "BRP03", ""]])

        def humano_repetido(d, ent):
            escreve_csv(ent["humanos"], ["id", "pedido", s.COLUNA_HUMANOS], HUMANOS + [["P02", "BRP02", "outro"]])

        def outro_pedido(d, ent):
            escreve_csv(ent["humanos"], ["id", "pedido", s.COLUNA_HUMANOS], [["P02", "BRX", "bomba; poço"], ["P03", "BRP03", "nenhum"]])

        def outra_patente(d, ent):
            escreve_csv(ent["vinte"], ["id", "pedido", "fonte"], [["P02", "BRP02", "x"], ["P04", "BRP04", "x"]])

        def ajuste(d, ent):
            escreve_csv(ent["vinte"], ["id", "pedido", "fonte"], [["P02", "BRP02", "x"], ["P01", "BRP01", "x"]])
            escreve_csv(ent["humanos"], ["id", "pedido", s.COLUNA_HUMANOS], [["P02", "BRP02", "bomba; poço"], ["P01", "BRP01", "nenhum"]])

        for muda in (programa, fase, motor, versao, falta, repetida, trechos, extracao_alterada, poucos_humanos,
                     humano_vazio, humano_repetido, outro_pedido, outra_patente, ajuste):
            with self.subTest(muda.__name__):
                tenta(muda)

    def test_ambiente_valido_passa(self):
        """Garante que os casos de parada acima param pelo motivo testado, e não por defeito do ambiente."""
        with tempfile.TemporaryDirectory() as d:
            ent = ambiente(d, respostas_padrao())
            with EsperadosDois():
                s.gera(saida=os.path.join(d, "saida"), origem=os.path.join(d, "origem"), **ent)


if __name__ == "__main__":
    unittest.main()
