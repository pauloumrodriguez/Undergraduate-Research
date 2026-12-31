"""Monta a pasta que vai para o Drive (notebooks/piloto_qwen), congela o prompt e cria a planilha da lista humana.

Uso: py src/etapa5_pacote.py pacote <versao>
     py src/etapa5_pacote.py congela <versao>
     py src/etapa5_pacote.py planilha
"""
import csv
import json
import os
import shutil
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from etapa5_extracao import le_bytes, sha, verifica_pasta

AMOSTRA = "resultados/etapa5/amostra.csv"
PASTA = "notebooks/piloto_qwen"
PLANILHA = "resultados/etapa5/memes_humanos.csv"
PROGRAMA = os.path.join(os.path.dirname(os.path.abspath(__file__)), "etapa5_extracao.py")


def pacote(versao, pasta=PASTA, amostra=AMOSTRA, programa=PROGRAMA):
    prompt = f"prompt_memes_{versao}.txt"
    shutil.copyfile(amostra, os.path.join(pasta, "amostra.csv"))
    shutil.copyfile(programa, os.path.join(pasta, "etapa5_extracao.py"))
    s = {n: sha(le_bytes(pasta, n)) for n in ("amostra.csv", "etapa5_extracao.py", prompt)}
    with open(os.path.join(pasta, "manifesto.json"), "w", encoding="utf-8", newline="\n") as f:
        json.dump({"versao": versao, "prompt": prompt, "sha256": s}, f, indent=1)
    return s


def congela(versao, pasta=PASTA, amostra=AMOSTRA, programa=PROGRAMA):
    """Grava congelado.json uma única vez, só se a pasta, o manifesto e os originais forem os mesmos."""
    m = verifica_pasta(pasta, "ajuste")
    if m["versao"] != versao:
        raise SystemExit(f"o manifesto é da {m['versao']}, não da {versao}: rode pacote {versao} antes")
    for nome, original in (("amostra.csv", amostra), ("etapa5_extracao.py", programa)):
        if sha(le_bytes(original)) != m["sha256"][nome]:
            raise SystemExit(f"{nome} mudou depois do pacote: rode pacote {versao} de novo")
    try:
        with open(os.path.join(pasta, "congelado.json"), "x", encoding="utf-8", newline="\n") as f:
            json.dump({"versao": versao, "prompt": m["prompt"], "sha256": m["sha256"]}, f, indent=1)
    except FileExistsError:
        raise SystemExit("congelado.json já existe: o prompt só se congela uma vez") from None
    return m["sha256"]


def planilha(amostra=AMOSTRA, saida=PLANILHA):
    with open(amostra, encoding="utf-8-sig", newline="") as f:
        linhas = [r for r in csv.DictReader(f) if r["conferencia_humana"] == "sim"]
    with open(saida, "x", encoding="utf-8-sig", newline="") as f:
        w = csv.writer(f)
        w.writerow(["id", "pedido", "titulo", "resumo", "memes (separados por ;)", "fora do tema? (sim)", "observacao"])
        w.writerows([r["id"], r["pedido"], r["titulo"], r["resumo"], "", "", ""] for r in linhas)
    return len(linhas)


if __name__ == "__main__":
    comandos = {"pacote": pacote, "congela": congela, "planilha": planilha}
    if len(sys.argv) < 2 or sys.argv[1] not in comandos or len(sys.argv) != (2 if sys.argv[1] == "planilha" else 3):
        raise SystemExit(__doc__)
    print(comandos[sys.argv[1]](*sys.argv[2:]))
