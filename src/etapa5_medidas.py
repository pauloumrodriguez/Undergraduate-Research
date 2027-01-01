"""Confere e congela a planilha julgada da conferência humana do piloto (rodada 1).

Uso: py src/etapa5_medidas.py confere
Regras: docs/decisoes.md, 30/12/2026, "Piloto: como medir precisão, revocação e F1".
Aponta as células inconsistentes; sem nenhuma, congela a planilha julgada por hash.
Cada conferência fica registrada em conferencias.jsonl. Na tela, só linha e tipo do problema.
"""
import csv
import datetime
import hashlib
import json
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import etapa5_planilha_cega as pc

PASTA = pc.SAIDA
JULGAMENTO = [pc.CORRESPONDE, pc.E_MEME, pc.DATA]
FIXAS = [c for c in pc.CABECALHO if c not in JULGAMENTO]
NAO = ("não", "nao")
DIAS_ATE_REJULGAR = 3


def sha(caminho):
    with open(caminho, "rb") as f:
        return hashlib.sha256(f.read()).hexdigest()


def le_linhas(caminho):
    with open(caminho, encoding="utf-8-sig", newline="") as f:
        return list(csv.reader(f))


def celula(v):
    return v.replace("\r\n", "\n")


def humanos_por_patente(caminho):
    """Quantos memes humanos cada patente tem, pela lista congelada (não pela planilha)."""
    return {r["id"]: len(pc.lista_humana(r[pc.COLUNA_HUMANOS])) for r in pc.le_csv(caminho)}


def problemas(em_branco, julgada, n_humanos):
    """[(linha, problema)]. Confere que só o julgamento mudou e que cada linha julgada é coerente."""
    if julgada[:1] != em_branco[:1]:
        return [("cabeçalho", "diferente do da planilha em branco")]
    if len(julgada) != len(em_branco):
        return [("arquivo", f"{len(julgada) - 1} linhas, e a planilha em branco tem {len(em_branco) - 1}")]
    cab = em_branco[0]
    col = {c: cab.index(c) for c in cab}
    achados, vistos = [], set()
    for b, j in zip(em_branco[1:], julgada[1:]):
        n = b[col["linha"]]
        if len(j) != len(cab):
            achados.append((n, "número de colunas diferente"))
            continue
        if any(celula(j[col[c]]) != celula(b[col[c]]) for c in FIXAS):
            achados.append((n, "coluna fora do julgamento foi mudada"))
            continue
        pid = b[col["id"]]
        corr, meme = j[col[pc.CORRESPONDE]].strip(), j[col[pc.E_MEME]].strip().casefold()
        if corr and not re.fullmatch(r"[0-9]+", corr):
            achados.append((n, "correspondência não é um número só"))
        elif corr and not 1 <= int(corr) <= n_humanos[pid]:
            faixa = f"1 a {n_humanos[pid]}" if n_humanos[pid] else "a lista humana é \"nenhum\""
            achados.append((n, f"meme nº {corr} não existe nesta patente ({faixa})"))
        if meme not in ("", "sim") + NAO:
            achados.append((n, "\"é meme?\" com valor diferente de sim ou não"))
        elif corr and meme in NAO:
            achados.append((n, "correspondência com \"não\""))
        elif not corr and not meme:
            achados.append((n, "\"é meme?\" vazio sem correspondência"))
        if pid not in vistos and not j[col[pc.DATA]].strip():
            achados.append((n, "falta a data na primeira linha da patente"))
        vistos.add(pid)
    return achados


def datas(julgada):
    """(última data, avisos). Datas em dd/mm/aaaa; outra forma vira aviso, não problema."""
    col = julgada[0].index(pc.DATA)
    lidas, avisos = [], []
    for j in julgada[1:]:
        v = j[col].strip()
        if not v:
            continue
        try:
            lidas.append(datetime.datetime.strptime(v, "%d/%m/%Y").date())
        except ValueError:
            avisos.append((j[0], "data fora do formato dd/mm/aaaa"))
    return (max(lidas) if lidas else None), avisos


def confere(pasta=PASTA, humanos=pc.HUMANOS, agora=None):
    """Confere a planilha julgada; sem problema, congela. Devolve (problemas, avisos, congelamento ou None)."""
    registro = pc.le_json(pasta, "hashes.json")
    em_branco, julgada = os.path.join(pasta, "planilha_cega.csv"), os.path.join(pasta, "planilha_julgada.csv")
    if sha(em_branco) != registro["sha256"]["planilha_cega.csv"]:
        raise SystemExit("a planilha em branco não é a gerada em 30/12")
    if sha(humanos) != registro["entradas"][humanos]:
        raise SystemExit("a lista humana não é a congelada")
    linhas_b, linhas_j = le_linhas(em_branco), le_linhas(julgada)
    achados = problemas(linhas_b, linhas_j, humanos_por_patente(humanos))
    ultima, avisos = datas(linhas_j) if not achados else (None, [])
    agora = agora or datetime.datetime.now().isoformat(timespec="seconds")
    h = sha(julgada)
    with open(os.path.join(pasta, "conferencias.jsonl"), "a", encoding="utf-8") as f:
        f.write(json.dumps({"quando": agora, "sha256_julgada": h, "problemas": achados, "avisos": avisos},
                           ensure_ascii=False) + "\n")
    if achados:
        return achados, avisos, None
    arq = os.path.join(pasta, "congelada.json")
    if os.path.exists(arq):
        antigo = pc.le_json(arq)
        if antigo["sha256_julgada"] != h:
            raise SystemExit("a planilha julgada já foi congelada com outro conteúdo; não vou trocar")
        return [], avisos, antigo
    congelamento = {"sha256_julgada": h, "sha256_em_branco": registro["sha256"]["planilha_cega.csv"],
                    "linhas": len(linhas_j) - 1, "congelada_em": agora,
                    "ultima_data_de_julgamento": ultima.strftime("%d/%m/%Y") if ultima else None,
                    "rejulgamento_a_partir_de": (ultima + datetime.timedelta(days=DIAS_ATE_REJULGAR)).strftime("%d/%m/%Y")
                    if ultima else None}
    with open(arq, "x", encoding="utf-8") as f:
        json.dump(congelamento, f, ensure_ascii=False, indent=1)
    return [], avisos, congelamento


def main():
    if sys.argv[1:] != ["confere"]:
        raise SystemExit(__doc__)
    achados, avisos, congelamento = confere()
    for n, p in achados:
        print(f"linha {n}: {p}")
    for n, p in avisos:
        print(f"aviso, linha {n}: {p}")
    if achados:
        print(f"{len(achados)} problema(s). Corrija só essas células no Sheets, baixe de novo e rode outra vez.")
        raise SystemExit(1)
    print("sem problemas; planilha julgada congelada")
    for k, v in congelamento.items():
        print(f"  {k}: {v}")


if __name__ == "__main__":
    main()
