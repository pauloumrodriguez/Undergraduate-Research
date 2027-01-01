"""Sorteia as linhas do rejulgamento da conferência humana do piloto e monta a planilha em branco.

Uso: py src/etapa5_rejulgamento.py
Regras: docs/decisoes.md, 30/12/2026 ("Rejulgamento", em "Piloto: como medir precisão, revocação e F1"):
10% das linhas da planilha da rodada 1, sorteadas com random.Random(20261234) sobre as linhas em ordem,
julgadas de novo às cegas, pelo menos 3 dias depois do fim do julgamento.
A planilha nova traz só termo e textos, sem nenhum julgamento anterior. Nada é gravado por cima.
"""
import csv
import datetime
import json
import os
import random
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import etapa5_medidas as md
import etapa5_planilha_cega as pc

SAIDA = "resultados/etapa5/rejulgamento"
SEMENTE = 20261234
N_LINHAS = 53  # 10% de 526 = 52,6, arredondado para cima (decisão do Paulo, 01/01/2027, antes do sorteio)


def sorteia(em_branco, n, semente=SEMENTE):
    """Números das linhas sorteadas, em ordem. em_branco: linhas do csv, com cabeçalho."""
    linhas = [r[0] for r in em_branco[1:]]
    return sorted(random.Random(semente).sample(linhas, n), key=int)


def monta(em_branco, sorteadas):
    """Planilha do rejulgamento: as linhas sorteadas, com título, resumo e lista humana na primeira de cada patente."""
    cab = em_branco[0]
    c = {k: cab.index(k) for k in cab}
    textos, atual = {}, None
    for r in em_branco[1:]:
        if r[c["titulo"]] or r[c["resumo"]] or r[c["memes humanos"]]:
            atual = r[c["id"]]
            textos[atual] = (r[c["titulo"]], r[c["resumo"]], r[c["memes humanos"]])
    quero, saida, vistos = set(sorteadas), [cab], set()
    for r in em_branco[1:]:
        if r[c["linha"]] not in quero:
            continue
        nova = list(r)
        nova[c[pc.CORRESPONDE]] = nova[c[pc.E_MEME]] = nova[c[pc.DATA]] = ""
        pid = r[c["id"]]
        nova[c["titulo"]], nova[c["resumo"]], nova[c["memes humanos"]] = textos[pid] if pid not in vistos else ("", "", "")
        vistos.add(pid)
        saida.append(nova)
    return saida


def gera(n=None, pasta=md.PASTA, saida=SAIDA, hoje=None):
    n = N_LINHAS if n is None else n
    if n is None:
        raise SystemExit("falta decidir quantas linhas o rejulgamento tem (docs/decisoes.md)")
    if os.path.exists(saida):
        raise SystemExit(f"{saida} já existe: o rejulgamento é sorteado uma única vez")
    cong = pc.le_json(pasta, "congelada.json")
    hoje = hoje or datetime.date.today()
    inicio = datetime.datetime.strptime(cong["rejulgamento_a_partir_de"], "%d/%m/%Y").date()
    if hoje < inicio:
        raise SystemExit(f"o rejulgamento só pode ser feito a partir de {cong['rejulgamento_a_partir_de']}")
    registro = pc.le_json(pasta, "hashes.json")
    em_branco = os.path.join(pasta, "planilha_cega.csv")
    if md.sha(em_branco) != registro["sha256"]["planilha_cega.csv"]:
        raise SystemExit("a planilha em branco não é a gerada em 30/12")
    linhas = md.le_linhas(em_branco)
    sorteadas = sorteia(linhas, n)
    planilha = monta(linhas, sorteadas)
    os.makedirs(saida)
    arq = os.path.join(saida, "planilha_rejulgamento.csv")
    with open(arq, "x", encoding="utf-8-sig", newline="") as f:
        csv.writer(f).writerows(planilha)
    info = {"semente": SEMENTE, "linhas": n, "de": len(linhas) - 1, "sorteadas": sorteadas,
            "sha256": {"planilha_rejulgamento.csv": md.sha(arq)}, "sha256_planilha_cega": registro["sha256"]["planilha_cega.csv"],
            "gerada_em": hoje.isoformat()}
    with open(os.path.join(saida, "sorteio.json"), "x", encoding="utf-8") as f:
        json.dump(info, f, ensure_ascii=False, indent=1)
    return info


def main():
    info = gera()
    print(f"{info['linhas']} linhas sorteadas de {info['de']}; sha256 da planilha: {info['sha256']['planilha_rejulgamento.csv']}")


if __name__ == "__main__":
    main()
