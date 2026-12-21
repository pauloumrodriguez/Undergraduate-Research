"""Sorteia as famílias do piloto de extração (etapa 5) e junta título e resumo de cada uma.

Uso: py src/etapa5_amostra.py <patstat.csv> <saida.csv>
População: famílias cujo primeiro depósito é de 2006 a 2010, com resumo em português (PATSTAT ou INPI).
"""
import csv
import os
import random
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from acentos import corrige
from etapa4_recontagem import le, numero
from etapa4_restaura_maiusculas import le_planilha, le_titulos

CONSULTA = "resultados/etapa4/11_2_petroleo_ep_A.csv"
FINAIS = "resultados/etapa4/resumos_finais.csv"
SEMENTE = 20261220
TAMANHOS = {"ajuste": 10, "avaliacao": 50}
HUMANO = 20
FORA_DO_TEMA = {"PI1004557", "PI0916143"}


def populacao(linhas, inpi):
    """{familia: (deposito, numero, fonte)}: o pedido com resumo de depósito mais antigo; empate, menor número."""
    ano, melhor = {}, {}
    for r in linhas:
        f, n = r["familia"], numero(r["pedido"])
        ano[f] = min(ano.get(f, "9999"), r["deposito"][:4])
        fonte = "PATSTAT" if r["resumo_pt"] == "true" else "INPI" if n in inpi else None
        if fonte:
            melhor[f] = min(melhor.get(f, ("99999999",)), (r["deposito"], n, fonte))
    return {f: v for f, v in melhor.items() if "2006" <= ano[f] <= "2010"}


def cotas(n, grupos):
    """Divide n entre os grupos em proporção ao tamanho, pelos maiores restos."""
    total = sum(grupos.values())
    c = {g: n * t // total for g, t in grupos.items()}
    for g in sorted(grupos, key=lambda g: (-(n * grupos[g] % total), g))[:n - sum(c.values())]:
        c[g] += 1
    return c


def sorteia(pop, semente=SEMENTE):
    """[(familia, grupo, conferencia_humana)], estratificado pela fonte do texto."""
    rnd, por_fonte = random.Random(semente), {}
    for f in sorted(pop):
        por_fonte.setdefault(pop[f][2], []).append(f)
    tam = {k: len(v) for k, v in por_fonte.items()}
    aj, av, hu = (cotas(n, tam) for n in (TAMANHOS["ajuste"], TAMANHOS["avaliacao"], HUMANO))
    saida = []
    for k in sorted(por_fonte):
        s = rnd.sample(por_fonte[k], aj[k] + av[k])
        saida += [(f, "ajuste", False) for f in s[:aj[k]]]
        saida += [(f, "avaliacao", i < hu[k]) for i, f in enumerate(s[aj[k]:])]
    rnd.shuffle(saida)
    return sorted(saida, key=lambda x: x[1])


def textos_inpi():
    finais = {r["pedido"]: r["resumo"] for r in le(FINAIS)}
    return {p: finais[p] if portal else corrige(t) for _, _, p, t, portal in le_planilha()}


def textos_patstat(arquivo, pedidos):
    csv.field_size_limit(10**9)
    achados = {}
    with open(arquivo, encoding="utf-8-sig", newline="") as f:
        for r in csv.DictReader(f):
            if r["appln_auth"] == "BR" and r["publn_nr"] in pedidos:
                if r["publn_nr"] in achados:
                    raise ValueError(f"{r['publn_nr']}: pedido repetido no PATSTAT")
                achados[r["publn_nr"]] = r
    return achados


def monta(sorteio, pop, inpi, patstat, titulos):
    linhas = []
    for i, (f, grupo, humano) in enumerate(sorteio, 1):
        dep, n, fonte = pop[f]
        p = patstat.get(n, {})
        if fonte == "PATSTAT" and p.get("idioma_resumo") != "pt":
            raise ValueError(f"{n}: resumo do PATSTAT ausente ou fora do português")
        resumo = p["resumo"] if fonte == "PATSTAT" else inpi[n]
        titulo = p["titulo"] if p.get("titulo") and p["idioma_titulo"] == "pt" else titulos.get(n, "")
        if not titulo.strip() or not resumo.strip():
            raise ValueError(f"{n}: sem título ou sem resumo")
        linhas.append({"id": f"P{i:02d}", "grupo": grupo, "conferencia_humana": "sim" if humano else "nao",
                       "familia": f, "pedido": n, "deposito": dep, "fonte": fonte,
                       "fora_do_tema_conhecida": "sim" if n in FORA_DO_TEMA else "nao",
                       "titulo": " ".join(titulo.split()), "resumo": " ".join(resumo.split())})
    return linhas


def main(arq_patstat, saida):
    if os.path.exists(saida):
        raise FileExistsError(f"{saida}: o sorteio é feito uma única vez")
    inpi = textos_inpi()
    pop = populacao(le(CONSULTA), inpi)
    fontes = [v[2] for v in pop.values()]
    print(len(pop), "famílias:", {k: fontes.count(k) for k in sorted(set(fontes))})
    if len(pop) != 3098:
        raise ValueError("a população não bate com a recontagem (3.098)")
    sorteio = sorteia(pop)
    patstat = textos_patstat(arq_patstat, {pop[f][1] for f, _, _ in sorteio})
    linhas = monta(sorteio, pop, inpi, patstat, le_titulos())
    os.makedirs(os.path.dirname(saida) or ".", exist_ok=True)
    with open(saida, "x", encoding="utf-8-sig", newline="") as f:
        w = csv.DictWriter(f, list(linhas[0]))
        w.writeheader()
        w.writerows(linhas)


if __name__ == "__main__":
    main(*sys.argv[1:])
