"""
Baixa o Alcorão completo (português + árabe) e salva em data/alcorao_pt.json.

Uso (na raiz do projeto):
    python scripts/baixar_alcorao.py
    python scripts/baixar_alcorao.py --edicao pt.elhayek

Depois, faça commit de data/alcorao_pt.json para o app no Heroku já subir com o texto completo.
"""
import argparse
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from rag import corpus  # noqa: E402

if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--edicao", default=corpus.EDICAO_PT, help="edição de api.alquran.cloud (ex.: pt.elhayek)")
    args = ap.parse_args()
    corpus.EDICAO_PT = args.edicao

    print(f"Baixando edição '{args.edicao}' de api.alquran.cloud …")
    dados = corpus.baixar_da_api(timeout=120)
    with open(corpus.ARQ_COMPLETO, "w", encoding="utf-8") as f:
        json.dump(dados, f, ensure_ascii=False)
    print(f"OK: {len(dados['passagens'])} versículos salvos em {corpus.ARQ_COMPLETO}")
