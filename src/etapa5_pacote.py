"""Monta a pasta que vai para o Drive (notebooks/piloto_qwen) e a planilha da lista humana de memes.

Uso: py src/etapa5_pacote.py pacote <versao>
     py src/etapa5_pacote.py planilha
"""
import csv
import json
import os
import shutil
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from etapa5_extracao import le_bytes, sha

AMOSTRA = "resultados/etapa5/amostra.csv"
PASTA = "notebooks/piloto_qwen"
PLANILHA = "resultados/etapa5/memes_humanos.csv"


def pacote(versao, pasta=PASTA, amostra=AMOSTRA):
    prompt = f"prompt_memes_{versao}.txt"
    shutil.copyfile(amostra, os.path.join(pasta, "amostra.csv"))
    shutil.copyfile(os.path.join(os.path.dirname(os.path.abspath(__file__)), "etapa5_extracao.py"),
                    os.path.join(pasta, "etapa5_extracao.py"))
    s = {n: sha(le_bytes(pasta, n)) for n in ("amostra.csv", "etapa5_extracao.py", prompt)}
    with open(os.path.join(pasta, "manifesto.json"), "w", encoding="utf-8", newline="\n") as f:
        json.dump({"versao": versao, "prompt": prompt, "sha256": s}, f, indent=1)
    return s


def planilha(amostra=AMOSTRA, saida=PLANILHA):
    with open(amostra, encoding="utf-8-sig", newline="") as f:
        linhas = [r for r in csv.DictReader(f) if r["conferencia_humana"] == "sim"]
    with open(saida, "x", encoding="utf-8-sig", newline="") as f:
        w = csv.writer(f)
        w.writerow(["id", "pedido", "titulo", "resumo", "memes (separados por ;)", "fora do tema? (sim)", "observacao"])
        w.writerows([r["id"], r["pedido"], r["titulo"], r["resumo"], "", "", ""] for r in linhas)
    return len(linhas)


if __name__ == "__main__":
    print(pacote(sys.argv[2]) if sys.argv[1] == "pacote" else planilha())
