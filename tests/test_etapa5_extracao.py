import csv
import json
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
import etapa5_extracao as x

T = {"T1": "Válvula de controle", "R1": "A válvula de controle regula o fluxo."}


def resposta(termo="válvula de controle", evid=("R1",), rel=()):
    return json.dumps({"memes": [{"termo": termo, "tipo": "material", "evidencias": list(evid)}],
                       "relacoes": list(rel), "funcoes": [], "efeitos": []})


class TestPartes(unittest.TestCase):
    def test_segmenta_sem_perder_texto(self):
        texto = "Frase um. " + "palavra " * 100 + "fim; outra parte."
        s = x.segmenta(texto, "R")
        self.assertEqual(" ".join(s.values()), texto)
        self.assertTrue(all(len(v) <= x.MAX_TRECHO for v in s.values()))
        self.assertEqual(list(s)[0], "R1")
        self.assertEqual("".join(x.segmenta("a" * 600, "R").values()), "a" * 600)

    def test_conserta_maiusculas_com_acento_minusculo(self):
        self.assertEqual(x.conserta_maiusculas("SISTEMA, MéTODO DE CONTROLAR VIBRAçãO INDUZIDA POR VóRTICE."),
                         "SISTEMA, MÉTODO DE CONTROLAR VIBRAÇÃO INDUZIDA POR VÓRTICE.")
        self.assertEqual(x.conserta_maiusculas("óLEO E GáS; FORMAçàO; ORIFìCIO; OPERAçõES"),
                         "ÓLEO E GÁS; FORMAÇÀO; ORIFÌCIO; OPERAÇÕES")
        for certo in ("é apresentado um sistema", "Válvula de controle", "medição Ez on-line", "pH 7,5",
                      "MÉTODO PARA PRODUÇÃO", "CO2", "Já", "ÓLEO", "McDonáld", "poço_1", ""):
            self.assertEqual(x.conserta_maiusculas(certo), certo)

    def test_trechos_usam_texto_consertado(self):
        t = x.trechos_da({"titulo": "VáLVULA", "resumo": "A VáLVULA regula. é usada no poço."})
        self.assertEqual(t, {"T1": "VÁLVULA", "R1": "A VÁLVULA regula.", "R2": "é usada no poço."})

    def test_conserto_nao_muda_os_cortes(self):
        for n in (250, 252, 254, 256, 258):
            texto = "a" * n + " VIBRAçãO INDUZIDA POR VóRTICE; " + "PERFURAçãO " * 40 + "fim."
            antes, depois = x.segmenta(texto, "R"), x.segmenta(x.conserta_maiusculas(texto), "R")
            self.assertEqual([len(v) for v in antes.values()], [len(v) for v in depois.values()])

    def test_confere_termo_no_trecho(self):
        m, d = x.confere(resposta("VALVULA de controle"), "stop", T)
        self.assertEqual((m["json_valido"], m["memes"], m["memes_no_trecho"]), (True, 1, 1))
        m, _ = x.confere(resposta("controle válvula"), "stop", T)
        self.assertEqual((m["memes_no_trecho"], m["memes_palavras_no_trecho"]), (0, 1))
        self.assertEqual(x.confere(resposta("valv"), "stop", T)[0]["memes_no_trecho"], 0)

    def test_falhas_nao_viram_lista_vazia(self):
        for texto, fim in (("{", "stop"), (resposta(), "length"), (resposta(evid=("R9",)), "stop"), ("[]", "stop"),
                           (resposta(evid=()), "stop")):
            m, d = x.confere(texto, fim, T)
            self.assertFalse(m["json_valido"])
            self.assertIsNone(d)

    def test_relacao_so_conta_com_memes_da_lista(self):
        r = {"meme_a": "válvula de controle", "meme_b": "bomba", "evidencias": ["R1"]}
        m, _ = x.confere(resposta(rel=[r]), "stop", T)
        self.assertEqual((m["relacoes"], m["relacoes_com_memes_da_lista"]), (1, 0))

    def test_resposta_vazia_e_valida_mas_aparece(self):
        vazia = json.dumps({"memes": [], "relacoes": [], "funcoes": [], "efeitos": []})
        m, _ = x.confere(vazia, "stop", T)
        s = x.resume([m, x.confere(resposta(), "stop", T)[0]], 1)
        self.assertEqual((s["json_valido"], s["validas_sem_memes"]), (2, 1))

    def test_diagnostico_aceita_cerca_markdown(self):
        r = x.diagnostico(lambda c, e: [("```json\n" + resposta() + "\n```", "stop", 1, 1)], [[]], [T])
        self.assertEqual(r[0]["medidas"]["memes"], 1)

    def test_exemplo_do_prompt_segue_o_formato(self):
        texto = (Path(__file__).resolve().parents[1] / "notebooks/piloto_qwen/prompt_memes_v2.txt").read_text(encoding="utf-8")
        trechos = dict(l[1:].split("] ", 1) for l in texto.splitlines() if l.startswith("["))
        m, _ = x.confere(next(l for l in texto.splitlines() if l.startswith("{")), "stop", trechos)
        self.assertEqual((m["json_valido"], m["memes"], m["relacoes_com_memes_da_lista"]), (True, 4, 1))

    def test_meme_alheio_a_patente(self):
        self.assertEqual(x.confere(resposta("lâmina flexível"), "stop", T)[0]["memes_alheios"], 1)
        self.assertEqual(x.confere(resposta("controles de fluxos"), "stop", T)[0]["memes_alheios"], 0)

    def test_resume(self):
        a, b = x.confere(resposta(), "stop", T)[0], x.confere("{", "stop", T)[0]
        s = x.resume([a, b], 18)
        self.assertEqual((s["json_valido_parcela"], s["segundos_por_patente"], s["horas_para_20_mil"]), (0.5, 9.0, 50.0))


class TestRodada(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.p = Path(self.tmp.name)
        with open(self.p / "amostra.csv", "w", encoding="utf-8-sig", newline="") as f:
            w = csv.writer(f)
            w.writerow(["id", "grupo", "pedido", "titulo", "resumo"])
            w.writerows([f"P{i}", "ajuste" if i < 3 else "avaliacao", f"PI{i}", T["T1"], T["R1"]] for i in range(5))
        (self.p / "prompt.txt").write_text("extraia", encoding="utf-8")
        self.manifesto()
        self.gpu_original = x.gpu
        self.cargas, x.gpu = 0, lambda: "falsa"

    def tearDown(self):
        x.gpu = self.gpu_original
        self.tmp.cleanup()

    def manifesto(self):
        s = {n: x.sha((self.p / n).read_bytes()) for n in ("amostra.csv", "prompt.txt")}
        (self.p / "manifesto.json").write_text(json.dumps({"versao": "v1", "prompt": "prompt.txt", "sha256": s}))
        return s

    def falso(self, modelo):
        self.cargas += 1
        return (lambda c, e: [(resposta(), "stop", 10, 5) for _ in c]), {"vllm": "falso"}

    def test_roda_e_nao_repete(self):
        r = x.roda("teste", "qwen3-8b", str(self.p), self.falso)
        self.assertEqual((r["patentes"], r["json_valido"], r["memes_sem_formato_forcado"]), (2, 2, 2))
        self.assertEqual(r["patentes_com_maiusculas_corrigidas"], 0)
        arq = self.p / "resultados/teste/v1/qwen3-8b/respostas.jsonl"
        self.assertEqual([json.loads(l)["id"] for l in arq.read_text(encoding="utf-8").splitlines()], ["P0", "P1"])
        x.roda("teste", "qwen3-8b", str(self.p), self.falso)
        self.assertEqual(self.cargas, 1)

    def test_conta_e_grava_o_texto_consertado(self):
        with open(self.p / "amostra.csv", "w", encoding="utf-8-sig", newline="") as f:
            w = csv.writer(f)
            w.writerow(["id", "grupo", "pedido", "titulo", "resumo"])
            w.writerows([["P0", "ajuste", "PI0", "VáLVULA DE CONTROLE", T["R1"]], ["P1", "ajuste", "PI1", T["T1"], T["R1"]]])
        self.manifesto()
        r = x.roda("teste", "qwen3-8b", str(self.p), self.falso)
        self.assertEqual(r["patentes_com_maiusculas_corrigidas"], 1)
        arq = self.p / "resultados/teste/v1/qwen3-8b/respostas.jsonl"
        self.assertEqual(json.loads(arq.read_text(encoding="utf-8").splitlines()[0])["trechos"]["T1"], "VÁLVULA DE CONTROLE")

    def test_avaliacao_exige_congelamento(self):
        with self.assertRaises(SystemExit):
            x.roda("avaliacao", "qwen3-8b", str(self.p), self.falso)
        congelado = {"versao": "v1", "prompt": "prompt.txt", "sha256": self.manifesto()}
        for chave, outro in (("versao", "v0"), ("prompt", "outro.txt")):
            (self.p / "congelado.json").write_text(json.dumps({**congelado, chave: outro}))
            with self.assertRaises(SystemExit):
                x.roda("avaliacao", "qwen3-8b", str(self.p), self.falso)
        (self.p / "congelado.json").write_text(json.dumps(congelado))
        self.assertEqual(x.roda("avaliacao", "qwen3-8b", str(self.p), self.falso)["patentes"], 2)

    def test_prompt_sem_hash_para(self):
        (self.p / "solto.txt").write_text("outro prompt", encoding="utf-8")
        s = {n: x.sha((self.p / n).read_bytes()) for n in ("amostra.csv", "prompt.txt")}
        (self.p / "manifesto.json").write_text(json.dumps({"versao": "v1", "prompt": "solto.txt", "sha256": s}))
        with self.assertRaises(SystemExit):
            x.roda("teste", "qwen3-8b", str(self.p), self.falso)

    def test_arquivo_trocado_para(self):
        (self.p / "prompt.txt").write_text("outro", encoding="utf-8")
        with self.assertRaises(SystemExit):
            x.roda("teste", "qwen3-8b", str(self.p), self.falso)

    def test_nao_sobrescreve_outra_configuracao(self):
        x.roda("teste", "qwen3-8b", str(self.p), self.falso)
        (self.p / "prompt.txt").write_text("outro", encoding="utf-8")
        self.manifesto()
        with self.assertRaises(SystemExit):
            x.roda("teste", "qwen3-8b", str(self.p), self.falso)


if __name__ == "__main__":
    unittest.main()
