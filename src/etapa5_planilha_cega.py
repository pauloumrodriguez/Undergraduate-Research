"""Monta a planilha cega da conferência humana do piloto (rodada 1) e o arquivo de origem.

Uso: py src/etapa5_planilha_cega.py
Regras: docs/decisoes.md, 30/12/2026, "Piloto: como medir precisão, revocação e F1".
Uma linha por chave da união dos três modelos em cada uma das 20 patentes, sem dizer de quem é.
Quem deu cada termo vai para outra pasta, que só os scripts leem.
Na tela, só contagens: nenhum termo aparece. Nada é gravado por cima.
"""
import csv
import hashlib
import json
import os
import platform
import random
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import etapa5_extracao as x
from etapa5_extracao import conserta_maiusculas, normal

PACOTE = "notebooks/piloto_qwen"
PROGRAMA = "src/etapa5_extracao.py"
RODADA = "resultados/etapa5/colab_6/resultados/avaliacao"
MODELOS = ["qwen3-8b", "qwen3-14b-awq", "qwen3.5-9b"]
VINTE = "resultados/etapa5/conferencia_humana_v2.csv"
HUMANOS = "resultados/etapa5/memes_humanos.csv"
COLUNA_HUMANOS = "memes (separados por ;)"
HUMANOS_ESPERADOS = 112
SAIDA = "resultados/etapa5/planilha_cega"
ORIGEM = "resultados/etapa5/NAO_ABRIR_origem_da_planilha"
SEMENTE = 20261231
CORRESPONDE = "corresponde ao meme nº"
E_MEME = "é meme? (sim/não)"
DATA = "data"
CABECALHO = ["linha", "id", "termo", CORRESPONDE, E_MEME, DATA, "titulo", "resumo", "memes humanos"]


def sha(caminho):
    with open(caminho, "rb") as f:
        return hashlib.sha256(f.read()).hexdigest()


def le_csv(caminho):
    with open(caminho, encoding="utf-8-sig", newline="") as f:
        return list(csv.DictReader(f))


def le_json(*partes):
    with open(os.path.join(*partes), encoding="utf-8") as f:
        return json.load(f)


def chave(termo):
    """A chave do protocolo: "_" vira espaço; depois sem acento, sem maiúscula, só as palavras."""
    return normal(termo.replace("_", " "))


def lista_humana(texto):
    """Memes humanos de uma patente, na ordem escrita; repetidos pela chave contam uma vez; "nenhum" = vazia."""
    if texto.strip().casefold() == "nenhum":
        return []
    vistos, lista = set(), []
    for m in (p.strip() for p in texto.split(";")):
        if not m:
            continue
        k = chave(m)
        if not k:
            raise SystemExit(f"meme humano sem chave: {m!r}")
        if k not in vistos:
            vistos.add(k)
            lista.append(m)
    if not lista:
        raise SystemExit("célula da lista humana vazia: o protocolo só define \"nenhum\"")
    return lista


def termos_do_modelo(registro):
    """(chaves, quantas vazias). Resposta inválida ou cortada não tem termos."""
    if registro["extracao"] is None or not registro["medidas"]["json_valido"]:
        return set(), 0
    ks = [chave(t["termo"]) for t in registro["extracao"]["memes"]]
    return {k for k in ks if k}, sum(not k for k in ks)


def numerada(lista):
    return "\n".join(f"{i}. {m}" for i, m in enumerate(lista, 1)) or "(nenhum)"


def monta(textos, humanos, termos, semente=SEMENTE):
    """textos: id -> (titulo, resumo); humanos: id -> lista; termos: modelo -> id -> chaves.

    Devolve as linhas da planilha e as da origem. Patentes na ordem do id; em cada uma, as chaves
    da união em ordem alfabética, embaralhadas por um só gerador, usado patente a patente.
    """
    rnd, planilha, origem = random.Random(semente), [], []
    for pid in sorted(textos):
        uniao = sorted(set().union(*(termos[m].get(pid, set()) for m in MODELOS)))
        rnd.shuffle(uniao)
        titulo, resumo = textos[pid]
        for j, k in enumerate(uniao):
            n = len(planilha) + 1
            primeira = j == 0
            planilha.append([n, pid, k, "", "", "", titulo if primeira else "", resumo if primeira else "",
                             numerada(humanos[pid]) if primeira else ""])
            origem.append([n, pid, k] + [int(k in termos[m].get(pid, set())) for m in MODELOS])
    return planilha, origem


def leitura(textos, humanos):
    """Texto de apoio para ler ao lado da planilha: título, resumo e lista humana de cada patente."""
    partes = []
    for pid in sorted(textos):
        titulo, resumo = textos[pid]
        partes.append(f"===== {pid} =====\nTÍTULO: {titulo}\n\nRESUMO: {resumo}\n\nMEMES HUMANOS:\n{numerada(humanos[pid])}\n")
    return "\n".join(partes)


def arriscada(valor):
    """Célula que o Google Sheets pode converter em fórmula ou número."""
    v = str(valor)
    return v[:1] in ("=", "+", "-", "@") or bool(re.fullmatch(r"0\d+|\d+[eE]\d+", v))


def carrega(pacote=PACOTE, programa=PROGRAMA, rodada=RODADA, vinte=VINTE, humanos=HUMANOS):
    """Lê e confere as entradas. Para se algo não bater com o manifesto congelado."""
    manifesto = le_json(pacote, "manifesto.json")
    amostra = os.path.join(pacote, "amostra.csv")
    if sha(amostra) != manifesto["sha256"]["amostra.csv"]:
        raise SystemExit("amostra.csv não é a do manifesto")
    if sha(programa) != manifesto["sha256"]["etapa5_extracao.py"]:
        raise SystemExit("o programa de extração mudou depois do congelamento")
    ids = [r["id"] for r in le_csv(vinte)]
    linhas_h = le_csv(humanos)
    por_id = {r["id"]: r for r in linhas_h}
    if len(set(ids)) != len(ids) or len(por_id) != len(linhas_h) or set(ids) != set(por_id):
        raise SystemExit("as patentes da lista humana não são as da conferência")
    am = {r["id"]: r for r in le_csv(amostra)}
    if any(am.get(i, {}).get("grupo") != "avaliacao" or por_id[i]["pedido"] != am[i]["pedido"] for i in ids):
        raise SystemExit("patente da conferência fora das 50 de avaliação ou com outro pedido")
    textos = {i: (conserta_maiusculas(am[i]["titulo"]), conserta_maiusculas(am[i]["resumo"])) for i in ids}
    hum = {i: lista_humana(por_id[i][COLUNA_HUMANOS]) for i in ids}
    termos, vazias, entradas = {}, {}, {}
    for m in MODELOS:
        pasta = os.path.join(rodada, manifesto["versao"], m)
        rel = le_json(pasta, "relatorio.json")
        versao = x.sha(json.dumps([manifesto["sha256"], x.MODELOS[m], x.MOTOR, x.JSON_FORCADO, x.MAX_SAIDA], sort_keys=True))
        if (rel["fase"] != "avaliacao" or rel["versao_prompt"] != manifesto["versao"] or rel["sha256"] != manifesto["sha256"]
                or rel["motor"] != x.MOTOR or rel["versao"] != versao):
            raise SystemExit(f"{m}: o relatório não é da avaliação com o pacote e o motor congelados")
        arq = os.path.join(pasta, "respostas.jsonl")
        regs = {}
        with open(arq, encoding="utf-8") as f:
            for linha in f:
                g = json.loads(linha)
                if g["id"] in regs:
                    raise SystemExit(f"{m}: patente repetida nas respostas")
                regs[g["id"]] = g
        for i in ids:
            g = regs.get(i)
            if g is None or g["pedido"] != am[i]["pedido"]:
                raise SystemExit(f"{m}: falta patente da conferência nas respostas")
            if g["trechos"] != x.trechos_da(am[i]) or x.confere(g["resposta"], g["fim"], g["trechos"])[1] != g["extracao"]:
                raise SystemExit(f"{m}: resposta que não bate com o texto ou com a extração gravada")
        termos[m], vazias[m] = {}, 0
        for i in ids:
            termos[m][i], v = termos_do_modelo(regs[i])
            vazias[m] += v
        entradas[arq] = sha(arq)
    for c in (amostra, programa, vinte, humanos):
        entradas[c] = sha(c)
    entradas["src/etapa5_planilha_cega.py"] = sha(os.path.abspath(__file__))
    return textos, hum, termos, vazias, entradas


def grava_csv(caminho, cabecalho, linhas):
    with open(caminho, "x", encoding="utf-8-sig", newline="") as f:
        w = csv.writer(f)
        w.writerow(cabecalho)
        w.writerows(linhas)


def gera(saida=SAIDA, origem=ORIGEM, **entradas):
    for pasta in (saida, origem):
        if os.path.exists(pasta):
            raise SystemExit(f"{pasta} já existe: a planilha cega é gerada uma única vez")
    textos, hum, termos, vazias, hashes = carrega(**entradas)
    n_humanos = sum(map(len, hum.values()))
    if n_humanos != HUMANOS_ESPERADOS:
        raise SystemExit(f"{n_humanos} memes humanos, e o protocolo diz {HUMANOS_ESPERADOS}")
    planilha, linhas_o = monta(textos, hum, termos)
    os.makedirs(saida)
    os.makedirs(origem)
    arq_p = os.path.join(saida, "planilha_cega.csv")
    arq_t = os.path.join(saida, "textos_das_20.txt")
    arq_o = os.path.join(origem, "origem.csv")
    grava_csv(arq_p, CABECALHO, planilha)
    grava_csv(arq_o, ["linha", "id", "termo"] + MODELOS, linhas_o)
    with open(arq_t, "x", encoding="utf-8", newline="\n") as f:
        f.write(leitura(textos, hum))
    contagens = {
        "linhas": len(planilha),
        "linhas_por_patente": {i: sum(r[1] == i for r in planilha) for i in sorted(textos)},
        "chaves_por_modelo": {m: sum(map(len, termos[m].values())) for m in MODELOS},
        "chaves_vazias_descartadas": vazias,
        "memes_humanos": n_humanos,
        "celulas_arriscadas_no_sheets": sum(arriscada(v) for r in planilha for v in r),
    }
    registro = {"semente": SEMENTE, "python": platform.python_version(),
                "sha256": {"planilha_cega.csv": sha(arq_p), "textos_das_20.txt": sha(arq_t), "origem.csv": sha(arq_o)},
                "entradas": hashes, "contagens": contagens}
    with open(os.path.join(saida, "hashes.json"), "x", encoding="utf-8") as f:
        json.dump(registro, f, ensure_ascii=False, indent=1)
    return registro


def main():
    r = gera()
    c = r["contagens"]
    print("linhas da planilha:", c["linhas"])
    print("por patente:", " ".join(f"{i}={n}" for i, n in c["linhas_por_patente"].items()))
    print("chaves por modelo nas 20:", c["chaves_por_modelo"])
    print("chaves vazias descartadas:", c["chaves_vazias_descartadas"])
    print("memes humanos:", c["memes_humanos"])
    print("células que o Sheets pode converter:", c["celulas_arriscadas_no_sheets"])
    for nome, h in r["sha256"].items():
        print(f"sha256 {nome}: {h}")
    print("sha256 do script:", r["entradas"]["src/etapa5_planilha_cega.py"])


if __name__ == "__main__":
    main()
