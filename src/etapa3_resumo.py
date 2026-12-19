"""Resume os CSVs das consultas da etapa 3 por ano e por janela.

Uso: py src/etapa3_resumo.py [pasta]   (padrão: resultados/etapa3)
"""
import csv
import statistics
import sys
from pathlib import Path

JANELAS = [(2005, 2009), (2010, 2014), (2015, 2019), (2020, 2024)]


def ler(caminho):
    with open(caminho, newline="", encoding="utf-8-sig") as f:
        linhas = list(csv.DictReader(f))
    for linha in linhas:
        for k, v in linha.items():
            if v is not None and v.lstrip("-").isdigit():
                linha[k] = int(v)
    return linhas


def pct(a, b):
    return round(100 * a / b, 1) if b else None


def por_ano(linhas02):
    out = []
    for r in linhas02:
        n = r["n_publicacoes"]
        out.append({
            "ano": r["ano_deposito"], "publicacoes": n, "familias": r["n_familias"],
            "pct_com_resumo": pct(r["n_com_resumo"], n), "pct_resumo_pt": pct(r["n_resumo_pt"], n),
            "pct_resumo_en": pct(r["n_resumo_en"], n), "pct_com_ipc": pct(r["n_com_ipc"], n),
            "pct_com_cpc": pct(r["n_com_cpc"], n),
            "pct_algum_depositante_br": pct(r["n_algum_depositante_br"], n),
            "com_data_concessao": r["n_com_data_concessao"], "sem_familia": r["n_sem_familia"],
        })
    return out


def por_janela(linhas02, janelas=JANELAS):
    out = []
    for ini, fim in janelas:
        rs = [r for r in linhas02 if ini <= r["ano_deposito"] <= fim]
        n = sum(r["n_publicacoes"] for r in rs)
        out.append({
            "janela": f"{ini}-{fim}", "anos_presentes": len(rs), "publicacoes": n,
            "familias_soma_anual": sum(r["n_familias"] for r in rs),
            "publicacoes_com_resumo_pt": sum(r["n_resumo_pt"] for r in rs),
            "pct_resumo_pt": pct(sum(r["n_resumo_pt"] for r in rs), n),
        })
    return out


def queda_vs_referencia(linhas02, ref=(2015, 2019)):
    med = statistics.median(r["n_familias"] for r in linhas02 if ref[0] <= r["ano_deposito"] <= ref[1])
    return med, {r["ano_deposito"]: pct(r["n_familias"], med) for r in linhas02}


def totais_batem(linhas02, linhas03, linhas04):
    t = [sum(r["n_publicacoes"] for r in ls) for ls in (linhas02, linhas03, linhas04)]
    return t, len(set(t)) == 1


def por_tipo(linhas03):
    out = {}
    for r in linhas03:
        d = out.setdefault(r["application_kind"], {"publicacoes": 0, "com_resumo": 0})
        d["publicacoes"] += r["n_publicacoes"]
        d["com_resumo"] += r["n_com_resumo"]
    return out


def meses_anomalos(linhas06, ref=(201801, 202212), limiar=0.25, normal=0.5):
    vol = {r["ano_mes_publicacao"]: r["n_publicacoes"] for r in linhas06}
    med = statistics.median(v for m, v in vol.items() if ref[0] <= m <= ref[1])
    meses, m = [], min(vol)
    while m <= max(vol):
        meses.append(m)
        m = m + 1 if m % 100 < 12 else (m // 100 + 1) * 100 + 1
    baixos = [(m, vol.get(m, 0)) for m in meses if vol.get(m, 0) < limiar * med]
    ultimo_normal = max(m for m in meses if vol.get(m, 0) >= normal * med)
    return med, baixos, ultimo_normal


def resumo_amostra(linhas05):
    tam = [len(r["resumo_pt"] or "") for r in linhas05]
    com = [t for t in tam if t > 0]
    return {
        "n": len(linhas05),
        "sem_titulo_nem_resumo": sum(1 for r in linhas05 if not r["titulo_pt"] and not r["resumo_pt"]),
        "sem_ipc": sum(1 for r in linhas05 if not r["ipcs"]),
        "com_depositante_br": sum(1 for r in linhas05 if "(BR)" in (r["depositantes"] or "")),
        "resumo_pt_caracteres_min_mediana_max": (min(com), statistics.median(com), max(com)) if com else None,
    }


JANELAS_PLANOS = {"A-treino": (2006, 2010), "A-teste": (2011, 2015),
                  "B-treino": (2010, 2014), "B-teste": (2013, 2017)}


def cobertura_por_janela(linhas07, tipo="A", janelas=JANELAS_PLANOS):
    out = []
    for nome, (ini, fim) in janelas.items():
        rs = [r for r in linhas07 if r["application_kind"] == tipo and ini <= r["ano_deposito"] <= fim]
        fam = sum(r["n_familias"] for r in rs)
        pt = sum(r["n_familias_com_resumo_pt"] for r in rs)
        br = sum(r["n_familias_algum_depositante_br"] for r in rs)
        out.append({"janela": nome, "anos": f"{ini}-{fim}", "tipo": tipo, "familias": fam,
                    "familias_com_resumo_pt": pt, "pct_resumo_pt": pct(pt, fam),
                    "pct_depositante_br": pct(br, fam), "anos_presentes": len(rs)})
    return out


def gravar(caminho, linhas):
    with open(caminho, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(linhas[0]))
        w.writeheader()
        w.writerows(linhas)


def main(pasta="resultados/etapa3"):
    p = Path(pasta)
    l02 = ler(p / "02_resumo_por_ano.csv")
    l03 = ler(p / "03_tipo_de_documento.csv")
    l04 = ler(p / "04_idiomas.csv")

    t, ok = totais_batem(l02, l03, l04)
    print(f"Total de publicações (02, 03, 04): {t}  -> batem? {ok}")

    anos = por_ano(l02)
    med, rel = queda_vs_referencia(l02)
    print(f"\nMediana anual de famílias 2015-2019: {med}")
    print("ano  famílias  %da_mediana  %resumo_pt  %resumo_en  %ipc  %dep_BR  concessão  sem_família")
    for a in anos:
        print(f"{a['ano']}  {a['familias']:>7}  {rel[a['ano']]:>10}  {a['pct_resumo_pt']:>9}"
              f"  {a['pct_resumo_en']:>9}  {a['pct_com_ipc']:>5}  {a['pct_algum_depositante_br']:>6}"
              f"  {a['com_data_concessao']:>8}  {a['sem_familia']:>10}")

    jan = por_janela(l02)
    print("\nPor janela:")
    for j in jan:
        print("  ", j)

    print("\nPor tipo de pedido (03):")
    for k, d in sorted(por_tipo(l03).items(), key=lambda kv: -kv[1]["publicacoes"]):
        print(f"   {k}: {d['publicacoes']} publicações, {pct(d['com_resumo'], d['publicacoes'])}% com resumo")

    tot04 = sum(r["n_publicacoes"] for r in l04)
    print("\nIdiomas do resumo (04), % das publicações:")
    agg = {}
    for r in l04:
        agg[r["idiomas_resumo"] or "(sem resumo)"] = agg.get(r["idiomas_resumo"] or "(sem resumo)", 0) + r["n_publicacoes"]
    for k, v in sorted(agg.items(), key=lambda kv: -kv[1]):
        print(f"   {k}: {v} ({pct(v, tot04)}%)")

    if (p / "06_datas_de_publicacao.csv").exists():
        med, baixos, ult = meses_anomalos(ler(p / "06_datas_de_publicacao.csv"))
        print(f"\nConsulta 06: mediana mensal de publicações 2018-2022 = {med}")
        print(f"   último mês com volume >= 50% da mediana: {ult}")
        print(f"   meses abaixo de 25% da mediana (mês, publicações): {baixos}")
    if (p / "05_amostra.csv").exists():
        print("\nConsulta 05 (amostra de 20, depósito em 2015):", resumo_amostra(ler(p / "05_amostra.csv")))

    if (p / "07_familias_com_resumo.csv").exists():
        l07 = ler(p / "07_familias_com_resumo.csv")
        print("\nConsulta 07: % de famílias com resumo em português, por ano (A = invenção, U = modelo de utilidade):")
        for r in l07:
            print(f"   {r['ano_deposito']} {r['application_kind']}: {r['n_familias']:>6} famílias,"
                  f" {pct(r['n_familias_com_resumo_pt'], r['n_familias']):>5}% com resumo,"
                  f" {pct(r['n_familias_algum_depositante_br'], r['n_familias']):>5}% com depositante BR")
        cob = cobertura_por_janela(l07, "A") + cobertura_por_janela(l07, "U")
        print("\nConsulta 07 por janela dos planos A e B:")
        for c in cob:
            print("  ", c)
        gravar(p / "cobertura_por_janela.csv", cob)

    gravar(p / "resumo_por_ano.csv", anos)
    gravar(p / "resumo_por_janela.csv", jan)
    print(f"\nGravados: {p / 'resumo_por_ano.csv'}, {p / 'resumo_por_janela.csv'}")


if __name__ == "__main__":
    main(*sys.argv[1:])
