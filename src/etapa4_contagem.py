"""Aplica a um tema os critérios eliminatórios e o teto definidos antes da contagem.

Uso: py src/etapa4_contagem.py <A|B> <listas_ipc_proposta.csv> <tema> <dados/ipc> <saida.csv> <linhas no BigQuery> <parte1.csv> [parte2.csv ...]
"""
import csv
import hashlib
import io
import re
import sys
import zipfile
from collections import Counter
from itertools import combinations
from pathlib import Path

from etapa4_gerar_sql import FIM, codigos_do_tema
from etapa4_ipc_no_corte import EDICAO, Corte, ler_concordancia, pais
from etapa4_listas_ipc import ler_esquema
from etapa4_reclassificacao import datas_de_criacao

PLANOS = {"A": {"treino": (2006, 2010), "teste": (2011, 2015), "alvos": {1: 2011, 3: 2013, 5: 2015}, "principal": 5},
          "B": {"treino": (2010, 2014), "teste": (2013, 2017), "alvos": {1: 2015, 3: 2017}, "principal": 3}}
MIN_FAMILIAS, MIN_TEXTO, MIN_PARES = 1500, 0.80, 200
IPC_COMPLETO = re.compile(r"[A-H]\d{2}[A-Z]\d{1,4}/\d{2,6}")
TETO = {"A": 13227, "B": 15971}


def ler_familias(linhas, fim, lista):
    fam, vistos = {}, set()
    for n, r in enumerate(linhas, 2):
        if (None in r or None in r.values() or not re.fullmatch(r"\d{8}", r["deposito"])
                or not {r["resumo_pt"], r["depositante_br"]} <= {"true", "false"}):
            raise ValueError(f"linha {n} incompleta ou fora do formato do BigQuery: {r}")
        ano = int(r["deposito"][:4])
        if not 2005 <= ano <= fim:
            raise ValueError(f"depósito fora do período permitido: {r['deposito']}")
        if (r["familia"], r["pedido"]) in vistos:
            raise ValueError(f"pedido repetido: {r['pedido']}")
        vistos.add((r["familia"], r["pedido"]))
        f = fam.setdefault(r["familia"], {"ano": ano, "resumo": False, "br": False, "pedidos": [], "anos_resumo": []})
        f["ano"] = min(f["ano"], ano)
        f["resumo"] |= r["resumo_pt"] == "true"
        f["br"] |= r["depositante_br"] == "true"
        f["anos_resumo"] += [ano] * (r["resumo_pt"] == "true")
        f["pedidos"].append((ano, {c for c in (r["ipc"] or "").split(";") if IPC_COMPLETO.fullmatch(c)}))
    fora = [k for k, f in fam.items() if not any(c & lista for _, c in f["pedidos"])]
    if fora:
        raise ValueError(f"{len(fora)} famílias sem código da lista, ex.: {fora[:3]}")
    return fam


def codigos(f, corte, grupo=False):
    s = {corte.traduzir(c, cods)[1] for _, cods in f["pedidos"] for c in cods} - {None}
    return {c.split("/")[0] + "/00" for c in s} if grupo else s


def pares(cods):
    return set(combinations(sorted(cods), 2))


def pares_novos(fam, corte, rede, ate, grupo=False, rede_toda=False):
    ini, fim = rede
    nos, historico, alvo = set(), set(), set()
    for f in fam.values():
        c = codigos(f, corte, grupo)
        if f["ano"] <= fim:
            historico |= pares(c)
            if (f["resumo"] or rede_toda) and f["ano"] >= ini:
                nos |= c
        elif f["ano"] <= ate and f["resumo"]:
            alvo |= pares(c)
    return {p for p in alvo - historico if p[0] in nos and p[1] in nos}


def avaliar(fam, plano, corte):
    p, m = PLANOS[plano], {}
    for nome in ("treino", "teste"):
        ini, fim = p[nome]
        js = [f for f in fam.values() if ini <= f["ano"] <= fim]
        com = [f for f in js if f["resumo"]]
        m[f"{nome}_familias"], m[f"{nome}_com_resumo"] = len(js), len(com)
        m[f"{nome}_texto"] = len(com) / len(js) if js else 0.0
        m[f"{nome}_br_com_resumo"] = sum(f["br"] for f in com)
        m[f"{nome}_br_sem_resumo"] = sum(f["br"] for f in js if not f["resumo"])
    for h, ate in p["alvos"].items():
        m[f"pares_novos_{h}a"] = len(pares_novos(fam, corte, p["treino"], ate))
        m[f"pares_novos_{h}a_grupo"] = len(pares_novos(fam, corte, p["treino"], ate, True))
    m["com_resumo_desde_2005"] = sum(f["resumo"] for f in fam.values())
    ini, corte_ano = p["treino"]
    rede = [f for f in fam.values() if ini <= f["ano"] <= corte_ano]
    m["familias_da_rede_com_pedido_depois_do_corte"] = sum(any(a > corte_ano for a, _ in f["pedidos"]) for f in rede)
    m["treino_resumo_so_de_pedido_depois_do_corte"] = sum(f["resumo"] and min(f["anos_resumo"]) > corte_ano for f in rede)
    m["familias_sem_family_id"] = sum(k.startswith("sem_familia_") for k in fam)
    m["treino_resumos_que_faltam"] = max(0, max(MIN_FAMILIAS, -(-4 * len(rede) // 5)) - m["treino_com_resumo"])
    m["pares_novos_principal_se_toda_a_rede_de_treino_tivesse_resumo"] = len(
        pares_novos(fam, corte, p["treino"], p["alvos"][p["principal"]], rede_toda=True))
    classes = Counter(corte.traduzir(c, cods)[0] for f in rede if f["resumo"] for _, cods in f["pedidos"] for c in cods)
    m.update({f"treino_codigos_{k}": v for k, v in sorted(classes.items())})
    m["volume_ok"] = min(m["treino_com_resumo"], m["teste_com_resumo"]) >= MIN_FAMILIAS
    m["texto_ok"] = min(m["treino_texto"], m["teste_texto"]) >= MIN_TEXTO
    m["pares_ok"] = m[f"pares_novos_{p['principal']}a"] >= MIN_PARES
    m["passa"] = m["volume_ok"] and m["texto_ok"] and m["pares_ok"]
    m["recortar_pelo_teto"] = m["com_resumo_desde_2005"] > TETO[plano]
    return m


def carregar_corte(pasta, ano):
    def xml(nome):
        for z in sorted(Path(pasta).glob("*.zip")):
            with zipfile.ZipFile(z) as zf:
                for n in zf.namelist():
                    if n.rsplit("/", 1)[-1] == nome:
                        return zf.read(n)
        raise FileNotFoundError(nome)
    ed = EDICAO[str(ano)]
    atual = xml("EN_ipc_scheme_20260101.xml")
    conc = {}
    for z in sorted(Path(pasta).glob("concordancia_*.zip")):
        with zipfile.ZipFile(z) as zf:
            for n in zf.namelist():
                if re.fullmatch(r"ipc_concordancelist_20\d{6}\.xml", n.rsplit("/", 1)[-1]):
                    conc[n[-12:-4]] = ler_concordancia(zf.read(n).decode("utf-8"))
    return Corte(pais(ler_esquema(io.BytesIO(xml(f"EN_ipc_scheme_{ed}.xml")))), pais(ler_esquema(io.BytesIO(atual))),
                 datas_de_criacao(atual.decode("utf-8")), conc, ed)


def main(plano, listas, tema, pasta, saida, n_linhas, *entradas):
    with open(listas, encoding="utf-8-sig", newline="") as f:
        lista = set(codigos_do_tema(csv.DictReader(f), tema))
    linhas = []
    for parte in entradas:
        dados = Path(parte).read_bytes()
        print(Path(parte).name, len(dados), "bytes, sha256", hashlib.sha256(dados).hexdigest())
        linhas += csv.DictReader(io.StringIO(dados.decode("utf-8-sig"), newline=""))
    if not entradas or len(linhas) != int(n_linhas):
        raise ValueError(f"{len(linhas)} linhas em {len(entradas)} arquivo(s); o BigQuery informou {n_linhas}")
    fam = ler_familias(linhas, FIM[plano], lista)
    print("linhas", len(linhas), "| famílias", len(fam))
    m = avaliar(fam, plano, carregar_corte(pasta, PLANOS[plano]["treino"][1]))
    with open(saida, "w", encoding="utf-8-sig", newline="") as f:
        w = csv.writer(f)
        w.writerow(["tema", "plano", "medida", "valor"])
        for k, v in m.items():
            w.writerow([tema, plano, k, v])
            print(k, v)


if __name__ == "__main__":
    main(*sys.argv[1:])
