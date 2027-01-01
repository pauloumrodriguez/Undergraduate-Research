"""Confere e congela a planilha julgada da conferência humana do piloto (rodada 1) e calcula as medidas.

Uso:
  py src/etapa5_medidas.py confere   aponta células inconsistentes; sem nenhuma, congela a planilha julgada
  py src/etapa5_medidas.py mede      precisão, revocação e F1 por modelo, intervalos e regras de escolha
Regras: docs/decisoes.md, 20/12/2026 (regras 1 a 4) e 30/12/2026 ("se nenhum modelo ficar abaixo de
20 horas" e "como medir precisão, revocação e F1").
"""
import csv
import datetime
import hashlib
import json
import os
import platform
import random
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import etapa5_planilha_cega as pc

PASTA = pc.SAIDA
ORIGEM = os.path.join(pc.ORIGEM, "origem.csv")
MEDIDAS = "resultados/etapa5/medidas_rodada1.json"
JULGAMENTO = [pc.CORRESPONDE, pc.E_MEME, pc.DATA]
FIXAS = [c for c in pc.CABECALHO if c not in JULGAMENTO]
NAO = ("não", "nao")
DIAS_ATE_REJULGAR = 3
SEMENTE_BOOTSTRAP = 20261232
REAMOSTRAS = 10000
LIMITE_JSON = 0.95
LIMITE_HORAS = 20.00
PRECISAO_MINIMA = 0.70
METRICAS = ["P", "R", "F1", "P_estrita", "F1_estrito"]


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


def julgamentos(julgada):
    """linha -> (id, termo, nº do meme humano ou None, "sim" / "não" / "")."""
    cab = julgada[0]
    c = {k: cab.index(k) for k in cab}
    saida = {}
    for j in julgada[1:]:
        corr, meme = j[c[pc.CORRESPONDE]].strip(), j[c[pc.E_MEME]].strip().casefold()
        saida[j[c["linha"]]] = (j[c["id"]], j[c["termo"]], int(corr) if corr else None, "não" if meme in NAO else meme)
    return saida


def contagens(julgada, origem, n_humanos, modelos=pc.MODELOS):
    """modelo -> patente -> termos, "sim", com correspondência, "não" e memes humanos achados (conjunto)."""
    jul = julgamentos(julgada)
    if origem[0] != ["linha", "id", "termo"] + list(modelos):
        raise SystemExit("cabeçalho da origem inesperado")
    if [r[:3] for r in origem[1:]] != [[n, pid, t] for n, (pid, t, _, _) in jul.items()]:
        raise SystemExit("a origem não tem as mesmas linhas da planilha")
    if {pid for pid, _, _, _ in jul.values()} - set(n_humanos):
        raise SystemExit("patente da planilha fora da lista humana")
    por = {m: {pid: {"termos": 0, "sim": 0, "corresponde": 0, "nao": 0, "achados": set()} for pid in n_humanos}
           for m in modelos}
    for r in origem[1:]:
        pid, _, corr, meme = jul[r[0]]
        if not set(r[3:]) <= {"0", "1"} or "1" not in r[3:]:
            raise SystemExit(f"linha {r[0]} da origem com marca inválida")
        for m, marca in zip(modelos, r[3:]):
            if marca == "1":
                x = por[m][pid]
                x["termos"] += 1
                if corr is not None:
                    x["corresponde"] += 1
                    x["sim"] += 1
                    x["achados"].add(corr)
                elif meme == "sim":
                    x["sim"] += 1
                else:
                    x["nao"] += 1
    return por


def totais(por_patente, ids, n_humanos):
    """Soma as contagens das patentes de ids (com repetição, como no bootstrap)."""
    t = {"termos": 0, "sim": 0, "corresponde": 0, "nao": 0, "achados": 0, "humanos": 0}
    for i in ids:
        x = por_patente[i]
        for k in ("termos", "sim", "corresponde", "nao"):
            t[k] += x[k]
        t["achados"] += len(x["achados"])
        t["humanos"] += n_humanos[i]
    return t


def medidas(t):
    """P, R e F1 micro; as estritas usam só termos com correspondência. Sem termos, P = 0."""
    p = t["sim"] / t["termos"] if t["termos"] else 0.0
    pe = t["corresponde"] / t["termos"] if t["termos"] else 0.0
    r = t["achados"] / t["humanos"]
    return {"P": p, "R": r, "F1": 2 * p * r / (p + r) if p + r else 0.0,
            "P_estrita": pe, "F1_estrito": 2 * pe * r / (pe + r) if pe + r else 0.0}


def percentil(ordenados, q):
    """Percentil com interpolação linear (o padrão do numpy)."""
    h = (len(ordenados) - 1) * q
    i = int(h)
    if i + 1 >= len(ordenados):
        return ordenados[i]
    return ordenados[i] + (h - i) * (ordenados[i + 1] - ordenados[i])


def intervalo(valores):
    o = sorted(valores)
    return [percentil(o, 0.025), percentil(o, 0.975)] if o else None


def bootstrap(por, n_humanos, semente=SEMENTE_BOOTSTRAP, reamostras=REAMOSTRAS):
    """Bootstrap pareado: as mesmas patentes sorteadas para todos os modelos. Devolve (séries, descartadas)."""
    ids, rnd, descartadas = sorted(n_humanos), random.Random(semente), 0
    series = {m: {k: [] for k in METRICAS} for m in por}
    for _ in range(reamostras):
        s = rnd.choices(ids, k=len(ids))
        if not sum(n_humanos[i] for i in s):
            descartadas += 1
            continue
        for m in por:
            v = medidas(totais(por[m], s, n_humanos))
            for k in METRICAS:
                series[m][k].append(v[k])
    return series, descartadas


def regra1(relatorios, modelos=pc.MODELOS):
    """JSON válido em pelo menos 95%; depois, o limite de 20 h, só se algum destes ficar em até 20,00 h."""
    bons = [m for m in modelos if relatorios[m]["json_valido"] >= LIMITE_JSON * relatorios[m]["patentes"]]
    if any(relatorios[m]["horas_para_20_mil"] <= LIMITE_HORAS for m in bons):
        return [m for m in bons if relatorios[m]["horas_para_20_mil"] <= LIMITE_HORAS]
    return bons


def regras_2_e_4(pontos, passa, horas, series, modelos=pc.MODELOS):
    """Regra 2 (maior F1; se o intervalo da diferença para o mais rápido incluir zero, fica o mais rápido) e regra 4."""
    if not passa:
        return {"mais_rapido": None, "vencedor_f1": None, "diferenca_f1": None, "escolhido_regra_2": None,
                "precisao_do_escolhido": None, "vencedor_f1_estrito": None, "escolhido": None}
    rapidez = {m: (horas[m], modelos.index(m)) for m in passa}
    rapido = min(passa, key=rapidez.get)

    def maior(chave):
        topo = max(pontos[m][chave] for m in passa)
        return min((m for m in passa if pontos[m][chave] == topo), key=rapidez.get)
    vencedor = maior("F1")
    diferenca, escolhido = None, rapido
    if vencedor != rapido:
        dif = [a - b for a, b in zip(series[vencedor]["F1"], series[rapido]["F1"])]
        ic = intervalo(dif)
        inclui_zero = ic[0] <= 0 <= ic[1]
        diferenca = {"entre": [vencedor, rapido], "ponto": pontos[vencedor]["F1"] - pontos[rapido]["F1"],
                     "intervalo": ic, "inclui_zero": inclui_zero}
        escolhido = rapido if inclui_zero else vencedor
    return {"mais_rapido": rapido, "vencedor_f1": vencedor, "diferenca_f1": diferenca, "escolhido_regra_2": escolhido,
            "precisao_do_escolhido": pontos[escolhido]["P"], "vencedor_f1_estrito": maior("F1_estrito"),
            "escolhido": escolhido if pontos[escolhido]["P"] >= PRECISAO_MINIMA else None}


def mede(pasta=PASTA, origem=ORIGEM, humanos=pc.HUMANOS, rodada=pc.RODADA, pacote=pc.PACOTE, saida=MEDIDAS):
    """Confere as entradas congeladas, calcula as medidas e aplica as regras. Grava uma vez só."""
    if os.path.exists(saida):
        raise SystemExit(f"{saida} já existe: as medidas são calculadas uma única vez")
    registro, cong = pc.le_json(pasta, "hashes.json"), pc.le_json(pasta, "congelada.json")
    em_branco, julgada = os.path.join(pasta, "planilha_cega.csv"), os.path.join(pasta, "planilha_julgada.csv")
    conferidos = {em_branco: registro["sha256"]["planilha_cega.csv"], julgada: cong["sha256_julgada"],
                  origem: registro["sha256"]["origem.csv"], humanos: registro["entradas"][humanos]}
    for arq, esperado in conferidos.items():
        if sha(arq) != esperado:
            raise SystemExit(f"{arq} não é o arquivo congelado")
    n_humanos = humanos_por_patente(humanos)
    if sum(n_humanos.values()) != pc.HUMANOS_ESPERADOS:
        raise SystemExit("a lista humana não tem os memes do protocolo")
    linhas_b, linhas_j = le_linhas(em_branco), le_linhas(julgada)
    if problemas(linhas_b, linhas_j, n_humanos):
        raise SystemExit("a planilha julgada não passa na conferência")
    por = contagens(linhas_j, le_linhas(origem), n_humanos)
    versao = pc.le_json(pacote, "manifesto.json")["versao"]
    relatorios = {m: pc.le_json(rodada, versao, m, "relatorio.json") for m in pc.MODELOS}
    if any(r["fase"] != "avaliacao" or r["versao_prompt"] != versao for r in relatorios.values()):
        raise SystemExit("relatório que não é da rodada de avaliação")
    series, descartadas = bootstrap(por, n_humanos)
    todos = sorted(n_humanos)
    modelos = {}
    for m in pc.MODELOS:
        t = totais(por[m], todos, n_humanos)
        modelos[m] = {"contagens": {**t, "sim_com_correspondencia": t["corresponde"],
                                    "sim_sem_correspondencia": t["sim"] - t["corresponde"],
                                    "humanos_nao_achados": t["humanos"] - t["achados"],
                                    "chaves_vazias_descartadas": registro["contagens"]["chaves_vazias_descartadas"][m]},
                      "pontos": medidas(t), "intervalos": {k: intervalo(series[m][k]) for k in METRICAS},
                      "json_valido": relatorios[m]["json_valido"], "patentes": relatorios[m]["patentes"],
                      "horas_para_20_mil": relatorios[m]["horas_para_20_mil"]}
    passa = regra1(relatorios)
    regras = regras_2_e_4({m: modelos[m]["pontos"] for m in pc.MODELOS}, passa,
                          {m: relatorios[m]["horas_para_20_mil"] for m in pc.MODELOS}, series)
    resultado = {"calculado_em": datetime.datetime.now().isoformat(timespec="seconds"), "python": platform.python_version(),
                 "semente_bootstrap": SEMENTE_BOOTSTRAP, "reamostras": REAMOSTRAS, "reamostras_descartadas": descartadas,
                 "entradas": {a: h for a, h in conferidos.items()}, "modelos": modelos,
                 "regra_1_passam": passa, **regras}
    with open(saida, "x", encoding="utf-8") as f:
        json.dump(resultado, f, ensure_ascii=False, indent=1)
    return resultado


def mostra(r):
    def f(v):
        return f"{v:.3f}"
    for m, x in r["modelos"].items():
        p, i, c = x["pontos"], x["intervalos"], x["contagens"]
        print(f"== {m}: {c['termos']} termos, {c['sim']} sim ({c['sim_com_correspondencia']} com correspondência), "
              f"{c['nao']} não; {c['achados']} de {c['humanos']} memes humanos achados")
        for k in METRICAS:
            print(f"   {k}: {f(p[k])} [{f(i[k][0])}; {f(i[k][1])}]")
    print("reamostras descartadas:", r["reamostras_descartadas"])
    print("regra 1, passam:", r["regra_1_passam"], "| mais rápido:", r["mais_rapido"])
    print("maior F1:", r["vencedor_f1"], "| maior F1 estrito:", r["vencedor_f1_estrito"])
    d = r["diferenca_f1"]
    if d:
        print(f"diferença de F1 {d['entre'][0]} − {d['entre'][1]}: {f(d['ponto'])} [{f(d['intervalo'][0])}; "
              f"{f(d['intervalo'][1])}], inclui zero: {d['inclui_zero']}")
    print("escolhido pela regra 2:", r["escolhido_regra_2"], "| precisão dele:",
          f(r["precisao_do_escolhido"]) if r["escolhido_regra_2"] else "-")
    print("escolhido depois da regra 4:", r["escolhido"] or "nenhum (precisão abaixo de 0,70)")


def main():
    if sys.argv[1:] == ["mede"]:
        mostra(mede())
        return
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
