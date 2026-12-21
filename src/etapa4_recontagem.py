"""Reconta um tema no plano A com os resumos recuperados no INPI. A recontagem é feita uma única vez.

Uso: py src/etapa4_recontagem.py confere <consulta_A.csv>
     py src/etapa4_recontagem.py roda <consulta_A.csv> <listas_ipc.csv> <tema> <dados/ipc> <07_familias_com_resumo.csv> <saida.csv>
"confere" só casa os pedidos recuperados com a consulta, sem calcular critério. Os critérios são os de etapa4_contagem.py.
"""
import csv
import os
import re
import sys

import etapa4_contagem as c
from etapa4_gerar_sql import codigos_do_tema
from etapa4_lista_sem_resumo import sem_resumo


def le(nome):
    with open(nome, encoding="utf-8-sig", newline="") as f:
        return list(csv.DictReader(f))


def numero(pedido):
    return re.fullmatch(r"BR-(\w+)-\w+", pedido)[1]


def aplica(linhas, recuperados):
    """Cópia das linhas com resumo_pt = true nos pedidos recuperados; recusa pedido fora da lista dos que faltavam."""
    recuperados = set(recuperados)
    faltavam = {(r["familia"], r["pedido"]) for r in sem_resumo(linhas) if numero(r["pedido"]) in recuperados}
    fora = recuperados - {numero(p) for _, p in faltavam}
    if fora:
        raise ValueError(f"{len(fora)} pedidos fora da lista sem resumo, ex.: {sorted(fora)[:3]}")
    novas = [{**r, "resumo_pt": "true"} if (r["familia"], r["pedido"]) in faltavam else r for r in linhas]
    return novas, len({f for f, _ in faltavam})


def novo_teto(base, recuperadas, limite=20000):
    """(fator, teto) do plano A: soma as famílias recuperadas (2006-10) nos dois termos da razão 2005-20 / 2005-15."""
    def soma(fim):
        return recuperadas + sum(int(r["n_familias_com_resumo_pt"]) for r in base
                                 if r["application_kind"] == "A" and 2005 <= int(r["ano_deposito"]) <= fim)
    fator = soma(2020) / soma(2015)
    return fator, int(limite / fator)


def main(modo, consulta, *resto):
    from etapa4_restaura_maiusculas import le_planilha
    recuperados = [p for _, _, p, _, _ in le_planilha()]
    linhas, familias = aplica(le(consulta), recuperados)
    print(len(recuperados), "pedidos recuperados |", familias, "famílias")
    if len(recuperados) != familias:
        raise ValueError("mais de um pedido recuperado na mesma família")
    if modo == "confere":
        return
    listas, tema, pasta, base, saida = resto
    if os.path.exists(saida):
        raise FileExistsError(f"{saida}: a recontagem é feita uma única vez")
    fator, teto = novo_teto(le(base), familias)
    c.TETO["A"] = teto
    fam = c.ler_familias(linhas, c.FIM["A"], set(codigos_do_tema(le(listas), tema)))
    m = {"familias_recuperadas": familias, "fator_do_teto": fator, "teto": teto,
         **c.avaliar(fam, "A", c.carregar_corte(pasta, c.PLANOS["A"]["treino"][1]))}
    with open(saida, "x", encoding="utf-8-sig", newline="") as f:
        w = csv.writer(f)
        w.writerow(["tema", "plano", "medida", "valor"])
        for k, v in m.items():
            w.writerow([tema, "A", k, v])
            print(k, v)


if __name__ == "__main__":
    if sys.argv[1] not in ("confere", "roda"):
        raise SystemExit(__doc__)
    main(*sys.argv[1:])
