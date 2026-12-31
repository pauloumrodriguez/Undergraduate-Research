"""Piloto de extração de memes com o Qwen (etapa 5), rodada 1: uma chamada por patente, em lote, no Colab.

Uso: python etapa5_extracao.py <fase> <modelo> <pasta>
fase: teste (2 patentes do ajuste), ajuste (10) ou avaliacao (50; exige prompt congelado em congelado.json).
A pasta tem amostra.csv, o prompt e manifesto.json. Na tela só aparecem números, nunca os memes.
"""
import csv
import hashlib
import json
import os
import re
import subprocess
import sys
import time
import unicodedata

MODELOS = {
    "qwen3-8b": ("Qwen/Qwen3-8B", "b968826d9c46dd6066d109eabc6255188de91218", {}),
    "qwen3-14b-awq": ("Qwen/Qwen3-14B-AWQ", "31c69efc29464b6bb0aee1398b5a7b50a99340c3", {}),
    "qwen3.5-9b": ("Qwen/Qwen3.5-9B", "c202236235762e1c871ad0ccb60c8ee5ba337b9a", {"language_model_only": True}),
}
MOTOR = {"dtype": "auto", "max_model_len": 6144, "gpu_memory_utilization": 0.92, "max_num_seqs": 64, "seed": 42}
JSON_FORCADO = {"backend": "xgrammar", "disable_any_whitespace": True}
MAX_SAIDA = 2048
MAX_TRECHO = 256
TIPOS = ["equipamento_ou_componente", "material", "processo", "mecanismo"]
ACENTUADAS = "áàâãäéèêëíìîïóòôõöúùûüç"
FAMILIAS_PROJECAO = 20000


def sha(dado):
    return hashlib.sha256(dado if isinstance(dado, bytes) else dado.encode("utf-8")).hexdigest()


def le_bytes(*partes):
    with open(os.path.join(*partes), "rb") as f:
        return f.read()


def grava(nome, texto):
    with open(nome + ".tmp", "w", encoding="utf-8", newline="\n") as f:
        f.write(texto)
    os.replace(nome + ".tmp", nome)


def segmenta(texto, letra):
    """{ID: trecho}: corta em fim de frase e ponto e vírgula; trecho longo é cortado em espaço, até 256 caracteres."""
    trechos = []
    for frase in re.split(r"(?<=[.;])\s+", texto.strip()):
        while len(frase) > MAX_TRECHO:
            corte = frase.rfind(" ", 0, MAX_TRECHO + 1)
            corte = corte if corte > 0 else MAX_TRECHO
            trechos.append(frase[:corte])
            frase = frase[corte:].lstrip()
        if frase:
            trechos.append(frase)
    return {f"{letra}{i}": t for i, t in enumerate(trechos, 1)}


def conserta_maiusculas(texto):
    """Palavra em maiúsculas com acentuada minúscula ("VIBRAçãO") volta a ser toda maiúscula; o tamanho não muda."""
    def troca(p):
        w = p.group()
        minusculas = [c for c in w if c.islower()]
        ok = sum(c.isupper() for c in w) >= 2 and minusculas and all(c in ACENTUADAS for c in minusculas)
        return w.upper() if ok else w
    return re.sub(r"[^\W\d_]+", troca, texto)


def trechos_da(linha):
    return {**segmenta(conserta_maiusculas(linha["titulo"]), "T"), **segmenta(conserta_maiusculas(linha["resumo"]), "R")}


def esquema(ids):
    texto = {"type": "string", "minLength": 1, "maxLength": 200}
    evid = {"type": "array", "items": {"type": "string", "enum": list(ids)}, "minItems": 1, "maxItems": 4}

    def lista(campos, limite):
        campos = {**campos, "evidencias": evid}
        return {"type": "array", "maxItems": limite, "items": {
            "type": "object", "properties": campos, "required": list(campos), "additionalProperties": False}}
    props = {"memes": lista({"termo": texto, "tipo": {"type": "string", "enum": TIPOS}}, 20),
             "relacoes": lista({"meme_a": texto, "meme_b": texto}, 8),
             "funcoes": lista({"descricao": texto}, 4),
             "efeitos": lista({"descricao": texto, "categoria": {
                 "type": "string", "enum": ["reducao_custos", "ganho_eficiencia", "outro"]}}, 4)}
    return {"type": "object", "properties": props, "required": list(props), "additionalProperties": False}


def mensagens(prompt, trechos):
    return [{"role": "system", "content": prompt},
            {"role": "user", "content": "\n".join(f"[{k}] {v}" for k, v in trechos.items())}]


def normal(s):
    s = unicodedata.normalize("NFD", s.casefold())
    return " ".join(re.findall(r"\w+", "".join(c for c in s if not unicodedata.combining(c))))


def confere(resposta, fim, trechos):
    """Medidas automáticas de uma resposta. JSON fora do esquema ou cortado é falha, não lista vazia."""
    m = {"cortada": fim == "length", "json_valido": False, "memes": 0, "memes_no_trecho": 0,
         "memes_palavras_no_trecho": 0, "memes_alheios": 0, "memes_repetidos": 0, "relacoes": 0, "relacoes_com_memes_da_lista": 0}
    if m["cortada"]:
        return m, None
    try:
        d = json.loads(resposta)
        memes, rel = d["memes"], d["relacoes"]
        if set(d) != {"memes", "relacoes", "funcoes", "efeitos"}:
            return m, None
        for x in memes + rel + d["funcoes"] + d["efeitos"]:
            if not x["evidencias"] or not set(x["evidencias"]) <= set(trechos):
                return m, None
        termos = [normal(x["termo"]) for x in memes]
        pares = [(normal(x["meme_a"]), normal(x["meme_b"])) for x in rel]
    except (ValueError, KeyError, TypeError, AttributeError):
        return m, None
    patente = {p[:5] for p in normal(" ".join(trechos.values())).split()}
    for x, t in zip(memes, termos):
        m["memes_alheios"] += any(len(p) > 3 and p[:5] not in patente for p in t.split())
        fonte = normal(" ".join(v for k, v in trechos.items() if k in x["evidencias"]))
        m["memes_no_trecho"] += bool(t) and f" {t} " in f" {fonte} "
        m["memes_palavras_no_trecho"] += bool(t) and set(t.split()) <= set(fonte.split())
    m.update(json_valido=True, memes=len(memes), memes_repetidos=len(termos) - len(set(termos)), relacoes=len(rel),
             relacoes_com_memes_da_lista=sum(a != b and a in termos and b in termos for a, b in pares))
    return m, d


def resume(medidas, segundos):
    n = len(medidas)
    s = {k: sum(x[k] for x in medidas) for k in medidas[0]}
    validas = s["json_valido"]

    def razao(a, b):
        return round(a / b, 4) if b else None
    return {"patentes": n, "json_valido": validas, "json_valido_parcela": razao(validas, n), "cortadas": s["cortada"],
            "validas_sem_memes": sum(x["json_valido"] and not x["memes"] for x in medidas),
            "memes": s["memes"], "memes_por_patente_valida": razao(s["memes"], validas),
            "memes_no_trecho_parcela": razao(s["memes_no_trecho"], s["memes"]),
            "memes_palavras_no_trecho_parcela": razao(s["memes_palavras_no_trecho"], s["memes"]),
            "memes_alheios": s["memes_alheios"], "memes_no_limite": sum(x["memes"] >= 20 for x in medidas),
            "memes_repetidos": s["memes_repetidos"], "relacoes": s["relacoes"],
            "relacoes_com_memes_da_lista_parcela": razao(s["relacoes_com_memes_da_lista"], s["relacoes"]),
            "segundos_geracao": round(segundos, 2), "segundos_por_patente": round(segundos / n, 3),
            "horas_para_20_mil": round(segundos / n * FAMILIAS_PROJECAO / 3600, 2)}


def escolhe(linhas, fase):
    ajuste = [r for r in linhas if r["grupo"] == "ajuste"]
    return {"teste": ajuste[:2], "ajuste": ajuste, "avaliacao": [r for r in linhas if r["grupo"] == "avaliacao"]}[fase]


def verifica_pasta(pasta, fase):
    """Confere os hashes do manifesto; a avaliação só roda com o programa e o prompt congelados."""
    manifesto = json.loads(le_bytes(pasta, "manifesto.json"))
    if manifesto["prompt"] not in manifesto["sha256"]:
        raise SystemExit("o prompt do manifesto não tem hash; refaça o pacote")
    for nome, esperado in manifesto["sha256"].items():
        if sha(le_bytes(pasta, nome)) != esperado:
            raise SystemExit(f"{nome}: o arquivo do Drive não é o do manifesto; suba de novo")
    if fase == "avaliacao":
        arq = os.path.join(pasta, "congelado.json")
        congelado = json.loads(le_bytes(arq)) if os.path.exists(arq) else {}
        if any(congelado.get(k) != manifesto[k] for k in ("versao", "prompt", "sha256")):
            raise SystemExit("a avaliação só roda depois de congelar o prompt (falta congelado.json válido)")
    return manifesto


def gpu():
    r = subprocess.run(["nvidia-smi", "--query-gpu=name,driver_version,memory.total,memory.used",
                        "--format=csv,noheader"], capture_output=True, text=True)
    return r.stdout.strip()


def gerador(modelo):
    """Carrega o modelo e devolve (função que gera, versões)."""
    import torch
    import transformers
    import vllm
    from vllm import LLM, SamplingParams
    from vllm.sampling_params import StructuredOutputsParams
    nome, revisao, extra = MODELOS[modelo]
    llm = LLM(model=nome, revision=revisao, tokenizer_revision=revisao, structured_outputs_config=JSON_FORCADO,
              **MOTOR, **extra)

    def gera(conversas, esquemas):
        """Esquema None gera sem formato forçado (só no diagnóstico da fase de teste)."""
        params = [SamplingParams(temperature=0, max_tokens=MAX_SAIDA, seed=MOTOR["seed"],
                                 structured_outputs=StructuredOutputsParams(json=e) if e else None) for e in esquemas]
        saida = llm.chat(conversas, params, use_tqdm=False, chat_template_kwargs={"enable_thinking": False})
        return [(o.outputs[0].text, o.outputs[0].finish_reason, len(o.prompt_token_ids), len(o.outputs[0].token_ids))
                for o in saida]
    return gera, {"vllm": vllm.__version__, "torch": torch.__version__, "transformers": transformers.__version__}


def diagnostico(gera, conversas, trechos):
    """Mesmas patentes sem formato forçado: mostra se listas vazias vêm do prompt ou da gramática."""
    registros = []
    for t, (texto, fim, _, n_sai) in zip(trechos, gera(conversas, [None] * len(conversas)), strict=True):
        limpo = re.sub(r"^\s*```(?:json)?\s*|\s*```\s*$", "", texto)
        registros.append({"resposta": texto, "tokens_saida": n_sai, "medidas": confere(limpo, fim, t)[0]})
    return registros


def roda(fase, modelo, pasta, carrega=gerador):
    manifesto = verifica_pasta(pasta, fase)
    prompt = le_bytes(pasta, manifesto["prompt"]).decode("utf-8")
    versao = sha(json.dumps([manifesto["sha256"], MODELOS[modelo], MOTOR, JSON_FORCADO, MAX_SAIDA], sort_keys=True))
    destino = os.path.join(pasta, "resultados", fase, manifesto["versao"], modelo)
    relatorio = os.path.join(destino, "relatorio.json")
    if os.path.exists(relatorio):
        if json.loads(le_bytes(relatorio))["versao"] != versao:
            raise SystemExit(f"{destino}: já há resultado de outra configuração; não vou sobrescrever")
        print(modelo, "já rodado; nada a fazer")
        return json.loads(le_bytes(relatorio))
    with open(os.path.join(pasta, "amostra.csv"), encoding="utf-8-sig", newline="") as f:
        linhas = escolhe(list(csv.DictReader(f)), fase)
    trechos = [trechos_da(r) for r in linhas]
    conversas = [mensagens(prompt, t) for t in trechos]
    esquemas = [esquema(t) for t in trechos]
    inicio = time.time()
    gera, versoes = carrega(modelo)
    carga = time.time() - inicio
    gera(conversas[:1], esquemas[:1])
    inicio = time.time()
    saidas = gera(conversas, esquemas)
    segundos = time.time() - inicio
    registros, medidas = [], []
    for r, t, c, (texto, fim, n_ent, n_sai) in zip(linhas, trechos, conversas, saidas, strict=True):
        m, dados = confere(texto, fim, t)
        medidas.append(m)
        registros.append({"id": r["id"], "pedido": r["pedido"], "trechos": t, "resposta": texto, "fim": fim,
                          "tokens_entrada": n_ent, "tokens_saida": n_sai, "sha256_entrada": sha(json.dumps(c)),
                          "medidas": m, "extracao": dados})
    rel = {"fase": fase, "modelo": modelo, "repositorio": MODELOS[modelo][0], "revisao": MODELOS[modelo][1],
           "versao": versao, "versao_prompt": manifesto["versao"], "sha256": manifesto["sha256"], "motor": MOTOR,
           "max_saida": MAX_SAIDA, "versoes": versoes, "gpu": gpu(), "segundos_carga": round(carga, 1),
           "patentes_com_maiusculas_corrigidas": sum(any(conserta_maiusculas(r[c]) != r[c] for c in ("titulo", "resumo"))
                                                     for r in linhas),
           **resume(medidas, segundos)}
    os.makedirs(destino, exist_ok=True)
    if fase == "teste":
        livres = diagnostico(gera, conversas, trechos)
        rel["memes_sem_formato_forcado"] = sum(x["medidas"]["memes"] for x in livres)
        rel["json_valido_sem_formato_forcado"] = sum(x["medidas"]["json_valido"] for x in livres)
        grava(os.path.join(destino, "diagnostico.jsonl"), "".join(json.dumps(x, ensure_ascii=False) + "\n" for x in livres))
    grava(os.path.join(destino, "respostas.jsonl"), "".join(json.dumps(x, ensure_ascii=False) + "\n" for x in registros))
    grava(relatorio, json.dumps(rel, ensure_ascii=False, indent=1))
    for k in ("gpu", "segundos_carga", "patentes", "patentes_com_maiusculas_corrigidas", "json_valido", "cortadas", "memes",
              "validas_sem_memes", "memes_alheios", "memes_repetidos", "memes_no_limite", "segundos_por_patente", "horas_para_20_mil", "memes_sem_formato_forcado",
              "json_valido_sem_formato_forcado"):
        if k in rel:
            print(f"  {k}: {rel[k]}")
    if rel["validas_sem_memes"]:
        print("  ATENÇÃO: há resposta sem nenhum meme")
    return rel


if __name__ == "__main__":
    if len(sys.argv) != 4 or sys.argv[1] not in ("teste", "ajuste", "avaliacao") or sys.argv[2] not in MODELOS:
        raise SystemExit(__doc__)
    roda(*sys.argv[1:])
